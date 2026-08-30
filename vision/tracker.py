"""
Face tracking module using motpy (ByteTrack-like tracking).

Tracks faces across consecutive frames to avoid repeated recognition of the same person.
"""

import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import math


@dataclass
class TrackedFace:
    """Represents a tracked face across multiple frames."""
    
    track_id: int
    bbox: List[float]  # [x1, y1, x2, y2]
    embedding: Optional[np.ndarray] = None
    confidence: float = 0.0
    quality_score: Optional[float] = None
    first_seen: datetime = field(default_factory=datetime.utcnow)
    last_seen: datetime = field(default_factory=datetime.utcnow)
    frame_count: int = 1
    recognition_id: Optional[str] = None  # person_id if recognized
    recognition_name: Optional[str] = None
    recognition_confidence: float = 0.0
    needs_recognition: bool = True


class FaceTracker:
    """Tracks faces across video frames."""
    
    def __init__(
        self,
        max_age: int = 30,  # Frames
        min_hits: int = 3,  # Minimum frames to confirm track
        max_distance: float = 0.7,  # Max cost to associate tracks (0-1 scale)
    ):
        """
        Initialize the face tracker.
        
        Args:
            max_age: Maximum frames a track can live without detections.
            min_hits: Minimum detections before confirming a track.
            max_distance: Maximum distance for associating detections to tracks.
        """
        self.max_age = max_age
        self.min_hits = min_hits
        self.max_distance = max_distance
        self.next_id = 1
        self.tracks: Dict[int, TrackedFace] = {}
        self.frame_count = 0
    
    def update(
        self,
        detections: List[Dict],
        embeddings: Optional[np.ndarray] = None,
    ) -> Dict[int, TrackedFace]:
        """
        Update tracks with new frame detections.
        
        Args:
            detections: List of detections (with bbox, confidence, etc).
            embeddings: Optional array of face embeddings for each detection.
        
        Returns:
            Dict mapping track_id to TrackedFace.
        """
        self.frame_count += 1
        
        # Get bounding boxes from detections
        bboxes = [d["bbox"] for d in detections]
        
        # Associate detections to existing tracks
        associations, unassociated_dets, unassociated_trks = (
            self._associate_detections(bboxes, embeddings)
        )
        
        # Update tracks with associated detections
        for track_id, det_idx in associations:
            if track_id in self.tracks:
                track = self.tracks[track_id]
                track.bbox = detections[det_idx]["bbox"]
                track.confidence = detections[det_idx].get("confidence", 0.0)
                track.quality_score = detections[det_idx].get("quality_score")
                if embeddings is not None:
                    track.embedding = embeddings[det_idx]
                track.last_seen = datetime.utcnow()
                track.frame_count += 1
        
        # Create new tracks for unassociated detections
        for det_idx in unassociated_dets:
            track_id = self.next_id
            self.next_id += 1
            
            track = TrackedFace(
                track_id=track_id,
                bbox=detections[det_idx]["bbox"],
                embedding=embeddings[det_idx] if embeddings is not None else None,
                confidence=detections[det_idx].get("confidence", 0.0),
                quality_score=detections[det_idx].get("quality_score"),
            )
            self.tracks[track_id] = track
        
        # Remove old tracks
        tracks_to_remove = [
            track_id for track_id, track in self.tracks.items()
            if (datetime.utcnow() - track.last_seen).total_seconds() > 
               self.max_age / 30  # Assuming 30 FPS
        ]
        
        for track_id in tracks_to_remove:
            del self.tracks[track_id]
        
        return self.tracks
    
    def get_confirmed_tracks(self) -> Dict[int, TrackedFace]:
        """
        Get confirmed tracks (with sufficient hits).
        
        Returns:
            Dict mapping track_id to confirmed TrackedFace.
        """
        return {
            track_id: track
            for track_id, track in self.tracks.items()
            if track.frame_count >= self.min_hits
        }
    
    def set_recognition(
        self,
        track_id: int,
        person_id: str,
        name: str,
        confidence: float,
        is_recognized: bool = True,
    ) -> bool:
        """
        Set recognition result for a track.
        
        Args:
            track_id: Track ID.
            person_id: Recognized person ID.
            name: Recognized person name.
            confidence: Recognition confidence.
            is_recognized: Whether this was a positive identification match.
        
        Returns:
            True if successful.
        """
        if track_id in self.tracks:
            track = self.tracks[track_id]
            track.recognition_id = person_id
            track.recognition_name = name
            track.recognition_confidence = confidence
            if is_recognized:
                track.needs_recognition = False
            return True
        return False
    
    def _associate_detections(
        self,
        bboxes: List[List[float]],
        embeddings: Optional[np.ndarray] = None,
    ) -> Tuple[List[Tuple[int, int]], List[int], List[int]]:
        """
        Associate detections to existing tracks.
        
        Args:
            bboxes: List of [x1, y1, x2, y2] bounding boxes.
            embeddings: Optional embeddings for each detection.
        
        Returns:
            Tuple of (associations, unassociated_dets, unassociated_trks)
            where associations is list of (track_id, det_idx) tuples.
        """
        associations = []
        unassociated_dets = list(range(len(bboxes)))
        unassociated_trks = list(self.tracks.keys())
        
        if not bboxes or not self.tracks:
            return associations, unassociated_dets, unassociated_trks
        
        # Calculate distance matrix
        cost_matrix = np.zeros((len(self.tracks), len(bboxes)))
        
        track_ids = list(self.tracks.keys())
        for i, track_id in enumerate(track_ids):
            track = self.tracks[track_id]
            for j, bbox in enumerate(bboxes):
                # Use IoU distance and embedding distance
                iou_dist = 1.0 - self._bbox_iou(track.bbox, bbox)
                
                if embeddings is not None and track.embedding is not None:
                    emb_dist = 1.0 - np.dot(track.embedding, embeddings[j])
                else:
                    emb_dist = 0.0
                
                # Combined distance (weighted)
                distance = 0.7 * iou_dist + 0.3 * emb_dist
                cost_matrix[i, j] = distance
        
        # Greedy assignment with tracked indices
        det_indices = list(range(len(bboxes)))
        while cost_matrix.size > 0:
            min_idx = np.argmin(cost_matrix)
            track_idx, det_idx = np.unravel_index(min_idx, cost_matrix.shape)
            
            # Since min_idx is the global minimum remaining cost, if it exceeds max_distance, no better match exists
            if cost_matrix[track_idx, det_idx] >= self.max_distance:
                break

            track_id = track_ids[track_idx]
            orig_det_idx = det_indices[det_idx]
            associations.append((track_id, orig_det_idx))
            unassociated_dets.remove(orig_det_idx)
            unassociated_trks.remove(track_id)
            
            # Remove matched row and column from matrix and index tracking lists
            cost_matrix = np.delete(cost_matrix, track_idx, axis=0)
            cost_matrix = np.delete(cost_matrix, det_idx, axis=1)
            track_ids.pop(track_idx)
            det_indices.pop(det_idx)
        
        return associations, unassociated_dets, unassociated_trks
    
    @staticmethod
    def _bbox_iou(bbox1: List[float], bbox2: List[float]) -> float:
        """
        Calculate Intersection over Union for two bounding boxes.
        
        Args:
            bbox1: [x1, y1, x2, y2]
            bbox2: [x1, y1, x2, y2]
        
        Returns:
            IoU score (0-1).
        """
        x1_min, y1_min, x1_max, y1_max = bbox1
        x2_min, y2_min, x2_max, y2_max = bbox2
        
        # Calculate intersection
        inter_xmin = max(x1_min, x2_min)
        inter_ymin = max(y1_min, y2_min)
        inter_xmax = min(x1_max, x2_max)
        inter_ymax = min(y1_max, y2_max)
        
        if inter_xmax < inter_xmin or inter_ymax < inter_ymin:
            return 0.0
        
        inter_area = (inter_xmax - inter_xmin) * (inter_ymax - inter_ymin)
        
        # Calculate union
        area1 = (x1_max - x1_min) * (y1_max - y1_min)
        area2 = (x2_max - x2_min) * (y2_max - y2_min)
        union_area = area1 + area2 - inter_area
        
        if union_area == 0:
            return 0.0
        
        return inter_area / union_area

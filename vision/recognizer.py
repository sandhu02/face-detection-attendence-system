import numpy as np
from insightface.app import FaceAnalysis


class FaceRecognizer:

    def __init__(self):
        self.app = FaceAnalysis(
            name="buffalo_l"
        )

        # CPU
        self.app.prepare(
            ctx_id=-1,
            det_size=(640, 640)
        )

    def get_faces(self, image):
        """
        Detect faces and generate ArcFace embeddings.
        """
        return self.app.get(image)

    def get_embedding(self, image):
        """
        Returns the normalized ArcFace embedding
        for the largest face in the image.
        """

        faces = self.get_faces(image)

        if not faces:
            return None

        # Select largest face
        face = max(
            faces,
            key=lambda f: (f.bbox[2] - f.bbox[0]) *
                          (f.bbox[3] - f.bbox[1])
        )

        return face.normed_embedding.astype(np.float32)

    @staticmethod
    def similarity(embedding1, embedding2):
        """
        Cosine similarity between normalized embeddings.
        """

        return float(
            np.dot(embedding1, embedding2)
        )
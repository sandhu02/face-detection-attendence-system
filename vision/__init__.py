"""
Vision package for face detection, tracking, recognition, and quality assessment.
Includes runtime compatibility patches for third-party libraries (insightface / scikit-image).
"""

import warnings

# Suppress scikit-image FutureWarning from insightface face alignment
warnings.filterwarnings(
    "ignore",
    category=FutureWarning,
    message=r".*`estimate` is deprecated.*",
)

# Runtime compatibility patch for insightface if using newer scikit-image
try:
    from skimage import transform as trans
    import insightface.utils.face_align as face_align

    if hasattr(trans.SimilarityTransform, "from_estimate"):
        _orig_estimate_norm = face_align.estimate_norm

        def _patched_estimate_norm(lmk, image_size=112, mode="arcface"):
            assert lmk.shape == (5, 2)
            assert image_size % 112 == 0 or image_size % 128 == 0
            if image_size % 112 == 0:
                ratio = float(image_size) / 112.0
                diff_x = 0
            else:
                ratio = float(image_size) / 128.0
                diff_x = 8.0 * ratio
            dst = face_align.arcface_dst * ratio
            dst[:, 0] += diff_x
            tform = trans.SimilarityTransform.from_estimate(lmk, dst)
            return tform.params[0:2, :]

        face_align.estimate_norm = _patched_estimate_norm
except Exception:
    pass

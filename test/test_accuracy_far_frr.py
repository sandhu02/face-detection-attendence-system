"""
Recognition Accuracy & Threshold Stress Test (FAR / FRR Evaluation)
====================================================================
Simulates large-scale enrolled person populations (N = 100 to 1,000+) 
with synthetic intra-person variants (same person across photos) and 
inter-person variants (different persons).

Evaluates False Acceptance Rate (FAR), False Rejection Rate (FRR), 
and identifies the Equal Error Rate (EER) threshold for optimal accuracy.
"""

import sys
import numpy as np
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def generate_base_face_embedding() -> np.ndarray:
    """Generates a random 512-D float32 normalized face embedding vector."""
    vec = np.random.randn(512).astype(np.float32)
    return vec / np.linalg.norm(vec)


def generate_intra_person_variant(base_vec: np.ndarray, noise_std: float = 0.18) -> np.ndarray:
    """
    Generates a realistic variant embedding for the same person 
    (simulating lighting, expression, or slight angle differences).
    """
    noise = np.random.randn(512).astype(np.float32) * noise_std
    variant = base_vec + noise
    return variant / np.linalg.norm(variant)


def run_far_frr_evaluation(num_persons: int = 500, variants_per_person: int = 5, noise_std: float = 0.18):
    """
    Evaluates FAR and FRR across a sweep of cosine similarity thresholds.
    """
    print("\n" + "=" * 70)
    print(f"   RECOGNITION ACCURACY & FAR / FRR ACCURACY TEST (N={num_persons} Persons)   ")
    print("=" * 70)
    print(f"Parameters:")
    print(f"  - Enrolled Persons (N):         {num_persons}")
    print(f"  - Test Variants per Person:    {variants_per_person}")
    print(f"  - Intra-Person Perturbation:   std = {noise_std}\n")


    # Step 1: Generate base enrolled templates
    enrolled_embeddings = np.stack([generate_base_face_embedding() for _ in range(num_persons)])

    # Step 2: Generate Positive Pairs (Same Person variants)
    positive_sims = []
    for i in range(num_persons):
        base = enrolled_embeddings[i]
        for _ in range(variants_per_person):
            variant = generate_intra_person_variant(base, noise_std=noise_std)
            sim = float(np.dot(base, variant))
            positive_sims.append(sim)

    # Step 3: Generate Negative Pairs (Different Person matches)
    # Cross-match random queries against enrolled gallery
    num_neg_samples = min(20000, num_persons * (num_persons - 1) // 2)
    idx1 = np.random.randint(0, num_persons, size=num_neg_samples)
    idx2 = np.random.randint(0, num_persons, size=num_neg_samples)
    mask = idx1 != idx2
    idx1, idx2 = idx1[mask], idx2[mask]

    negative_sims = np.sum(enrolled_embeddings[idx1] * enrolled_embeddings[idx2], axis=1).tolist()

    positive_sims = np.array(positive_sims)
    negative_sims = np.array(negative_sims)

    print(f"Generated:")
    print(f"  - Positive Pairs (Same Person):      {len(positive_sims):,}")
    print(f"  - Negative Pairs (Different Person): {len(negative_sims):,}")
    print(f"  - True Match Cosine Similarity:      Mean = {np.mean(positive_sims):.4f}, Std = {np.std(positive_sims):.4f}")
    print(f"  - Impostor Match Cosine Similarity:  Mean = {np.mean(negative_sims):.4f}, Std = {np.std(negative_sims):.4f}")


    # Step 4: Sweep Thresholds from 0.20 to 0.80
    thresholds = np.arange(0.20, 0.81, 0.05)
    print("\n-------------------------------------------------------------------------")
    print(f"{'Threshold':^10} | {'FAR (%)':^12} | {'FRR (%)':^12} | {'Accuracy (%)':^14} | {'Notes':^15}")
    print("-------------------------------------------------------------------------")

    best_threshold = 0.50
    min_eer_diff = 100.0

    for tau in thresholds:
        far = np.mean(negative_sims >= tau) * 100  # False Acceptance Rate
        frr = np.mean(positive_sims < tau) * 100   # False Rejection Rate
        acc = (np.mean(positive_sims >= tau) + np.mean(negative_sims < tau)) / 2.0 * 100

        eer_diff = abs(far - frr)
        note = ""
        if eer_diff < min_eer_diff:
            min_eer_diff = eer_diff
            best_threshold = tau
            note = "[Optimal EER]"

        print(f"{tau:^10.2f} | {far:^12.3f} | {frr:^12.3f} | {acc:^14.2f} | {note:^15}")

    print("-------------------------------------------------------------------------")
    print(f"\nEvaluation Summary:")
    print(f"  - Recommended Threshold (Equal Error Rate): {best_threshold:.2f}")
    print(f"  - At Threshold {best_threshold:.2f}:")
    far_opt = np.mean(negative_sims >= best_threshold) * 100
    frr_opt = np.mean(positive_sims < best_threshold) * 100
    print(f"      - False Acceptance Rate (FAR):  {far_opt:.3f}%")
    print(f"      - False Rejection Rate (FRR):   {frr_opt:.3f}%")
    print("=========================================================================\n")



if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="FAR/FRR Recognition Accuracy Benchmark.")
    parser.add_argument("--persons", type=int, default=500, help="Number of simulated enrolled persons")
    parser.add_argument("--variants", type=int, default=5, help="Test face variants per person")
    parser.add_argument("--noise", type=float, default=0.18, help="Intra-person embedding variance noise")
    args = parser.parse_args()

    run_far_frr_evaluation(num_persons=args.persons, variants_per_person=args.variants, noise_std=args.noise)

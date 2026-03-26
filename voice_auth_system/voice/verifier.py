import numpy as np
from fastdtw import fastdtw
from scipy.spatial.distance import euclidean


def compare_mfcc(ref, live):

    if ref is None or live is None:
        return float("inf")

    ref = ref.T
    live = live.T

    try:
        distance, path = fastdtw(ref, live, dist=euclidean)

        # 🔥 NORMALIZE DISTANCE (VERY IMPORTANT)
        distance = distance / len(path)

        return distance

    except Exception as e:
        print("⚠️ DTW error:", e)
        return float("inf")


def is_match(distance, threshold=1.1):
    # Normalized DTW distance for matching phrases is typically 0.3 - 0.7
    # Different phrases or silence usually yield > 1.5
    return distance < threshold
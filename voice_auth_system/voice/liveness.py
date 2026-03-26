import librosa
import numpy as np


def extract_liveness_features(wav_path, sr=16000):
    y, sr = librosa.load(wav_path, sr=sr)

    # Short-time energy
    energy = np.sum(y ** 2) / len(y)

    # Energy variation
    frame_energy = librosa.feature.rms(y=y)[0]
    energy_std = np.std(frame_energy)

    # Spectral flatness
    flatness = np.mean(librosa.feature.spectral_flatness(y=y))

    return {
        "energy": energy,
        "energy_std": energy_std,
        "flatness": flatness
    }
def is_live_voice(features):
    """
    Returns (is_live, reason)
    """

    if features["energy_std"] < 0.01:
        return False, "Low energy variation (possible replay)"

    if features["flatness"] > 0.35:
        return False, "High spectral flatness (speaker playback)"

    return True, "Live voice detected"

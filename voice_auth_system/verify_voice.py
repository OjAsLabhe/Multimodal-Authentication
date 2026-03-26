import os
import numpy as np
import librosa

from voice_auth_system.audio.recorder import record_audio
from voice_auth_system.voice.mfcc import extract_mfcc
from voice_auth_system.voice.verifier import compare_mfcc, is_match
from voice_auth_system.voice.liveness import extract_liveness_features, is_live_voice


def verify_voice():

    print("\n🎙️ VOICE VERIFICATION")

    phrase = "my voice verifies my identity"
    print(f'➡️ "{phrase}"')
    print("🎤 Speak now...")

    base_dir = os.path.dirname(os.path.dirname(__file__))
    data_dir = os.path.join(base_dir, "data")

    live_path = os.path.join(data_dir, "voice_live.wav")

    print("🎤 Recording...")
    record_audio(live_path, duration=3)
    print("✅ Recording complete")

    y, sr = librosa.load(live_path, sr=16000)

    if np.mean(np.abs(y)) < 0.01:
        print("❌ No speech detected")
        return False

    live_mfcc = extract_mfcc(live_path)

    distances = []

    for i in range(3):
        ref_path = os.path.join(data_dir, f"phrase_{i}.npy")

        if os.path.exists(ref_path):
            ref = np.load(ref_path)
            dist = compare_mfcc(ref, live_mfcc)
            distances.append(dist)

    if not distances:
        print("❌ No reference voice")
        return False

    best = min(distances)

    print(f"📏 DTW Distance: {best:.2f}")

    match = is_match(best)

    if match:
        print("✅ VOICE MATCHED")
    else:
        print("❌ VOICE NOT MATCHED")

    features = extract_liveness_features(live_path)
    live = is_live_voice(features)

    if live:
        print("🫁 Live voice detected")
    else:
        print("⚠️ Possible spoof")

    return match and live


if __name__ == "__main__":
    verify_voice()
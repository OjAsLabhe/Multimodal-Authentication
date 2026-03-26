import os
import numpy as np
from voice_auth_system.audio.recorder import record_audio
from voice_auth_system.voice.mfcc import extract_mfcc


PHRASES = [
    "secure access confirmed",
    "my voice verifies my identity",
    "authentication successful"
]


def register_voice():

    os.makedirs("data", exist_ok=True)

    print("🎙️ VOICE REGISTRATION")

    for idx, phrase in enumerate(PHRASES):

        print(f'\nPhrase {idx+1}: "{phrase}"')
        print("🎤 Speak now...")

        wav_path = f"data/phrase_{idx}.wav"
        mfcc_path = f"data/phrase_{idx}.npy"

        print("🎤 Recording...")
        record_audio(wav_path, duration=3)
        print("✅ Done")

        mfcc = extract_mfcc(wav_path)

        if mfcc is not None:
            np.save(mfcc_path, mfcc)
            print("✅ Saved")
        else:
            print("❌ Failed, retrying...")
            return register_voice()

    print("\n🎉 Voice registration completed")


if __name__ == "__main__":
    register_voice()
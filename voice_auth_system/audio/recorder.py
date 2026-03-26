import sounddevice as sd
import numpy as np
from scipy.io.wavfile import write
import time


def record_audio(filename, duration=5, sample_rate=16000):
    print(f"🎙️ Recording for {duration} seconds...")
    audio = sd.rec(
        int(duration * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype=np.float32
    )
    sd.wait()

    audio = np.squeeze(audio)
    write(filename, sample_rate, audio)

    print(f"✅ Audio saved to {filename}")


if __name__ == "__main__":
    record_audio("data/test_voice.wav", duration=5)
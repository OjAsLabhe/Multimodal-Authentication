import numpy as np
import librosa

def extract_mfcc(wav_path, sr=16000):

    try:
        y, sr = librosa.load(wav_path, sr=sr)
        y = np.nan_to_num(y)

        if len(y) < 100:
            return None

        mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)

        # 🔥 CRITICAL FIX: NORMALIZATION
        mfcc = (mfcc - np.mean(mfcc)) / (np.std(mfcc) + 1e-6)

        return mfcc

    except Exception as e:
        print("⚠️ MFCC error:", e)
        return None
from flask import Flask, render_template, request, jsonify
import base64
import numpy as np
import cv2
import pickle
import os
import time

# Core logic imports instead of CLI wrappers
from voice_auth_system.voice.mfcc import extract_mfcc
from voice_auth_system.voice.verifier import compare_mfcc, is_match
from voice_auth_system.voice.liveness import extract_liveness_features, is_live_voice
from faceauthsystem.final_auth_engine import FaceVerifier

app = Flask(__name__)

# Initialize Face system
verifier = FaceVerifier()

# Ensure data directories exist
os.makedirs("faceauthsystem/data", exist_ok=True)
os.makedirs("data", exist_ok=True)

FACE_PATH = "faceauthsystem/data/face_embedding.pkl"


# =========================
# HOME
# =========================
@app.route("/")
def home():
    return render_template("index.html")


# =========================
# REGISTER (FACE + VOICE)
# =========================
@app.route("/register", methods=["POST"])
def register():
    try:
        # ---------- FACE ----------
        image = request.form.get("image")
        if not image:
            return jsonify({"result": "❌ No image provided", "success": False})

        img_bytes = base64.b64decode(image.split(",")[1])
        np_arr = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

        faces = verifier.get_faces(frame)
        if len(faces) == 0:
            return jsonify({"result": "❌ No face detected in frame", "success": False})

        with open(FACE_PATH, "wb") as f:
            pickle.dump(faces[0].embedding, f)

        # Update the reference for subsequent verifies seamlessly
        verifier.load_reference()

        # ---------- VOICE ----------
        import librosa
        for i in range(3):
            audio_file = request.files.get(f"audio_{i}")
            if not audio_file:
                return jsonify({"result": f"❌ Audio {i+1} missing", "success": False})
            
            wav_path = f"data/voice_register_{i}.wav"
            audio_file.save(wav_path)
            
            # Check for silence using librosa like original script did
            y, sr = librosa.load(wav_path, sr=16000)
            if np.mean(np.abs(y)) < 0.005:  # lowered slightly to accommodate web mics
                return jsonify({"result": f"❌ No speech detected in phrase {i+1} (silence)", "success": False})
            
            mfcc = extract_mfcc(wav_path)
            if mfcc is not None:
                np.save(f"data/phrase_{i}.npy", mfcc)
            else:
                return jsonify({"result": f"❌ Failed to extract phrase {i+1}", "success": False})

        return jsonify({"result": "✅ Face + Voice Registered Successfully", "success": True})
    except Exception as e:
        return jsonify({"result": f"❌ Error: {str(e)}", "success": False})


# =========================
# VERIFY FACE
# =========================
@app.route("/verify_face", methods=["POST"])
def verify_face():
    try:
        # ---------- FACE ----------
        image = request.json.get("image")
        if not image:
             return jsonify({"match": False, "error": "No image provided"})
             
        img_bytes = base64.b64decode(image.split(",")[1])
        np_arr = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

        if not os.path.exists(FACE_PATH):
            return jsonify({"match": False, "error": "No face registered"})

        if verifier.ref_embedding is None:
            verifier.load_reference()

        match, sim = verifier.verify(frame)
        
        if not match and sim == 0.0:
            return jsonify({"match": False, "error": "No face detected in frame"})

        return jsonify({"match": bool(match), "sim": float(sim)})
    except Exception as e:
        return jsonify({"match": False, "error": str(e)})

# =========================
# VERIFY VOICE
# =========================
@app.route("/verify_voice", methods=["POST"])
def verify_voice():
    try:
        start = time.time()
        audio_file = request.files.get("audio")
        phrase_idx = request.form.get("phrase_idx", "0")
        
        if not audio_file:
            return jsonify({"match": False, "error": "No audio provided"})
        
        live_path = "data/voice_live.wav"
        audio_file.save(live_path)
        
        # Check for silence
        import librosa
        y, sr = librosa.load(live_path, sr=16000)
        if np.mean(np.abs(y)) < 0.005:
            return jsonify({"match": False, "error": "No speech detected (silence)"})
        
        live_mfcc = extract_mfcc(live_path)
        if live_mfcc is None:
            return jsonify({"match": False, "error": "Could not extract MFCC"})
            
        ref_path = f"data/phrase_{phrase_idx}.npy"
        if not os.path.exists(ref_path):
             return jsonify({"match": False, "error": "No voice registered"})
             
        ref = np.load(ref_path)
        dist = compare_mfcc(ref, live_mfcc)
        match = is_match(dist)
        
        # Verify Liveness
        features = extract_liveness_features(live_path)
        live_flag, live_reason = is_live_voice(features)

        final = bool(match and live_flag)
        
        print(f"🎙️ VOICE CHECK: dist={dist:.2f}, match={match}, live={live_flag} ({live_reason}) -> FINAL: {final}")
        
        return jsonify({
            "match": final,
            "dist": float(dist),
            "live": bool(live_flag),
            "match_only": bool(match),
            "duration": round(time.time() - start, 2)
        })
    except Exception as e:
        return jsonify({"match": False, "error": str(e)})


if __name__ == "__main__":
    app.run(debug=True)
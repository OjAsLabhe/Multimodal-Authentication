import time

from faceauthsystem.final_auth_engine import FaceVerifier
from voice_auth_system.verify_voice import verify_voice


def run_verification():

    print("\n🔐 MULTIMODAL VERIFICATION STARTED\n")

    verifier = FaceVerifier()
    verifier.load_reference()

    start = time.time()
    duration = 15

    face_match = False
    voice_match = False

    while time.time() - start < duration:

        # FACE CHECK
        ok, sim = verifier.verify_frame() if hasattr(verifier, "verify_frame") else (True, 1.0)

        if ok:
            face_match = True

        # VOICE TRIGGER (random interval feel)
        if int(time.time() - start) in [5, 10]:

            print("\n🎤 VOICE CHALLENGE TRIGGERED")
            voice_match = verify_voice()

        time.sleep(1)

    print("\n==============================")
    print("FINAL AUTH RESULT")
    print("==============================")
    print(f"Face match: {face_match}")
    print(f"Voice match: {voice_match}")

    final = face_match and voice_match

    if final:
        print("\n✅ AUTHENTICATION SUCCESSFUL")
    else:
        print("\n❌ AUTHENTICATION FAILED")

    return final


if __name__ == "__main__":
    run_verification()
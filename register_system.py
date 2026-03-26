from faceauthsystem.register_face_onnx import register_face
from voice_auth_system.register_voice import register_voice


def run_registration():

    print("\n📸 FACE REGISTRATION\n")
    register_face()

    print("\n🎤 VOICE REGISTRATION\n")
    register_voice()

    print("\n✅ REGISTRATION COMPLETE")


if __name__ == "__main__":
    run_registration()
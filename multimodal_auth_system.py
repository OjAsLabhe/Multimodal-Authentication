import cv2
import time
import random
import threading

# Face system
from faceauthsystem.final_auth_engine import FaceVerifier
from faceauthsystem.liveness.blink import BlinkDetector
from faceauthsystem.liveness.head_motion import HeadMotionDetector

# Voice system
from voice_auth_system.verify_voice import verify_voice

# ================================
# SETTINGS
# ================================

SESSION_DURATION = 15
VOICE_CHALLENGES = 2

# ================================
# INITIALIZE FACE SYSTEM
# ================================

verifier = FaceVerifier()
verifier.load_reference()

blink = BlinkDetector()
motion = HeadMotionDetector()

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Camera not accessible")
    exit()

# ================================
# STATE VARIABLES
# ================================

face_match = False
blink_seen = False
motion_seen = False

voice_verified_count = 0

# random voice trigger times
voice_times = sorted(random.sample(range(3, SESSION_DURATION-2), VOICE_CHALLENGES))

voice_running = False

# ================================
# VOICE THREAD
# ================================

def run_voice_check():

    global voice_verified_count
    global voice_running

    voice_running = True

    print("\n🎤 VOICE CHALLENGE TRIGGERED")
    result = verify_voice()

    if result:
        print("✅ Voice Verified")
        voice_verified_count += 1
    else:
        print("❌ Voice Verification Failed")

    voice_running = False

# ================================
# START AUTH SESSION
# ================================

print("\n🔐 MULTIMODAL AUTHENTICATION STARTED")
print("Face verification running...")
print("Voice challenges at:", voice_times)

start_time = time.time()
trigger_index = 0

while True:

    ret, frame = cap.read()
    if not ret:
        break

    elapsed = int(time.time() - start_time)

    # ============================
    # FACE VERIFICATION
    # ============================

    match, similarity = verifier.verify(frame)

    if match:
        face_match = True

    blink_now, blink_count = blink.update(frame)
    motion_now = motion.update(frame)

    if blink_now:
        blink_seen = True

    if motion_now:
        motion_seen = True

    # ============================
    # RANDOM VOICE TRIGGER
    # ============================

    if trigger_index < len(voice_times):

        if elapsed >= voice_times[trigger_index] and not voice_running:

            voice_thread = threading.Thread(target=run_voice_check)
            voice_thread.start()

            trigger_index += 1

    # ============================
    # DISPLAY
    # ============================

    cv2.putText(frame, f"Time: {elapsed}s / {SESSION_DURATION}s", (20,40),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,255),2)

    cv2.putText(frame, f"Face match: {face_match}", (20,70),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0),2)

    cv2.putText(frame, f"Blinks: {blink_count}", (20,100),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,0),2)

    cv2.putText(frame, f"Head motion: {motion_seen}", (20,130),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,200,0),2)

    cv2.putText(frame, f"Voice verified: {voice_verified_count}", (20,160),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200,255,200),2)

    cv2.imshow("Multimodal Auth", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

    if elapsed >= SESSION_DURATION:
        break

cap.release()
cv2.destroyAllWindows()

# ================================
# FINAL RESULT
# ================================

print("\n==============================")
print("FINAL AUTHENTICATION RESULT")
print("==============================")

print("Face match:", face_match)
print("Blink detected:", blink_seen)
print("Head motion detected:", motion_seen)
print("Voice verifications:", voice_verified_count)

if face_match and blink_seen and motion_seen and voice_verified_count >= 1:

    print("\n✅ AUTHENTICATION SUCCESSFUL")

else:

    print("\n❌ AUTHENTICATION FAILED")
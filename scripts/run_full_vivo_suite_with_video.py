import os
import subprocess
import time

DEVICE = "10BE3H02PL0007Y"
VIDEO_REMOTE = "/sdcard/vivo_v228_workflow.mp4"
VIDEO_LOCAL_DIR = os.path.abspath("GO-ON_FINAL_AUDIT/VIDEO_EVIDENCE/MOBILE_WORKFLOWS")
os.makedirs(VIDEO_LOCAL_DIR, exist_ok=True)
VIDEO_LOCAL = os.path.join(VIDEO_LOCAL_DIR, "VIVO_V228_PHYSICAL_WORKFLOW.mp4")

def main():
    print("Starting screenrecord on Vivo V2334 in background...")
    # Start screenrecord
    rec_proc = subprocess.Popen([
        "adb", "-s", DEVICE, "shell", "screenrecord", "--time-limit", "180", "--bit-rate", "4000000", VIDEO_REMOTE
    ])
    time.sleep(2)

    try:
        print("Running role testing suite...")
        import sys
        sys.path.insert(0, os.path.abspath("scripts"))
        import test_remaining_roles
        test_remaining_roles.main()
    finally:
        print("Stopping screenrecord...")
        # Send SIGINT to screenrecord
        subprocess.run(["adb", "-s", DEVICE, "shell", "pkill", "-2", "screenrecord"])
        time.sleep(3)
        rec_proc.terminate()
        rec_proc.wait(timeout=5)

        print(f"Pulling video from {VIDEO_REMOTE} to {VIDEO_LOCAL}...")
        subprocess.run(["adb", "-s", DEVICE, "pull", VIDEO_REMOTE, VIDEO_LOCAL])
        if os.path.exists(VIDEO_LOCAL):
            sz = os.path.getsize(VIDEO_LOCAL)
            print(f"Video saved successfully! Size: {sz} bytes")
            # Copy to artifact directory as well
            artifact_dir = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"
            import shutil
            shutil.copy2(VIDEO_LOCAL, os.path.join(artifact_dir, "VIVO_V228_PHYSICAL_WORKFLOW.mp4"))
            print("Copied video to artifact directory")

if __name__ == "__main__":
    main()

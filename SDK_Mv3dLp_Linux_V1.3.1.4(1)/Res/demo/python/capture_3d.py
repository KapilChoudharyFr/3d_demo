# -- coding: utf-8 --
"""
Interactive 3D Laser Scanner Capture Tool
==========================================
- Prompts user to start capture (y/n)
- Shows where files are being saved
- Counts how many scans have been captured
- Prompts user to stop at any time
"""

import sys
import os
import ctypes
from ctypes import pointer, byref
import datetime
import threading

from Mv3dLpImport.Mv3dLpApi import *
from Mv3dLpImport.Mv3dLpDefine import *
from Mv3dLpImport.Mv3dLpDefine import (
    ImageType_Depth, ImageType_Profile,
    FileType_TIFF_F32, FileType_PLY
)

# ─────────────────────────────────────────────────────────────────────────────
# CONFIG — change these if needed
# ─────────────────────────────────────────────────────────────────────────────
SAVE_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "captured_scans")
DEVICE_INDEX = 0          # which camera to use if multiple are found
GRAB_TIMEOUT_MS = 2000    # how long to wait for each frame (milliseconds)
# ─────────────────────────────────────────────────────────────────────────────


def print_banner():
    print("=" * 60)
    print("   3D Laser Scanner — Interactive Capture Tool")
    print("=" * 60)


def find_and_connect():
    """Discover cameras on network and connect to the first one."""
    print("\n🔍 Searching for 3D cameras on network...")

    nDeviceNum = ctypes.c_uint(0)
    ret = Mv3dLp.MV3D_LP_GetDeviceNumber(byref(nDeviceNum))
    if ret != 0:
        print(f"  ❌ Failed to enumerate devices. Error: 0x{ret:08X}")
        sys.exit(1)

    if nDeviceNum.value == 0:
        print("  ❌ No cameras found on the network.")
        print("     → Make sure the camera is powered on and connected.")
        sys.exit(1)

    print(f"  ✅ Found {nDeviceNum.value} camera(s).\n")

    # List all found devices
    stDeviceList = MV3D_LP_DEVICE_INFO_LIST()
    Mv3dLp.MV3D_LP_GetDeviceList(pointer(stDeviceList.DeviceInfo[0]), 20, byref(nDeviceNum))

    for i in range(nDeviceNum.value):
        model = "".join(chr(c) for c in stDeviceList.DeviceInfo[i].chModelName if c != 0)
        sn    = "".join(chr(c) for c in stDeviceList.DeviceInfo[i].chSerialNumber if c != 0)
        ip    = "".join(chr(c) for c in stDeviceList.DeviceInfo[i].chCurrentIp if c != 0)
        print(f"  [{i}]  Model: {model.strip()}  |  SN: {sn.strip()}  |  IP: {ip.strip()}")

    # Connect to DEVICE_INDEX
    camera = Mv3dLp()
    sn_bytes = stDeviceList.DeviceInfo[DEVICE_INDEX].chSerialNumber
    print(f"\n  🔗 Connecting to device [{DEVICE_INDEX}]...")
    ret = camera.MV3D_LP_OpenDeviceBySN(sn_bytes)
    if ret != 0:
        print(f"  ❌ Failed to open device. Error: 0x{ret:08X}")
        sys.exit(1)

    print("  ✅ Connected successfully!")
    return camera


def ensure_save_folder():
    """Create the output folder if it doesn't exist."""
    os.makedirs(SAVE_FOLDER, exist_ok=True)


def generate_filename(image_type, scan_count):
    """Auto-generate a timestamped filename."""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    if image_type == ImageType_Depth:
        return os.path.join(SAVE_FOLDER, f"depth_{scan_count:04d}_{timestamp}.tiff")
    elif image_type == ImageType_Profile:
        return os.path.join(SAVE_FOLDER, f"profile_{scan_count:04d}_{timestamp}.ply")
    else:
        return os.path.join(SAVE_FOLDER, f"frame_{scan_count:04d}_{timestamp}.bin")


def ask_stop():
    """Ask in a separate thread whether to stop."""
    ans = input("\n  ⏸  Stop capturing? (y/n): ").strip().lower()
    return ans == 'y'


def run_capture(camera):
    """Main capture loop."""
    ensure_save_folder()

    print(f"\n📂 Files will be saved to:")
    print(f"   {SAVE_FOLDER}\n")

    # Start scanning
    ret = camera.MV3D_LP_StartMeasure()
    if ret != 0:
        print(f"  ❌ Failed to start measurement. Error: 0x{ret:08X}")
        camera.MV3D_LP_CloseDevice()
        sys.exit(1)

    print("  ✅ Camera scanning started.\n")
    print("─" * 60)
    print(f"  {'Scan #':<8} {'Type':<12} {'Size':<18} {'File Saved'}")
    print("─" * 60)

    scan_count = 0
    stop_flag = threading.Event()

    def stop_listener():
        """Background thread: waits for user to press Enter to stop."""
        input("\n  >> Press  ENTER  at any time to stop capturing...\n")
        stop_flag.set()

    listener = threading.Thread(target=stop_listener, daemon=True)
    listener.start()

    try:
        while not stop_flag.is_set():
            stImageData = MV3D_LP_IMAGE_DATA()
            ret = camera.MV3D_LP_GetImage(pointer(stImageData), GRAB_TIMEOUT_MS)

            if ret != 0:
                # Timeout or no frame — just retry
                continue

            # Skip invalid/dropped frames
            if not stImageData.bValid:
                print(f"  ⚠️  Frame {scan_count+1} dropped (packet loss), skipping.")
                continue

            scan_count += 1

            # Determine type label
            if stImageData.enImageType == ImageType_Depth:
                type_label = "Depth (TIFF)"
                file_type  = FileType_TIFF_F32
            elif stImageData.enImageType == ImageType_Profile:
                type_label = "Profile (PLY)"
                file_type  = FileType_PLY
            else:
                type_label = f"Other(0x{stImageData.enImageType:08X})"
                file_type  = FileType_BMP

            # Generate save path
            save_path = generate_filename(stImageData.enImageType, scan_count)

            # Save the file
            ret_save = camera.MV3D_LP_SaveImage(
                pointer(stImageData),
                file_type,
                save_path.encode('utf-8')
            )

            size_kb = stImageData.nDataLen / 1024
            if ret_save == 0:
                print(f"  #{scan_count:<7} {type_label:<12} {size_kb:>7.1f} KB    ✅ {os.path.basename(save_path)}")
            else:
                print(f"  #{scan_count:<7} {type_label:<12} {size_kb:>7.1f} KB    ❌ Save failed (0x{ret_save:08X})")

    except KeyboardInterrupt:
        print("\n\n  ⚠️  Interrupted by Ctrl+C.")

    return scan_count


def main():
    print_banner()

    # Ask user to start
    print()
    choice = input("  Start capture? (y/n): ").strip().lower()
    if choice != 'y':
        print("  Exiting. Goodbye!")
        sys.exit(0)

    # Connect to camera
    camera = find_and_connect()

    print()
    choice = input("  Camera ready. Begin scanning now? (y/n): ").strip().lower()
    if choice != 'y':
        print("  Closing camera and exiting.")
        camera.MV3D_LP_CloseDevice()
        sys.exit(0)

    # Run the capture loop
    total_scans = run_capture(camera)

    # Cleanup
    print("\n" + "─" * 60)
    print(f"  🛑 Capture stopped.")
    print(f"  📊 Total scans captured : {total_scans}")
    print(f"  📂 Files saved in       : {SAVE_FOLDER}")
    print("─" * 60)

    camera.MV3D_LP_StopMeasure()
    camera.MV3D_LP_CloseDevice()
    print("\n  ✅ Camera disconnected. Done!\n")


if __name__ == "__main__":
    main()

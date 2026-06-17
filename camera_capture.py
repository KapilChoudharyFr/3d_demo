# -- coding: utf-8 --
"""
Camera Capture Module
=====================
Wraps the MV3D Laser Profiler SDK to provide:
  - One-time camera initialization
  - A single-shot capture function (capture ONE .ply point cloud and stop)
  - Proper cleanup/shutdown

Usage from Flask:
    from camera_capture import CameraCapture
    cam = CameraCapture()
    cam.initialize()           # call once at startup
    filepath = cam.capture()   # call each time the frontend button is clicked
    cam.shutdown()             # call on app exit
"""

import sys
import os
import ctypes
from ctypes import pointer, byref
import datetime
import threading

# ── Add the SDK demo/python directory to sys.path so we can import the SDK ──
SDK_PYTHON_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "SDK_Mv3dLp_Linux_V1.3.1.4(1)", "Res", "demo", "python"
)
if SDK_PYTHON_DIR not in sys.path:
    sys.path.insert(0, SDK_PYTHON_DIR)

from Mv3dLpImport.Mv3dLpApi import *
from Mv3dLpImport.Mv3dLpDefine import *
from Mv3dLpImport.Mv3dLpDefine import (
    ImageType_Depth,
    FileType_PLY,
    MV3D_LP_ENUM_IMAGEMODE,
)

# ── Image mode constants ──
ImageMode_Origin_Image     = 1
ImageMode_PointCloud_Image = 4
ImageMode_Range_Image      = 7

# ── Default save folder ──
DEFAULT_SAVE_FOLDER = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "captured_scans"
)


class CameraCapture:
    """Encapsulates the 3D camera lifecycle and provides single-shot capture."""

    def __init__(self, save_folder=None, device_index=0, grab_timeout_ms=2000):
        self.save_folder = save_folder or DEFAULT_SAVE_FOLDER
        self.device_index = device_index
        self.grab_timeout_ms = grab_timeout_ms

        self._camera = None
        self._initialized = False
        self._measuring = False
        self._lock = threading.Lock()        # prevents concurrent captures
        self._scan_count = 0

    # ──────────────────────────────────────────────────────────────────
    # Initialisation: discover devices → open → set image mode → start
    # ──────────────────────────────────────────────────────────────────
    def initialize(self):
        """Discover, connect, configure, and start the camera.
        Call this ONCE (e.g. when Flask app starts up).
        """
        if self._initialized:
            print("[CameraCapture] Already initialised — skipping.")
            return

        # 1) Discover devices
        nDeviceNum = ctypes.c_uint(0)
        ret = Mv3dLp.MV3D_LP_GetDeviceNumber(byref(nDeviceNum))
        if ret != 0:
            raise RuntimeError(f"Failed to enumerate devices. Error: 0x{ret:08X}")
        if nDeviceNum.value == 0:
            raise RuntimeError("No 3D camera found on the network.")

        print(f"[CameraCapture] Found {nDeviceNum.value} device(s).")

        # 2) Get device list
        stDeviceList = MV3D_LP_DEVICE_INFO_LIST()
        Mv3dLp.MV3D_LP_GetDeviceList(
            pointer(stDeviceList.DeviceInfo[0]), 20, byref(nDeviceNum)
        )

        for i in range(nDeviceNum.value):
            model = "".join(
                chr(c) for c in stDeviceList.DeviceInfo[i].chModelName if c != 0
            )
            sn = "".join(
                chr(c) for c in stDeviceList.DeviceInfo[i].chSerialNumber if c != 0
            )
            print(f"  [{i}]  Model: {model.strip()}  |  SN: {sn.strip()}")

        # 3) Open device
        self._camera = Mv3dLp()
        sn_bytes = stDeviceList.DeviceInfo[self.device_index].chSerialNumber
        ret = self._camera.MV3D_LP_OpenDeviceBySN(sn_bytes)
        if ret != 0:
            raise RuntimeError(f"Failed to open device. Error: 0x{ret:08X}")
        print("[CameraCapture] Device opened successfully.")

        # 4) Set image mode to Range Image (depth)
        param = MV3D_LP_PARAM()
        param.ParamInfo.stEnumParam.nCurValue = ImageMode_Range_Image
        ret = self._camera.MV3D_LP_SetParam(
            MV3D_LP_ENUM_IMAGEMODE.encode("ascii"), param
        )
        # Some cameras may not support this — log but don't fail
        if ret != 0:
            print(f"[CameraCapture] Warning: set image mode returned 0x{ret:08X}")

        # 5) Start measurement
        ret = self._camera.MV3D_LP_StartMeasure()
        if ret != 0:
            self._camera.MV3D_LP_CloseDevice()
            raise RuntimeError(f"Failed to start measurement. Error: 0x{ret:08X}")
        self._measuring = True

        # 6) Ensure output directory exists
        os.makedirs(self.save_folder, exist_ok=True)

        self._initialized = True
        print(f"[CameraCapture] Initialised. Files → {self.save_folder}")

    # ──────────────────────────────────────────────────────────────────
    # Single-shot capture
    # ──────────────────────────────────────────────────────────────────
    def capture(self):
        """Grab frames until we get ONE depth frame, convert to point cloud,
        save as .ply, and return the absolute path to the saved file.

        Follows the exact same flow as BasicDemo_DepthToPointCloud.py:
        - MV3D_LP_GetImage → check ImageType_Depth
        - MV3D_LP_MapDepthToPointCloud
        - MV3D_LP_SaveImage with "" (SDK auto-generates the filename)
        - Then we find the generated file and move it to our save folder.

        Raises RuntimeError on failure.
        """
        if not self._initialized:
            raise RuntimeError("Camera not initialised. Call initialize() first.")

        with self._lock:
            max_attempts = 50  # safety limit so we don't loop forever
            for attempt in range(max_attempts):
                stImageData = MV3D_LP_IMAGE_DATA()
                ret = self._camera.MV3D_LP_GetImage(
                    pointer(stImageData), self.grab_timeout_ms
                )
                if ret != 0:
                    # Timeout / no frame — retry
                    continue

                print(
                    f"[CameraCapture] Got frame: "
                    f"FrameNum={stImageData.nFrameNum}, "
                    f"DataLen={stImageData.nDataLen}, "
                    f"Size={stImageData.nWidth}x{stImageData.nHeight}, "
                    f"Type=0x{stImageData.enImageType:08X}"
                )

                if stImageData.enImageType == ImageType_Depth:
                    # ── Convert depth → point cloud (exactly like the demo) ──
                    stPointCloudImageData = MV3D_LP_IMAGE_DATA()
                    ret = self._camera.MV3D_LP_MapDepthToPointCloud(
                        pointer(stImageData), pointer(stPointCloudImageData)
                    )
                    if ret != 0:
                        raise RuntimeError(
                            f"MapDepthToPointCloud failed. Error: 0x{ret:08X}"
                        )

                    # ── Snapshot existing .ply files in CWD before saving ──
                    import glob
                    cwd = os.getcwd()
                    existing_plys = set(glob.glob(os.path.join(cwd, "*.ply")))

                    # ── Save exactly like the original demo: pass "" ──
                    ret = self._camera.MV3D_LP_SaveImage(
                        pointer(stPointCloudImageData), FileType_PLY, ""
                    )
                    if ret != 0:
                        raise RuntimeError(
                            f"SaveImage (PLY) failed. Error: 0x{ret:08X}"
                        )

                    # ── Find the newly created file ──
                    new_plys = set(glob.glob(os.path.join(cwd, "*.ply"))) - existing_plys
                    if not new_plys:
                        # Fallback: find newest .ply in CWD
                        all_plys = glob.glob(os.path.join(cwd, "*.ply"))
                        if all_plys:
                            new_plys = {max(all_plys, key=os.path.getmtime)}
                        else:
                            raise RuntimeError(
                                "SaveImage succeeded but no new .ply file found in CWD"
                            )

                    sdk_filepath = new_plys.pop()

                    # ── Move to our save folder with a clean name ──
                    self._scan_count += 1
                    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H_%M_%S_%f")[:-3]
                    final_name = f"Image_Cloud_{timestamp}.ply"
                    final_path = os.path.join(self.save_folder, final_name)

                    import shutil
                    shutil.move(sdk_filepath, final_path)

                    print(f"[CameraCapture] ✅ Saved: {final_path}")
                    return final_path

            # If we exhausted all attempts without a depth frame
            raise RuntimeError(
                f"No depth frame received after {max_attempts} attempts."
            )

    # ──────────────────────────────────────────────────────────────────
    # Shutdown
    # ──────────────────────────────────────────────────────────────────
    def shutdown(self):
        """Stop measurement and close the device. Call on app exit."""
        if self._camera is None:
            return
        if self._measuring:
            self._camera.MV3D_LP_StopMeasure()
            self._measuring = False
            print("[CameraCapture] Measurement stopped.")
        self._camera.MV3D_LP_CloseDevice()
        self._initialized = False
        print("[CameraCapture] Device closed.")

    # ──────────────────────────────────────────────────────────────────
    # Properties
    # ──────────────────────────────────────────────────────────────────
    @property
    def is_ready(self):
        return self._initialized and self._measuring

    @property
    def scan_count(self):
        return self._scan_count

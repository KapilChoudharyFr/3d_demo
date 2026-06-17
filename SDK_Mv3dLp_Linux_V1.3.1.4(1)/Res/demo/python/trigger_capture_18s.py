# -- coding: utf-8 --
import sys
import ctypes
import os
import datetime
from Mv3dLpImport.Mv3dLpApi import *
from Mv3dLpImport.Mv3dLpDefine import *

ParamType_Int = 2
ParamType_Float = 3
ParamType_Enum = 4

# Map ImageType from Define if not present
try:
    from Mv3dLpImport.Mv3dLpDefine import ImageType_Depth, FileType_PLY
except ImportError:
    ImageType_Depth = 0x011000B8
    FileType_PLY = 1

def set_enum(camera, key, val):
    p = MV3D_LP_PARAM()
    p.enParamType = ParamType_Enum
    p.ParamInfo.stEnumParam.nCurValue = val
    r = camera.MV3D_LP_SetParam(key.encode('ascii'), byref(p))
    print(f"  Set {key}={val} -> {'OK' if r==0 else f'FAIL 0x{r:x}'}")

def set_int(camera, key, val):
    p = MV3D_LP_PARAM()
    p.enParamType = ParamType_Int
    p.ParamInfo.stIntParam.nCurValue = val
    r = camera.MV3D_LP_SetParam(key.encode('ascii'), byref(p))
    print(f"  Set {key}={val} -> {'OK' if r==0 else f'FAIL 0x{r:x}'}")

if __name__ == "__main__":
    nDeviceNum = ctypes.c_uint(0)
    Mv3dLp.MV3D_LP_GetDeviceNumber(byref(nDeviceNum))
    if nDeviceNum.value == 0:
        print("No device found!")
        sys.exit()

    stDeviceList = MV3D_LP_DEVICE_INFO_LIST()
    Mv3dLp.MV3D_LP_GetDeviceList(pointer(stDeviceList.DeviceInfo[0]), 20, byref(nDeviceNum))

    camera = Mv3dLp()
    ret = camera.MV3D_LP_OpenDeviceBySN(stDeviceList.DeviceInfo[0].chSerialNumber)
    if ret != 0:
        print(f"Open failed 0x{ret:x}")
        sys.exit()
    print("Device opened successfully!")

    # --- Configure for 18-second triggered capture ---
    print("\nConfiguring camera settings...")
    set_enum(camera, "TriggerMode", 1)              # Trigger ON
    set_enum(camera, "TriggerSource", 7)             # Software trigger
    set_int(camera, "AcquisitionBurstFrameCount", 16200)  # 900Hz * 18s = 16200 lines

    # Start measurement (camera is armed, waiting for trigger)
    ret = camera.MV3D_LP_StartMeasure()
    if ret != 0:
        print(f"StartMeasure failed 0x{ret:x}")
        camera.MV3D_LP_CloseDevice()
        sys.exit()

    print("\n==================================================")
    print("Camera is armed and waiting.")
    input("Press ENTER to send Software Trigger and start the 18s scan...")
    print("==================================================")

    # Fire the software trigger — scan starts NOW
    ret = camera.MV3D_LP_SoftTrigger()
    print(f"SoftTrigger -> {'OK' if ret==0 else f'FAIL 0x{ret:x}'}")
    print("Scanning for ~18 seconds... please wait...")

    # Wait for the complete frame (timeout = 25 seconds to be safe)
    stImageData = MV3D_LP_IMAGE_DATA()
    ret = camera.MV3D_LP_GetImage(pointer(stImageData), 25000)

    if ret == 0:
        print(f"\n✅ Got image! Frame#{stImageData.nFrameNum}, "
              f"Size={stImageData.nDataLen/1024:.0f}KB, "
              f"W={stImageData.nWidth}, H={stImageData.nHeight}")

        # Save as PLY
        save_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "captured_ply")
        os.makedirs(save_dir, exist_ok=True)
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        fname = os.path.join(save_dir, f"scan_18s_{ts}.ply")

        if stImageData.enImageType == ImageType_Depth:
            print("Mapping Depth Image to Point Cloud...")
            stPC = MV3D_LP_IMAGE_DATA()
            r2 = camera.MV3D_LP_MapDepthToPointCloud(pointer(stImageData), pointer(stPC))
            if r2 == 0:
                print(f"Saving point cloud...")
                r_save = camera.MV3D_LP_SaveImage(pointer(stPC), FileType_PLY, fname.encode('utf-8'))
                if r_save == 0:
                    print(f"✅ Saved point cloud: {fname}")
                else:
                    print(f"❌ Save image failed with error: 0x{r_save:x}")
            else:
                print(f"❌ MapDepthToPointCloud failed with error: 0x{r2:x}")
        else:
            print("Saving image directly...")
            r_save = camera.MV3D_LP_SaveImage(pointer(stImageData), FileType_PLY, fname.encode('utf-8'))
            if r_save == 0:
                print(f"✅ Saved point cloud: {fname}")
            else:
                print(f"❌ Save image failed with error: 0x{r_save:x}")
    else:
        print(f"\n❌ GetImage failed! ret=0x{ret:x} (or timed out)")

    camera.MV3D_LP_StopMeasure()
    camera.MV3D_LP_CloseDevice()
    print("\nDevice closed. Done!")

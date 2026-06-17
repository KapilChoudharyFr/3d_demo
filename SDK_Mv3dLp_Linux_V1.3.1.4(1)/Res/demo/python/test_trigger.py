# -- coding: utf-8 --
import sys
import ctypes
from Mv3dLpImport.Mv3dLpApi import *
from Mv3dLpImport.Mv3dLpDefine import *

ParamType_Enum = 4

if __name__ == "__main__":
    nDeviceNum = ctypes.c_uint(0)
    nDeviceNum_p = byref(nDeviceNum)
    ret = Mv3dLp.MV3D_LP_GetDeviceNumber(nDeviceNum_p)
    if ret != 0 or nDeviceNum.value == 0:
        print("No device found or enum failed.")
        sys.exit()

    stDeviceList = MV3D_LP_DEVICE_INFO_LIST()
    ret = Mv3dLp.MV3D_LP_GetDeviceList(pointer(stDeviceList.DeviceInfo[0]), 20, nDeviceNum_p)
    
    camera = Mv3dLp()
    ret = camera.MV3D_LP_OpenDeviceBySN(stDeviceList.DeviceInfo[0].chSerialNumber)
    if ret != 0:
        print("Open device failed ret:", ret)
        sys.exit()
    print("Device opened successfully!")

    # Helper function to get ENUM param
    def get_enum_param(key):
        param = MV3D_LP_PARAM()
        ret = camera.MV3D_LP_GetParam(key.encode('ascii'), byref(param))
        if ret == 0:
            supported = []
            for j in range(param.ParamInfo.stEnumParam.nSupportedNum):
                supported.append(param.ParamInfo.stEnumParam.nSupportValue[j])
            print(f"[{key}] Current Value: {param.ParamInfo.stEnumParam.nCurValue} | Supported Values: {supported}")
            return param.ParamInfo.stEnumParam.nCurValue, supported
        else:
            print(f"Failed to get {key}, ret[0x{ret:x}]")
            return None, []

    # Helper function to set ENUM param
    def set_enum_param(key, val):
        param = MV3D_LP_PARAM()
        param.enParamType = ParamType_Enum
        param.ParamInfo.stEnumParam.nCurValue = val
        ret = camera.MV3D_LP_SetParam(key.encode('ascii'), byref(param))
        if ret == 0:
            print(f"Successfully set {key} to {val}")
        else:
            print(f"Failed to set {key} to {val}, ret[0x{ret:x}]")

    try:
        while True:
            print("\n===============================")
            print("   Camera Settings Controller  ")
            print("===============================")
            print("1. View Current Settings")
            print("2. Set TriggerMode (0=Off / 1=On)")
            print("3. Set TriggerSource (Line/Encoder/etc.)")
            print("4. Set ImageMode (Origin/PointCloud/Range/etc.)")
            print("5. Quit")
            print("===============================")
            choice = input("Enter choice (1-5): ").strip()

            if choice == '1':
                print("\n--- Current Settings ---")
                get_enum_param("TriggerMode")
                get_enum_param("TriggerSource")
                get_enum_param("ImageMode")
            elif choice == '2':
                cur, supported = get_enum_param("TriggerMode")
                val_str = input(f"Enter new TriggerMode value (e.g. {supported}): ").strip()
                if val_str.isdigit():
                    set_enum_param("TriggerMode", int(val_str))
            elif choice == '3':
                cur, supported = get_enum_param("TriggerSource")
                val_str = input(f"Enter new TriggerSource value (e.g. {supported}): ").strip()
                if val_str.isdigit():
                    set_enum_param("TriggerSource", int(val_str))
            elif choice == '4':
                cur, supported = get_enum_param("ImageMode")
                val_str = input(f"Enter new ImageMode value (e.g. {supported}): ").strip()
                if val_str.isdigit():
                    set_enum_param("ImageMode", int(val_str))
            elif choice == '5' or not choice:
                break
            else:
                print("Invalid choice, try again.")
    except KeyboardInterrupt:
        print("\nExiting...")
    finally:
        camera.MV3D_LP_CloseDevice()
        print("Device closed.")

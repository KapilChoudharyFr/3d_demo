# -- coding: utf-8 --
import sys
import ctypes
from Mv3dLpImport.Mv3dLpApi import *
from Mv3dLpImport.Mv3dLpDefine import *

ParamType_Bool = 1
ParamType_Int = 2
ParamType_Float = 3
ParamType_Enum = 4
ParamType_String = 5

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

    possible_params = [
        # Name, Type
        ("Height", ParamType_Int),
        ("Width", ParamType_Int),
        ("AcquisitionFrameRate", ParamType_Float),
        ("AcquisitionLineRate", ParamType_Float),
        ("AcquisitionBurstFrameCount", ParamType_Int),
        ("FrameBurst", ParamType_Int),
        ("LineCount", ParamType_Int),
        ("AcquisitionLineCount", ParamType_Int),
        ("MovingSpeed", ParamType_Float),
        ("Speed", ParamType_Float),
        ("ConveyorSpeed", ParamType_Float),
        ("WorkingDistance", ParamType_Float),
        ("WD", ParamType_Float),
        ("Exposure", ParamType_Float),
        ("Gain", ParamType_Float),
    ]

    print("\n--- Querying All Possible Parameters ---")
    for key, p_type in possible_params:
        param = MV3D_LP_PARAM()
        ret = camera.MV3D_LP_GetParam(key.encode('ascii'), byref(param))
        if ret == 0:
            if p_type == ParamType_Int or param.enParamType == ParamType_Int:
                print(f"[{key}] Integer - Cur: {param.ParamInfo.stIntParam.nCurValue}, Min: {param.ParamInfo.stIntParam.nMin}, Max: {param.ParamInfo.stIntParam.nMax}")
            elif p_type == ParamType_Float or param.enParamType == ParamType_Float:
                print(f"[{key}] Float - Cur: {param.ParamInfo.stFloatParam.fCurValue:.3f}, Min: {param.ParamInfo.stFloatParam.fMin:.3f}, Max: {param.ParamInfo.stFloatParam.fMax:.3f}")
            else:
                print(f"[{key}] Type {param.enParamType}")
        else:
            # Try other parameter types if key failed
            found = False
            for test_type in [ParamType_Int, ParamType_Float, ParamType_Enum, ParamType_Bool]:
                param_test = MV3D_LP_PARAM()
                param_test.enParamType = test_type
                ret_t = camera.MV3D_LP_GetParam(key.encode('ascii'), byref(param_test))
                if ret_t == 0:
                    print(f"[{key}] Found with Type {test_type}!")
                    found = True
                    break
            if not found:
                pass # print(f"[{key}] Not found (ret: 0x{ret:x})")

    camera.MV3D_LP_CloseDevice()
    print("Device closed.")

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

    def set_int_param(key, val):
        param = MV3D_LP_PARAM()
        param.enParamType = ParamType_Int
        param.ParamInfo.stIntParam.nCurValue = val
        ret_s = camera.MV3D_LP_SetParam(key.encode('ascii'), byref(param))
        if ret_s == 0:
            print(f"Successfully set {key} to {val}")
        else:
            print(f"Failed to set {key} to {val}, ret[0x{ret_s:x}]")

    def set_float_param(key, val):
        param = MV3D_LP_PARAM()
        param.enParamType = ParamType_Float
        param.ParamInfo.stFloatParam.fCurValue = val
        ret_s = camera.MV3D_LP_SetParam(key.encode('ascii'), byref(param))
        if ret_s == 0:
            print(f"Successfully set {key} to {val}")
        else:
            print(f"Failed to set {key} to {val}, ret[0x{ret_s:x}]")

    print("\n--- Applying Requested Parameters ---")
    
    # 1. Frame Rate (fps) -> AcquisitionFrameRate = 900.0
    set_float_param("AcquisitionFrameRate", 900.0)

    # 2. Frame Burst -> AcquisitionBurstFrameCount = 5000
    set_int_param("AcquisitionBurstFrameCount", 5000)

    # 3. Working Distance -> WorkingDistance = 100.0
    set_float_param("WorkingDistance", 100.0)

    # 4. Height -> Height = 4000 (Let's check if this is accepted)
    set_int_param("Height", 4000)

    # Let's query them again to verify what actually applied
    print("\n--- Verification ---")
    def query_param(key, param_type):
        param = MV3D_LP_PARAM()
        ret_q = camera.MV3D_LP_GetParam(key.encode('ascii'), byref(param))
        if ret_q == 0:
            if param_type == ParamType_Int:
                print(f"[{key}] Cur: {param.ParamInfo.stIntParam.nCurValue}, Min: {param.ParamInfo.stIntParam.nMin}, Max: {param.ParamInfo.stIntParam.nMax}")
            elif param_type == ParamType_Float:
                print(f"[{key}] Cur: {param.ParamInfo.stFloatParam.fCurValue:.3f}")
        else:
            print(f"[{key}] Failed to query")

    query_param("AcquisitionFrameRate", ParamType_Float)
    query_param("AcquisitionBurstFrameCount", ParamType_Int)
    query_param("WorkingDistance", ParamType_Float)
    query_param("Height", ParamType_Int)

    camera.MV3D_LP_CloseDevice()
    print("Device closed.")

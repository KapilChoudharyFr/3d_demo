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

    def query_param(key, param_type):
        param = MV3D_LP_PARAM()
        ret = camera.MV3D_LP_GetParam(key.encode('ascii'), byref(param))
        if ret == 0:
            if param_type == ParamType_Int:
                print(f"[{key}] Integer - Cur: {param.ParamInfo.stIntParam.nCurValue}, Min: {param.ParamInfo.stIntParam.nMin}, Max: {param.ParamInfo.stIntParam.nMax}, Inc: {param.ParamInfo.stIntParam.nInc}")
                return param.ParamInfo.stIntParam.nCurValue
            elif param_type == ParamType_Float:
                print(f"[{key}] Float - Cur: {param.ParamInfo.stFloatParam.fCurValue:.3f}, Min: {param.ParamInfo.stFloatParam.fMin:.3f}, Max: {param.ParamInfo.stFloatParam.fMax:.3f}")
                return param.ParamInfo.stFloatParam.fCurValue
            elif param_type == ParamType_Enum:
                supported = [param.ParamInfo.stEnumParam.nSupportValue[j] for j in range(param.ParamInfo.stEnumParam.nSupportedNum)]
                print(f"[{key}] Enum - Cur: {param.ParamInfo.stEnumParam.nCurValue}, Supported: {supported}")
                return param.ParamInfo.stEnumParam.nCurValue
        else:
            print(f"[{key}] Failed to query (ret: 0x{ret:x})")
        return None

    print("\n--- Querying Parameters ---")
    query_param("Height", ParamType_Int)
    query_param("Width", ParamType_Int)
    query_param("TriggerMode", ParamType_Enum)
    query_param("TriggerSource", ParamType_Enum)
    query_param("ExposureTime", ParamType_Float)
    query_param("Gain", ParamType_Float)
    query_param("AcquisitionLineRate", ParamType_Float)
    query_param("AcquisitionFrameRate", ParamType_Float)

    camera.MV3D_LP_CloseDevice()
    print("Device closed.")

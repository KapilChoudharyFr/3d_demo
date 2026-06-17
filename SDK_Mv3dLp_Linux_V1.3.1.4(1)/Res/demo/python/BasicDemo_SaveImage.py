# -- coding: utf-8 --
import sys
import threading
from Mv3dLpImport.Mv3dLpApi import *
from Mv3dLpImport.Mv3dLpDefine import *
import ctypes
import os

from Mv3dLpImport.Mv3dLpDefine import ImageType_Depth, ImageType_Profile, FileType_BMP, FileType_PLY

g_bExit = False



if __name__ == "__main__":
    nDeviceNum=ctypes.c_uint(0)
    nDeviceNum_p=byref(nDeviceNum)
    ret=Mv3dLp.MV3D_LP_GetDeviceNumber(nDeviceNum_p) # 获取设备数量 | Get Device Number
    if  ret!=0:
        print("enum devices fail! ret[0x%x]" % ret)
        sys.exit()
    if  nDeviceNum==0:
        print("find no device!")
        sys.exit()
    print("find devices numbers:", nDeviceNum.value)

    stDeviceList = MV3D_LP_DEVICE_INFO_LIST();
    net = Mv3dLp.MV3D_LP_GetDeviceList(pointer(stDeviceList.DeviceInfo[0]), 20, nDeviceNum_p)
    for i in range(0, nDeviceNum.value):
        print("\ndevice: [%d]" % i)
        strModeName = ""
        for per in stDeviceList.DeviceInfo[i].chModelName:
            strModeName = strModeName + chr(per)
        print("device model name: %s" % strModeName)

        strSerialNumber = ""
        for per in stDeviceList.DeviceInfo[i].chSerialNumber:
            strSerialNumber = strSerialNumber + chr(per)
        print("device SerialNumber: %s" % strSerialNumber)

    # 创建相机示例 | Create device Object
    camera=Mv3dLp()
    nConnectionNum = 0

    # 打开设备 | Open Device
    ret = camera.MV3D_LP_OpenDeviceBySN(stDeviceList.DeviceInfo[int(nConnectionNum)].chSerialNumber)
    print("open device ret: ", ret)
    if ret != 0:
        print("open device fail! ret[0x%x]" % ret)
        sys.exit()

    # # 设置/获取参数 | Set/Get Parameters
    # ParamType_Int = 2
    # ParamType_Float = 3

    # def set_int_param(key, val):
    #     param = MV3D_LP_PARAM()
    #     param.enParamType = ParamType_Int
    #     param.ParamInfo.stIntParam.nCurValue = val
    #     ret_s = camera.MV3D_LP_SetParam(key.encode('ascii'), byref(param))
    #     if ret_s == 0:
    #         print(f"Successfully set {key} to {val}")
    #     else:
    #         print(f"Failed to set {key} to {val}, ret[0x{ret_s:x}]")

    # def set_float_param(key, val):
    #     param = MV3D_LP_PARAM()
    #     param.enParamType = ParamType_Float
    #     param.ParamInfo.stFloatParam.fCurValue = val
    #     ret_s = camera.MV3D_LP_SetParam(key.encode('ascii'), byref(param))
    #     if ret_s == 0:
    #         print(f"Successfully set {key} to {val}")
    #     else:
    #         print(f"Failed to set {key} to {val}, ret[0x{ret_s:x}]")

    # def get_int_param(key):
    #     param = MV3D_LP_PARAM()
    #     param.enParamType = ParamType_Int
    #     ret_g = camera.MV3D_LP_GetParam(key.encode('ascii'), byref(param))
    #     if ret_g == 0:
    #         print(f"Current {key}: {param.ParamInfo.stIntParam.nCurValue} (Min: {param.ParamInfo.stIntParam.nMin}, Max: {param.ParamInfo.stIntParam.nMax})")
    #         return param.ParamInfo.stIntParam.nCurValue
    #     else:
    #         print(f"Failed to get {key}, ret[0x{ret_g:x}]")
    #         return None

    # def get_float_param(key):
    #     param = MV3D_LP_PARAM()
    #     param.enParamType = ParamType_Float
    #     ret_g = camera.MV3D_LP_GetParam(key.encode('ascii'), byref(param))
    #     if ret_g == 0:
    #         print(f"Current {key}: {param.ParamInfo.stFloatParam.fCurValue:.3f} (Min: {param.ParamInfo.stFloatParam.fMin:.3f}, Max: {param.ParamInfo.stFloatParam.fMax:.3f})")
    #         return param.ParamInfo.stFloatParam.fCurValue
    #     else:
    #         print(f"Failed to get {key}, ret[0x{ret_g:x}]")
    #         return None

    # print("\n--- Current Parameter Settings ---")
    # get_float_param("AcquisitionFrameRate")
    # get_int_param("AcquisitionBurstFrameCount")
    # get_int_param("Height")

    # print("\n--- Setting Parameters ---")
    # set_float_param("AcquisitionFrameRate", 900.0)
    # set_int_param("AcquisitionBurstFrameCount", 5000)
    # set_int_param("Height", 4000)

    # print("\n--- Verifying Parameter Settings ---")
    # get_float_param("AcquisitionFrameRate")
    # get_int_param("AcquisitionBurstFrameCount")
    # get_int_param("Height")
    # print()

    # 开始工作 | Start Measure
    ret=camera.MV3D_LP_StartMeasure()
    if ret != 0:
        print ("start measure fail! ret[0x%x]" % ret)
        camera.MV3D_LP_CloseDevice()
        sys.exit()

    while True:
        print("getting image...")
        stImageData=MV3D_LP_IMAGE_DATA()
        ret=camera.MV3D_LP_GetImage(pointer(stImageData),1000)
        print("get image ret: ", ret)
        if ret==0:
            print("get image:nFrameNum[%d],nDataLen[%d],nWidth[%d],nHeight[%d]" % (
                stImageData.nFrameNum, stImageData.nDataLen, stImageData.nWidth, stImageData.nHeight))
            if stImageData.enImageType==ImageType_Depth:
                ret = camera.MV3D_LP_SaveImage(pointer(stImageData), FileType_BMP, "")
                if ret == 0:
                    print("save depth image success!")
                else:
                    print("save depth image failed...")
            if stImageData.enImageType==ImageType_Profile:
                ret = camera.MV3D_LP_SaveImage(pointer(stImageData), FileType_PLY, "")
                if ret == 0:
                    print("save profile image success!")
                else:
                    print("save profile image failed...")
        if g_bExit == True:
            break

    # 停止工作 | Stop Measure
    ret=camera.MV3D_LP_StopMeasure()
    if ret != 0:
        print ("stop measure fail! ret[0x%x]" % ret)
        sys.exit()

    # 关闭设备 | Close Device
    ret=camera.MV3D_LP_CloseDevice()
    if ret != 0:
        print ("close device fail! ret[0x%x]" % ret)
        sys.exit()

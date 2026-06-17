# -- coding: utf-8 --

import sys
from Mv3dLpImport.Mv3dLpApi import *
from Mv3dLpImport.Mv3dLpDefine import *
import os
import time
import ctypes
g_bExit = False

FrameInfoCallBack=CFUNCTYPE(None, c_void_p,c_void_p)

def image_callback(pstImageData, pUser):
    if pstImageData==None:
        print("no data")
        return
    stImageData = cast(pstImageData, POINTER(MV3D_LP_IMAGE_DATA)).contents
    if stImageData.nDataLen != 0:
        print("get image:nFrameNum[%d],nDataLen[%d],nWidth[%d],nHeight[%d]" % (
            stImageData.nFrameNum, stImageData.nDataLen, stImageData.nWidth, stImageData.nHeight))
    else:
        print("no data[0x%x]" % ret)

CALL_BACK_FUN=FrameInfoCallBack(image_callback)

if __name__ == "__main__":

    nDeviceNum = ctypes.c_uint(0)
    nDeviceNum_p = byref(nDeviceNum)
    ret = Mv3dLp.MV3D_LP_GetDeviceNumber(nDeviceNum_p)  # 获取设备数量 | Get Device Number
    if ret != 0:
        print("enum devices fail! ret[0x%x]" % ret)
        sys.exit()
    if nDeviceNum == 0:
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
    camera = Mv3dLp()
    #nConnectionNum = input("please input the number of the device to connect:")
    nConnectionNum = 0
    if int(nConnectionNum) >= nDeviceNum.value:
        print("intput error!")
        sys.exit()

    # 打开设备 | Open Device
    ret = camera.MV3D_LP_OpenDeviceBySN(stDeviceList.DeviceInfo[int(nConnectionNum)].chSerialNumber)
    if ret != 0:
        print("open device fail! ret[0x%x]" % ret)
        sys.exit()

    # 注册回调函数 | Register ImageData CallBack
    camera.MV3D_LP_RegisterImageDataCallBack(CALL_BACK_FUN,None)

    # 开始工作 | Start Measure
    ret=camera.MV3D_LP_StartMeasure()
    if ret != 0:
        print ("start measure fail! ret[0x%x]" % ret)
        camera.MV3D_LP_CloseDevice()
        sys.exit()
        

    time.sleep(100000)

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

    sys.exit()



# -- coding: utf-8 --
import threading
import sys
from Mv3dLpImport.Mv3dLpApi import *
from Mv3dLpImport.Mv3dLpDefine import *
import ctypes
import os

from Mv3dLpImport.Mv3dLpDefine import ImageType_Depth, ImageType_Profile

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
    if ret != 0:
        print("open device fail! ret[0x%x]" % ret)
        sys.exit()

    # 开始工作 | Start Measure
    ret=camera.MV3D_LP_StartMeasure()
    if ret != 0:
        print ("start measure fail! ret[0x%x]" % ret)
        camera.MV3D_LP_CloseDevice()
        sys.exit()

    while True:
        stImageData=MV3D_LP_IMAGE_DATA()
        ret=camera.MV3D_LP_GetImage(pointer(stImageData),1000)
        if ret==0:
            print("get image:nFrameNum[%d],nDataLen[%d],nWidth[%d],nHeight[%d]" % (
                stImageData.nFrameNum, stImageData.nDataLen, stImageData.nWidth, stImageData.nHeight))
            if stImageData.enImageType==ImageType_Depth:
                # parse depth
                nPointCount = stImageData.nDataLen / sizeof(ctypes.c_short)
                short_data = ctypes.cast(stImageData.pData, ctypes.POINTER(ctypes.c_short))
                for i in range(int(nPointCount)):
                    x = short_data[i]
                    #print("depth value：[%d]" % (x))
                # parse intensity
                nPointCount = stImageData.nIntensityDataLen
                byte_data = ctypes.cast(stImageData.pIntensityData, ctypes.POINTER(ctypes.c_ubyte))
                for i in range(int(nPointCount)):
                    x = byte_data[i]
                    #print("intensity value：[%d]" % (x))
                stPointCloudImageData = MV3D_LP_IMAGE_DATA()
                ret = camera.MV3D_LP_MapDepthToPointCloud(pointer(stImageData), pointer(stPointCloudImageData))
                if ret == 0:
                    print("map depth to point cloud success!")
                    # parse pointcloud
                    nPointCount = stPointCloudImageData.nDataLen / (sizeof(ctypes.c_float) * 3)
                    float_data = ctypes.cast(stPointCloudImageData.pData, ctypes.POINTER(ctypes.c_float))
                    for i in range(int(nPointCount)):
                        x = float_data[i * 3]
                        y = float_data[i * 3 + 1]
                        z = float_data[i * 3 + 2]
                        #print("pointcloud x value：[%f],y value：[%f],z value：[%f]" % (x, y, z))
                else:
                    print("map depth to point cloud failed...")
            if stImageData.enImageType==ImageType_Profile:
                # parse profile
                nPointCount = stImageData.nDataLen / (sizeof(ctypes.c_short) * 3)
                short_data = ctypes.cast(stImageData.pData, ctypes.POINTER(ctypes.c_short))
                for i in range(int(nPointCount)):
                    x = short_data[i * 3]
                    y = short_data[i * 3 + 1]
                    z = short_data[i * 3 + 2]
                    #print("profile x value：[%d],y value：[%d],z value：[%d]" % (x, y, z))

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

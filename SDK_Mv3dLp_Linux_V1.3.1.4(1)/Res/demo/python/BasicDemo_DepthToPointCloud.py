# -- coding: utf-8 --
import threading
from Mv3dLpImport.Mv3dLpApi import *
from Mv3dLpImport.Mv3dLpDefine import *
import ctypes
import os

from Mv3dLpImport.Mv3dLpDefine import ImageType_Depth, ImageType_Profile, FileType_PLY, MV3D_LP_ENUM_IMAGEMODE

ImageMode_Origin_Image                      =   1
ImageMode_PointCloud_Image                  =   4
ImageMode_Range_Image                       =   7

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

    # 设置深度图模式 | set depth imagemode
    param = MV3D_LP_PARAM()
    param.ParamInfo.stEnumParam.nCurValue = ImageMode_Range_Image
    ret = camera.MV3D_LP_SetParam(MV3D_LP_ENUM_IMAGEMODE.encode('ascii'), param)
    #if ret != 0:
    #    print("set param fail! ret[0x%x]" % ret)
    #    sys.exit()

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
                stPointCloudImageData = MV3D_LP_IMAGE_DATA()
                ret = camera.MV3D_LP_MapDepthToPointCloud(pointer(stImageData), pointer(stPointCloudImageData))
                if ret == 0:
                    ret = camera.MV3D_LP_SaveImage(pointer(stPointCloudImageData), FileType_PLY, "")
                    if ret == 0:
                        print("save pointcloud image success!")
                    else:
                        print("save pointcloud image failed...")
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

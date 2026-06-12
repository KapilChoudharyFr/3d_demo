
#include "../common/common.hpp"

int main(int argc,char** argv)
{
    LOGD("dll version: %s.", MV3D_LP_GetVersion());

    ASSERT_OK(MV3D_LP_Initialize());

    unsigned int nDevNum = 0;
    ASSERT_OK(MV3D_LP_GetDeviceNumber(&nDevNum));
    LOGD("MV3D_LP_GetDeviceNumber success! nDevNum:%d.", nDevNum);
    ASSERT(nDevNum);

    // 查找设备 | Enumerate devices
    LOG("---------------------------------------------------------------\r\n");
    std::vector<MV3D_LP_DEVICE_INFO> devs(nDevNum);
    ASSERT_OK(MV3D_LP_GetDeviceList(&devs[0], nDevNum, &nDevNum));
    for (unsigned int i = 0; i < nDevNum; i++)
    {  
        LOG("Index[%d]. SerialNum[%s] IP[%s] Name[%s].\r\n", i, devs[i].chSerialNumber, devs[i].chCurrentIp, devs[i].chModelName);
    }
    LOG("---------------------------------------------------------------");

    //打开设备，默认打开第一个 | Open device, default first
    unsigned int nIndex  = 0;
    void* handle = NULL;
    ASSERT_OK(MV3D_LP_OpenDeviceBySN(&handle, devs[nIndex].chSerialNumber));
    LOGD("OpenDevice success.");

    //设置深度图模式 | Set range image mode
    MV3D_LP_PARAM pstValue;
    memset(&pstValue, 0, sizeof(MV3D_LP_PARAM));
    pstValue.ParamInfo.stEnumParam.nCurValue = ImageMode_Range_Image;
    ASSERT_OK(MV3D_LP_SetParam(handle, "ImageMode", &pstValue));
    LOGD("Set Param success.");

    // 开始工作流程 | Start measure
    ASSERT_OK(MV3D_LP_StartMeasure(handle));
    LOGD("Start measure success.");

    BOOL bExit_Main = FALSE;
    while (!bExit_Main )
    {
        // 获取图像数据 | Get image data
        MV3D_LP_IMAGE_DATA    stImageData;
        int nRet = MV3D_LP_GetImage(handle, &stImageData, 5);
        if (MV3D_LP_OK == nRet)
        {
            LOGD("MV3D_LP_GetImage success: framenum (%d) height(%d) width(%d) len (%d)!\r\n", stImageData.nFrameNum,
                stImageData.nHeight, stImageData.nWidth, stImageData.nDataLen);

            MV3D_LP_IMAGE_DATA stPointCloudImage;
            nRet = MV3D_LP_MapDepthToPointCloud(&stImageData, &stPointCloudImage);
            if (MV3D_LP_OK != nRet)
            {
                break;
            }

            LOGD("MV3D_LP_MapDepthToPointCloud Run Succeed: framenum (%d) len (%d)!", stPointCloudImage.nFrameNum, stPointCloudImage.nDataLen);
        }

        //按任意键退出 | Press any key to exit
        if (_kbhit())
        {
            bExit_Main = TRUE;
        }
    }

    ASSERT_OK(MV3D_LP_StopMeasure(handle));
    ASSERT_OK(MV3D_LP_CloseDevice(&handle));
    ASSERT_OK(MV3D_LP_Finalize());

    LOGD("Main done!");
    return  0;
}


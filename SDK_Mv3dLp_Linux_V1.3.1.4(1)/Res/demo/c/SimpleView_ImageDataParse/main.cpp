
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
        LOG("Index[%d]. SerialNum[%s] IP[%s] name[%s] 产品线[%d].\r\n", i, devs[i].chSerialNumber, devs[i].chCurrentIp, devs[i].chModelName, (devs[i].nDevTypeInfo & 0xff000000) >> 24);
    }
    LOG("---------------------------------------------------------------");

    //打开设备，默认打开第一个 | Open device, default first
    unsigned int nIndex  = 0;
    void* handle = NULL;
    ASSERT_OK(MV3D_LP_OpenDeviceBySN(&handle, devs[nIndex].chSerialNumber));
    LOGD("OpenDevice success.");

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

            if(ImageType_Depth == stImageData.enImageType)  
            {
                short* pData = (short*)stImageData.pData;           // C16
                for(int i = 0; i < stImageData.nWidth * stImageData.nHeight; i++)
                {
                    LOGD("parse depth Value (%d)!\r\n", *(pData + i));

                    if(i > 100)   // 防止打印过多 | Prevent excessive printing
                    {
                        break;
                    }
                }

                unsigned char* pIntensityData = stImageData.pIntensityData;           // Mono8
                for(int i = 0; i < stImageData.nWidth * stImageData.nHeight; i++)
                {
                    LOGD("parse depth intensity Value (%d)!\r\n", *(pIntensityData + i));

                    if(i > 100)   // 防止打印过多 | Prevent excessive printing
                    {
                        break;
                    }
                }
            }

            if(ImageType_Profile == stImageData.enImageType)  
            {
                short* pData = (short*)stImageData.pData;           // C16
                for(int i = 0; i < stImageData.nWidth * stImageData.nHeight; i++)
                {
                    LOGD("parse pointcloud Value (%d,%d,%d)!\r\n", *(pData + i*3), *(pData + i*3 + 1), *(pData + i*3 + 2));

                    if(i > 100)   // 防止打印过多 | Prevent excessive printing
                    {
                        break;
                    }
                }

                unsigned char* pIntensityData = stImageData.pIntensityData;           // Mono8
                for(int i = 0; i < stImageData.nWidth * stImageData.nHeight; i++)
                {
                    LOGD("parse pointcloud intensity Value (%d)!\r\n", *(pIntensityData + i));

                    if(i > 100)   // 防止打印过多 | Prevent excessive printing
                    {
                        break;
                    }
                }
            }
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


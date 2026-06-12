
#include "../common/common.hpp"

int main(int argc,char** argv)
{
    LOGD("dll version: %s.", MV3D_LP_GetVersion());

    ASSERT_OK(MV3D_LP_Initialize());

    char  chIP[16] = "";
    LOG("Please enter the camera IP to be connect：\n");
    scanf("%s",chIP);

    //根据IP打开设备 | Open device by IP
    void* handle = NULL;
    ASSERT_OK(MV3D_LP_OpenDeviceByIP(&handle, chIP));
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
        }

        //按q键退出 | Press q key to exit
        if (_kbhit())
        {
			if ('q' == _getch())
            {
                LOGD("recieve exit cmd!");
                bExit_Main = TRUE;
            }
        }
    }

    ASSERT_OK(MV3D_LP_StopMeasure(handle));
    ASSERT_OK(MV3D_LP_CloseDevice(&handle));
    ASSERT_OK(MV3D_LP_Finalize());

    LOGD("Main done!");
    return  0;
}


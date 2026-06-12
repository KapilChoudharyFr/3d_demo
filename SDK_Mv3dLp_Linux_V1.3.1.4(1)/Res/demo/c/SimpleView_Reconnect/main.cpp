
#include "../common/common.hpp"

char chSerialNum[16] = {0};
void* handle = NULL;

void WaitForKeyPress(void)
{
    while(!_kbhit())
    {
        msleep(10);
    }
    _getch();
}

void __stdcall  CallBackFunc(MV3D_LP_IMAGE_DATA* pstImageData, void* pUser)
{
    if (NULL != pstImageData)
    {
        LOGD("get image success: framenum (%d) height(%d) width(%d)  len (%d)!\r\n", pstImageData->nFrameNum,
            pstImageData->nHeight, pstImageData->nWidth, pstImageData->nDataLen);
    }
    else
    {
        LOGD("pstImageData is null!\r\n");
    }
}

void __stdcall  ExceptCallBackFunc(MV3D_LP_EXCEPTION_INFO* pstExceptInfo, void* pUser)
{
    if (NULL != pstExceptInfo)
    {
        LOGD("device is offline.");

        ASSERT_OK(MV3D_LP_StopMeasure(handle));
        ASSERT_OK(MV3D_LP_CloseDevice(&handle));
        LOGD("Waitting...");
        int nRet =    MV3D_LP_OK;
        while(true)
        {
            nRet = MV3D_LP_OpenDeviceBySN(&handle, chSerialNum);
            if (MV3D_LP_OK == nRet)
            {
                LOGD("%s\n" , chSerialNum);
                LOGD("OpenDevice success.");
                break;
            }
            else
            {
                LOGD("OpenDevice Fail.");
                Sleep(1000*2);
            }
        }
        
        ASSERT_OK(MV3D_LP_RegisterImageDataCallBack(handle, CallBackFunc, handle));
        ASSERT_OK(MV3D_LP_RegisterExceptionCallBack(handle, ExceptCallBackFunc, handle));

        // 开始工作流程| Start measure
        ASSERT_OK(MV3D_LP_StartMeasure(handle));
        LOGD("Start measure success.");
        LOGD("Press a key to stop measure.\n");
 
    }
    else
    {
        LOGD("pstExceptInfo is null!\r\n");
    }
}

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

	//拷贝设备序列号 | Copy device serialnumber
    memcpy(chSerialNum,devs[0].chSerialNumber,strlen(devs[0].chSerialNumber)+1);

    ASSERT_OK(MV3D_LP_OpenDeviceBySN(&handle, devs[nIndex].chSerialNumber));
    LOGD("OpenDevice success.");

    ASSERT_OK(MV3D_LP_RegisterImageDataCallBack(handle, CallBackFunc, handle));
    ASSERT_OK(MV3D_LP_RegisterExceptionCallBack(handle, ExceptCallBackFunc, handle));

    // 开始工作流程 | Start measure
    ASSERT_OK(MV3D_LP_StartMeasure(handle));
    LOGD("Start measure success.");

    LOGD("Press a key to stop measure.\n");
    WaitForKeyPress();
	
	ASSERT_OK(MV3D_LP_StopMeasure(handle));
	ASSERT_OK(MV3D_LP_CloseDevice(&handle));
	ASSERT_OK(MV3D_LP_Finalize());

    LOGD("Main done!");
    return  0;
}


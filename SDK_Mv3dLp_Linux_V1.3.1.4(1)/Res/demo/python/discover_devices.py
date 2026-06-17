# -- coding: utf-8 --
import sys
import ctypes
from Mv3dLpImport.Mv3dLpApi import *
from Mv3dLpImport.Mv3dLpDefine import *

if __name__ == "__main__":
    nDeviceNum = ctypes.c_uint(0)
    nDeviceNum_p = byref(nDeviceNum)
    ret = Mv3dLp.MV3D_LP_GetDeviceNumber(nDeviceNum_p)
    if ret != 0:
        print("enum devices fail! ret[0x%x]" % ret)
        sys.exit()
    if nDeviceNum.value == 0:
        print("find no device!")
        sys.exit()
    print("find devices numbers:", nDeviceNum.value)

    stDeviceList = MV3D_LP_DEVICE_INFO_LIST()
    ret = Mv3dLp.MV3D_LP_GetDeviceList(pointer(stDeviceList.DeviceInfo[0]), 20, nDeviceNum_p)
    
    for i in range(0, nDeviceNum.value):
        print(f"\n--- Device {i} ---")
        info = stDeviceList.DeviceInfo[i]
        
        def to_str(ubyte_arr):
            s = ""
            for x in ubyte_arr:
                if x == 0:
                    break
                s += chr(x)
            return s
            
        print("Model Name        :", to_str(info.chModelName))
        print("Serial Number     :", to_str(info.chSerialNumber))
        print("IP Address        :", to_str(info.chCurrentIp))
        print("Subnet Mask       :", to_str(info.chCurrentSubNetMask))
        print("Gateway           :", to_str(info.chDefultGateWay))
        print("Network Interface :", to_str(info.chNetExport))

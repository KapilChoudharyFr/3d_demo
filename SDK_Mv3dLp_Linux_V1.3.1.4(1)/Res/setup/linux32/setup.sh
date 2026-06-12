#!/bin/bash

echo "================ The install path is: /opt"

source ~/.bashrc

echo "================ Install MvCamCtrlSDK "

echo "Install path: /opt/MVS"
if [ ! -d "/opt/MVS/" ];then
mkdir /opt/MVS
else
echo "/opt/MVS is exist"
fi
if [ ! -d "/opt/MVS/lib" ];then
mkdir /opt/MVS/lib
else
echo "/opt/MVS/lib is exist"
fi
if [ ! -d "/opt/MVS/license" ];then
mkdir /opt/MVS/license
else
echo "/opt/MVS/license is exist"
fi
if [ ! -d "/opt/MVS/doc" ];then
mkdir /opt/MVS/doc
else
echo "/opt/MVS/doc is exist"
fi
if [ ! -d "/opt/MVS/include" ];then
mkdir /opt/MVS/include
else
echo "/opt/MVS/include is exist"
fi
cp -rf ../../../MVCC/Libs/* /opt/MVS/lib

echo "================ Install Mv3dLpSDK"

echo "Install path: /opt/Mv3dLpSDK"

if [ ! -d "/opt/Mv3dLpSDK/" ];then
mkdir /opt/Mv3dLpSDK
else
echo "/opt/Mv3dLpSDK is exist"
fi

if [ ! -d "/opt/Mv3dLpSDK/lib" ];then
mkdir /opt/Mv3dLpSDK/lib
else
echo "/opt/Mv3dLpSDK/lib is exist"
fi

if [ ! -d "/opt/Mv3dLpSDK/cfg" ];then
mkdir /opt/Mv3dLpSDK/cfg
else
echo "/opt/Mv3dLpSDK/cfg is exist"
fi

if [ ! -d "/opt/Mv3dLpSDK/license" ];then
mkdir /opt/Mv3dLpSDK/license
else
echo "/opt/Mv3dLpSDK/license is exist"
fi

cp -rf ../../../Libs/* /opt/Mv3dLpSDK/lib
cp -rf ../../../Libs/linux32/*.ini /opt/Mv3dLpSDK/cfg
cp -rf ../../license/* /opt/Mv3dLpSDK/license

rm /opt/Mv3dLpSDK/lib/aarch64/*.ini
rm /opt/Mv3dLpSDK/lib/linux64/*.ini
rm /opt/Mv3dLpSDK/lib/linux32/*.ini

echo "================= Set up the SDK environment"

source ./set_env_path.sh 

echo "================ Install MvCamCtrlSDK complete!"

echo "Tips: You should be launch a new terminal or execute source command for the bash environment!"

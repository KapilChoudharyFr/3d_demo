#/bin/sh

if echo ${MVCAM_COMMON_RUNENV} | grep --silent /opt/MVS/lib; then
  echo "MVCAM_COMMON_RUNENV has already been set"  
else
  echo "" >> /etc/profile
	echo "export MVCAM_COMMON_RUNENV=/opt/MVS/lib" >> /etc/profile
  echo "set MVCAM_COMMON_RUNENV success"
fi

if echo ${MV3D_LP_COMMON_RUNENV} | grep --silent /opt/Mv3dLpSDK/lib; then
  echo "MV3D_LP_COMMON_RUNENV has already been set"   
else
  echo "" >> /etc/profile
	echo "export MV3D_LP_COMMON_RUNENV=/opt/Mv3dLpSDK/lib" >> /etc/profile
  echo "set MV3D_LP_COMMON_RUNENV success"
fi

ADD_MVS_PATH=/opt/MVS/lib/aarch64

if echo ${LD_LIBRARY_PATH} | grep --silent /opt/MVS/lib/aarch64; then
  echo "env LD_LIBRARY_PATH=$ADD_MVS_PATH:\$LD_LIBRARY_PATH has already been set"
else
  echo "" >> /etc/profile
  echo "export LD_LIBRARY_PATH=$ADD_MVS_PATH:\$LD_LIBRARY_PATH" >> /etc/profile
  echo "set LD_LIBRARY_PATH=$ADD_MVS_PATH:\$LD_LIBRARY_PATH success"
fi

ADD_MV3D_LP_PATH=/opt/Mv3dLpSDK/lib/aarch64

if echo ${LD_LIBRARY_PATH} | grep --silent /opt/Mv3dLpSDK/lib/aarch64; then
  echo "env LD_LIBRARY_PATH=$ADD_MV3D_LP_PATH:\$LD_LIBRARY_PATH has already been set"
else
  echo "" >> /etc/profile
  echo "export LD_LIBRARY_PATH=$ADD_MV3D_LP_PATH:\$LD_LIBRARY_PATH" >> /etc/profile
  echo "set LD_LIBRARY_PATH=$ADD_MV3D_LP_PATH:\$LD_LIBRARY_PATH success"
fi
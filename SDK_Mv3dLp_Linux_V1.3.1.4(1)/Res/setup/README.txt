Installation Guide for Mv3dLpSDK Software Suite for Linux x86 and ARM

Installation of the Mv3dLpSDK Software Suite
=======================================================

To install the Mv3dLpSDK Software Suite for Linux, you need the
correct installation package for your architecture. We provide packages
for x86, x86_64, aarch64.

This installation guide assumes that you are going to install the
Mv3dLpSDK Software Suite to the /opt/Mv3dLpSDK directory.

Note: Root permissions are needed to write to /opt.

To install the Mv3dLpSDK Software Suite in /opt/Mv3dLpSDK
follow these steps:

  1. Change to the directory which contains "setup.sh", eg:\Res\setup\aarch64

  2. Execute the installer script
    1) sudo sh setup.sh
    2) sh set_env_path.sh 
	
  3. Refresh environment variables
       source /etc/profile
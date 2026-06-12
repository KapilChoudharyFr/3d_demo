LIBS    =  -L$(MV3D_LP_COMMON_RUNENV)/aarch64

INCLUDE_DIR = -I./../../../common/include \
-I../../../../../../Include

Demo: ../../main.cpp
	g++ -g -o main ../../main.cpp $(INCLUDE_DIR)  -Wl,-rpath=./  $(LIBS) -lMv3dLp -ldl
	

clean:
	rm main -rf

LIBS    =  -L$(MV3D_LP_COMMON_RUNENV)/linux32

INCLUDE_DIR = -I./../../../common/include \
-I../../../../../../Include

Demo: ../../main.cpp
	g++ -g -o main ../../main.cpp $(INCLUDE_DIR)  -Wl,-rpath=./  $(LIBS) -lMv3dLp -ldl  -m32
	

clean:
	rm main -rf

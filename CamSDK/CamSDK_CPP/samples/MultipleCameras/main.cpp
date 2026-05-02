#include <iostream>
#include <string.h>
#include "Camera.h"
using namespace std;
using namespace gen3d;

int main(int argc, char* argv[])
{
	Camera * cameraPtr = CreateCamera(CamType::CamPro);
	std::vector<CameraInfo> camInfoVector;
	int ret = cameraPtr->DiscoverCameras(camInfoVector);
	if (AC_OK != ret) {
		cout << "No cameras found, ret :" << ret << endl;
		DestoryCamera(cameraPtr);
		return ret;
	}

	for (auto& camInfo : camInfoVector) { // notice: You should use 'auto&' instead of 'auto', because we will get some important parameters from the camera into 'CameraInfo' into when 'Open'.
		ret = cameraPtr->Open(camInfo);
		if (AC_OK != ret) {
			cout << "Camera open failed, ret :" << ret << endl;
			DestoryCamera(cameraPtr);
			return ret;
		}
	}

	size_t index = 0;
	for (auto &camInfo : camInfoVector) {
		printf("index %d : %s.\n", index++, camInfo.cameraIP.data());
		ret = cameraPtr->CameraGetVersion(camInfo);
		if (AC_OK != ret) {
			std::cout << "cameraSystemVersion:\t" << camInfo.cameraSystemVersion << std::endl;
			std::cout << "cameraOSVersion:\t" << camInfo.cameraOSVersion << std::endl;
			std::cout << "sdkVersion:\t" << camInfo.sdkVersion << std::endl;
		}
	}

	for (auto& camInfo : camInfoVector) {
		cameraPtr->Close(camInfo);
	}
	DestoryCamera(cameraPtr);

	return 0;
}


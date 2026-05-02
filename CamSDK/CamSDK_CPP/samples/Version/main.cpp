#include <iostream>
#include <string.h>
#include "Camera.h"
using namespace std;
using namespace gen3d;

//More info is available after open camera
void PrintCameraInfo(const std::vector<CameraInfo> camInfoVector)
{
	for (int i = 0; i < camInfoVector.size(); i++)
	{
		printf("[Camera index %d]:\n", i);
		CameraInfo cameraInfo = camInfoVector[i];
		std::cout << "  Camera IP:              " << cameraInfo.cameraIP << std::endl;
		std::cout << "  Serial Number:          " << cameraInfo.serialNum << std::endl;
		std::cout << "  Mac Address:            " << cameraInfo.macAddr << std::endl;
		std::cout << "  Camera Version:         " << cameraInfo.cameraSystemVersion << std::endl;
		std::cout << "  Model:                  " << cameraInfo.cameraModel << std::endl;
		std::cout << "  Is DHCP:                " << (0 == cameraInfo.isDHCP ? "No" : "Yes") << std::endl;
		std::cout << "  Status:                 " << (AC_OK == cameraInfo.errorCode ? "Ready" : "Error") << std::endl;
	}
}

int DiscoverCameras(Camera * cameraPtr, CameraInfo &cameraInfo)
{
	//Get List of available devices on the network
	std::vector<CameraInfo> camInfoVector;
	int ret = cameraPtr->DiscoverCameras(camInfoVector);
	if (AC_OK != ret) {
		std::cout << "No cameras found, ret :" << ret << std::endl;
		DestoryCamera(cameraPtr);
		return ret;
	}

	//Print out camera info
	PrintCameraInfo(camInfoVector);

	//Select the camera to open, the default is the first one
	unsigned int nIndex = 0;
	if (camInfoVector.size() > 1)
	{
		std::cout << "Please Input camera index: " << std::endl;
		cin >> nIndex;
		if (nIndex >= camInfoVector.size() || nIndex < 0)
		{
			std::cout << "Input error, the default selection index is 0.\n" << std::endl;
			nIndex = 0;
		}
	}

	cameraInfo = camInfoVector[nIndex];
	return ret;
}

int main(int argc, char* argv[])
{
	Camera * cameraPtr = CreateCamera(CamType::CamPro);

	CameraInfo cameraInfo;
	int ret = DiscoverCameras(cameraPtr, cameraInfo);
	if (AC_OK != ret) {
		std::cout << "Discover camera failed, ret :" << ret << std::endl;
		return ret;
	}

	ret = cameraPtr->Open(cameraInfo);
	if (AC_OK != ret) {
		std::cout << "Camera open failed, ret :" << ret << std::endl;
		DestoryCamera(cameraPtr);
		return ret;
	}

	ret = cameraPtr->CameraGetVersion(cameraInfo);
	if (AC_OK != ret) {
		std::cout << "Camera open failed, ret :" << ret << std::endl;
		DestoryCamera(cameraPtr);
		return ret;
	}

	std::cout << "cameraSystemVersion:\t" << cameraInfo.cameraSystemVersion << std::endl;
	std::cout << "algorithmVersion:\t" << cameraInfo.algorithmVersion << std::endl;
	std::cout << "memsVersion:\t\t" << cameraInfo.memsVersion << std::endl;
	std::cout << "cameraOSVersion:\t" << cameraInfo.cameraOSVersion << std::endl;
	std::cout << "sdkVersion:\t" << cameraInfo.sdkVersion << std::endl;

	//Disconnect from camera
	cameraPtr->Close(cameraInfo);

	//Destory from camera
	DestoryCamera(cameraPtr);

	return 0;
}

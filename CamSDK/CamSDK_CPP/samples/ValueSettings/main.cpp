#include <iostream>
#include <string.h>
#include "Camera.h"
using namespace std;
using namespace gen3d;

void PrintCameraInfo(const std::vector<CameraInfo> camInfoVector);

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

	int cntCapture = 0;
	while (true)
	{
		printf("\r\nPress q to exit, or press these key to use...............Capture cnt : %d.\r\n", ++cntCapture);
		printf("Set Values\r\n");
		printf("1.SetDelayTime           2.SetExposeTime              3.SetLightingType\r\n");
		printf("4.SetWorkMode_Soft       5.SetWorkMode_GPIO           9.SetTriggerOutParam\r\n");
		printf("11.SetSoftSingleAsyncTrigger  \r\n");
		printf("12.SetHDRCount           13.SetHDRExpos2Time          14.SetHDRExpos3Time\r\n");
		printf("Get Values\r\n");
		printf("15.GetDelayTime          16.GetExposeTime             17.GetLightingType\r\n");
		printf("18.GetFillHole           19.GetSmooth\r\n");
		printf("20.GetWorkMode       	 22.GetWrapphaseType\r\n");
		printf("24.GetIRResolutionSize   25.GetRGBResolutionSize\r\n");
		printf("26.GetHDRCount           27.GetHDRExpos2Time          28.GetHDRExpos3Time\r\n");
		char cmdBuf[256] = {};
		std::cin >> cmdBuf;
		if (0 == strcmp(cmdBuf, "q"))
		{
			break;
		}
		auto SetValue = [&cameraPtr, &cameraInfo](std::string key) {
			int32_t value = 0;
			cout << "please input a value: ";
			cin >> value;
			int ret = cameraPtr->SetValue(cameraInfo, key, value);
			cout << "ret:" << ret << endl;
			return ret;
		};
		auto GetValue = [&cameraPtr, &cameraInfo](std::string key) {
			int32_t value = 0;
			int ret = cameraPtr->GetValue(cameraInfo, key, value);
			cout << "ret:" << ret << " output: " << value << endl;
		};
		auto SetIntValueOfVec = [&cameraPtr, &cameraInfo](std::string key, int32_t value) {
			int ret = cameraPtr->SetValue(cameraInfo, key, value);
			cout << "ip:" << cameraInfo.cameraIP << " ret:" << ret << endl;
		};
		auto GetIntValueOfVec = [&cameraPtr, &cameraInfo](std::string key) {
			int32_t value = 0;
			int ret = cameraPtr->GetValue(cameraInfo, key, value);
			cout << "ip:" << cameraInfo.cameraIP << " ret:" << ret << " output: " << value << endl;
		};
		if (0 == strcmp(cmdBuf, "1"))
		{
			SetValue("CaptureDelay");
		}
		if (0 == strcmp(cmdBuf, "2"))
		{
			SetValue("Exposure");
		}
		if (0 == strcmp(cmdBuf, "3"))
		{
			SetValue("LightSource");
		}
		if (0 == strcmp(cmdBuf, "4"))
		{
			SetIntValueOfVec("TriggerMode", Camera_SoftTrigger);
		}
		if (0 == strcmp(cmdBuf, "5"))
		{
			SetIntValueOfVec("TriggerMode", Camera_GPIOTrigger);
		}
		if (0 == strcmp(cmdBuf, "9"))
		{
			cameraPtr->CameraSetTriggerOutParam(cameraInfo, 2, 2, 100);
		}
		if (0 == strcmp(cmdBuf, "11"))
		{
			SetIntValueOfVec("TriggerMode", Camera_SoftSingleAsyncTrigger);
		}
		if (0 == strcmp(cmdBuf, "12"))
		{
			SetValue("HDR");
		}
		if (0 == strcmp(cmdBuf, "13")) {
			SetValue("HDRExposure2");
		}
		if (0 == strcmp(cmdBuf, "14")) {
			SetValue("HDRExposure3");
		}
		if (0 == strcmp(cmdBuf, "15"))
		{
			GetValue("CaptureDelay");
		}
		if (0 == strcmp(cmdBuf, "16"))
		{
			GetValue("Exposure");
		}
		if (0 == strcmp(cmdBuf, "17"))
		{
			GetValue("LightSource");
		}
		if (0 == strcmp(cmdBuf, "18"))
		{
			GetValue("FillHole");
		}
		if (0 == strcmp(cmdBuf, "19"))
		{
			GetValue("Smooth");
		}
		if (0 == strcmp(cmdBuf, "20"))
		{
			GetValue("TriggerMode");
		}
		if (0 == strcmp(cmdBuf, "22"))
		{
			GetValue("WrapphaseType");
		}
		if (0 == strcmp(cmdBuf, "24"))
		{
			std::cout << "irWidth = " << cameraInfo.camParam.irWidth << std::endl << "irHeight = " << cameraInfo.camParam.irHeight << std::endl;
		}
		if (0 == strcmp(cmdBuf, "25"))
		{
			std::cout << "rgbWidth = " << cameraInfo.camParam.irWidth << std::endl << "rgbHeight = " << cameraInfo.camParam.irHeight << std::endl;
		}
		if (0 == strcmp(cmdBuf, "26"))
		{
			GetValue("HDR");
		}
		if (0 == strcmp(cmdBuf, "27")) {
			GetValue("HDRExposure2");
		}
		if (0 == strcmp(cmdBuf, "28")) {
			GetValue("HDRExposure3");
		}
	}

	//Disconnect from camera
	cameraPtr->Close(cameraInfo);

	//Destory from camera
	DestoryCamera(cameraPtr);

	return AC_OK;
}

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
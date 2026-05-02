#include <iostream>
#include <string.h>
#include "Camera.h"
#include "util.hpp"
using namespace std;
using namespace gen3d;

using namespace std;
using namespace gen3d;

int DiscoverCameras(Camera * cameraPtr, CameraInfo &cameraInfo);
void SaveFrameDataFiles(FrameData &frameData, const CameraInfo& cameraInfo);
void CaptureFrameDataConfigure(CameraInfo & camInfo);
void PrintFrameDataInfo(const FrameData &frameData, const CameraInfo& cameraInfo);
void PrintCameraInfo(const std::vector<CameraInfo> camInfoVector);

class MyFrameDataHandler : public FrameDataHandler {
public:
	virtual void Handle(const CameraInfo& cameraInfo, FrameData& frameData)
	{
		printf("My FrameData Handler. FrameData from: %s\n", cameraInfo.cameraIP.data());

		//Print out FrameData info
		PrintFrameDataInfo(frameData, cameraInfo);

		//Save FrameData in multiple formats 
		SaveFrameDataFiles(frameData, cameraInfo);
	}
};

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

	//Configure the type of FrameData before capturing 
	CaptureFrameDataConfigure(cameraInfo);

	//Configure TriggerMode to software async trigger
	cameraPtr->SetValue(cameraInfo, "TriggerMode", CameraWorkMode::Camera_SoftSingleAsyncTrigger);

	MyFrameDataHandler myFrameDataHandler;
	cameraPtr->RegisterFrameDataHandler(myFrameDataHandler);

	while (1) {
		std::this_thread::sleep_for(std::chrono::milliseconds(100)); 
		printf("Press q to exit, or press 1 to get data from async trigger................\r\n");
		char cmdBuf[256] = {};
		std::cin >> cmdBuf;
		if (0 == strcmp(cmdBuf, "q")) {
			break;
		}
		if (0 == strcmp(cmdBuf, "1")) {
			cameraPtr->CaptureDataAsync(cameraInfo);
		}
	}

	//Disconnect from camera
	cameraPtr->Close(cameraInfo);

	//Destory from camera
	DestoryCamera(cameraPtr);

	return 0;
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

void SaveFrameDataFiles(FrameData &frameData, const CameraInfo& cameraInfo)
{
	std::string path;
	create_outdir(path);

	//The 'sendPoint3D' of outputSettings in CameraInfo needs to be configured to true
	if (frameData.point3DSize > 0)
		save_point2pcd_b(frameData, path);

	//The 'sendPoint3D, sendNormals, sendPointColor 'of outputSettings in CameraInfo needs to be configured to true
	if (frameData.point3DSize > 0 && frameData.normalsSize > 0)
		save_point2ply_normal_color(frameData, path);

	//The 'sendPoint3D, sendPointUV, sendTriangleIndices 'of outputSettings in CameraInfo needs to be configured to true
	if (frameData.point3DSize > 0 && frameData.pointUVSize > 0 && frameData.triangleIndicesSize > 0)
		save_point2obj(frameData, path);

	//The 'sendTexture'of outputSettings in CameraInfo needs to be configured to true
	if (frameData.textureSize > 0)
		save_rgb(frameData.texture, &cameraInfo.camParam, path);

	//The 'sendTexture, sendPointUV'of outputSettings in CameraInfo needs to be configured to true
	if (frameData.textureSize > 0 && frameData.pointUVSize > 0)
		save_rgb_align_depth(frameData.texture, frameData, &cameraInfo.camParam, path);

	//The 'sendDepthmap 'of outputSettings in CameraInfo needs to be configured to true
	if (frameData.depthmapSize > 0)
		save_deepmap(frameData.depthmap, &cameraInfo.camParam, path);
}

void CaptureFrameDataConfigure(CameraInfo & camInfo)
{
	camInfo.outputSettings.sendPoint3D = true;
	camInfo.outputSettings.sendPointUV = false;
	camInfo.outputSettings.sendTriangleIndices = false;
	camInfo.outputSettings.sendDepthmap = false;
	camInfo.outputSettings.sendNormals = false;
	camInfo.outputSettings.sendPointColor = false;
	camInfo.outputSettings.sendTexture = true;

	if (camInfo.rgbStatus == AC_E_NOT_EXSIT) {
		camInfo.outputSettings.sendPointUV = false;
		camInfo.outputSettings.sendPointColor = false;
		camInfo.outputSettings.sendTexture = false;
	}
}

void PrintFrameDataInfo(const FrameData &frameData, const CameraInfo& cameraInfo)
{
	std::cout << "  Camera irWidth:          " << cameraInfo.camParam.irWidth << std::endl;
	std::cout << "  Camera irHeight:         " << cameraInfo.camParam.irHeight << std::endl;
	std::cout << "  Camera textureWidth:     " << cameraInfo.camParam.textureWidth << std::endl;
	std::cout << "  Camera textureHeight:    " << cameraInfo.camParam.textureHeight << std::endl << std::endl;

	std::cout << "   point3DSize:            " << frameData.point3DSize << std::endl;
	std::cout << "   pointUVSize:            " << frameData.pointUVSize << std::endl;
	std::cout << "   triangleIndicesSize:    " << frameData.triangleIndicesSize << std::endl;
	std::cout << "   depthmapSize:           " << frameData.depthmapSize << std::endl;
	std::cout << "   normalsSize:            " << frameData.normalsSize << std::endl;
	std::cout << "   pointColorSize:         " << frameData.pointColorSize << std::endl;
	std::cout << "   textureSize:            " << frameData.textureSize << std::endl;
	std::cout << "   pointCount:             " << frameData.pointCount << std::endl;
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
#include <iostream>
#include <string.h>
#include "Camera.h"
#include "util.hpp"
using namespace std;
using namespace gen3d;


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

#define IR_PIXELTYPE_MONO8 (8)
#define IR_PIXELTYPE_MONO10 (10)
#define IR_PIXELTYPE_MONO12 (12)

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

	//Configure a better projection mode 
	int wrapphaseType = 0;
	ret = cameraPtr->GetValue(cameraInfo, "WrapphaseType", wrapphaseType);
	if (AC_OK == ret && wrapphaseType != 9)
	{
		ret = cameraPtr->SetValue(cameraInfo, "WrapphaseType", 9);
		if (AC_E_OUT_OF_RANGE == ret) { // current mems version doesn't support 9
			ret = cameraPtr->SetValue(cameraInfo, "WrapphaseType", 5);
			if (AC_OK != ret) {
				cout << "Camera set wrapphaseType failed, ret :" << ret << endl;
			}
		}
	}

	//Configure a better image pixel type 
	
	int betterPixelFormat = IR_PIXELTYPE_MONO12;
	std::string strNodeAttributeJson;
	ret = cameraPtr->GetNodeAttributeJson(cameraInfo, "PixelFormat", strNodeAttributeJson);
	if (ret == AC_OK) {
		if (strNodeAttributeJson.find("Mono12") == std::string::npos && strNodeAttributeJson.find("Mono10") != std::string::npos)
			betterPixelFormat = IR_PIXELTYPE_MONO10;
	}
	ret = cameraPtr->SetValue(cameraInfo, "PixelFormat", betterPixelFormat);
	if (AC_OK != ret) {
		cout << "Camera set pixelType failed, ret :" << ret << endl;
	}

	//Configure a better exposure time and hdr
	int exposureTime = 5;
	ret = cameraPtr->SetValue(cameraInfo, "Exposure", exposureTime);
	if (AC_OK != ret) {
		cout << "Camera set exposureTime failed, ret :" << ret << endl;
	}

	//Configure the hdr to 2 
	ret = cameraPtr->SetValue(cameraInfo, "HDR", 2);
	if (AC_OK != ret) {
		cout << "Camera set IR_HDRCnt failed, ret :" << ret << endl;
	}

	//Configure the hdr2 exposure time to 25 
	exposureTime = 25;
	ret = cameraPtr->SetValue(cameraInfo, "HDRExposure2", exposureTime);
	if (AC_OK != ret) {
		cout << "Camera set IR_HDRExposure2 failed, ret :" << ret << endl;
	}

	//Configure the type of FrameData before capturing 
	CaptureFrameDataConfigure(cameraInfo);

	//Configure WorkMode to software trigger, WorkMode defaults is the software trigger
	cameraPtr->SetValue(cameraInfo, "TriggerMode", CameraWorkMode::Camera_SoftTrigger);

	FrameData frameData;
	ret = cameraPtr->Capture(cameraInfo, frameData);
	if (AC_OK != ret) {
		std::cout << "Camera Capture failed, ret :" << ret << std::endl;
		DestoryCamera(cameraPtr);
		return ret;
	}

	//Print out FrameData info
	PrintFrameDataInfo(frameData, cameraInfo);

	//Save FrameData in multiple formats 
	SaveFrameDataFiles(frameData, cameraInfo);

	//Disconnect from camera
	cameraPtr->Close(cameraInfo);

	//Destory from camera
	DestoryCamera(cameraPtr);
	return AC_OK;
}
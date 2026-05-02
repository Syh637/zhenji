#include <iostream>
#include <string.h>
#include "Camera.h"
#include "util.hpp"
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

void CaptureFrameDataConfigure(CameraInfo & camInfo)
{
	camInfo.outputSettings.sendPoint3D = true;
	camInfo.outputSettings.sendPointUV = true;
	camInfo.outputSettings.sendTriangleIndices = false;
	camInfo.outputSettings.sendDepthmap = true;
	camInfo.outputSettings.sendNormals = false;
	camInfo.outputSettings.sendPointColor = false;
	camInfo.outputSettings.sendTexture = false;
	camInfo.outputSettings.sendRemapTexture = false;

	if (camInfo.rgbStatus == AC_E_NOT_EXSIT) {
		camInfo.outputSettings.sendPointUV = false;
		camInfo.outputSettings.sendPointColor = false;
		camInfo.outputSettings.sendTexture = false;
	}
}

int DiscoverCamerasAndOpen(Camera * cameraPtr, CameraInfo &cameraInfo)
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

	ret = cameraPtr->Open(cameraInfo);
	if (AC_OK != ret) {
		std::cout << "Camera open failed, ret :" << ret << std::endl;
		DestoryCamera(cameraPtr);
		return ret;
	}

	return ret;
}

int GetCameraIntrinsic(Camera *cam, CameraInfo& camInfo)
{
	CameraParam &camParam = camInfo.camParam;
	CAMERA_POSITION cameraPosition = CAMERA_POSITION::CAM_LEFT;
	if (camParam.depthType == DEPTH_MAP_ALIGN_RGB)
		cameraPosition = CAMERA_POSITION::CAM_RGB;
	std::vector<double> cameraIntrinsic;
	auto ret = cam->Get3DCameraIntrinsic(camInfo, cameraPosition, cameraIntrinsic);
	if (ret != AC_OK)
		return ret;
	size_t matrixDimension = std::sqrt(cameraIntrinsic.size());
	std::cout << "Get3DCameraIntrinsic:" << std::endl;
	for (size_t i = 0; i < matrixDimension; i++) {
		for (size_t j = 0; j < matrixDimension; j++) {
			std::cout << cameraIntrinsic[i * matrixDimension + j] << "\t\t";
		}
		std::cout << std::endl;
	}
	return ret;
}

int GetCameraExtrinsic(Camera *cam, CameraInfo& camInfo)
{
	CameraParam &camParam = camInfo.camParam;
	EXTRINSIC_TYPE extrinsicType = EXTRINSIC_TYPE::POINT_TO_CAM_LEFT;
	std::vector<double> cameraExtrinsic;
	auto ret = cam->Get3DCameraExtrinsic(camInfo, extrinsicType, cameraExtrinsic);
	if (ret != AC_OK)
		return ret;
	size_t matrixDimension = std::sqrt(cameraExtrinsic.size());
	std::cout << "Get3DCameraExtrinsic:" << std::endl;
	for (size_t i = 0; i < matrixDimension; i++) {
		for (size_t j = 0; j < matrixDimension; j++) {
			std::cout << cameraExtrinsic[i * matrixDimension + j] << "\t\t";
		}
		std::cout << std::endl;
	}

	return ret;
}

int ReconstructPointsTest(Camera *cam, CameraInfo& camInfo)
{
	std::vector<Point2f> leftPoints = { {897.63, 848.37}, {896.557, 818.848}, {895.443, 789.152} };
	std::vector<Point2f> rightPoints = { {1035, 848.382}, {1034.09, 818.564}, {1033.25, 789.067} };
	std::vector<Point3f> points;
	auto ret = cam->ReconstructPoints(camInfo, leftPoints, rightPoints, points);
	std::cout << "ReconstructPoints result: ";
	for (auto &iter : points) {
		std::cout << iter.x << " " << iter.y << " " << iter.z << std::endl;
	}
	return ret;
}

int main(int argc, char* argv[])
{
	Camera * cam = CreateCamera(CamType::CamPro);

	CameraInfo cameraInfo;
	int ret = DiscoverCamerasAndOpen(cam, cameraInfo);
	if (AC_OK != ret) {
		return ret;
	}
	
	GetCameraIntrinsic(cam, cameraInfo);
	GetCameraExtrinsic(cam, cameraInfo);
	ReconstructPointsTest(cam, cameraInfo);

	if (cameraInfo.rgbStatus != AC_E_NOT_EXSIT) {

		//Configure the type of FrameData before capturing 
		CaptureFrameDataConfigure(cameraInfo);

		//Configure TriggerMode to software trigger, TriggerMode defaults to the software trigger
		cam->SetValue(cameraInfo, "TriggerMode", CameraWorkMode::Camera_SoftTrigger);

		FrameData frameData;
		ret = cam->Capture(cameraInfo, frameData);

		// Convert the point cloud to RGB size, with the coordinate system of the left camera
		CameraParam &camParam = cameraInfo.camParam;
		cv::Mat outPoints(camParam.textureHeight, camParam.textureWidth, CV_32FC3, cv::Scalar(0));
		GetPointsByRGB(frameData, camParam, outPoints); 

		// Get point cloud in RGB coordinate system.
		if (cam->SetValue(cameraInfo, "PointCloudCoordinateSystemType", 1) == AC_OK) { // 0: LeftCameraCoordinate 1: TextureCameraCoordinate
			ret = cam->Capture(cameraInfo, frameData);
		}
	}

	//Disconnect from camera
	cam->Close(cameraInfo);
	//Destory from camera
	DestoryCamera(cam);
	return 0;
}

#pragma once
#ifdef _MSC_VER
	#ifdef CAMERA_EXPORTS
	#define CAMERA_API __declspec(dllexport)
	#else
	#define CAMERA_API __declspec(dllimport)
	#endif
#else
	#define CAMERA_API
#endif

#include "GenericError.h" // All functions (except for returning void) will return a specific error code defined in here. Returns AC_OK if the operation is successful.
#include "Common.h" // Some necessary data structures are defined in here.

namespace gen3d
{
	class CAMERA_API Camera
	{
	public:

		/*! DiscoverCameras() :
		* @brief: Discover camera(s) by broadcasting.
		* @param camInfoVector: Store the discovered camera(s) in vector.
		* @param timeout: Set the timeout(unit: ms) of discovering.
		* @return: Success, return AC_OK. Failure, return error code(e.g. AC_E_NO_CAMERA).
		*/
		virtual int DiscoverCameras(std::vector<CameraInfo>& camInfoVector, const uint32_t timeout = 1000) = 0;

		/*! Open() :
		* @brief: Open a camera and get some parameters from camera into cameraInfo.
		* @param cameraInfo: a struct of camera info.
		* @param timeout: Set the timeout(unit: ms) of the operation.
		* @return: Success, return AC_OK. Failure, return error code.
		*/
		virtual int Open(CameraInfo& cameraInfo, const uint32_t timeout = 60000) = 0;

		/*! Capture() :
		* @brief: Capture the data of the camera(cameraInfo).
		* @param frameData: A struct be used to restore the data. The struct will automatically allocate memory and automatically release memory at the end of its life cycle.
		*/
		virtual int Capture(const CameraInfo& cameraInfo, FrameData& frameData) = 0;

		/*! RegisterErrorCodeHandler() :
		* @brief: Register the ErrorCode Handler. So that you can handle the real-time error code in Trigger mode(contains Camera_GPIOTrigger Camera_SoftContinuousTrigger Camera_SoftSingleAsyncTrigger).
		* @param errorCodeHandler: The ErrorCode Handler. Customize your Handler by overloading class 'ErrorCodeHandler'.
		*/
		virtual void RegisterErrorCodeHandler(ErrorCodeHandler& errorCodeHandler) = 0;

		/*! RegisterFrameDataHandler() :
		* @brief: Register the FrameData Handler. So that you can handle the real-time FrameData in Trigger mode(contains Camera_GPIOTrigger Camera_SoftContinuousTrigger Camera_SoftSingleAsyncTrigger).
		* @param frameDataHandler: The FrameData Handler. Customize your Handler by overloading class 'FrameDataHandler'.
		* @param timeout: Set The timeout in ms of waiting data.
		*/
		virtual void RegisterFrameDataHandler(FrameDataHandler& frameDataHandler, const uint32_t timeout = INFINITE) = 0;

		/*! Capture() :
		* @brief: Single asynchronous trigger, the working mode (CameraWorkMode) needs to be set to Camera_SoftSingleAsyncTrigger, and data is obtained through the GPIODataCallBack interface. 
		*/
		virtual int CaptureDataAsync(const CameraInfo& cameraInfo) = 0;

		/*! SetCameraIP() :
		* @brief: Set the camera's IP to a static IP.
		*/
		virtual void SetCameraIP(const CameraInfo& cameraInfo, const std::string newIP) = 0;

		/*! SetCameraToDHCP() :
		* @brief: Set the camera's network to DHCP.
		*/
		virtual void SetCameraToDHCP(const CameraInfo& cameraInfo) = 0;

		/*! CameraGetStatus() :
		* @brief: Get some real-time info from camera and update into cameraInfo.
		*/
		virtual int CameraGetStatus(CameraInfo& cameraInfo) = 0;

		/*! SetValue/GetValue():
		* @brief: Set/Get the value into/from camera by ParamType. 
		*    When Set, the function will check the validity of value according to the rules('range' 'DataType' 'read and write properties' and so on) explained in Common.h
		*    When Set/Get, the value's data type must match ParamType according to the 'DataType:' explained in Common.h. Defalut 'DataType' is 'int32_t'.
		*/
		virtual int SetValue(CameraInfo& cameraInfo, const ParamType type, const int32_t value) = 0;
		virtual int GetValue(const CameraInfo& cameraInfo, const ParamType type, int32_t &value) = 0;
		virtual int SetValue(CameraInfo& cameraInfo, const ParamType type, const float value) = 0;
		virtual int GetValue(const CameraInfo& cameraInfo, const ParamType type, float &value) = 0;

		/*! SendMemsCommands() and SendAndRecvMemsCommands():
		* @brief: Send original hexadecimal string commands to MEMS laser.
		*/
		virtual int SendMemsCommands(const CameraInfo& cameraInfo, const std::string strCommands) = 0;
		virtual int SendAndRecvMemsCommands(const CameraInfo& cameraInfo, const std::string strCommands, std::string &strRecv) = 0;

		/*! CameraGetVersion():
		* @brief: Get the version information from camera. We will call the function in Open() automatically.
		*/
		virtual int CameraGetVersion(CameraInfo& cameraInfo) = 0;

		/*! CameraSet/SetTriggerOutParam():
		* @brief: Set/Get the param values of the GPIO(Trigger) mode.
		* @param mode: GPIO trigger mode. Range:[0, 4]
		* @param cycleNumValue: Number of output square waves.
		* @param cycleLenValue: The length of the output square wave, in ms.
		*/
		virtual int CameraSetTriggerOutParam(const CameraInfo& cameraInfo, const uint16_t mode, const uint16_t cycleNumValue, const uint16_t cycleLenValue) = 0;
		virtual int CameraGetTriggerOutParam(const CameraInfo& cameraInfo, uint16_t& mode, uint16_t& cycleNumValue, uint16_t& cycleLenValue) = 0;	

		/*! CameraReboot():
		* @brief: Send the reboot command to camera.
		*/
		virtual int CameraReboot(const CameraInfo& cameraInfo) = 0;

		/*! AddParamGroup():
		* @brief: Add a new param group to camera.
		* @param paramGroupName: The name of this param group.
		*/
		virtual int AddParamGroup(const CameraInfo& cameraInfo, const std::string& paramGroupName) = 0;
		
		/*! GetParamGroups():
		* @brief: Get all of the param groups in camera.
		* @param paramGroupNames: The names of all param groups in camera.
		*/
		virtual int GetParamGroups(const CameraInfo& cameraInfo, std::vector<std::string> &paramGroupNames) = 0;
		
		/*! DeleteParamGroup():
		* @brief: Delete a param group in camera.
		* @param paramGroupName: The name of the param group in camera.
		*/
		virtual int DeleteParamGroup(const CameraInfo& cameraInfo, const std::string& paramGroupName) = 0;
		
		/*! ApplyParamGroup():
		* @brief: Apply a param group in camera.
		* @param paramGroupName: The name of the param group in camera.
		*/
		virtual int ApplyParamGroup(const CameraInfo& cameraInfo, const std::string& paramGroupName) = 0;

		/*! ReconstructPoints():
		* @brief: Reconstruct points for hand-eye calibration
		* @param[in]  leftPoints  : left picture feature points
		* @param[in]  rightPoints : right picture feature points
		* @param[out] points      : reconstructed points
		*/
		virtual int ReconstructPoints(const CameraInfo& cameraInfo, std::vector<Point2f> leftPoints, std::vector<Point2f> rightPoints, std::vector<Point3f>& points) = 0;

		/*! GetAttributeTreeJson():
		* @brief: Get the attribute tree json of camera
		* @param[out] strAttributeTreeJson: the attribute tree json of camera
		*/
		virtual int GetAttributeTreeJson(const CameraInfo& cameraInfo, std::string& strAttributeTreeJson) = 0;

		/*! GetNodeAttributeJson():
		* @brief: Get the node's attribute json by key
		* @param[out] strNodeAttributeJson: the node's attribute json
		*/
		virtual int GetNodeAttributeJson(const CameraInfo& cameraInfo, const std::string key, std::string& strNodeAttributeJson) = 0;

		/*! SetValue/GetValue():
		* @brief: Set/Get the value into/from camera by key. 
		*    You can query all supported keys, their range , types, step and other information through GetAttributeTreeJson().
		*/
		virtual int SetValue(CameraInfo& cameraInfo, const std::string key, const bool value) = 0;
		virtual int SetValue(CameraInfo& cameraInfo, const std::string key, const int value) = 0;
		virtual int SetValue(CameraInfo& cameraInfo, const std::string key, const float value) = 0;
		virtual int SetValue(CameraInfo& cameraInfo, const std::string key, const double value) = 0;

		virtual int GetValue(const CameraInfo& cameraInfo, const std::string key, bool& value) = 0;
		virtual int GetValue(const CameraInfo& cameraInfo, const std::string key, int& value) = 0;
		virtual int GetValue(const CameraInfo& cameraInfo, const std::string key, float& value) = 0;
		virtual int GetValue(const CameraInfo& cameraInfo, const std::string key, double& value) = 0;

		/*!
		* @brief : Obtain the 3D camera internal parameter matrix, and the customer obtains Z through depth maps and calculates x, y, and z based on the internal parameters provided by the interface
		* @param position [IN] : Camera position
		* @param cameraIntrinsic [OUT] : 3D camera internal parameter matrix:
			///  a 3x3 matrix
			///  |.|.|.|
			///  | --|---|---|
			///  | fx|  0| cx|
			///  |  0| fy| cy|
			///  |  0|  0|  1|
		* @return : Success, return 0. Failure, return error code.
		*/
		virtual int Get3DCameraIntrinsic(const CameraInfo& cameraInfo, const CAMERA_POSITION cameraPosition, std::vector<double>& cameraIntrinsic) = 0;

		/*!
		* @brief : Calculate the transformation matrix from point cloud to target camera coordinate system
		* @param extrinsicType [IN]  : Type of point cloud to target camera coordinate system
		* @param cameraExtrinsic [OUT]    : Transformation matrix£º
			///  a 4x4 matrix
			///  |.|.|.|.|
			///  |---|----|----|---|
			///  |r11| r12| r13| t1|
			///  |r21| r22| r23| t2|
			///  |r31| r32| r33| t3|
			///  | 0 |   0|   0|  1|
			// This parameter is used to convert coordinate points in the initial coordinate system to a new coordinate system
			// R11  R12  R13  T1 : The rotation coefficients and offsets of x, y, and z axes in the new coordinate system
			// R21  R22  R23  T2 : The rotation coefficients and offsets of the x, y, and z axes in the new coordinate system are respectively y
			// R31  R32  R33  T3 : The rotation coefficients and offsets of the x, y, and z axes in the new coordinate system are respectively z
		* @return : Success, return 0. Failure, return error code.
		*/
		virtual int Get3DCameraExtrinsic(const CameraInfo& cameraInfo, const EXTRINSIC_TYPE extrinsicType, std::vector<double>& cameraExtrinsic) = 0;

		/*!
		* @brief : Obtain the 3D camera distortion coefficients
		* @param position [IN] : Camera position
		* @param distortionCoefficients [OUT] : 3D camera distortion coefficients:
			///  a 1x5 matrix, contains two radial distortion coefficients and three tangential distortion coefficients
			///  | p1| p2| k1| k2| k3|
		* @return : Success, return 0. Failure, return error code.
		*/
		virtual int GetDistortionCoefficients(const CameraInfo& cameraInfo, const CAMERA_POSITION cameraPosition, std::vector<double>& distortionCoefficients) = 0;

		/*! Close():
		* @brief: Close and disconnect from the camera.
		*/
		virtual void Close(const CameraInfo& cameraInfo) = 0;

		virtual ~Camera(void) {};
	};

	/*! CreateCamera() :
	* @brief: Create the camera object.  Called only once when the program starts,paired with the DestoryCamera interface.
	* @param type: the type is CamPro (defined in Common.h).
	* @return: the pointer to create the camera(s).
	*/
	CAMERA_API Camera* CreateCamera(CamType type);

	/*! DestoryCamera() :
	* @brief: Close and disconnect the camera, destruct the camera object.  Called only once at the end of the program, paired with the CreateCamera interface.
	* @param cam: The pointer of the camera(s).
	*/
	CAMERA_API void DestoryCamera(Camera* cam);
};

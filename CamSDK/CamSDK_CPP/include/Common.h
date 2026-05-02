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

#include <string>
#include <vector>
#include <map>
#include <functional>
#include <array>

#ifndef INFINITE
#define INFINITE 0xFFFFFFFF  // Infinite timeout
#endif

#define DEPTH_MAP_ALIGN_RGB 1
#define DEPTH_MAP_ALIGN_CAMERA 2

#define BINOCULAR_RECONSTRUCTION 0
#define MONOCULAR_RECONSTRUCTION 2

namespace gen3d
{
	/* "CamType" is used to instantiate the camera handle by API CreateCamera(). Only support CamPro currently. */
	enum CamType {
		CamPro,
	};

	/* "CameraWorkMode" is used to define the current working mode of the camera. */
	enum CameraWorkMode {
		Camera_SoftTrigger = 0,           // software trigger (default)
		Camera_GPIOTrigger = 1,           // hardware GPIO trigger
		Camera_SoftSingleAsyncTrigger = 3 // software single asynchronous trigger
	};

	/* "ParamType" contains some parameters that can be SetValue/GetValue. 
	*Important notice : the value range is a regular range, and the exact range value needs to be obtained through GetNodeAttributeJson.
	*The hexadecimal enumeration value defined following is also the command value sent to the camera */
	enum ParamType {
		ParamType_Begin  = 0x0100,

		Capture_WorkMode  = 0x0101, // @brief: camera's working mode          @range: [0,3]      @default: 0(Camera_SoftTrigger)  @value meaning: see CameraWorkMode above
		Capture_Delay     = 0x0102, // @brief: delay time(ms) before capture  @range: [0,65535]  @default: 0

		IR_Exposure       = 0x0200, // @brief: exposure time(ms) of mono camera      @range: [1, 100]  @default: 15 
		IR_Gain           = 0x0201, // @brief: gain of mono camera                   @range: [0, 15]   @default: 0
		IR_LightSource    = 0x0202, // @brief: light source of mono camera           @range: [0, 1]    @default: 0(MEMS laser)
		IR_HDRCnt         = 0x0203, // @brief: times of HDR of mono camera           @range: [1, 3]    @default: 1  @value meaning: HDRExposure2 and HDRExposure3 do not take effect when this parameter is set to 1
		IR_HDRExposure2   = 0x0204, // @brief: 2nd exposure time(ms) of mono camera  @range: [1, 100]  @default: 25
		IR_HDRExposure3   = 0x0205, // @brief: 3rd exposure time(ms) of mono camera  @range: [1, 100]  @default: 5
		IR_PixelType	  = 0x0206, // @brief: type of mono camera image pixel       @range: {8, 10, 12}   @default: 8  @value meaning: The value only can be 8 , 10 or 12. The corresponding type is Mono8, Mono10 and Mono12 respectively.

		Rgb_BrightnessSet = 0x0300, // @brief: brightness setting of RGB camera    @range: [-64, 64]    @default: 0
		Rgb_Contrast      = 0x0301, // @brief: contrast of RGB camera              @range: [0, 100]     @default: 50
		Rgb_Saturation    = 0x0302, // @brief: saturation of RGB camera            @range: [0, 100]     @default: 64
		Rgb_Hue           = 0x0303, // @brief: hue of RGB camera                   @range: [-180, 180]  @default: 0
		Rgb_Gamma         = 0x0304, // @brief: Gamma coefficient of RGB camera     @range: [100, 500]   @default: 300
		Rgb_WhiteBalanceTemperature     = 0x0305, // @brief: white balance temperature of RGB camera            @range: [2800, 6500]  @default: 4600 @step: 10
		Rgb_Sharpness                   = 0x0306, // @brief: sharpness of RGB camera                            @range: [0, 100]      @default: 50
		Rgb_BacklightCompensation       = 0x0307, // @brief: backlight compensation of RGB camera               @range: [0, 2]        @default: 0
		Rgb_ExposureAbsolute            = 0x0308, // @brief: exposure time of RGB camera                        @range: [50, 10000]   @default: 350
		Rgb_WhiteBalanceTemperatureAuto = 0x0309, // @brief: antomatic white balance temperature of RGB camera  @range: [0, 1]        @default: 1   @value meaning: 1(Auto) 0(Manual)
		Rgb_ExposureAuto                = 0x030A, // @brief: automatic exposure of RGB camera                   @range: [1, 3]        @default: 3   @value meaning: 3(Auto) 1(Manual)

		Mems_TriggerDelay  = 0x0400, // @brief: MEMS laser trigger interval time(ms). It must be greater than the maximum IR exposure time.  @range: [1, 1000]  @default: 25
		Mems_LaserKValue   = 0x0401, // @brief: MEMS laser's power.  @range: [0, 200]  @default: 50

		Algo_DepthMapType          = 0x0500, // @brief: depth map type                       @range: [1, 2]            @default: 2   @value meaning: 1(texture alignment) 2(point cloud alignment)
		Algo_DilateKsize           = 0x0501, // @brief: size of the window to fill the hole  @range: {3, 5, 7, 9, 11}  @default: 11  @value meaning: More holes will be filled when the value is larger
		Algo_FillHole              = 0x0502, // @brief: enable switch of hole filling        @range: [0, 1]            @default: 0(disabled)
		Algo_KSize                 = 0x0503, // @brief: size of smoothing window             @range: {3, 5, 7, 9, 11, 13, 15, 17, 19, 21} @default: 11
		Algo_Sigma                 = 0x0504, // @brief: Gaussian smooth standard deviation   @range: [1, 7]            @default: 7   @value meaning: Larger value means harder smoothing
		Algo_Smooth                = 0x0505, // @brief: enable switch of smooth  @range: [0, 1]  @default: 0(disabled)
		Algo_SmoothType            = 0x0506, // @brief: smoothing type           @range: [0, 4]  @default: 2  @value meaning: 0(Gaussian smoothing), 1(bilateral smoothing), 2(Z-mean smoothing), 3(Z-bilateral smoothing), 4(Z-median smoothing)
		Algo_ZfRangeMax            = 0x0507, // @brief: filter out points where z-direction is greater than max (mm)   @range: [0, 4000]  @default: 3000 @DataType: float
		Algo_ZfRangeMin            = 0x0508, // @brief: filter out points where z-direction is less than min (mm)      @range: [0, 3000]  @default: 40   @DataType: float
		Algo_WrapphaseType         = 0x0509, // @brief: projection type of laser                     @range: [0, 11]   @default: based on system and mems version. attention: value 10/11 means signle white/black picture type, cann't generate apoint cloud under this type.
		Algo_FilterType            = 0x050B, // @brief: filtering type  @range: {1, 3}  @default: 3  @value meaning:  1(gradient filtering), 3( piece segment match filtering)
		Algo_TriThreshold          = 0x050C, // @brief: filtering threshold of point cloud triangle  @range: [0, 300]  @default: 0
		Algo_ShadowThreshold       = 0x050F, // @brief: shadow threshold               @range: [0, 5]       @default: 0(disabled)
		Algo_GradNeedSerialNum     = 0x0510, // @brief: continuous effective phase     @range: [1, 5]       @default: 3   @remark: It takes effect when gradient filtering and multi-gradient matching are enabled.
		Algo_RecommendedZfRangeMax = 0x0511, // @brief: recommended maximum z-direction distance (mm)       @read and write properties: ReadOnly
		Algo_RecommendedZfRangeMin = 0x0512, // @brief: recommended minimum z-direction distance (mm)       @read and write properties: ReadOnly
		Algo_OutlierRemoval        = 0x0513, // @brief: outlier filtering              @range: [0, 1]       @default: 0(disabled)
		Algo_XfRangeMax            = 0x0514, // @brief: upper limit of x-direction coordinate value in point cloud ROI (mm)  @range: [-10000.0, 10000.0]  @default: 10000.0   @DataType: float
		Algo_XfRangeMin            = 0x0515, // @brief: lower limit of x-direction coordinate value in point cloud ROI (mm)  @range: [-10000.0, 10000.0]  @default: -10000.0  @DataType: float
		Algo_YfRangeMax            = 0x0516, // @brief: upper limit of y-direction coordinate value in point cloud ROI (mm)  @range: [-10000.0, 10000.0]  @default: 10000.0   @DataType: float
		Algo_YfRangeMin            = 0x0517, // @brief: lower limit of y-direction coordinate value in point cloud ROI (mm)  @range: [-10000.0, 10000.0]  @default: -10000.0  @DataType: float
		Algo_ImageFilterType       = 0x0518, // @brief: type of fringe image filtering  @range: [0, 1]     @default: 0   @value meaning: 0 means disabled and 1 means Gaussian filtering
		Algo_SmoothRadius          = 0x0519, // @brief: radius of Z smoothing           @range: [1, 5]     @default: 2   @value meaning: Larger value means harder smoothing
		Algo_ZSigma                = 0x051A, // @brief: scale factor in Z smoothing     @range: [20, 150]  @default: 20  @value meaning: Larger value means harder smoothing
		Algo_TextureMappingType    = 0x051C, // @brief: texture mapping type            @range: [0, 2]     @default: 1   @value meaning: 0 means disabled, 1 means RGB texture mapping; 2 means IR mapping
		Algo_LrCheck               = 0x051D, // @brief: left and right disparity consistency check switch  @range: [0, 1] @default: 0      @value meaning: 0 means disabled, 1 means enabling Consistency Check
		Algo_LrCheckThreshold      = 0x051E, // @brief: disparity constraint threshold  @range: [0.3, 2.0] @default: 1.0  @DataType: float @value meaning: Larger value means harder threshold

		ParamType_End = 0x0E00,

		ParamType_Get_Offset = 0xA000 // @brief: In order to distinguish between set and get in internal communication, the get command will add this offset.
	};

	struct FrameInfo {
		uint64_t frameIndex = 0; // Frame index counted from the connection start
		double frameTimestamp = 0.0; // Unix timestamp with precision in seconds
		double frameTotalDuration = 0.0; // Frame total duration in ms
		double frameAcquisitionDuration = 0.0; // Frame acquisition duration in ms
		double frameComputationDuration = 0.0; // Frame computation duration in ms	
		double frameTransferDuration = 0.0; // Frame transfer duration in ms
	};

	/* "FrameData" is the data structure used to store the frame data returned from the camera. It will automatically allocate and free memory*/
	class CAMERA_API FrameData {
	public:
		FrameData() {}
		virtual ~FrameData(); // will free the memory

		FrameData &operator=(const FrameData& other); // will deep copy
		FrameData(const FrameData& other); // will deep copy
		bool operator==(const FrameData& other) const = delete;

		FrameData(FrameData&& other) noexcept;
		FrameData& operator=(FrameData&& other) noexcept;

		FrameInfo frameInfo;

		/* The length below does not include the number of bytes of the data type .
		@ point3D: the data storage method is x0y0z0xlylz1x2y2z2..., its length is point3DSize.
		@ pointUV : UV data , its length is irWidth * irHeight * 2.
		@ triangleIndices : Triangular patch data , its length is triangleIndicesSize , same as irWidth * irHeight * 6.
		@ depthmap : depth data , its length is textureWidth * textureHeight when "depthType = 1" in CameraParam. Its length is irWidth * irHeight when "depthType = 2".
		@ normals : normal vector data ( normal [ nx ny nz ]), its length is irWidth * irHeight * 3.
		@ pointColor : Color data , its length is pointColorSize , same as irWidth * irHeight * 3.
		@ texture : raw texture data , its length is textureWidth * textureHeight * 3.
		@ remapTexture : remaped mono texture data, it contains a bright and a normal picture for left and right(FYI: monocular camera doesn’t contain right) respectively. Each picture length is irWidth * irHeight.
		*/
		float *point3D = nullptr;
		float *pointUV = nullptr;
		int *triangleIndices = nullptr;
		float *depthmap = nullptr;
		float *normals = nullptr;
		unsigned char *pointColor = nullptr;
		unsigned char *texture = nullptr;
		unsigned char *remapTexture = nullptr;

		size_t point3DSize = 0;
		size_t pointUVSize = 0;
		size_t triangleIndicesSize = 0;
		size_t depthmapSize = 0;
		size_t normalsSize = 0;
		size_t pointColorSize = 0;
		size_t textureSize = 0;
		size_t pointCount = 0;
		size_t remapTextureSize = 0;
	};

	/* Select the desired output, in order to reduce the overall capture time. All chosen outputs will be transported from the Device */
	struct OutputSettings {
		bool sendPoint3D = true;
		bool sendPointUV = false;
		bool sendTriangleIndices = false;
		bool sendDepthmap = false;
		bool sendNormals = false;
		bool sendPointColor = false;
		bool sendTexture = false;
		bool sendRemapTexture = false;
	};

	/* "CameraParam" contains some important camera parameters. It is especially useful when saving images. */
	struct CameraParam {
		int textureWidth = 2592;
		int textureHeight = 1944;
		int irWidth = 1280;
		int irHeight = 1024;
		int monoWidth = 1280;
		int monoHeight = 1024;
		int irPerNum = 12;
		int hdrCnt = 1;
		int pixelBytes = 1;
		int depthType = DEPTH_MAP_ALIGN_RGB;
		int reconstructionType = 0; // 0: Binocular Reconstruction 2：Monocular Reconstruction
	};
	
	/* "CameraInfo" is a data structure of camera information. Equivalent to "handle". Most APIs require it as the first parameter. */
	struct CameraInfo {
		int errorCode = 0;
		std::string cameraName;
		std::string model;
		std::string cameraModel;
		std::string cameraIP;
		unsigned int port = 60000;
		std::string userIP;
		std::string serialNum;
		std::string macAddr;
		std::string cameraSystemVersion;		//camera system version
		std::string algorithmVersion;			//algorithm version
		std::string memsVersion;				//mems hardware version
		std::string cameraOSVersion;			//camera OS version
		std::string sdkVersion;		            //user SDK version
		mutable int rgbStatus = 0;			    // 0 is ok, other errorcode is bad.
		std::string memsStatus;				    //"-999" is bad, other is mems's temperature
		bool isDHCP = false;
		std::string moduleID;
	
		int algoType = 0;
		mutable CameraParam camParam;
		OutputSettings outputSettings;
	};

	// ErrorCode Default Handler in Trigger Mode.
	class ErrorCodeHandler {
	public:
		virtual ~ErrorCodeHandler() {}
		virtual void Handle(int errorCode) { printf("ErrorCode Default Handler. errorCode: %d\n", errorCode); }
	};

	// FrameData Default Handler in Trigger Mode.
	class FrameDataHandler {
	public:
		virtual ~FrameDataHandler() {}
		virtual void Handle(const CameraInfo& cameraInfo, FrameData& frameData) { printf("FrameData Default Handler\n"); }
	};

	typedef struct Point3f {
		float x;
		float y;
		float z;
	}Point3f;

	typedef struct Point2f {
		float x;
		float y;
	}Point2f;

	typedef enum {
		CAM_LEFT = 0x00,
		CAM_RGB = 0x01,
		CAM_RIGHT = 0x02,
	} CAMERA_POSITION;

	// This parameter is used to represent the target coordinate system
	typedef enum {
		POINT_TO_CAM_LEFT = 0x00,
		POINT_TO_CAM_RGB = 0x01,
		POINT_TO_CAM_RIGHT = 0x02,  // reserved
	} EXTRINSIC_TYPE;
};

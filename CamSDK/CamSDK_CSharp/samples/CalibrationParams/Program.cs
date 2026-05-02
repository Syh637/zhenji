using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using gen3d;
using OpenCvSharp;

namespace CalibrationParams
{
    class Program
    {
        private static Gen3DCamera camera3d;

        static void Main(string[] args)
        {
            camera3d = new Gen3DCamera();
            camera3d.cam.DiscoverCameras(camera3d.camInfoVector, 1000);
            if (camera3d.camInfoVector.Count() < 0)
            {
                Console.WriteLine("No Found Camera!!");
                Console.ReadLine();
                return;
            }

            CameraInfoVector cameraInfoVector = new CameraInfoVector();
            CameraInfo cameraInfo = new CameraInfo();
            if (camera3d.cam.Open(camera3d.camInfoVector[0]) != CameraPro.AC_OK)
            {
                Console.WriteLine("Failed to open camera {0}!!", camera3d.camInfoVector[0].cameraIP);
                Console.ReadLine();
                return;
            }
            else
            {
                Console.WriteLine("Open Camera {0} Sucessfully", camera3d.camInfoVector[0].cameraIP);
                cameraInfo = camera3d.camInfoVector[0];
                cameraInfoVector.Add(cameraInfo);
            }
            CameraParam cameraParam = cameraInfo.camParam;

            Point2fVector leftPoints = new Point2fVector(3);
            leftPoints.Add(new Point2f(897.63, 848.37));
            leftPoints.Add(new Point2f(896.557, 818.848));
            leftPoints.Add(new Point2f(895.443, 789.152));
            Point2fVector rightPoints = new Point2fVector(3);
            if (0 == cameraParam.reconstructionType)
            {
                rightPoints.Add(new Point2f(1035, 848.382));
                rightPoints.Add(new Point2f(1034.09, 818.564));
                rightPoints.Add(new Point2f(1033.25, 789.067));
            }

            Point3fVector points = new Point3fVector();
            camera3d.cam.ReconstructPoints(cameraInfo, leftPoints, rightPoints, points);
            for (int j = 0; j < points.Count(); j++)
                Console.WriteLine("Point {0} : {1} {2} {3}", j + 1, points[j].x, points[j].y, points[j].z);

            if (cameraInfo.rgbStatus != CameraPro.AC_E_NOT_EXSIT)
            {
                Util tools = new Util();
                CaptureFrameDataConfigure(ref cameraInfo);

                camera3d.cam.SetValue(cameraInfo, "TriggerMode", (int)CameraWorkMode.Camera_SoftTrigger);

                CameraParam camParam = cameraInfo.camParam;
                FrameData frameData = new FrameData();
                if (camera3d.cam.Capture(cameraInfo, frameData) == CameraPro.AC_OK)
                {
                    Mat outPoints = new Mat(camParam.textureHeight, camParam.textureWidth, MatType.CV_32FC3, new Scalar(0));
                    tools.GetPointsByRGB(ref frameData, ref camParam, ref outPoints);

                    Mat outputDepth = new Mat(camParam.textureHeight, camParam.textureWidth, MatType.CV_32FC1, new Scalar(0));
                    DoubleVector cameraExtrinsic = new DoubleVector();
                    if (camera3d.cam.Get3DCameraExtrinsic(cameraInfo, EXTRINSIC_TYPE.POINT_TO_CAM_RGB, cameraExtrinsic) == CameraPro.AC_OK)
                    {
                        Mat outputPoints = new Mat(camParam.textureHeight, camParam.textureWidth, MatType.CV_32FC3, new Scalar(0));
                        tools.GetPointsByRGBWithTransformation(ref frameData, ref camParam, ref cameraExtrinsic, ref outputPoints, ref outputDepth);
                    }
                }
            }

            camera3d.cam.Close(cameraInfo);
            CameraPro.DestoryCamera(camera3d.cam);

            Console.ReadLine();
            return;
        }

        public static void CaptureFrameDataConfigure(ref CameraInfo camInfo)
        {
            camInfo.outputSettings.sendPoint3D = true;
            camInfo.outputSettings.sendPointUV = true;
            camInfo.outputSettings.sendTriangleIndices = true;
            camInfo.outputSettings.sendDepthmap = true;
            camInfo.outputSettings.sendNormals = true;
            camInfo.outputSettings.sendPointColor = true;
            camInfo.outputSettings.sendTexture = true;
            camInfo.outputSettings.sendRemapTexture = true;
            if (camInfo.rgbStatus == CameraPro.AC_E_NOT_EXSIT)
            {
                camInfo.outputSettings.sendPointUV = false;
                camInfo.outputSettings.sendPointColor = false;
                camInfo.outputSettings.sendTexture = false;
            }
        }
    }
}

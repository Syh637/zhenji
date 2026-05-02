using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using gen3d;

namespace HighQualityCapture
{
    class Program
    {
        private static Gen3DCamera camera3d;

        static void Main(string[] args)
        {
            camera3d = new Gen3DCamera();
            int ret = camera3d.cam.DiscoverCameras(camera3d.camInfoVector, 1000);
            if (camera3d.camInfoVector.Count() < 0 || CameraPro.AC_OK != ret)
            {
                Console.WriteLine("No Found Camera!!");
                CameraPro.DestoryCamera(camera3d.cam);
                Console.ReadLine();
                return;
            }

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
            }

            CameraParam cameraParam = cameraInfo.camParam;
            FrameData frameData = new FrameData();
            Util tools = new Util();

            int wrapphaseType = 0;
            ret = camera3d.cam.GetValue(cameraInfo, "WrapphaseType", ref wrapphaseType);
            if (CameraPro.AC_OK == ret || wrapphaseType != 9)
            {
                ret = camera3d.cam.SetValue(cameraInfo, "WrapphaseType", 9);
                if (CameraPro.AC_E_OUT_OF_RANGE == ret)
                {
                    ret = camera3d.cam.SetValue(cameraInfo, "WrapphaseType", 5);
                }
                if (CameraPro.AC_OK != ret)
                {
                    Console.WriteLine("Camera set wrapphaseType failed, ret : {0}", ret);
                }
            }

            int pixelType = 0;
            ret = camera3d.cam.GetValue(cameraInfo, "PixelFormat", ref pixelType);
            if (CameraPro.AC_OK == ret || pixelType != 12)
            {
                ret = camera3d.cam.SetValue(cameraInfo, "PixelFormat", 12);
                if (CameraPro.AC_OK != ret)
                {
                    Console.WriteLine("Camera set pixelType failed, ret : {0}", ret);
                }
            }

            int exposureTime = 0;
            ret = camera3d.cam.GetValue(cameraInfo, "Exposure", ref exposureTime);
            if (CameraPro.AC_OK == ret || exposureTime <= 30)
            {
                ret = camera3d.cam.SetValue(cameraInfo, "Exposure", 30);
                if (CameraPro.AC_OK != ret)
                {
                    Console.WriteLine("Camera set pixelType failed, ret : {0}", ret);
                }
            }

            SetOutputSettings(ref cameraInfo);
            ret = camera3d.cam.Capture(cameraInfo, frameData);
            Console.Write("Capture return {0}", ret);
            if (ret != CameraPro.AC_OK)
            {
                Console.WriteLine(", and Capture Error");
            }
            else
                Console.WriteLine(", and Capture Sucessfully");
            unsafe
            {
                SaveImages(ref tools, ref cameraParam, ref frameData);
            }

            camera3d.cam.Close(cameraInfo);
            CameraPro.DestoryCamera(camera3d.cam);

            Console.ReadLine();
            return;
        }

        public static void SetOutputSettings(ref CameraInfo cameraInfo)
        {
            if (cameraInfo.camParam.reconstructionType != Util.BINOCULAR_RECONSTRUCTION)
            {
                cameraInfo.outputSettings.sendDepthmap = true;
                cameraInfo.outputSettings.sendNormals = true;
                cameraInfo.outputSettings.sendPoint3D = true;
                cameraInfo.outputSettings.sendPointColor = false;
                cameraInfo.outputSettings.sendPointUV = true;
                cameraInfo.outputSettings.sendTexture = false;
                cameraInfo.outputSettings.sendTriangleIndices = true;
                cameraInfo.outputSettings.sendRemapTexture = true;
            }
            else
            {
                cameraInfo.outputSettings.sendDepthmap = true;
                cameraInfo.outputSettings.sendNormals = true;
                cameraInfo.outputSettings.sendPoint3D = true;
                cameraInfo.outputSettings.sendPointColor = true;
                cameraInfo.outputSettings.sendPointUV = true;
                cameraInfo.outputSettings.sendTexture = true;
                cameraInfo.outputSettings.sendTriangleIndices = true;
                cameraInfo.outputSettings.sendRemapTexture = true;
            }
        }

        #region SaveImages
        unsafe public static void SaveImages(ref Util tools, ref CameraParam cameraParam, ref FrameData frameData)
        {
            string path = "";
            tools.create_outdir(ref path);
            if ((global::System.IntPtr)frameData.point3D != global::System.IntPtr.Zero)
                tools.save_point2pcd_b(ref frameData, path);
            if ((global::System.IntPtr)frameData.texture != global::System.IntPtr.Zero)
                tools.save_rgb(frameData.texture, cameraParam, path);
            if ((global::System.IntPtr)frameData.depthmap != global::System.IntPtr.Zero)
                tools.save_deepmap2tiff(frameData.depthmap, cameraParam, path);
            if ((global::System.IntPtr)frameData.texture != global::System.IntPtr.Zero &&
                (global::System.IntPtr)frameData.pointUV != global::System.IntPtr.Zero)
                tools.save_rgb_align_depth(frameData.texture, ref frameData, cameraParam, path);
            if ((global::System.IntPtr)frameData.point3D != global::System.IntPtr.Zero &&
                (global::System.IntPtr)frameData.pointUV != global::System.IntPtr.Zero &&
                (global::System.IntPtr)frameData.triangleIndices != global::System.IntPtr.Zero)
                tools.save_point2wrl(ref frameData, path);
            if ((global::System.IntPtr)frameData.point3D != global::System.IntPtr.Zero &&
                (global::System.IntPtr)frameData.pointUV != global::System.IntPtr.Zero &&
                (global::System.IntPtr)frameData.triangleIndices != global::System.IntPtr.Zero)
                tools.save_point2obj(ref frameData, path);
            if ((global::System.IntPtr)frameData.point3D != global::System.IntPtr.Zero &&
                (global::System.IntPtr)frameData.triangleIndices != global::System.IntPtr.Zero)
                tools.save_point2ply(ref frameData, path);
            if ((global::System.IntPtr)frameData.point3D != global::System.IntPtr.Zero &&
                (global::System.IntPtr)frameData.triangleIndices != global::System.IntPtr.Zero)
                tools.save_point2ply_b(ref frameData, path);
            if ((global::System.IntPtr)frameData.normals != global::System.IntPtr.Zero &&
                (global::System.IntPtr)frameData.triangleIndices != global::System.IntPtr.Zero)
                tools.save_point2stl(ref frameData, path);
            if ((global::System.IntPtr)frameData.point3D != global::System.IntPtr.Zero)
                tools.save_point2tiff(ref frameData, cameraParam, path);
            if ((global::System.IntPtr)frameData.point3D != global::System.IntPtr.Zero)
                tools.save_point2pcd(ref frameData, path);
            if ((global::System.IntPtr)frameData.point3D != global::System.IntPtr.Zero &&
                (global::System.IntPtr)frameData.normals != global::System.IntPtr.Zero &&
                (global::System.IntPtr)frameData.pointColor != global::System.IntPtr.Zero)
                tools.save_point2ply_normal_color(ref frameData, path);
            if ((global::System.IntPtr)frameData.remapTexture != global::System.IntPtr.Zero)
                tools.save_ir(frameData.remapTexture, cameraParam, path, true);
        }
        #endregion
    }
}

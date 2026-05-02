using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using gen3d;

namespace MultipleOpenCamera
{
    class Program
    {
        private static Gen3DCamera camera3d;

        static void Main(string[] args)
        {
            camera3d = new Gen3DCamera();

            //Camera Discover succeed once
            int ret = camera3d.cam.DiscoverCameras(camera3d.camInfoVector, 1000);
            if (camera3d.camInfoVector.Count() < 0 || CameraPro.AC_OK != ret)
            {
                Console.WriteLine("No Found Camera!!");
                CameraPro.DestoryCamera(camera3d.cam);
                Console.ReadLine();
                return;
            }

            //Camera open succeed once
            CameraInfo cameraInfo = new CameraInfo();
            string cameraIP = "";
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
                cameraIP = cameraInfo.cameraIP;
            }

            //Camera Close succeed once
            camera3d.cam.Close(cameraInfo);
            camera3d.camInfoVector.Clear();
            Thread.Sleep(2000);

            //Camera Discover succeed twice
            ret = camera3d.cam.DiscoverCameras(camera3d.camInfoVector, 1000);
            if (camera3d.camInfoVector.Count() < 0 || CameraPro.AC_OK != ret)
            {
                Console.WriteLine("No Found Camera!!");
                CameraPro.DestoryCamera(camera3d.cam);
                Console.ReadLine();
                return;
            }
            //Camera open succeed twice
            for (int i = 0; i < camera3d.camInfoVector.Count(); i++)
            {
                if (camera3d.camInfoVector[i].cameraIP == cameraIP)
                {
                    if (camera3d.cam.Open(camera3d.camInfoVector[i]) != CameraPro.AC_OK)
                    {
                        Console.WriteLine("Failed to open camera {0}!!", camera3d.camInfoVector[i].cameraIP);
                        Console.ReadLine();
                        return;
                    }
                    else
                    {
                        Console.WriteLine("Open Camera {0} Sucessfully", camera3d.camInfoVector[i].cameraIP);
                        cameraInfo = camera3d.camInfoVector[i];
                    }
                }
            }

            CameraParam cameraParam = cameraInfo.camParam;
            FrameData frameData = new FrameData();
            Util tools = new Util();

            SetOutputSettings(ref cameraInfo);
            ret = camera3d.cam.Capture(cameraInfo, frameData);
            Console.Write("Capture return {0}", ret);
            if (ret != CameraPro.AC_OK)
            {
                Console.WriteLine(", and Capture Error");
                Console.ReadLine();
                return;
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

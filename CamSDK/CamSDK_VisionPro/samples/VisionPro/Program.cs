using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using gen3d;

namespace Version
{
    class Program
    {
        private static Gen3DCamera camera3d;

        static void Main(string[] args)
        {
            util m_util = new util();

            Console.WriteLine("Cognex version: VisionPro {0}", m_util.GetVersion());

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
            string wantedIP = ""; // Enter the IP address of the camera to connect

            if (wantedIP == "")
            {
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
            }
            else
            {
                for (int i = 0; i < camera3d.camInfoVector.Count(); i++)
                    if (camera3d.camInfoVector[i].cameraIP == wantedIP) 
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
                        break;
                    }
            }

            #region ConfirmCameraModel
            m_util.SetCamerModel(cameraInfo.cameraModel);
            #endregion

            CameraParam cameraParam = cameraInfo.camParam;
            FrameData frameData = new FrameData();

            unsafe { SetOutputSettings(ref cameraInfo); }
            ret = camera3d.cam.Capture(cameraInfo, frameData);
            Console.Write("Capture return {0}", ret);
            if (ret != CameraPro.AC_OK)
            {
                Console.WriteLine(", and capture ERROR");
            }
            else
                Console.WriteLine(", and capture sucessfully");

            unsafe
            {
                try
                {
                    // Save CogImage16Range to an IDB file
                    m_util.SaveIdb(m_util.CoefPointCloud2Range16(cameraParam, frameData));

                    Console.WriteLine("Coef over ... Input \'Enter\' to exit.");
                }
                catch (Exception ex)
                {
                    Console.WriteLine("Map ERROR, {0}", ex.ToString());
                }
            }
            Console.ReadLine();
            return;
        }

        public unsafe static void SetOutputSettings(ref CameraInfo camInfo)
        {
            camInfo.outputSettings.sendPoint3D = true;
            camInfo.outputSettings.sendPointUV = false;
            camInfo.outputSettings.sendTriangleIndices = false;
            camInfo.outputSettings.sendDepthmap = false;
            camInfo.outputSettings.sendNormals = false;
            camInfo.outputSettings.sendPointColor = false;
            camInfo.outputSettings.sendTexture = false;
            camInfo.outputSettings.sendRemapTexture = false;
        }

    }
}

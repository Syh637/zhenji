using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using gen3d;

namespace CaptureGPIOTrigger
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

            CSharpErrCodeFunCallback registerErrCodeFun = new CSharpErrCodeFunCallback();
            camera3d.cam.RegisterErrorCodeHandler(registerErrCodeFun);

            CSharpGPIODataFunCallback registerGPIODataFun = new CSharpGPIODataFunCallback();
            camera3d.cam.RegisterFrameDataHandler(registerGPIODataFun);

            camera3d.cam.Close(cameraInfo);
            CameraPro.DestoryCamera(camera3d.cam);

            Console.ReadLine();
            return;
        }

        public class CSharpErrCodeFunCallback : ErrorCodeHandler
        {
            public CSharpErrCodeFunCallback()
            : base()
            {
            }

            public override void Handle(int errorCode)
            {
                Console.WriteLine("[CSharpErrCodeFunCallback].run() {0}", errorCode);
            }

        }


        public class CSharpGPIODataFunCallback : FrameDataHandler
        {
            public CSharpGPIODataFunCallback()
            : base()
            {
            }

            public override void Handle(CameraInfo cameraInfo, FrameData frameData)
            {
                Console.WriteLine("[CSharpGPIODataFunCallback].run() {0}", cameraInfo.cameraIP);
            }

        }
    }
}

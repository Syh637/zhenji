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

            camera3d.cam.CameraGetVersion(cameraInfo);
            Console.WriteLine(string.Format("cameraSystemVersion: {0}.", cameraInfo.cameraSystemVersion));
            Console.WriteLine(string.Format("algorithmVersion: {0}.", cameraInfo.algorithmVersion));
            Console.WriteLine(string.Format("memsVersion: {0}.", cameraInfo.memsVersion));
            Console.WriteLine(string.Format("cameraOSVersion: {0}.", cameraInfo.cameraOSVersion));
            Console.WriteLine(string.Format("sdkVersion: {0}.", cameraInfo.sdkVersion));

            camera3d.cam.Close(cameraInfo);
            CameraPro.DestoryCamera(camera3d.cam);

            Console.ReadLine();
            return;
        }
    }
}

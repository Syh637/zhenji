using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using gen3d;

namespace MultipleCameras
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

            CameraInfoVector cameraInfoVector = new CameraInfoVector();
            for(int num = 0; num < camera3d.camInfoVector.Count(); num++)
            {
                ret = camera3d.cam.Open(camera3d.camInfoVector[num]);
                if (CameraPro.AC_OK != ret)
                    Console.WriteLine("{0} Camera open failed, ret {1}", camera3d.camInfoVector[num].cameraIP, ret);
                else
                    cameraInfoVector.Add(camera3d.camInfoVector[num]);
            }

            for (int num = 0; num < cameraInfoVector.Count(); num++)
                camera3d.cam.Close(cameraInfoVector[num]);

            CameraPro.DestoryCamera(camera3d.cam);

            Console.ReadLine();
            return;
        }
    }
}

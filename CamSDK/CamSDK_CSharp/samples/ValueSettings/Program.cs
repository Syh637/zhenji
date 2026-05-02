using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using gen3d;

namespace ValueSettings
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
            FrameData frameData = new FrameData();

            while (true)
            {
                Console.Write("Press q to exit, or press these key to use................\r\n");
                Console.Write("1.SetDelayTime               2.SetExposeTime          3.SetLightingType\r\n");
                Console.Write("4.SetWorkMode_Soft           5.SetWorkMode_GPIO       6.SetRGBISP\r\n");
                Console.Write("7.SetLightTriggerDelay       8.SetTriggerOutParam     9.NULL\r\n");
                Console.Write("10.SetSoftSingleAsyncTrigger 11.SetHDRCount           12.SetHDRExpos2Time \r\n");
                Console.Write("13.SetHDRExpos3Time          14.GetDelayTime          15.GetExposeTime\r\n");
                Console.Write("16.GetLightSource            17.GetFillHole           18.GetSmooth\r\n");
                Console.Write("19.GetWorkMode               20.GetRGBISP             21.GetWrapphaseType\r\n");
                Console.Write("22.GetIRResolutionSize       23.GetRGBResolutionSize  24.GetHDRCnt\r\n");
                Console.Write("25.GetHDRExpos2Time          26.GetHDRExpos3Time     \r\n");

                string cmdBuf = "1";
                cmdBuf = Console.ReadLine();

                SetValueDelegate SetValueDel = (type) => {
                    int value = 0;
                    Console.Write("please input the value : ");
                    try
                    {
                        value = int.Parse(Console.ReadLine());
                        int ret = camera3d.cam.SetValue(cameraInfo, type, value);
                        if (ret != CameraPro.AC_OK)
                            Console.WriteLine("ret = {0}, failed to set value", ret);
                    }
                    catch (FormatException e)
                    {
                        TextWriter errorWriter = Console.Error;
                        errorWriter.WriteLine(e.Message);
                    }
                };

                SetValueExDelegate SetValueExDel = (key) => {
                    int value = 0;
                    Console.Write("please input the value : ");
                    try
                    {
                        value = int.Parse(Console.ReadLine().Trim());
                        int ret = camera3d.cam.SetValue(cameraInfo, key, value);
                        if (ret != CameraPro.AC_OK)
                            Console.WriteLine("ret = {0}, failed to set value", ret);
                    }
                    catch (FormatException e)
                    {
                        TextWriter errorWriter = Console.Error;
                        errorWriter.WriteLine(e.Message);
                    }
                };

                GetValueDelegate GetValueDel = (type) => {
                    int value = 0;
                    int ret = camera3d.cam.GetValue(cameraInfo, type, ref value);
                    Console.WriteLine("ret = {0}, value = {1}", ret, value);
                };

                GetValueExDelegate GetValueExDel = (key) => {
                    int value = 0;
                    int ret = camera3d.cam.GetValue(cameraInfo, key, ref value);
                    Console.WriteLine("ret = {0}, value = {1}", ret, value);
                };

                if (cmdBuf == "q")
                {
                    break;
                }

                if (cmdBuf == "1")
                {
                    SetValueExDel("CaptureDelay");
                }

                if (cmdBuf == "2")
                {
                    SetValueExDel("Exposure");
                }

                if (cmdBuf == "3")
                {
                    SetValueExDel("LightSource");
                }

                if (cmdBuf == "4")
                {
                    int ret = camera3d.cam.SetValue(cameraInfo, "TriggerMode", (int)CameraWorkMode.Camera_SoftTrigger);
                    if (ret != CameraPro.AC_OK)
                        Console.WriteLine("ret = {0}, failed to set value", ret);
                }

                if (cmdBuf == "5")
                {
                    int ret = camera3d.cam.SetValue(cameraInfo, "TriggerMode", (int)CameraWorkMode.Camera_GPIOTrigger);
                    if (ret != CameraPro.AC_OK)
                        Console.WriteLine("ret = {0}, failed to set value", ret);
                }

                if (cmdBuf == "6")
                {
                    print_menu();
                    int value = 0;
                    Console.Write("input index : ");
                    try
                    {
                        value = int.Parse(Console.ReadLine());
                        SetValueDel(ParamType.Rgb_BrightnessSet + value);
                    }
                    catch (FormatException e)
                    {
                        TextWriter errorWriter = Console.Error;
                        errorWriter.WriteLine(e.Message);
                    }
                }

                if (cmdBuf == "7")
                {
                    SetValueExDel("ProjectorTriggerInterval");
                }

                if (cmdBuf == "8")
                {
                    int ret = camera3d.cam.CameraSetTriggerOutParam(cameraInfo, 2, 2, 100);
                    Console.WriteLine("CameraSetTriggerOutParam Return : {0}", ret);
                }

                if (cmdBuf == "10")
                {
                    int ret = camera3d.cam.SetValue(cameraInfo, ParamType.Capture_WorkMode, (int)CameraWorkMode.Camera_SoftSingleAsyncTrigger);
                    if (ret != CameraPro.AC_OK)
                        Console.WriteLine("ret = {0}, failed to set value", ret);
                }

                if (cmdBuf == "11")
                {
                    SetValueExDel("HDR");
                }

                if (cmdBuf == "12")
                {
                    SetValueExDel("HDRExposure2");
                }

                if (cmdBuf == "13")
                {
                    SetValueExDel("HDRExposure3");
                }

                if (cmdBuf == "14")
                {
                    SetValueExDel("CaptureDelay");
                }

                if (cmdBuf == "15")
                {
                    GetValueExDel("Exposure");
                }

                if (cmdBuf == "16")
                {
                    GetValueExDel("LightSource");
                }

                if (cmdBuf == "17")
                {
                    GetValueExDel("FillHole");
                }

                if (cmdBuf == "18")
                {
                    GetValueExDel("Smooth");
                }

                if (cmdBuf == "19")
                {
                    GetValueExDel("TriggerMode");
                }

                if (cmdBuf == "20")
                {
                    print_menu();
                    int value = 0;
                    Console.Write("input index : ");
                    try
                    {
                        value = int.Parse(Console.ReadLine());
                        GetValueDel(ParamType.Rgb_BrightnessSet + value);
                    }
                    catch (FormatException e)
                    {
                        TextWriter errorWriter = Console.Error;
                        errorWriter.WriteLine(e.Message);
                    }
                }

                if (cmdBuf == "21")
                {
                    GetValueExDel("WrapphaseType");
                }

                if (cmdBuf == "22")
                {
                    Console.WriteLine(String.Format("irWidth = {0:d}, irHeight = {1:d}.", cameraInfo.camParam.irWidth, cameraInfo.camParam.irHeight));
                }

                if (cmdBuf == "23")
                {
                    Console.WriteLine(String.Format("rgbWidth = {0:d}, rgbHeight = {1:d}.", cameraInfo.camParam.textureWidth, cameraInfo.camParam.textureHeight));
                }

                if (cmdBuf == "24")
                {
                    GetValueExDel("HDR");
                }

                if (cmdBuf == "25")
                {
                    GetValueExDel("HDRExposure2");
                }

                if (cmdBuf == "26")
                {
                    GetValueExDel("HDRExposure3");
                }

            }

            camera3d.cam.Close(cameraInfo);
            CameraPro.DestoryCamera(camera3d.cam);

            Console.ReadLine();
            return;
        }

        public delegate void SetValueDelegate(ParamType type);
        public delegate void GetValueDelegate(ParamType type);
        public delegate void SetValueExDelegate(string key);
        public delegate void GetValueExDelegate(string key);

        public static void print_menu()
        {
            Console.Write("0. BRIGHTNESS                     = 0,   //亮度 min=-64 max=64 step=1 default=0\n");
            Console.Write("1. CONTRAST                       = 1,   //对比度min=0 max=100 step=1 default=50\n");
            Console.Write("2. SATURATION                     = 2,   //饱和度 min=0 max=100 step=1 default=64\r\n");
            Console.Write("3. HUE                            = 3,   //色调   min=-180 max=180 step=1 default=0\r\n");
            Console.Write("4. GAMMA                          = 4,   //伽马系数 min=100 max=500 step=1 default=300\r\n");
            Console.Write("5. WHITE_BALANCE_TEMPERATURE      = 5,   //白平衡 min=2800 max=6500 step=10 default=4600 \r\n");
            Console.Write("6. SHARPNESS                      = 6,   //锐度   min=0 max=100 step=1 default=50\r\n");
            Console.Write("7. BACKLIGHT_COMPENSATION         = 7,   //背光补偿 min=0 max=2 step=1 default=0\r\n");
            Console.Write("8. EXPOSURE_ABSOLUTE              = 8,   //曝光时间 min=50 max=10000 step=1 default=166\r\n");
            Console.Write("9. WHITE_BALANCE_TEMPERATURE_AUTO = 9,   //自动白平衡 default=1 (自动)   value=0 (手动)\r\n");
            Console.Write("10. EXPOSURE_AUTO                 = 10,  //自动曝光   default=3 (自动)   value=1 (手动)\r\n");
        }

    }
}

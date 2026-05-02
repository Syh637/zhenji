using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using gen3d;
//     In order to adapt VisionPro to the maximum extent, it is best to open this project by VS2017.
//     This program needs the VisionPro referenced assemblies from the local Cognex software.
//     Modify the code framework according to VisionPro requirements.
using Cognex.VisionPro;
using Cognex.VisionPro.LinescanDistortionCorrection;
using Cognex.VisionPro.ImageFile;
using Cognex.VisionPro.ImageProcessing;
using Cognex.VisionPro.ApplicationWizard;
using Cognex.VisionPro3D;
///using Cognex.VisionPro3D.Cog3DPatMax;
using Cognex.VisionPro3D.Controls;
///using Cognex.VisionPro3D.Display;
using Cognex.VisionPro3D.Implementation;
using Cognex.VisionPro3D.Resources;
using System.IO;
using System.Runtime.InteropServices;

namespace gen3d
{
    public class util
    {
        public util()
        {

        }

        #region Verify the VisionPro version
        public string GetVersion()
        {
            return CogMisc.VisionProReleaseNumber();
        }
        #endregion

        #region Convert point cloud to Range16
        public unsafe CogImage16Range CoefPointCloud2Range16(CameraParam cameraParam, FrameData frameData)
        {
            if (frameData == null) return null;

            int iPointCloudWidth = cameraParam.irWidth;
            int iPointCloudHeight = cameraParam.irHeight;
            int stride16 = 0;
            int stride8 = 0;

            CogImage16Range myRangeImage = new CogImage16Range();
            try
            {
                myRangeImage.Allocate(iPointCloudWidth, iPointCloudHeight);
            }
            catch (Exception ex)
            {
                myRangeImage = null;
                throw new Exception("allocate memory error");
            }

            CogImage8Grey myMaskImage = myRangeImage.GetMaskData();
            ICogImage8PixelMemory pixel8Memory = myMaskImage.Get8GreyPixelMemory(CogImageDataModeConstants.ReadWrite, 0, 0, iPointCloudWidth, iPointCloudHeight);
            CogImage16Grey mygrey = myRangeImage.GetPixelData();
            ICogImage16PixelMemory pixel16memery = mygrey.Get16GreyPixelMemory(CogImageDataModeConstants.ReadWrite, 0, 0, iPointCloudWidth, iPointCloudHeight);
            stride16 = pixel16memery.Stride;
            stride8 = pixel8Memory.Stride;

            Cog3DMatrix3x3 mat_FromRootToSensor3D = new Cog3DMatrix3x3(RangeScale.X, 0, 0, 0, -RangeScale.Y, 0, 0, 0, RangeScale.Z);
            Cog3DVect3 translation_FromRootToSensor3D = new Cog3DVect3(RangeTransform.X, RangeTransform.Y, RangeTransform.Z);
            Cog3DTransformLinear linear_FromRootToSensor3D = new Cog3DTransformLinear(mat_FromRootToSensor3D, translation_FromRootToSensor3D);

            Cog3DMatrix3x3 mat_FromSensor3DToAinstec = new Cog3DMatrix3x3(1, 0, 0, 0, Math.Cos(Math.PI), -Math.Sin(Math.PI), 0, Math.Sin(Math.PI), Math.Cos(Math.PI));
            Cog3DVect3 translation_FromSensor3DToAinstec = new Cog3DVect3(0, 0, 0);
            Cog3DTransformLinear linear_FromSensor3DToAinstec = new Cog3DTransformLinear(mat_FromSensor3DToAinstec, translation_FromSensor3DToAinstec);

            Cog3DTransformLinear linear_FromRootToAinstec = linear_FromRootToSensor3D.Compose(linear_FromSensor3DToAinstec);

            CogTransform2DLinear linear_FromRootToSensor2D = new CogTransform2DLinear();
            linear_FromRootToSensor2D.SetMatrixElementsTranslation(mat_FromRootToSensor3D.GetElement(0, 0), mat_FromRootToSensor3D.GetElement(0, 1),
                mat_FromRootToSensor3D.GetElement(1, 0), mat_FromRootToSensor3D.GetElement(1, 1),
                translation_FromRootToSensor3D.X, translation_FromRootToSensor3D.Y);

            unsafe
            {
                ushort* zData_pixel = (ushort*)pixel16memery.Scan0;
                byte* zData_pixel_mask = (byte*)pixel8Memory.Scan0;
                int count_index = 0;

                float* mPointCloudData = frameData.point3D;

                for (int i = 0; i < iPointCloudHeight; i++)
                {

                    for (int j = 0; j < iPointCloudWidth; j++)
                    {

                        try
                        {
                            count_index++;

                            float X = *(mPointCloudData + i * iPointCloudWidth * 3 + j * 3);
                            float Y = *(mPointCloudData + i * iPointCloudWidth * 3 + j * 3 + 1);
                            float Z = *(mPointCloudData + i * iPointCloudWidth * 3 + j * 3 + 2);

                            #region MapPoint
                            Cog3DVect3 AinstecValue = new Cog3DVect3(X, Y, Z);
                            Cog3DVect3 RootValue = linear_FromRootToAinstec.MapPoint(AinstecValue);

                            int indexpixelddata_X = (int)Math.Ceiling(RootValue.X);
                            int indexpixelddata_Y = (int)Math.Ceiling(RootValue.Y);
                            if (indexpixelddata_X < 0) indexpixelddata_X = 0;
                            if (indexpixelddata_Y < 0) indexpixelddata_Y = 0;
                            if (indexpixelddata_Y >= iPointCloudHeight) indexpixelddata_Y = iPointCloudHeight - 1;
                            if (indexpixelddata_X >= iPointCloudWidth) indexpixelddata_X = iPointCloudWidth - 1;


                            int index_pixeldata = indexpixelddata_Y * stride16 + indexpixelddata_X;
                            int index_mask = indexpixelddata_Y * stride8 + indexpixelddata_X;

                            int tempvalue_Z = (int)Math.Ceiling(RootValue.Z);
                            ushort value_Z = 0;
                            byte value_Mask = 0;
                            if (tempvalue_Z < 0 || tempvalue_Z > 65535)
                            {
                                value_Z = 0;
                                value_Mask = 0;

                            }
                            else
                            {
                                value_Z = Convert.ToUInt16(tempvalue_Z);
                                value_Mask = 255;
                            }
                            *(zData_pixel_mask + index_mask) = value_Mask;
                            *(zData_pixel + index_pixeldata) = value_Z;
                            #endregion
                        }
                        catch (Exception ex)
                        {
                            myRangeImage = null;
                            throw new Exception("Point Cloud To Ranage Error:" + ex.ToString());

                        }
                        finally
                        {
                            pixel8Memory.Dispose();
                            pixel16memery.Dispose();
                        }

                    }

                }

                #region 2D Graph Convolution
                //Detect hollow points
                List<Tuple<int, int>> zeroArray = new List<Tuple<int, int>>();
                for (int i = 0; i < iPointCloudHeight; i++)
                {

                    for (int j = 0; j < iPointCloudWidth; j++)
                    {


                        if (i < 3 || j < 3 ||
                            i + 3 > iPointCloudHeight ||
                            j + 3 > iPointCloudWidth ||
                            *(zData_pixel + i * iPointCloudWidth + j) > 0) continue;

                        float tc = *(zData_pixel + (i - 1) * iPointCloudWidth + j);
                        float bc = *(zData_pixel + (i + 1) * iPointCloudWidth + j);
                        float lc = *(zData_pixel + i * iPointCloudWidth + (j - 1));
                        float rc = *(zData_pixel + i * iPointCloudWidth + (j + 1));

                        float tlc = *(zData_pixel + (i - 1) * iPointCloudWidth + (j - 1));
                        float trc = *(zData_pixel + (i - 1) * iPointCloudWidth + (j + 1));
                        float blc = *(zData_pixel + (i + 1) * iPointCloudWidth + (j - 1));
                        float brc = *(zData_pixel + (i + 1) * iPointCloudWidth + (j + 1));

                        if (tc <= 0 &&
                            bc <= 0 &&
                            lc <= 0 &&
                            rc <= 0 &&
                            tlc <= 0 &&
                            trc <= 0 &&
                            blc <= 0 &&
                            brc <= 0)
                            continue;
                        else
                        {
                            zeroArray.Add(Tuple.Create(i, j));
                        }

                    }

                }
                //Convolution Operation 
                for (int i = 0; i < zeroArray.Count; i++)
                {
                    float tc = *(zData_pixel + (zeroArray[i].Item1 - 1) * iPointCloudWidth + zeroArray[i].Item2);
                    float bc = *(zData_pixel + (zeroArray[i].Item1 + 1) * iPointCloudWidth + zeroArray[i].Item2);
                    float lc = *(zData_pixel + zeroArray[i].Item1 * iPointCloudWidth + (zeroArray[i].Item2 - 1));
                    float rc = *(zData_pixel + zeroArray[i].Item1 * iPointCloudWidth + (zeroArray[i].Item2 + 1));

                    float tlc = *(zData_pixel + (zeroArray[i].Item1 - 1) * iPointCloudWidth + (zeroArray[i].Item2 - 1));
                    float trc = *(zData_pixel + (zeroArray[i].Item1 - 1) * iPointCloudWidth + (zeroArray[i].Item2 + 1));
                    float blc = *(zData_pixel + (zeroArray[i].Item1 + 1) * iPointCloudWidth + (zeroArray[i].Item2 - 1));
                    float brc = *(zData_pixel + (zeroArray[i].Item1 + 1) * iPointCloudWidth + (zeroArray[i].Item2 + 1));

                    double tmpSum = 0;
                    int tmpCount = 0;
                    if (tc > 0)
                    {
                        tmpSum += tc;
                        tmpCount++;
                    }
                    if (bc > 0)
                    {
                        tmpSum += bc;
                        tmpCount++;
                    }
                    if (lc > 0)
                    {
                        tmpSum += lc;
                        tmpCount++;
                    }
                    if (rc > 0)
                    {
                        tmpSum += rc;
                        tmpCount++;
                    }

                    if (tlc > 0)
                    {
                        tmpSum += tlc;
                        tmpCount++;
                    }
                    if (trc > 0)
                    {
                        tmpSum += trc;
                        tmpCount++;
                    }
                    if (blc > 0)
                    {
                        tmpSum += blc;
                        tmpCount++;
                    }
                    if (brc > 0)
                    {
                        tmpSum += brc;
                        tmpCount++;
                    }
                    *(zData_pixel_mask + zeroArray[i].Item1 * iPointCloudWidth + zeroArray[i].Item2) = 255;
                    *(zData_pixel + zeroArray[i].Item1 * iPointCloudWidth + zeroArray[i].Item2) = (ushort)(tmpSum / tmpCount);
                }
                #endregion

            }
            if (myRangeImage != null)
            {
                myRangeImage.CoordinateSpaceTree3D.AddSpace("@", "Sensor3D", (ICog3DTransform)linear_FromRootToSensor3D, CogAddSpaceConstants.ReplaceDuplicate);
                myRangeImage.CoordinateSpaceTree.AddSpace("@", "Sensor2D", (ICogTransform2D)linear_FromRootToSensor2D, true, CogAddSpaceConstants.ReplaceDuplicate);
                myRangeImage.SelectedSpaceName = "Sensor2D";
                myRangeImage.SelectedSpaceName3D = "Sensor3D";
            }
            return myRangeImage;
        }
        #endregion

        #region Save the point cloud in TXT format
        public unsafe void SaveTxt(float[] gray, string path = "Test")
        {
            //Clear the TXT file
            StreamWriter sw = new StreamWriter(@".\\temp.txt", false);
            sw.WriteLine("");
            sw.Close();

            FileStream fpplyTmp = new FileStream(@".\\temp.txt", FileMode.Append);
            StreamWriter wrTmp = null;
            wrTmp = new StreamWriter(fpplyTmp);
            for (int i = 0; i < gray.Length / 3; i++)
                wrTmp.WriteLine("{0}, {1}, {2}", gray[i * 3 + 0], gray[i * 3 + 1], gray[i * 3 + 2]);
            wrTmp.Close();
        }
        #endregion

        #region Load the IDB file
        public unsafe void LoadIdb()
        {
            CogImageFile mImageFile = new CogImageFile();
            mImageFile.Open("/*FilePath*/", CogImageFileModeConstants.Read);
            CogImage16Range range = new CogImage16Range();
            range = (CogImage16Range)mImageFile[0];
            Console.WriteLine("Read IDB Over");
        }
        #endregion

        #region Save Range16 in IDB format
        public unsafe void SaveIdb(CogImage16Range range, string fileName = "Test")
        {
            /// Save IDB (VisionPro 9.6 sr2) 
            CogImageFile mImageFile = new CogImageFile();
            string dir = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
            ///保存至桌面
            mImageFile.Open(dir + "\\" + fileName + ".idb", CogImageFileModeConstants.Write);
            mImageFile.Append(range);
            mImageFile.Close();
        }
        #endregion

        #region Configure ModelMap & RangeScale
        public void SetCamerModel(string camerModel)
        {
            initModelMap(camerModel);
        }

        Cog3DVect3 PixelXLResolution = new Cog3DVect3(2048, 1536, 65535);
        Cog3DVect3 PixelLResolution = new Cog3DVect3(1624, 1240, 65535);
        Cog3DVect3 MiniIResolution = new Cog3DVect3(1280, 1024, 65535);
        Cog3DVect3 MiniFResolution = new Cog3DVect3(1280, 1024, 65535);
        Cog3DVect3 ProMResolution = new Cog3DVect3(1624, 1240, 65535);
        Cog3DVect3 ProLResolution = new Cog3DVect3(1624, 1240, 65535);
        Cog3DVect3 ProWRResolution = new Cog3DVect3(1624, 1240, 65535);
        Cog3DVect3 ProSResolution = new Cog3DVect3(1280, 1024, 65535);
        Cog3DVect3 ProSEResolution = new Cog3DVect3(1280, 1024, 65535);
        Cog3DVect3 ProXLResolution = new Cog3DVect3(1280, 1024, 65535);

        Cog3DVect3 PixelXLRange = new Cog3DVect3(2600, 2500, 3800 * 1.1);
        Cog3DVect3 PixelLRange = new Cog3DVect3(1700, 1400, 2070 * 1.1);
        Cog3DVect3 MiniIRange = new Cog3DVect3(800, 750, 842 * 1.1);
        Cog3DVect3 MiniFRange = new Cog3DVect3(700, 600, 700 * 1.1);
        Cog3DVect3 ProMRange = new Cog3DVect3(1300, 1000, 1573 * 1.1);
        Cog3DVect3 ProLRange = new Cog3DVect3(2100, 1800, 2800 * 1.1);
        Cog3DVect3 ProWRRange = new Cog3DVect3(3200, 3100, 3500 * 1.1);
        Cog3DVect3 ProSRange = new Cog3DVect3(700, 620, 700 * 1.1);
        Cog3DVect3 ProSERange = new Cog3DVect3(650, 640, 1000 * 1.1);
        Cog3DVect3 ProXLRange = new Cog3DVect3(3200, 3100, 3500 * 1.1);

        private void initModelMap(string camerModel)
        {
            AINSTECModelMap = new Dictionary<string, List<Cog3DVect3>>();
            RangeScale = new Cog3DVect3();
            RangeTransform = new Cog3DVect3();
            List<Cog3DVect3> resolutionList = new List<Cog3DVect3>();
            List<Cog3DVect3> rangeList = new List<Cog3DVect3>();
            List<Cog3DVect3> tmpList = new List<Cog3DVect3>();
            List<string> modelStrList = new List<string>();
            resolutionList.Add(PixelXLResolution);
            resolutionList.Add(PixelLResolution);
            resolutionList.Add(MiniIResolution);
            resolutionList.Add(MiniFResolution);
            resolutionList.Add(ProMResolution);
            resolutionList.Add(ProLResolution);
            resolutionList.Add(ProWRResolution);
            resolutionList.Add(ProSResolution);
            resolutionList.Add(ProSEResolution);
            resolutionList.Add(ProXLResolution);

            rangeList.Add(PixelXLRange);
            rangeList.Add(PixelLRange);
            rangeList.Add(MiniIRange);
            rangeList.Add(MiniFRange);
            rangeList.Add(ProMRange);
            rangeList.Add(ProLRange);
            rangeList.Add(ProWRRange);
            rangeList.Add(ProSRange);
            rangeList.Add(ProSERange);
            rangeList.Add(ProXLRange);

            modelStrList.Add("PIXEL-XL");
            modelStrList.Add("PIXEL-L");
            modelStrList.Add("MINI-I");
            modelStrList.Add("MINI-F");
            modelStrList.Add("PRO-M");
            modelStrList.Add("PRO-L");
            modelStrList.Add("PRO-WR");
            modelStrList.Add("PRO-S");
            modelStrList.Add("PRO-S-Enhanced");
            modelStrList.Add("PRO-XL");

            this.camerModel = camerModel == "" ? modelStrList.ElementAt(0) : camerModel;

            for (int i = 0; i < rangeList.Count(); i++)
            {
                tmpList.Clear();
                tmpList.Add(resolutionList.ElementAt(i));
                tmpList.Add(rangeList.ElementAt(i));
                AINSTECModelMap.Add(modelStrList.ElementAt(i), tmpList);
                if (modelStrList.ElementAt(i) == this.camerModel)
                {
                    RangeScale = GetRangeScale(resolutionList.ElementAt(i), rangeList.ElementAt(i));
                    RangeTransform = GetRangeTransform(resolutionList.ElementAt(i));
                }
            }
        }

        private Cog3DVect3 GetRangeScale(Cog3DVect3 resolution, Cog3DVect3 range)
        {
            Cog3DVect3 scalev = new Cog3DVect3(resolution.X / range.X, resolution.Y / range.Y, resolution.Z / range.Z);
            return scalev;
        }

        private Cog3DVect3 GetRangeTransform(Cog3DVect3 resolution)
        {
            Cog3DVect3 transform = new Cog3DVect3(resolution.X / 2, resolution.Y / 2, resolution.Z);
            return transform;
        }

        Dictionary<string, List<Cog3DVect3>> AINSTECModelMap;
        string camerModel = "";
        Cog3DVect3 RangeScale = new Cog3DVect3();
        Cog3DVect3 RangeTransform = new Cog3DVect3();
        #endregion
    }
}

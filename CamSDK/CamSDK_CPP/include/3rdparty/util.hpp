#ifndef UTIL_HPP
#define UTIL_HPP

#ifdef _MSC_VER
#include <windows.h>
#include <io.h>
#include <direct.h>
#endif

#include <math.h>
#include <string>
#include <vector>
#include <functional>
#include <atomic>
#include <time.h>
#include <sys/timeb.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <sys/types.h>
#include <sys/stat.h>
#include <utility>
#include <thread>
#include <chrono>
#include "Common.h"
#include "opencv2/core/core.hpp"
#include "opencv2/opencv.hpp"

#ifdef _MSC_VER
#include "libtiff.hpp"
#endif

#ifdef __unix
#define fopen_s(pFile,filename,mode) (*(pFile))=fopen((filename),  (mode))
#endif

static bool CreateDir(std::string fullPath);
static std::string get_current_date();
static std::string get_time_of_day();
static std::string get_current_time();

namespace gen3d
{
	inline int save_deepmap(const float* deepmap, const CameraParam * camparam, std::string rootPath);
	inline int save_deepmap2tiff(const float* deepmap, const CameraParam * camparam, std::string rootPath);
	inline int save_rgb(uchar* rgb, const CameraParam* camparam, std::string rootPath);
	inline int save_rgb_align_depth(uchar* rgb, FrameData &output, const CameraParam* camparam, std::string rootPath);
	inline int save_pointColor(uchar* pointColor, const CameraParam* camparam, std::string rootPath);
	inline int save_ir(uchar* mono, size_t monoSize, const CameraParam* camparam, std::string rootPath, bool isRemapTexture = false);
	inline int create_outdir(std::string &rootPath);
	inline int save_point2wrl(FrameData &output, std::string rootPath);
	inline int save_point2pcd(FrameData &output, std::string rootPath);
	inline int save_point2pcd_b(FrameData & output, std::string rootPath);
	inline int save_point2obj(FrameData &output, std::string rootPath);
	inline int save_point2ply(FrameData &output, std::string rootPath);
	inline int save_point2ply_normal_color(FrameData & output, std::string rootPath);
	inline int save_point2ply_b(FrameData & output, std::string rootPath);
	inline int save_point2stl(FrameData &output, std::string rootPath);
	inline int save_point2stl_b(FrameData & output, std::string rootPath);
	inline int save_point2tiff(FrameData & output, const CameraParam* camparam, std::string rootPath);
	inline int save_IMG_DepthMap2tiff(const FrameData & frameData, const CameraParam &camParam, const std::string &rootPath);
	inline int GetPointsByRGB(const FrameData &frameData, const CameraParam &camParam, cv::Mat &outPoints);
	inline int DepthToPoint3d(const CameraParam &camParam, const float *depthmap, std::vector<double>& cameraIntrinsic, float *point_cloud);
	inline int load_wrl2point(FrameData &output, std::string wrlPath);

	inline int calc_normal(FrameData* cloud,float* vertice, float * normal,int count)
	{
		int index1 = cloud->triangleIndices[count * 3 + 0];
		int index2 = cloud->triangleIndices[count * 3 + 1];
		int index3 = cloud->triangleIndices[count * 3 + 2];
		vertice[0] = cloud->point3D[3*index1 + 0];
		vertice[1] = cloud->point3D[3*index1 + 1];
		vertice[2] = cloud->point3D[3*index1 + 2];
		vertice[3] = cloud->point3D[3*index2 + 0];
		vertice[4] = cloud->point3D[3*index2 + 1];
		vertice[5] = cloud->point3D[3*index2 + 2];
		vertice[6] = cloud->point3D[3*index3 + 0];
		vertice[7] = cloud->point3D[3*index3 + 1];
		vertice[8] = cloud->point3D[3*index3 + 2];
		float detx1 = vertice[3] - vertice[0];
		float dety1 = vertice[4] - vertice[1];
		float detz1 = vertice[5] - vertice[2];
		float detx2 = vertice[6] - vertice[3];
		float dety2 = vertice[7] - vertice[4];
		float detz2 = vertice[8] - vertice[5];
		float nx = dety1*detz2-dety2*detz1;
		float ny = detx1*detz2-detx2*detz1;
		float nz = detx1*dety2-detx2*dety1;
		float len = sqrt(nx*nx+ny*ny+nz*nz);
		nx = nx / len;
		ny = ny / len;
		nz = nz / len;
		normal[0] = nx;
		normal[1] = ny;
		normal[2] = nz;

		return 0;
	}

	int save_deepmap(const float* deepmap, const CameraParam * camparam, std::string rootPath) {
		int width;
		int height;
		if (camparam->depthType == DEPTH_MAP_ALIGN_RGB) {
			width = camparam->textureWidth;
			height = camparam->textureHeight;
		} else {
			width = camparam->irWidth;
			height = camparam->irHeight;
		}
		cv::Mat deepmat = cv::Mat::zeros(height, width, CV_8UC1);
		float max = -555555, min = 555555;
		for (int i = 0; i < height; ++i) {
			for (int j = 0; j < width; ++j) {
				if (deepmap[i * width + j] != 0) {
					if (max < deepmap[i * width + j]) {
						max = deepmap[i * width + j];
					}
					if (min > deepmap[i * width + j]) {
						min = deepmap[i * width + j];
					}
				}
			}
		}
		for (int i = 0; i < height; ++i) {
			for (int j = 0; j < width; ++j) {
				if (deepmap[i * width + j] == 0)
					deepmat.at<unsigned char>(i, j) = 255;
				else
					deepmat.at<unsigned char>(i, j) = (unsigned char)((deepmap[i * width + j] - min) * 255 / (max - min));
			}
		}

		std::string name = rootPath + "/depth.bmp";
		std::string name_gray = rootPath + "/gray_depth.bmp";

		cv::Mat color;
		cv::applyColorMap(deepmat, color, cv::COLORMAP_RAINBOW);
		cv::imwrite(name, color);
		// cv::imwrite(name_gray, deepmat);
		return 0;
	}

	int save_deepmap2tiff(const float * deepmap, const CameraParam * camparam, std::string rootPath)
	{	
		if (!deepmap)
			return -1;
#ifdef _MSC_VER
		int width;
		int height;
		if (camparam->depthType == DEPTH_MAP_ALIGN_RGB) {
			width = camparam->textureWidth;
			height = camparam->textureHeight;
		} else {
			width = camparam->irWidth;
			height = camparam->irHeight;
		}
		float*data = new float[width*height];
		memcpy(data,deepmap,sizeof(float)*width*height);
		std::string tiffPath = rootPath + "/depth_t.tiff";
		TIFF* tiff = TIFFOpen(tiffPath.c_str(),"w");
		TIFF_FIELDS tiff_fields;
		tiff_fields.image_width = width;
		tiff_fields.image_length = height;
		TIFFInitField(tiff,tiff_fields);
		TIFFWriteRawDataStriped(tiff,tiff_fields,data);
		TIFFClose(tiff);
		delete[] data;
#endif
		return 0;
	}

	int save_rgb(uchar* rgb, const CameraParam* camparam, std::string rootPath)
	{
		uchar *tmp = rgb;
		int width = camparam->textureWidth;
		int height = camparam->textureHeight;
		std::string savePath = rootPath + "/t.bmp";

		cv::Mat matpic = cv::Mat::zeros(height, width, CV_8UC3);
		memcpy(matpic.data, tmp, height * width * 3 * sizeof(uchar));
#if 1
		cv::imwrite(savePath, matpic);
#else
		cv::resize(matpic, matpic, cv::Size(1280, 720));
		cv::imshow("x", matpic);
		cv::waitKey(100);
#endif
		return 0;
	}

	int save_rgb_align_depth(uchar * rgb, FrameData & output, const CameraParam * camparam, std::string rootPath)
	{
		int ir_width = camparam->irWidth;
		int ir_height = camparam->irHeight;
		int rgb_width = camparam->textureWidth;
		int rgb_height = camparam->textureHeight;
		cv::Mat align = cv::Mat::zeros(ir_height, ir_width, CV_8UC3);
		for(int i=0;i< ir_height;i++)
			for (int j = 0; j < ir_width; j++)
			{
				int ir_index = ir_width * i + j;
				float rgb_u = output.pointUV[2 * ir_index + 0];
				float rgb_v = output.pointUV[2 * ir_index + 1];
				int rgb_index = int(rgb_u * rgb_width + (1 - rgb_v) * rgb_height*rgb_width);
				if (rgb_index < 0 || rgb_index >= rgb_width * rgb_height) {
					continue;
				}
				align.data[3 * ir_index + 0] = rgb[3 * rgb_index + 0];
				align.data[3 * ir_index + 1] = rgb[3 * rgb_index + 1];
				align.data[3 * ir_index + 2] = rgb[3 * rgb_index + 2];
			}
		std::string savepath = rootPath + "/align.bmp";
		cv::imwrite(savepath,align);
		return 0;
	}

	int save_pointColor(uchar* pointColor, const CameraParam* camparam, std::string rootPath)
	{
		uchar *tmp = pointColor;
		int width = camparam->irWidth;
		int height = camparam->irHeight;
		std::string savePath = rootPath + "/pointColor.bmp";

		cv::Mat matpic = cv::Mat::zeros(height, width, CV_8UC3);
		memcpy(matpic.data, tmp, height * width * 3 * sizeof(uchar));
#if 1
		cv::imwrite(savePath, matpic);
#else
		cv::resize(matpic, matpic, cv::Size(1280, 720));
		cv::imshow("x", matpic);
		cv::waitKey(100);
#endif
		return 0;
	}

	int save_ir(uchar* mono, size_t monoSize, const CameraParam* camparam, std::string rootPath, bool isRemapTexture)
	{
		uchar* tmp = mono;
		int width = 0;
		int height = 0;
		if (isRemapTexture) {
			width = camparam->irWidth;
			height = camparam->irHeight;
		} else {
			width = camparam->monoWidth;
			height = camparam->monoHeight;
		}		
		
		int pixelBytes = camparam->pixelBytes;
		const int lrMultiple = camparam->reconstructionType == MONOCULAR_RECONSTRUCTION ? 1 : 2;
		size_t perCount = monoSize / camparam->pixelBytes/ lrMultiple / width / height;

		rootPath += '/';
		std::string imgLeftName = pixelBytes == 1 ? "L%d.bmp" : "L%d.tiff";
		std::string imgRightName = pixelBytes == 1 ? "R%d.bmp" : "R%d.tiff";
		std::string filePrefix;
		if (isRemapTexture) {
			filePrefix = "remap";
		}
		rootPath = rootPath + '/' + filePrefix;
		char img_name[1024];
		
		for (size_t i = 0; i < perCount * lrMultiple; ++i) {
			memset(img_name, 0, sizeof(img_name));
			std::string savePath = rootPath + imgLeftName;
			snprintf(img_name, sizeof(img_name), savePath.c_str(), i + 1);
			if (lrMultiple == 2) {
				if (i > perCount - 1) {
					savePath = rootPath + imgRightName;
					snprintf(img_name, sizeof(img_name), savePath.c_str(), i - perCount + 1);
				}
			}

			cv::Mat matpic = cv::Mat::zeros(height, width, pixelBytes == 1 ? CV_8UC1 : CV_16U);
			memcpy(matpic.data, tmp, height * width * sizeof(uchar) * pixelBytes);
			tmp += height * width * sizeof(uchar) * pixelBytes;
			cv::imwrite(img_name, matpic);
		}
		return 0;
	}

	int save_point2wrl(FrameData &output, std::string rootPath)
	{
		std::string wrlPath = rootPath + "/t.wrl";

		FILE *fpplyTmp = NULL;
		fopen_s(&fpplyTmp, wrlPath.c_str(), "w");

		fprintf(fpplyTmp, "#VRML V2.0 utf8\n");
		fprintf(fpplyTmp, "#SCU\n");
		fprintf(fpplyTmp, "Viewpoint\n");
		fprintf(fpplyTmp, "{\n}\nDEF Flames Shape\n{\n appearance Appearance \n");
		fprintf(fpplyTmp, "{\n texture  ImageTexture {  url  ");
		fprintf(fpplyTmp, "\"%s\" } \n } \n geometry IndexedFaceSet \n ", "t.bmp");
		fprintf(fpplyTmp, "{ \n solid FALSE \n ccw TRUE \n coord Coordinate \n { \n point \n [ \n");

		//Save the coordinates of all 3D points
		for (size_t i = 0; i < output.point3DSize; i = i + 3)
		{
			fprintf(fpplyTmp, "%f %f %f, \n", output.point3D[i + 0], output.point3D[i + 1], output.point3D[i + 2]);
		}

		fprintf(fpplyTmp, "]\n } \n texCoord TextureCoordinate \n");
		fprintf(fpplyTmp, "{ \n point \n [ \n");

		//Save all projection points on the texture
		for (size_t i = 0; i < output.pointUVSize; i = i + 2)
		{
			fprintf(fpplyTmp, "%f %f,\n", output.pointUV[i + 0], output.pointUV[i + 1]);
		}

		fprintf(fpplyTmp, "]\n } \n coordIndex \n [ \n");

		//Save the index of the three vertices of a triangular patch
		for (size_t i = 0; i < output.triangleIndicesSize; ++i)
		{
			fprintf(fpplyTmp, "%d, %d ,%d -1, \n", output.triangleIndices[i * 3 + 0], output.triangleIndices[i * 3 + 1], output.triangleIndices[i * 3 + 2]);
		}

		fprintf(fpplyTmp, "]\n texCoordIndex \n [ \n ");

		//Save the index of the three vertices of a 3D triangular patch
		for (size_t i = 0; i < output.triangleIndicesSize; ++i)
		{
			fprintf(fpplyTmp, "%d, %d ,%d -1, \n", output.triangleIndices[i * 3 + 0], output.triangleIndices[i * 3 + 1], output.triangleIndices[i * 3 + 2]);
		}

		fprintf(fpplyTmp, " ]\n } \n } \n ");
		fclose(fpplyTmp);
		return 0;
	}

	int create_outdir(std::string &rootPath)
	{
		static uint16_t count = 0;
		std::string exePath = ".";
		std::string firstDir = exePath + "/3DRecon";
		CreateDir(firstDir);
		std::string secondDir = firstDir + "/" + get_current_date();
		CreateDir(secondDir);

		std::string thirdDir = secondDir + "/" + get_time_of_day() + "_" + std::to_string(count++);
		CreateDir(thirdDir);

		std::string cameraPath = thirdDir;

		CreateDir(cameraPath);
		rootPath = cameraPath;
		return 0;
	}

	int save_point2pcd(FrameData & output, std::string rootPath)
	{
		std::string pcdPath = rootPath + "/t.pcd";

		FILE *fpplyTmp = NULL;
		fopen_s(&fpplyTmp, pcdPath.c_str(), "w");

		fprintf(fpplyTmp, "# .PCD v0.7 - Point Cloud Data file format\n");
		fprintf(fpplyTmp, "VERSION 0.7\n");
		fprintf(fpplyTmp, "FIELDS x y z\n");
		fprintf(fpplyTmp, "SIZE 4 4 4\n");
		fprintf(fpplyTmp, "TYPE F F F\n");
		fprintf(fpplyTmp, "COUNT 1 1 1\n");		
		fprintf(fpplyTmp, "WIDTH %d\n", int(output.point3DSize / 3));
		fprintf(fpplyTmp, "HEIGHT 1\n");
		fprintf(fpplyTmp, "VIEWPOINT 0 0 0 1 0 0 0\n");
		fprintf(fpplyTmp, "POINTS %d\n", int(output.point3DSize / 3));
		fprintf(fpplyTmp, "DATA ascii\n");

		//Save the coordinates of all 3D points
		for (size_t i = 0; i < output.point3DSize; i = i + 3)
		{
			fprintf(fpplyTmp, "%f %f %f\n", output.point3D[i + 0], output.point3D[i + 1], output.point3D[i + 2]);
		}

		fclose(fpplyTmp);
		return 0;
	}

	int save_point2pcd_b(FrameData & output, std::string rootPath)
	{
		std::string pcdPath = rootPath + "/t.pcd";

		FILE *fpplyTmp = NULL;
		fopen_s(&fpplyTmp, pcdPath.c_str(), "wb");

		fprintf(fpplyTmp, "# .PCD v0.7 - Point Cloud Data file format\n");
		fprintf(fpplyTmp, "VERSION 0.7\n");
		fprintf(fpplyTmp, "FIELDS x y z\n");
		fprintf(fpplyTmp, "SIZE 4 4 4\n");
		fprintf(fpplyTmp, "TYPE F F F\n");
		fprintf(fpplyTmp, "COUNT 1 1 1\n");
		fprintf(fpplyTmp, "WIDTH %d\n", int(output.point3DSize / 3));
		fprintf(fpplyTmp, "HEIGHT 1\n");
		fprintf(fpplyTmp, "VIEWPOINT 0 0 0 1 0 0 0\n");
		fprintf(fpplyTmp, "POINTS %d\n", int(output.point3DSize / 3));
		fprintf(fpplyTmp, "DATA binary\n");

		//Save the coordinates of all 3D points
		for (size_t i = 0; i < output.point3DSize; i = i + 3)
		{
			float x = output.point3D[i + 0];
			float y = output.point3D[i + 1];
			float z = output.point3D[i + 2];
			fwrite((void*)&x, 4, 1, fpplyTmp);
			fwrite((void*)&y, 4, 1, fpplyTmp);
			fwrite((void*)&z, 4, 1, fpplyTmp);
		}

		fclose(fpplyTmp);
		return 0;
	}

	int save_point2obj(FrameData & output, std::string rootPath)
	{
		std::string objPath = rootPath + "/t.obj";
		std::string mtlPath = rootPath + "/t.mtl";		

		FILE *file, *filem;
		fopen_s(&filem, mtlPath.c_str(), "w");
		fprintf(filem, "newmtl vtktexture\n");
		fprintf(filem, "map_Kd t.bmp\n");
		fclose(filem);
		fopen_s(&file, objPath.c_str(), "w");
		fprintf(file, "mtllib t.mtl\n");
		fprintf(file, "usemtl vtktexture\n");
		
		for (size_t i = 0; i < output.point3DSize; i = i + 3)
		{
			fprintf(file, "v %f %f %f \n", output.point3D[i + 0], output.point3D[i + 1], output.point3D[i + 2]);
		}
		
		for (size_t i = 0; i < output.pointUVSize; i = i + 2)
		{
			fprintf(file, "vt %f %f \n", output.pointUV[i + 0], output.pointUV[i + 1]);
		}
		
		for (size_t i = 0; i < output.triangleIndicesSize; ++i)
		{
			fprintf(file, "f %d/%d %d/%d %d/%d \n", output.triangleIndices[i * 3 + 0] + 1, output.triangleIndices[i * 3 + 0] + 1, output.triangleIndices[i * 3 + 1] + 1, output.triangleIndices[i * 3 + 1] + 1, output.triangleIndices[i * 3 + 2] + 1, output.triangleIndices[i * 3 + 2] + 1);
		}

		fclose(file);
		return 0;
	}

	int save_point2ply(FrameData & output, std::string rootPath)
	{
		std::string pcdPath = rootPath + "/t.ply";

		FILE *fpplyTmp = NULL;
		fopen_s(&fpplyTmp, pcdPath.c_str(), "w");

		fprintf(fpplyTmp, "ply\n");
		fprintf(fpplyTmp, "format ascii 1.0\n");
		fprintf(fpplyTmp, "element vertex %d\n", int(output.point3DSize / 3));
		fprintf(fpplyTmp, "property float x\n");
		fprintf(fpplyTmp, "property float y\n");
		fprintf(fpplyTmp, "property float z\n");
		fprintf(fpplyTmp, "end_header\n");

		//Save the coordinates of all 3D points
		for (size_t i = 0; i < output.point3DSize; i = i + 3)
		{
			fprintf(fpplyTmp, "%f %f %f\n", output.point3D[i + 0], output.point3D[i + 1], output.point3D[i + 2]);
		}

		fclose(fpplyTmp);
		return 0;
	}

	int save_point2ply_normal_color(FrameData & output, std::string rootPath)
	{
		if (!output.normals || !output.point3D)
			return -1;

		std::string plyPath = rootPath + "/t.ply";

		FILE *fpplyTmp = NULL;
		fopen_s(&fpplyTmp, plyPath.c_str(), "wb");
		fprintf(fpplyTmp, "ply\n");
		fprintf(fpplyTmp, "format ascii 1.0\n");
		fprintf(fpplyTmp, "element vertex %d\n", int(output.point3DSize / 3));
		fprintf(fpplyTmp, "property float x\n");
		fprintf(fpplyTmp, "property float y\n");
		fprintf(fpplyTmp, "property float z\n");
		fprintf(fpplyTmp, "property float nx\n");
		fprintf(fpplyTmp, "property float ny\n");
		fprintf(fpplyTmp, "property float nz\n");
		fprintf(fpplyTmp, "property uchar red\n");
		fprintf(fpplyTmp, "property uchar green\n");
		fprintf(fpplyTmp, "property uchar blue\n");
		fprintf(fpplyTmp, "element face %d\n", 0);
		fprintf(fpplyTmp, "property list uchar int vertex_indices\n");
		fprintf(fpplyTmp, "end_header\n");

		//Save the coordinates of all 3D points
		auto pointNum = output.point3DSize / 3;
		if (output.pointColor) {
			for (size_t i = 0; i < pointNum; i++) {
				fprintf(fpplyTmp, "%f %f %f %f %f %f %d %d %d\n", output.point3D[i * 3 + 0], output.point3D[i * 3 + 1], output.point3D[i * 3 + 2], output.normals[i * 3 + 0], output.normals[i * 3 + 1], output.normals[i * 3 + 2], output.pointColor[i * 3 + 2], output.pointColor[i * 3 + 1], output.pointColor[i * 3]);
			}
		} else {
			for (size_t i = 0; i < pointNum; i++) {
				fprintf(fpplyTmp, "%f %f %f %f %f %f %d %d %d\n", output.point3D[i * 3 + 0], output.point3D[i * 3 + 1], output.point3D[i * 3 + 2], output.normals[i * 3 + 0], output.normals[i * 3 + 1], output.normals[i * 3 + 2], 128, 128, 128);
			}
		}
		fclose(fpplyTmp);


		return 0;
	}

	int save_point2ply_b(FrameData & output, std::string rootPath)
	{
		std::string plyPath = rootPath + "/t.ply";

		FILE *fpplyTmp = NULL;
		fopen_s(&fpplyTmp, plyPath.c_str(), "wb");

		fprintf(fpplyTmp, "ply\n");
		fprintf(fpplyTmp, "format binary_little_endian 1.0\n");
		fprintf(fpplyTmp, "element vertex %d\n", int(output.point3DSize / 3));
		fprintf(fpplyTmp, "property float x\n");
		fprintf(fpplyTmp, "property float y\n");
		fprintf(fpplyTmp, "property float z\n");
		fprintf(fpplyTmp, "element face %d\n", int(output.triangleIndicesSize));
		fprintf(fpplyTmp, "property list uchar int vertex_indices\n");
		fprintf(fpplyTmp, "end_header\n");
		
		//Save the coordinates of all 3D points
		for (size_t i = 0; i < output.point3DSize; i = i + 3)
		{
			float x = output.point3D[i + 0];
			float y = output.point3D[i + 1];
			float z = output.point3D[i + 2];
			int size = sizeof(float);
			fwrite((void*)&x, size, 1, fpplyTmp);
			fwrite((void*)&y, size, 1, fpplyTmp);
			fwrite((void*)&z, size, 1, fpplyTmp);
		}

		for (size_t i = 0; i < output.triangleIndicesSize; ++i)
		{
			uchar n = 3;
			int v1 = output.triangleIndices[i * 3 + 0];
			int v2 = output.triangleIndices[i * 3 + 1];
			int v3 = output.triangleIndices[i * 3 + 2];
			int size1 = sizeof(uchar);
			int size2 = sizeof(int);
			fwrite((void*)&n, size1, 1, fpplyTmp);
			fwrite((void*)&v1, size2, 1, fpplyTmp);
			fwrite((void*)&v2, size2, 1, fpplyTmp);
			fwrite((void*)&v3, size2, 1, fpplyTmp);
		}

		fclose(fpplyTmp);
		return 0;
	}

	int save_point2stl(FrameData & output, std::string rootPath)
	{
		std::string stlPath = rootPath + "/t.stl";

		FILE *fpplyTmp = NULL;
		fopen_s(&fpplyTmp, stlPath.c_str(), "w");

		fprintf(fpplyTmp, "solid STL\n");
		for (size_t i = 0; i < output.triangleIndicesSize; ++i)
		{
			float vertices[9];
			float normal[3];
			calc_normal(&output, vertices, normal, (int)i);
			fprintf(fpplyTmp, "facet normal %f %f %f\n",normal[0], normal[1], normal[2]);
			fprintf(fpplyTmp, "outer loop\n");
			fprintf(fpplyTmp, "vertex %f %f %f\n", vertices[0], vertices[1], vertices[2]);
			fprintf(fpplyTmp, "vertex %f %f %f\n", vertices[3], vertices[4], vertices[5]);
			fprintf(fpplyTmp, "vertex %f %f %f\n", vertices[6], vertices[7], vertices[8]);
			fprintf(fpplyTmp, "endloop\n");
			fprintf(fpplyTmp, "endfacet\n");
		}
		
		fprintf(fpplyTmp, "endsolid STL\n");
		fclose(fpplyTmp);
		return 0;
	}

	int save_point2stl_b(FrameData & output, std::string rootPath)
	{
		std::string stlPath = rootPath + "/t.stl";

		FILE *fpplyTmp = NULL;
		fopen_s(&fpplyTmp, stlPath.c_str(), "wb");

		char head[] = "solid STL";
		char Attribute[] = "wl";
		fwrite((void*)head,1,80, fpplyTmp);
		int Count = int(output.triangleIndicesSize);
		fwrite((void*)&Count, 4, 1, fpplyTmp);
		for (size_t i = 0; i < output.triangleIndicesSize; ++i)
		{
			float vertices[9];
			float normal[3];
			calc_normal(&output, vertices, normal, (int)i);
			fwrite((void*)normal, 4, 3, fpplyTmp);
			fwrite((void*)vertices, 4, 9, fpplyTmp);
			fwrite((void*)Attribute, 1, 2, fpplyTmp);

		}
		
		fclose(fpplyTmp);
		return 0;
	}

	int save_point2tiff(FrameData & output, const CameraParam* camparam, std::string rootPath)
	{
#ifdef _MSC_VER
		int width = camparam->irWidth;
		int height = camparam->irHeight;
		std::string tiffPath = rootPath + "/t.tiff";
		TIFF* tiff = TIFFOpen(tiffPath.c_str(), "w");
		TIFF_FIELDS tiff_fields;
		tiff_fields.image_width = width;
		tiff_fields.image_length = height;
		tiff_fields.samples_per_pixel = 3;
		TIFFInitField(tiff, tiff_fields);
		TIFFWriteRawDataStriped(tiff, tiff_fields, output.point3D);
		TIFFClose(tiff);
#endif
		return 0;
	}

	int save_IMG_DepthMap2tiff(const FrameData & frameData, const CameraParam &camParam, const std::string &rootPath) 
	{
		cv::Mat pointMat;
		if (GetPointsByRGB(frameData, camParam, pointMat) != AC_OK)
			return -1;
#ifdef _MSC_VER
		std::string tiffPath = rootPath + "/IMG_DepthMap.tiff";
		TIFF* tiff = TIFFOpen(tiffPath.c_str(), "w");
		TIFF_FIELDS tiff_fields;
		tiff_fields.image_width = camParam.textureWidth;
		tiff_fields.image_length = camParam.textureHeight;
		tiff_fields.samples_per_pixel = 3;
		TIFFInitField(tiff, tiff_fields);
		TIFFWriteRawDataStriped(tiff, tiff_fields, (float*)pointMat.data);
		TIFFClose(tiff);
#endif
		return 0;
	}

	// Convert the point cloud to RGB size, with the coordinate system of the left camera, referring to CalibrationParams in samples
	int GetPointsByRGB(const FrameData &frameData, const CameraParam &camParam, cv::Mat &outPoints)
	{
		const auto point3D = frameData.point3D;
		const auto pointUV = frameData.pointUV;
		int width = camParam.irWidth;
		int height = camParam.irHeight;
		int textureWidth = camParam.textureWidth;
		int textureHeight = camParam.textureHeight;

		if (frameData.point3DSize != width * height * 3) {
			return -1;
		}

		if (point3D == nullptr || pointUV == nullptr) {
			std::cout << "Input points or pointUV is nullptr." << std::endl;
			return -1;
		}

		//The expanded points have the same RGB size
		cv::Mat pointMat(textureHeight, textureWidth, CV_32FC3, cv::Scalar(0));
		for (int r = 0; r < height; r++) {
			for (int c = 0; c < width; c++) {
				int idx = r * width + c;

				int x = int(round((1 - pointUV[idx * 2 + 1]) * textureHeight));
				int y = int(round(pointUV[idx * 2 + 0] * textureWidth));
				if (x < 0 || x >= textureHeight || y < 0 || y >= textureWidth)
					continue;

				pointMat.at<cv::Vec3f>(x, y)[0] = point3D[3 * idx];
				pointMat.at<cv::Vec3f>(x, y)[1] = point3D[3 * idx + 1];
				pointMat.at<cv::Vec3f>(x, y)[2] = point3D[3 * idx + 2];
			}
		}

		outPoints = pointMat;
		return 0;
	}

	// To convert depth maps to point clouds, the camera's internal parameters are required. Please refer to CalibrationParams in samples.
	int DepthToPoint3d(const CameraParam &camParam, const float *depthmap, std::vector<double>& cameraIntrinsic, float *point_cloud) {

		double fx = cameraIntrinsic[3 * 0 + 0];
		double cx = cameraIntrinsic[3 * 0 + 2];
		double cy = cameraIntrinsic[3 * 1 + 2];

		int width;
		int height;
		if (camParam.depthType == DEPTH_MAP_ALIGN_RGB) {
			width = camParam.textureWidth;
			height = camParam.textureHeight;
		} else {
			width = camParam.irWidth;
			height = camParam.irHeight;
		}

		for (int r = 0; r < height; r++) {
			for (int c = 0; c < width; c++) {
				int src_offset = r * width + c;
				int dst_offset = src_offset * 3;
				double z = depthmap[src_offset];
				if (std::abs(z) < 1e-6) {
					point_cloud[dst_offset + 0] = 0.0f;
					point_cloud[dst_offset + 1] = 0.0f;
					point_cloud[dst_offset + 2] = 0.0f;
				} else {
					double x = (c - cx) * z / fx;
					double y = (r - cy) * z / fx;
					point_cloud[dst_offset + 0] = (float)x;
					point_cloud[dst_offset + 1] = (float)y;
					point_cloud[dst_offset + 2] = (float)z;
				}
			}
		}
		return AC_OK;
	}

	int load_wrl2point(FrameData & output, std::string wrlPath)
	{
		std::ifstream fin(wrlPath.data(), std::ios_base::in);

		if (!fin.is_open() || output.point3D == NULL || output.pointUV == NULL || output.triangleIndices == NULL)
		{
			std::cout << "Cannot read the file." << std::endl;
			std::cout << "Please check again." << std::endl;
			return -1;
		}

		std::string line;
		int countP = 0;
		int countUV = 0;
		int countTri = 0;
#define SKIP_LINES \
			while (true) { \
			std::getline(fin, line); \
				if (line.find('[') != std::string::npos) { \
				break; \
				} \
			}

		SKIP_LINES;
		while (true) {
			std::getline(fin, line);
			if (line.find(']') != std::string::npos) {
				break;
			}
			else {
				std::stringstream ss;
				ss << line;
				float x, y, z;
				ss >> x >> y >> z;
				output.point3D[countP++] = x;
				output.point3D[countP++] = y;
				output.point3D[countP++] = z;
			}
		}

		SKIP_LINES;
		while (true) {
			getline(fin, line);
			if (line.find(']') != std::string::npos) {
				break;
			}
			else {
				std::stringstream ss;
				ss << line;
				float u, v;
				ss >> u >> v;

				output.pointUV[countUV++] = u;
				output.pointUV[countUV++] = v;

			}
		}

		SKIP_LINES;
		while (true) {
			getline(fin, line);
			if (line.find(']') != std::string::npos) {
				break;
			}
			else {
				std::stringstream ss;
				ss << line;
				int x, y, z;
				char t1, t2;
				ss >> x >> t1 >> y >> t2 >> z;
				output.triangleIndices[countTri++] = x;
				output.triangleIndices[countTri++] = y;
				output.triangleIndices[countTri++] = z;
			}
		}
		output.point3DSize = countP;
		int tmpN = countUV / 2;
		if (tmpN != int(output.point3DSize / 3))
			return -1;
		output.triangleIndicesSize = countTri / 3;

		return 0;
	}
};

inline bool CreateDir(const std::string fullPath)
{
#ifdef _MSC_VER
	if (_access(fullPath.c_str(), 0) != 0)
		_mkdir(fullPath.c_str());
	return true;
#else
	umask(0);
	int isCreat = ::mkdir(fullPath.c_str(), S_IRWXU | S_IRWXG | S_IRWXO);//S_IRUSR);
	if (!isCreat || errno == EEXIST)
		return true;
	else
		return false;
#endif
}

static std::string get_current_date()
{

	tm _tm;
	time_t _t = time(NULL);
#ifdef _MSC_VER
	localtime_s(&_tm, &_t);
#else
	localtime_r(&_t, &_tm);
#endif
	std::ostringstream oss;
	oss << _tm.tm_year + 1900 << "-" << _tm.tm_mon + 1 << "-" << _tm.tm_mday;
	return oss.str();
}

static std::string get_time_of_day()
{

	tm _tm;
	time_t _t = time(NULL);
#ifdef _MSC_VER
	localtime_s(&_tm, &_t);
#else
	localtime_r(&_t, &_tm);
#endif
	std::ostringstream oss;
	oss << _tm.tm_hour << "-" << _tm.tm_min << "-" << _tm.tm_sec;
	return oss.str();
}

static std::string get_current_time()
{
	tm _tm;
	struct timeb tp_cur;
	ftime(&tp_cur);
#ifdef WIN32
	localtime_s(&_tm, &tp_cur.time);
#else
	localtime_r(&tp_cur.time, &_tm);
#endif

	std::ostringstream oss;
	oss << _tm.tm_year + 1900 << "-" << _tm.tm_mon + 1 << "-" << _tm.tm_mday << " " << _tm.tm_hour << ":" << _tm.tm_min << ":" << _tm.tm_sec << "." << tp_cur.millitm;
	return oss.str();
}

#endif

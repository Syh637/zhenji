#ifndef TIFF_HPP
#define TIFF_HPP

#include "tiffiop.h"
#include "tiffio.h"
#include <iostream>
#include <fstream>

struct TIFF_FIELDS
{
	uint32 image_length = 1024;
	uint32 image_width = 1280;
	uint16 bit_per_sample = 32;
	uint16 compression = COMPRESSION_NONE;
	uint16 photometric_interpretation = PHOTOMETRIC_MINISBLACK;
	uint16 orientation = ORIENTATION_TOPLEFT;
	uint16 samples_per_pixel = 1;
	uint16 rows_per_strip = 1;
	uint16 planar_configuration = PLANARCONFIG_CONTIG;
	float X_resolution = 300;
	float Y_resolution = 300;
	uint16 sample_format = SAMPLEFORMAT_IEEEFP;
};


inline void TIFFInitField(TIFF* tif, TIFF_FIELDS tiff_fields);

inline int TIFFReadRawDataStriped(TIFF* tif, unsigned char* bitrev, uint32 &datalength);

inline int TIFFWriteRawDataStriped(TIFF* tif, TIFF_FIELDS tiff_fields, float *data);


void TIFFInitField(TIFF* tif, TIFF_FIELDS tiff_fields)
{
	TIFFSetField(tif, TIFFTAG_IMAGELENGTH, tiff_fields.image_length);
	TIFFSetField(tif, TIFFTAG_IMAGEWIDTH, tiff_fields.image_width);
	TIFFSetField(tif, TIFFTAG_BITSPERSAMPLE, tiff_fields.bit_per_sample);
	TIFFSetField(tif, TIFFTAG_COMPRESSION, tiff_fields.compression);
	TIFFSetField(tif, TIFFTAG_PHOTOMETRIC, tiff_fields.photometric_interpretation);
	TIFFSetField(tif, TIFFTAG_ORIENTATION, tiff_fields.orientation);
	TIFFSetField(tif, TIFFTAG_SAMPLESPERPIXEL, tiff_fields.samples_per_pixel);
	TIFFSetField(tif, TIFFTAG_ROWSPERSTRIP, tiff_fields.rows_per_strip);
	TIFFSetField(tif, TIFFTAG_PLANARCONFIG, tiff_fields.planar_configuration);
	TIFFSetField(tif, TIFFTAG_XRESOLUTION, tiff_fields.X_resolution);
	TIFFSetField(tif, TIFFTAG_YRESOLUTION, tiff_fields.Y_resolution);
	TIFFSetField(tif, TIFFTAG_SAMPLEFORMAT, tiff_fields.sample_format);
	TIFFSetField(tif, TIFFTAG_RESOLUTIONUNIT, RESUNIT_INCH);
}

int TIFFReadRawDataStriped(TIFF* tif, unsigned char* bitrev, uint32 &datalength)
{
	tstrip_t nstrips = TIFFNumberOfStrips(tif);
	uint64* stripbc = nullptr;
	unsigned char* rev_tmp = bitrev;
	datalength = 0;
	TIFFGetField(tif, TIFFTAG_STRIPBYTECOUNTS, &stripbc);
	if (stripbc != nullptr && nstrips > 0) {
		uint32 bufsize = (uint32)stripbc[0];
		tdata_t buf = _TIFFmalloc(bufsize);
		tstrip_t s;

		for (s = 0; s < nstrips; s++) {
			if (stripbc[s] > bufsize) {
				buf = _TIFFrealloc(buf, (tmsize_t)stripbc[s]);
				bufsize = (uint32)stripbc[s];
			}
			if (buf == nullptr) {
				fprintf(stderr,
					"Cannot allocate buffer to read strip %lu\n",
					(unsigned long)s);
				return -1;
			}
			if (TIFFReadRawStrip(tif, s, buf, (tmsize_t)stripbc[s]) < 0) {
				fprintf(stderr, "Error reading strip %lu\n",
					(unsigned long)s);
				return -1;
			}
			else
			{
				memcpy((void*)rev_tmp, buf, bufsize);
				rev_tmp += bufsize;
				datalength += bufsize;
			}
		}

		if (buf != NULL)
			_TIFFfree(buf);

	}
	else
	{
		fprintf(stderr, "Cannot  read strip \n");
		return -1;
	}
	return 0;
}

int TIFFWriteRawDataStriped(TIFF* tif, TIFF_FIELDS tiff_fields, float *data)
{
	tmsize_t bufsize = tiff_fields.image_width*tiff_fields.samples_per_pixel*tiff_fields.bit_per_sample / 8;
	unsigned char *buf = (unsigned char *)_TIFFmalloc(bufsize);
	unsigned char *tmp = (unsigned char *)data;
	tstrip_t nstrips = tiff_fields.image_length;
	tstrip_t s;

	for (s = 0; s < nstrips; s++)
	{
		memcpy(buf, tmp, bufsize);
		tmp += bufsize;
		if (TIFFWriteRawStrip(tif, s, buf, bufsize) < 0)
		{
			fprintf(stderr, "strip byte counts are missing\n");
			_TIFFfree(buf);
			return -1;
		}
	}
	TIFFWriteDirectory(tif);
	_TIFFfree(buf);
	return 0;
}

#endif

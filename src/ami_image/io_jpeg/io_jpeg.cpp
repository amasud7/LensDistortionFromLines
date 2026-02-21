#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <jpeglib.h>
#include "io_jpeg.h"

int ami_read_jpeg(char name[200], unsigned char **red, unsigned char **green,
                  unsigned char **blue, int *width, int *height)
{
  FILE *fp = fopen(name, "rb");
  if (!fp) {
    printf("file %s can not be read\n", name);
    return -1;
  }

  struct jpeg_decompress_struct cinfo;
  struct jpeg_error_mgr jerr;
  cinfo.err = jpeg_std_error(&jerr);
  jpeg_create_decompress(&cinfo);
  jpeg_stdio_src(&cinfo, fp);
  jpeg_read_header(&cinfo, TRUE);
  cinfo.out_color_space = JCS_RGB;
  jpeg_start_decompress(&cinfo);

  *width = cinfo.output_width;
  *height = cinfo.output_height;
  int size = (*width) * (*height);
  int row_stride = cinfo.output_width * cinfo.output_components;

  unsigned char *r = (unsigned char *)malloc(sizeof(unsigned char) * size);
  unsigned char *g = (unsigned char *)malloc(sizeof(unsigned char) * size);
  unsigned char *b = (unsigned char *)malloc(sizeof(unsigned char) * size);
  unsigned char *row_buffer = (unsigned char *)malloc(row_stride);

  for (int i = 0; i < *height; i++) {
    unsigned char *row_ptr = row_buffer;
    jpeg_read_scanlines(&cinfo, &row_ptr, 1);
    for (int j = 0; j < *width; j++) {
      int k = i * (*width) + j;
      int k2 = ((*height) - 1 - i) * (*width) + j;
      r[k2] = row_buffer[j * 3];
      g[k2] = row_buffer[j * 3 + 1];
      b[k2] = row_buffer[j * 3 + 2];
    }
  }

  jpeg_finish_decompress(&cinfo);
  jpeg_destroy_decompress(&cinfo);
  fclose(fp);
  free(row_buffer);

  *red = r;
  *green = g;
  *blue = b;
  return 0;
}

int ami_write_jpeg(char name[200], unsigned char *red, unsigned char *green,
                   unsigned char *blue, int width, int height)
{
  FILE *fp = fopen(name, "wb");
  if (!fp) {
    printf("file %s can not be written\n", name);
    return -1;
  }

  struct jpeg_compress_struct cinfo;
  struct jpeg_error_mgr jerr;
  cinfo.err = jpeg_std_error(&jerr);
  jpeg_create_compress(&cinfo);
  jpeg_stdio_dest(&cinfo, fp);

  cinfo.image_width = width;
  cinfo.image_height = height;
  cinfo.input_components = 3;
  cinfo.in_color_space = JCS_RGB;
  jpeg_set_defaults(&cinfo);
  jpeg_set_quality(&cinfo, 95, TRUE);
  jpeg_start_compress(&cinfo, TRUE);

  unsigned char *row_buffer = (unsigned char *)malloc(3 * width);

  for (int i = 0; i < height; i++) {
    for (int j = 0; j < width; j++) {
      int k = i * width + j;
      int k2 = (height - 1 - i) * width + j;
      row_buffer[j * 3]     = red[k2];
      row_buffer[j * 3 + 1] = green[k2];
      row_buffer[j * 3 + 2] = blue[k2];
    }
    unsigned char *row_ptr = row_buffer;
    jpeg_write_scanlines(&cinfo, &row_ptr, 1);
  }

  jpeg_finish_compress(&cinfo);
  jpeg_destroy_compress(&cinfo);
  fclose(fp);
  free(row_buffer);
  return 0;
}

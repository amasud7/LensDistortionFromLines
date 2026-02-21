/*
   Copyright (c) 2010-2014, AMI RESEARCH GROUP <lalvarez@dis.ulpgc.es>
   License : CC Creative Commons "Attribution-NonCommercial-ShareAlike"
   see http://creativecommons.org/licenses/by-nc-sa/3.0/es/deed.en
 */

#ifndef _IO_JPEG_H
#define _IO_JPEG_H

#ifdef __cplusplus
extern "C" {
#endif

    int ami_write_jpeg(char name[200], unsigned char *red, unsigned char *green, unsigned char *blue, int width, int height);
    int ami_read_jpeg(char name[200], unsigned char **red, unsigned char **green, unsigned char **blue, int *width, int *height);

#ifdef __cplusplus
}
#endif

#endif /* !_IO_JPEG_H */

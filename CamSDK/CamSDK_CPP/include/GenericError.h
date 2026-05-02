#ifndef _GENERIC_ERROR_H_
#define _GENERIC_ERROR_H_

#define AC_SUCCESS 0
#define AC_OK AC_SUCCESS

// operation related:
#define AC_E_UNKNOWN 1
#define AC_E_TIMEOUT 2
#define AC_E_NOT_SUPPORT 3
#define AC_E_VERSION 4
#define AC_E_LOGIC 5
#define AC_E_SET 6
#define AC_E_GET 7
#define AC_E_EXECUTE 8

// system/device related:
#define AC_E_BUSY 3000    // for compatibility
#define AC_E_OFFLINE 11
#define AC_E_NOT_EXIST 12
#define AC_E_NOT_FOUND 13
#define AC_E_INIT 14
#define AC_E_NOT_INIT 15
#define AC_E_OPEN 16
#define AC_E_NOT_OPENED 17
#define AC_E_NOT_READY 18

// permission related:
#define AC_E_NO_PERMISSION 20
#define AC_E_USER_PASSWORD 21
#define AC_E_NO_KEY 22
#define AC_E_LICENSE_OUT_OF_DATE 23
#define AC_E_VERIFY_LICENSE 24
#define AC_E_EXCEED_MAXIMUM_CALL_FREQUENCY 25

// handle/parameter related:
#define AC_E_INVALID_HANDLE 30
#define AC_E_INVALID_PARAM 31
#define AC_E_INVALID_LENGTH 32
#define AC_E_NULL_PTR 33
#define AC_E_OUT_OF_RANGE 34
#define AC_E_TYPE 35

// data related:
#define AC_E_DATA_IS_EMPTY 40
#define AC_E_DATA_SIZE 41
#define AC_E_DATA_EXCEPTION 42
#define AC_E_VERIFICATION 43
#define AC_E_FORMAT 44
#define AC_E_COMPRESSION 45
#define AC_E_DECOMPRESSION 46

// file related:
#define AC_E_FILE_NOT_EXIST 50
#define AC_E_FILE_READ 51
#define AC_E_FILE_WRITE 52
#define AC_E_FILE_TYPE 53
#define AC_E_FILE_CREATE 54
#define AC_E_FILE_OPEN 55

// network/communication related:
#define AC_E_NETWORK 60
#define AC_E_ADDRESS_UNREACHABLE 61
#define AC_E_IP_CONFLICT 62
#define AC_E_CONNECTION 63
#define AC_E_ALREADY_DISCONNECTED 64
#define AC_E_PARSE_PACKET 65
#define AC_E_ETH_NOT_LINK 66
#define AC_E_SLOW_TRANSMISSION_SPEED 67

// hardware related:
#define AC_E_READ 70
#define AC_E_WRITE 71
#define AC_E_NOT_ENOUGH_MEMORY 72
#define AC_E_NOT_ENOUGH_DISK_SPACE 73

// image related:
#define AC_E_IMAGE_IS_EMPTY 80
#define AC_E_IMAGE_SIZE 81
#define AC_E_IMAGE_FORMAT 82
#define AC_E_NUMBER_OF_IMAGES 83

// deprecated; not suggest; for compatibility:
#define AC_E_NO_CAMERA            AC_E_NOT_FOUND
#define AC_E_RECV_INCORRECT       AC_E_DATA_EXCEPTION
#define AC_E_VERSION_MISSMATCH    AC_E_VERSION
#define AC_E_CAMERA_IS_INVALID    AC_E_INVALID_HANDLE
#define AC_E_TYPE_MISSMATCH       AC_E_TYPE
#define AC_E_CMD_NOT_SUPPORT      AC_E_NOT_SUPPORT
#define AC_E_DECOMPRESS           AC_E_DECOMPRESSION
#define AC_E_NOT_EXSIT            AC_E_NOT_EXIST
#endif
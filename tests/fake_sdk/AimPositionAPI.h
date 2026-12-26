// Minimal test double for the SDK calls used by linux_driver.cpp.
// The production build always uses the vendor's own headers and shared library.
#pragma once
#include <string>
#include <vector>

constexpr int PtMaxNUM = 200;
using AimHandle = void*;
using UCHAR = unsigned char;
enum E_Interface { I_USB, I_ETHERNET, I_WIFI };
enum { AIMOOE_ERROR = -1, AIMOOE_OK = 0, AIMOOE_NOT_REFLASH = 5, DT_NONE = 0 };
struct T_AIMPOS_DATAPARA { int devtype; };
struct T_ManufactureInfo { unsigned short Year; UCHAR Month, Day; char Version[20]; UCHAR VersionLength; };
struct T_AimPosStatusInfo {};
struct T_MarkerInfo { int MarkerNumber; double MarkerCoordinate[600]; };
struct T_AimToolDataResult {
    bool validflag;
    char toolname[200];
    float MeanError, Rms, OriginCoor[3], tooltip[3], rotationvector[3], Qoxyz[4], Rto[3][3];
    std::vector<int> toolptidx;
    T_AimToolDataResult* next;
};

const char* Aim_API_GetLibVersion();
int Aim_API_Initial(AimHandle&);
int Aim_API_Close(AimHandle&);
int Aim_SetEthernetConnectIP(AimHandle, UCHAR, UCHAR, UCHAR, UCHAR);
int Aim_ConnectDevice(AimHandle, E_Interface, T_AIMPOS_DATAPARA&);
int Aim_SetAcquireData(AimHandle, E_Interface, int);
int Aim_SetToolInfoFilePath(AimHandle, const char*, bool = true);
int Aim_GetMarkerAndStatusFromHardware(AimHandle, E_Interface, T_MarkerInfo&, T_AimPosStatusInfo&);
int Aim_FindSpecificToolInfo(AimHandle, T_MarkerInfo&, std::vector<std::string>&, T_AimToolDataResult*, int);
int Aim_GetAimPositionIP(AimHandle, E_Interface, UCHAR&, UCHAR&, UCHAR&, UCHAR&);
int Aim_GetAimPositonMacAddress(AimHandle, char*);
int Aim_GetManufactureInfo(AimHandle, E_Interface, T_ManufactureInfo&);

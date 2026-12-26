#include "AimPositionAPI.h"
#include <cstdlib>
#include <cstring>

static UCHAR ip[4];
static int reads, loads;
static E_Interface method;

const char* Aim_API_GetLibVersion() { return "AP-200 test SDK"; }
int Aim_API_Initial(AimHandle& h) { h = ip; return 0; }
int Aim_API_Close(AimHandle& h) { h = nullptr; return 0; }
int Aim_SetEthernetConnectIP(AimHandle, UCHAR a, UCHAR b, UCHAR c, UCHAR d) {
    ip[0] = a; ip[1] = b; ip[2] = c; ip[3] = d;
    return 0;
}
int Aim_ConnectDevice(AimHandle h, E_Interface m, T_AIMPOS_DATAPARA& para) {
    method = m;
    para.devtype = 1;
    return h && ip[3] != 99 ? 0 : 1;
}
int Aim_SetAcquireData(AimHandle, E_Interface m, int mode) {
    return (m == method && mode == DT_NONE) ? 0 : -1;
}
int Aim_GetAimPositionIP(AimHandle, E_Interface, UCHAR& a, UCHAR& b, UCHAR& c, UCHAR& d) {
    a = ip[0]; b = ip[1]; c = ip[2]; d = ip[3];
    return 0;
}
int Aim_GetAimPositonMacAddress(AimHandle, char* mac) {
    std::strcpy(mac, "00:11:22:33:44:55");
    return 0;
}
int Aim_GetManufactureInfo(AimHandle, E_Interface, T_ManufactureInfo& info) {
    info = {2025, 5, 16, "v123", 4};
    return 0;
}
int Aim_SetToolInfoFilePath(AimHandle, const char* path, bool clear) {
    ++loads;
    return (clear && path[std::strlen(path)-1] == '/') ? 0 : -1;
}
int Aim_GetMarkerAndStatusFromHardware(AimHandle, E_Interface m, T_MarkerInfo& data, T_AimPosStatusInfo&) {
    if (m != method) return 3;
    ++reads;
    if (ip[3] == 98) std::_Exit(1);
    if (ip[3] == 97 || (ip[3] == 96 && reads == 1)) return AIMOOE_NOT_REFLASH;
    data.MarkerNumber = ip[3] == 95 ? 0 : 7;
    for (int i = 0; i < data.MarkerNumber; ++i) {
        data.MarkerCoordinate[3*i] = i;
        data.MarkerCoordinate[3*i+1] = reads;
        data.MarkerCoordinate[3*i+2] = loads;
    }
    return 0;
}
int Aim_FindSpecificToolInfo(AimHandle, T_MarkerInfo&, std::vector<std::string>& ids,
                             T_AimToolDataResult* t, int minimum) {
    if (minimum != 3) return 3;
    for (const auto& name : ids) {
        if (name == "missing") continue;
        if (t->validflag) t = t->next = new T_AimToolDataResult{};
        t->validflag = true;
        name.copy(t->toolname, 199);
        t->MeanError = 0.25f;
        t->Rms = 0.125f;
        t->OriginCoor[2] = 800;
        t->tooltip[1] = 100;
        t->rotationvector[0] = 1;
        t->Qoxyz[name == "A" ? 0 : 3] = 1;
        for (int i=0; i<3; ++i) t->Rto[i][i] = 1;
        if (name == "A") t->toolptidx = {4, -1, 1, 2};
        else t->toolptidx = {0, 3, 5};
    }
    return t->validflag ? 0 : AIMOOE_ERROR;
}

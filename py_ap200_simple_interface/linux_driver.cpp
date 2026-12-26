// Linux x86-64 only. Compile against the matching vendor headers and libstdc++.
// One process owns one SDK handle. Only the private socket carries application data.
#include "AimPositionAPI.h"
#include <algorithm>
#include <array>
#include <chrono>
#include <csignal>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <memory>
#include <sys/socket.h>
#include <thread>

namespace {
constexpr int max_tools = 50;
constexpr int max_points = 200;
static_assert(sizeof(int) == 4 && sizeof(float) == 4 && sizeof(double) == 8);
static_assert(PtMaxNUM == max_points);

using Packet = std::vector<char>;

void append(Packet& out, const void* data, size_t size) {
    const char* p = static_cast<const char*>(data);
    out.insert(out.end(), p, p + size);
}

template<class T>
void put(Packet& out, const T& value) {
    append(out, &value, sizeof(value));
}

// The SDK populates the caller's first node and allocates the remaining nodes.
// Every node contains a std::vector, so its destructor must run even on errors.
struct FreeResults {
    void operator()(T_AimToolDataResult* node) const {
        while (node) {
            auto* next = node->next;
            delete node;
            node = next;
        }
    }
};

class Camera {
public:
    AimHandle handle = nullptr;
    E_Interface interface = I_USB;
    std::string directory;
    std::vector<std::string> names;
    T_MarkerInfo markers{};
    T_AimPosStatusInfo status{};

    ~Camera() {
        if (handle) Aim_API_Close(handle);
    }

    int connect(const unsigned char* args, Packet& out) {
        interface = static_cast<E_Interface>(args[0]);
        if (interface == I_ETHERNET) {
            int rc = Aim_SetEthernetConnectIP(handle, args[1], args[2], args[3], args[4]);
            if (rc != AIMOOE_OK) return rc;
        }
        T_AIMPOS_DATAPARA device{};
        int rc = Aim_ConnectDevice(handle, interface, device);
        if (rc != AIMOOE_OK) return rc;
        put(out, static_cast<int>(device.devtype));
        // Direct reads require the SDK's background acquisition to be disabled.
        return Aim_SetAcquireData(handle, interface, DT_NONE);
    }

    int configure(const char* begin, const char* end) {
        // NUL-terminated directory followed by zero or more NUL-terminated IDs.
        if (begin == end || end[-1] != '\0') return AIMOOE_ERROR;
        std::string path(begin);
        begin += path.size() + 1;
        names.clear();
        while (begin < end) {
            if (names.size() == max_tools) return AIMOOE_ERROR;
            names.emplace_back(begin);
            begin += names.back().size() + 1;
        }
        if (!names.empty() && directory != path) {
            directory.clear();
            int rc = Aim_SetToolInfoFilePath(handle, path.c_str());
            if (rc != AIMOOE_OK) return rc;
            directory = path;
        }
        return AIMOOE_OK;
    }

    int frame(Packet& out) {
        int rc;
        for (int retry = 0; ; ++retry) {
            rc = Aim_GetMarkerAndStatusFromHardware(handle, interface, markers, status);
            if (rc != AIMOOE_NOT_REFLASH || retry == 5) break;
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        if (rc != AIMOOE_OK) return rc;
        const int count = markers.MarkerNumber;
        if (count < 0 || count > max_points) return AIMOOE_ERROR;
        put(out, count);
        append(out, markers.MarkerCoordinate, count * 3 * sizeof(double));
        if (names.empty() || count < 3) return AIMOOE_OK;

        std::unique_ptr<T_AimToolDataResult, FreeResults> results(new T_AimToolDataResult{});
        // The Windows wrapper also allows three visible markers per tool.
        rc = Aim_FindSpecificToolInfo(handle, markers, names, results.get(), 3);
        if (rc == AIMOOE_ERROR && !results->validflag) return AIMOOE_OK; // no match
        if (rc != AIMOOE_OK) return rc;
        int found = 0;
        for (auto* t = results.get(); t; t = t->next) {
            if (!t->validflag) continue;
            int n = static_cast<int>(t->toolptidx.size());
            if (++found > max_tools || n < 0 || n > max_points) return AIMOOE_ERROR;
            // Never send padding, pointers or STL objects. See _linux._decode_frame.
            char name[200]{};
            std::memcpy(name, t->toolname, strnlen(t->toolname, sizeof(name)));
            put(out, name);
            put(out, t->MeanError);
            put(out, t->Rms);
            put(out, t->OriginCoor);
            put(out, t->tooltip);
            put(out, t->rotationvector);
            put(out, t->Qoxyz);
            put(out, t->Rto);
            put(out, n);
            for (int index : t->toolptidx) put(out, index);
        }
        return AIMOOE_OK;
    }

    int command(const char* request, size_t size, Packet& out) {
        switch (request[0]) {
        case 'C':
            if (size != 6) return AIMOOE_ERROR;
            return connect(reinterpret_cast<const unsigned char*>(request + 1), out);
        case 'T':
            return configure(request + 1, request + size);
        case 'F':
            return frame(out);
        case 'I': {
            UCHAR a = 0, b = 0, c = 0, d = 0;
            int rc = Aim_GetAimPositionIP(handle, interface, a, b, c, d);
            put(out, a); put(out, b); put(out, c); put(out, d);
            return rc;
        }
        case 'A': {
            char mac[18]{};
            int rc = Aim_GetAimPositonMacAddress(handle, mac);
            append(out, mac, strnlen(mac, sizeof(mac)));
            return rc;
        }
        case 'M': {
            T_ManufactureInfo info{};
            int rc = Aim_GetManufactureInfo(handle, interface, info);
            put(out, info.Year); put(out, info.Month); put(out, info.Day);
            append(out, info.Version, std::min<size_t>(info.VersionLength, sizeof(info.Version)));
            return rc;
        }
        default:
            return AIMOOE_ERROR;
        }
    }
};
} // namespace

int main(int argc, char** argv) {
    // Loss of a network peer must not terminate the caller.
    std::signal(SIGPIPE, SIG_IGN);
    Camera camera;
    int rc = Aim_API_Initial(camera.handle);
    if (rc != AIMOOE_OK || !camera.handle) {
        std::cerr << "Aim_API_Initial failed: " << rc << '\n';
        return 1;
    }
    if (argc == 3 && std::strcmp(argv[1], "--check") == 0) {
        std::cout << Aim_API_GetLibVersion() << '\n';
        return Aim_SetToolInfoFilePath(camera.handle, argv[2]) == AIMOOE_OK ? 0 : 1;
    }
    if (argc != 2) return 1;
    const int fd = std::atoi(argv[1]);
    std::array<char, 65536> request;
    Packet reply;
    reply.reserve(65536);
    for (;;) {
        ssize_t n = recv(fd, request.data(), request.size(), 0);
        if (n <= 0) break; // parent closed its end
        reply.clear();
        put(reply, 0);
        rc = camera.command(request.data(), n, reply);
        if (rc != AIMOOE_OK) reply.resize(sizeof(rc));
        std::memcpy(reply.data(), &rc, sizeof(rc));
        if (send(fd, reply.data(), reply.size(), 0) != static_cast<ssize_t>(reply.size())) break;
    }
}

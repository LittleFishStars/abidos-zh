// VERSION.dll 代理：把 16 个标准导出转发到系统目录的真 version.dll。
// 本 DLL 本体即 abidos_zh.dll 的 hook 代码（DllMain 在 abidos_zh.c 中），
// 编译时链接到一起，输出文件名 version.dll。
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
// 不引入 winver.h：函数签名手写，避免 dllexport 重声明警告导致导出丢失

static HMODULE g_real;
static void *resolve(const char *name) {
    if (!g_real) {
        wchar_t path[MAX_PATH * 2];
        UINT n = GetSystemDirectoryW(path, MAX_PATH * 2);
        if (!n) return NULL;
        wcscat(path, L"\\version.dll");
        g_real = LoadLibraryW(path);
        if (!g_real) return NULL;
    }
    return (void *)GetProcAddress(g_real, name);
}

#define FWD(ret, name, args, call) \
    __declspec(dllexport) ret WINAPI name args { \
        typedef ret (WINAPI *PFN) args; \
        PFN fn = (PFN)resolve(#name); \
        if (!fn) { SetLastError(ERROR_PROC_NOT_FOUND); return (ret)0; } \
        return fn call; \
    }

FWD(DWORD, GetFileVersionInfoSizeW, (LPCWSTR a, LPDWORD b), (a, b))
FWD(DWORD, GetFileVersionInfoSizeA, (LPCSTR a, LPDWORD b), (a, b))
FWD(DWORD, GetFileVersionInfoSizeExW, (DWORD a, LPCWSTR b, LPDWORD c), (a, b, c))
FWD(DWORD, GetFileVersionInfoSizeExA, (DWORD a, LPCSTR b, LPDWORD c), (a, b, c))
FWD(BOOL, GetFileVersionInfoW, (LPCWSTR a, DWORD b, DWORD c, LPVOID d), (a, b, c, d))
FWD(BOOL, GetFileVersionInfoA, (LPCSTR a, DWORD b, DWORD c, LPVOID d), (a, b, c, d))
FWD(BOOL, GetFileVersionInfoExW, (DWORD a, LPCWSTR b, DWORD c, DWORD d, LPVOID e), (a, b, c, d, e))
FWD(BOOL, GetFileVersionInfoExA, (DWORD a, LPCSTR b, DWORD c, DWORD d, LPVOID e), (a, b, c, d, e))
FWD(DWORD, VerFindFileW, (DWORD a, LPWSTR b, LPWSTR c, LPWSTR d, LPWSTR e, PUINT f, LPWSTR g, PUINT h), (a, b, c, d, e, f, g, h))
FWD(DWORD, VerFindFileA, (DWORD a, LPSTR b, LPSTR c, LPSTR d, LPSTR e, PUINT f, LPSTR g, PUINT h), (a, b, c, d, e, f, g, h))
FWD(DWORD, VerInstallFileW, (DWORD a, LPWSTR b, LPWSTR c, LPWSTR d, LPWSTR e, LPWSTR f, LPWSTR g, PUINT h), (a, b, c, d, e, f, g, h))
FWD(DWORD, VerInstallFileA, (DWORD a, LPSTR b, LPSTR c, LPSTR d, LPSTR e, LPSTR f, LPSTR g, PUINT h), (a, b, c, d, e, f, g, h))
FWD(BOOL, VerQueryValueW, (LPCVOID a, LPCWSTR b, LPVOID *c, PUINT d), (a, b, c, d))
FWD(BOOL, VerQueryValueA, (LPCVOID a, LPCSTR b, LPVOID *c, PUINT d), (a, b, c, d))
FWD(DWORD, VerLanguageNameW, (DWORD a, LPWSTR b, DWORD c), (a, b, c))
FWD(DWORD, VerLanguageNameA, (DWORD a, LPSTR b, DWORD c), (a, b, c))

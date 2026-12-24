// ABI-DOS 汉化注入 DLL（Win32 层，AppInit_DLLs 加载）
// Hook kernelbase!CreateFileW/A：拦截 language.ini 与 NanumGothic-ExtraBold.ttf
// 的打开并重定向到 DLL 同目录副本。游戏目录文件不被修改。
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <wchar.h>
#include <string.h>
#include "MinHook.h"
#include <psapi.h>

typedef HANDLE (WINAPI *CreateFileW_t)(LPCWSTR, DWORD, DWORD, LPSECURITY_ATTRIBUTES, DWORD, DWORD, HANDLE);
typedef HANDLE (WINAPI *CreateFileA_t)(LPCSTR, DWORD, DWORD, LPSECURITY_ATTRIBUTES, DWORD, DWORD, HANDLE);
static CreateFileW_t g_origW;
static CreateFileA_t g_origA;
static HMODULE g_self;
static wchar_t g_dir[MAX_PATH * 2];
static wchar_t g_payloadIniW[MAX_PATH * 2];
static wchar_t g_payloadFontW[MAX_PATH * 2];
static char g_payloadIniA[MAX_PATH * 2];
static char g_payloadFontA[MAX_PATH * 2];
static char g_logA[MAX_PATH * 2];
static char g_memlogA[MAX_PATH * 2];

typedef BOOL (WINAPI *GetProcessMemoryInfo_t)(HANDLE, PPROCESS_MEMORY_COUNTERS, DWORD);
typedef BOOL (WINAPI *EmptyWorkingSet_t)(HANDLE);
typedef LONG (NTAPI *NtAllocateVirtualMemory_t)(HANDLE, PVOID *, ULONG_PTR, PSIZE_T, ULONG, ULONG);
static GetProcessMemoryInfo_t g_getMemInfo;
static EmptyWorkingSet_t g_emptyWS;
static NtAllocateVirtualMemory_t g_origNtAlloc;
static DWORD g_lastTrimTick = 0;
static DWORD g_traceCount = 0;

static void log_line(const char *prefix, const char *narrow_path) {
    CreateFileW_t orig = g_origW ? g_origW : &CreateFileW;
    wchar_t lp[MAX_PATH * 2];
    MultiByteToWideChar(CP_UTF8, 0, g_logA, -1, lp, MAX_PATH * 2);
    HANDLE f = orig(lp, FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    char buf[1024];
    int n = _snprintf(buf, sizeof(buf), "%s %s\n", prefix, narrow_path ? narrow_path : "");
    if (n > 0) { DWORD w = 0; WriteFile(f, buf, (DWORD)n, &w, NULL); }
    CloseHandle(f);
}

static int ends_ci_w(const wchar_t *path, const wchar_t *suffix) {
    size_t lp = wcslen(path), ls = wcslen(suffix);
    if (lp < ls) return 0;
    const wchar_t *tail = path + lp - ls;
    if (_wcsicmp(tail, suffix) != 0) return 0;
    return tail == path || tail[-1] == L'/' || tail[-1] == L'\\';
}
static int ends_ci_a(const char *path, const char *suffix) {
    size_t lp = strlen(path), ls = strlen(suffix);
    if (lp < ls) return 0;
    const char *tail = path + lp - ls;
    if (_stricmp(tail, suffix) != 0) return 0;
    return tail == path || tail[-1] == '/' || tail[-1] == '\\';
}
static int contains_ci_w(const wchar_t *path, const wchar_t *needle) {
    // 简单宽字符子串搜索（不区分大小写）
    size_t ln = wcslen(needle);
    if (ln == 0) return 0;
    for (const wchar_t *p = path; *p; p++) {
        size_t i = 0;
        while (i < ln && p[i] && towlower(p[i]) == towlower(needle[i])) i++;
        if (i == ln) return 1;
    }
    return 0;
}

// 只重定向读打开：带写权限的打开（游戏把语言文件复制到 AppData）走原路径，
// 避免英文原文覆盖掉中文副本。

// 大块虚拟内存分配追踪：DXVK/Wine 下 ~89MB 匿名块换向 ntdll!NtAllocateVirtualMemory
static void trace_alloc(SIZE_T bytes) {
    if (g_traceCount >= 4000) return;
    CreateFileW_t orig = g_origW ? g_origW : &CreateFileW;
    wchar_t lp[MAX_PATH * 2];
    MultiByteToWideChar(CP_UTF8, 0, g_memlogA, -1, lp, MAX_PATH * 2);
    HANDLE f = orig(lp, FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (f == INVALID_HANDLE_VALUE) return;
    if (GetFileSize(f, NULL) > 8 * 1024 * 1024) { CloseHandle(f); return; }
    PVOID frames[7] = {0};
    USHORT n = RtlCaptureStackBackTrace(1, 7, frames, NULL);
    char buf[768];
    int pos = _snprintf(buf, sizeof(buf), "%lu alloc=%zuMB", (unsigned long)GetTickCount(), bytes >> 20);
    for (USHORT i = 0; i < n && pos < (int)sizeof(buf) - 24; i++)
        pos += _snprintf(buf + pos, sizeof(buf) - pos, " %p", frames[i]);
    pos += _snprintf(buf + pos, sizeof(buf) - pos, "\n");
    DWORD w = 0;
    WriteFile(f, buf, (DWORD)strlen(buf), &w, NULL);
    CloseHandle(f);
    g_traceCount++;
}

static LONG NTAPI detour_NtAllocateVirtualMemory(HANDLE proc, PVOID *base, ULONG_PTR zerobits,
    PSIZE_T size, ULONG type, ULONG prot) {
    if (size && *size >= (64u * 1024u * 1024u)) trace_alloc(*size);
    return g_origNtAlloc(proc, base, zerobits, size, type, prot);
}

// 内存看门狗：RSS 超过阈值时裁剪工作集，防止持续增长触发系统 OOM；同时记录 RSS 曲线
static DWORD WINAPI mem_watchdog(LPVOID param) {
    (void)param;
    HANDLE k32 = GetModuleHandleW(L"kernel32.dll");
    if (!k32) k32 = LoadLibraryW(L"kernel32.dll");
    if (k32) g_getMemInfo = (GetProcessMemoryInfo_t)GetProcAddress(k32, "K32GetProcessMemoryInfo");
    HANDLE psapi = LoadLibraryW(L"psapi.dll");
    if (psapi) g_emptyWS = (EmptyWorkingSet_t)GetProcAddress(psapi, "EmptyWorkingSet");
    DWORD tick = 0;
    for (;;) {
        Sleep(15000);
        PROCESS_MEMORY_COUNTERS pmc;
        memset(&pmc, 0, sizeof(pmc));
        pmc.cb = sizeof(pmc);
        BOOL ok = g_getMemInfo ? g_getMemInfo(GetCurrentProcess(), &pmc, sizeof(pmc)) : FALSE;
        SIZE_T rssMB = ok ? (pmc.WorkingSetSize >> 20) : 0;
        tick++;
        if (ok && (rssMB >= 1000 || (tick % 8) == 0)) {
            char buf[256];
            _snprintf(buf, sizeof(buf), "mem rss=%zuMB tick=%lu", rssMB, (unsigned long)tick);
            log_line("info", buf);
        }
        if (ok && rssMB >= 1500) {
            DWORD now = GetTickCount();
            if (now - g_lastTrimTick >= 30000) {
                if (g_emptyWS) g_emptyWS(GetCurrentProcess());
                g_lastTrimTick = now;
                char buf[256];
                _snprintf(buf, sizeof(buf), "mem trim rss=%zuMB", rssMB);
                log_line("info", buf);
            }
        }
    }
    return 0;
}

static int is_write_access(DWORD access) {
    return (access & (GENERIC_WRITE | FILE_WRITE_DATA | FILE_WRITE_ATTRIBUTES |
                      FILE_APPEND_DATA | FILE_WRITE_EA)) != 0;
}

static HANDLE WINAPI detour_CreateFileW(LPCWSTR lpFileName, DWORD dwDesiredAccess, DWORD dwShareMode,
    LPSECURITY_ATTRIBUTES lpSecurityAttributes, DWORD dwCreationDisposition, DWORD dwFlagsAndAttributes, HANDLE hTemplateFile) {
    LPCWSTR use = lpFileName;
    if (lpFileName && lpFileName[0] && !is_write_access(dwDesiredAccess)) {
        char narrow[512];
        WideCharToMultiByte(CP_UTF8, 0, lpFileName, -1, narrow, sizeof(narrow), NULL, NULL);
        if (ends_ci_w(lpFileName, L"language.ini")) { log_line("redirect ini", narrow); use = g_payloadIniW; }
        else if (ends_ci_w(lpFileName, L"NanumGothic-ExtraBold.ttf")) { log_line("redirectW font", narrow); use = g_payloadFontW; }
        else if (contains_ci_w(lpFileName, L".ini") || contains_ci_w(lpFileName, L".ttf")) log_line("probeW", narrow);
    }
    return g_origW(use, dwDesiredAccess, dwShareMode, lpSecurityAttributes, dwCreationDisposition, dwFlagsAndAttributes, hTemplateFile);
}

static HANDLE WINAPI detour_CreateFileA(LPCSTR lpFileName, DWORD dwDesiredAccess, DWORD dwShareMode,
    LPSECURITY_ATTRIBUTES lpSecurityAttributes, DWORD dwCreationDisposition, DWORD dwFlagsAndAttributes, HANDLE hTemplateFile) {
    LPCSTR use = lpFileName;
    if (lpFileName && lpFileName[0] && !is_write_access(dwDesiredAccess)) {
        if (ends_ci_a(lpFileName, "language.ini")) { log_line("redirect ini", lpFileName); use = g_payloadIniA; }
        else if (ends_ci_a(lpFileName, "NanumGothic-ExtraBold.ttf")) { log_line("redirectA font", lpFileName); use = g_payloadFontA; }
        else if (strstr(lpFileName, ".ini") || strstr(lpFileName, ".ttf") || strstr(lpFileName, ".INI") || strstr(lpFileName, ".TTF")) log_line("probeA", lpFileName);
    }
    return g_origA(use, dwDesiredAccess, dwShareMode, lpSecurityAttributes, dwCreationDisposition, dwFlagsAndAttributes, hTemplateFile);
}

static void setup_paths(void) {
    GetModuleFileNameW(g_self, g_dir, MAX_PATH * 2);
    wchar_t *slash = wcsrchr(g_dir, L'\\');
    if (!slash) slash = wcsrchr(g_dir, L'/');
    if (slash) *slash = L'\0'; else g_dir[0] = L'\0';
    // 优先使用 DLL 目录下的 abidos-zh 子目录作为副本目录（部署时存在）
    {
        wchar_t sub[MAX_PATH * 2];
        _snwprintf(sub, MAX_PATH * 2, L"%s\\abidos-zh", g_dir);
        DWORD attr = GetFileAttributesW(sub);
        if (attr != INVALID_FILE_ATTRIBUTES && (attr & FILE_ATTRIBUTE_DIRECTORY)) wcscpy(g_dir, sub);
    }
    _snwprintf(g_payloadIniW, MAX_PATH * 2, L"%s\\language.ini", g_dir);
    _snwprintf(g_payloadFontW, MAX_PATH * 2, L"%s\\NanumGothic-ExtraBold.ttf", g_dir);
    wchar_t lp[MAX_PATH * 2];
    _snwprintf(lp, MAX_PATH * 2, L"%s\\abidos_zh.log", g_dir);
    WideCharToMultiByte(CP_UTF8, 0, g_payloadIniW, -1, g_payloadIniA, MAX_PATH * 2, NULL, NULL);
    WideCharToMultiByte(CP_UTF8, 0, g_payloadFontW, -1, g_payloadFontA, MAX_PATH * 2, NULL, NULL);
    WideCharToMultiByte(CP_UTF8, 0, lp, -1, g_logA, MAX_PATH * 2, NULL, NULL);
    wchar_t lpm[MAX_PATH * 2];
    _snwprintf(lpm, MAX_PATH * 2, L"%s\\abidos_zh_mem.log", g_dir);
    WideCharToMultiByte(CP_UTF8, 0, lpm, -1, g_memlogA, MAX_PATH * 2, NULL, NULL);
}

static DWORD WINAPI init_thread(LPVOID param) {
    (void)param;
    setup_paths();
    MH_STATUS st = MH_Initialize();
    wchar_t wmsg[512];
    _snwprintf(wmsg, 512, L"init MH=%d dir=%s", (int)st, g_dir);
    {
        char narrow[MAX_PATH * 2];
        WideCharToMultiByte(CP_UTF8, 0, wmsg, -1, narrow, sizeof(narrow), NULL, NULL);
        log_line("info", narrow);
    }
    HMODULE kb = GetModuleHandleW(L"kernelbase.dll");
    if (!kb) kb = LoadLibraryW(L"kernelbase.dll");
    if (!kb) { log_line("error", "no kernelbase"); return 0; }
    void *pW = (void *)GetProcAddress(kb, "CreateFileW");
    void *pA = (void *)GetProcAddress(kb, "CreateFileA");
    if (pW) {
        MH_CreateHook(pW, (LPVOID)detour_CreateFileW, (LPVOID *)&g_origW);
        MH_EnableHook(pW);
        log_line("info", "hooked CreateFileW");
    }
    if (pA) {
        MH_CreateHook(pA, (LPVOID)detour_CreateFileA, (LPVOID *)&g_origA);
        MH_EnableHook(pA);
        log_line("info", "hooked CreateFileA");
    }
    HMODULE nt = GetModuleHandleW(L"ntdll.dll");
    if (!nt) nt = LoadLibraryW(L"ntdll.dll");
    if (nt) {
        void *pN = (void *)GetProcAddress(nt, "NtAllocateVirtualMemory");
        if (pN) {
            MH_CreateHook(pN, (LPVOID)detour_NtAllocateVirtualMemory, (LPVOID *)&g_origNtAlloc);
            MH_EnableHook(pN);
            log_line("info", "hooked NtAllocateVirtualMemory");
        }
    }
    HANDLE wd = CreateThread(NULL, 0, mem_watchdog, NULL, 0, NULL);
    if (wd) CloseHandle(wd);
    return 0;
}

BOOL APIENTRY DllMain(HMODULE hModule, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        g_self = hModule;
        DisableThreadLibraryCalls(hModule);
        HANDLE th = CreateThread(NULL, 0, init_thread, NULL, 0, NULL);
        if (th) CloseHandle(th);
    }
    return TRUE;
}

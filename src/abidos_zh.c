// ABI-DOS 汉化注入 DLL（Win32 层，AppInit_DLLs 加载）
// Hook kernelbase!CreateFileW/A：拦截 language.ini 与 NanumGothic-ExtraBold.ttf
// 的打开并重定向到 DLL 同目录副本。游戏目录文件不被修改。
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <wchar.h>
#include <string.h>
#include "MinHook.h"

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

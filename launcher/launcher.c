#include <windows.h>
#include <shellapi.h>
#include <wchar.h>

static BOOL file_exists(const wchar_t *path)
{
    DWORD attr = GetFileAttributesW(path);
    return attr != INVALID_FILE_ATTRIBUTES && !(attr & FILE_ATTRIBUTE_DIRECTORY);
}

static BOOL try_launch(const wchar_t *exe, const wchar_t *extra, const wchar_t *script, const wchar_t *dir, const wchar_t *args)
{
    wchar_t expanded[MAX_PATH * 2];
    wchar_t line[MAX_PATH * 6];
    STARTUPINFOW si;
    PROCESS_INFORMATION pi;
    DWORD code = 0;

    ExpandEnvironmentStringsW(exe, expanded, MAX_PATH * 2);
    if (wcschr(expanded, L'\\') && !file_exists(expanded))
        return FALSE;
    swprintf(line, MAX_PATH * 6, L"\"%ls\" %ls \"%ls\" %ls", expanded, extra, script, args ? args : L"");
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    ZeroMemory(&pi, sizeof(pi));
    if (!CreateProcessW(NULL, line, NULL, NULL, FALSE, CREATE_NO_WINDOW, NULL, dir, &si, &pi))
        return FALSE;
    if (WaitForSingleObject(pi.hProcess, 3000) == WAIT_OBJECT_0) {
        GetExitCodeProcess(pi.hProcess, &code);
        if (code == 103 || code == 9009) {
            CloseHandle(pi.hThread);
            CloseHandle(pi.hProcess);
            return FALSE;
        }
    }
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return TRUE;
}

static BOOL portuguese(void)
{
    return (GetUserDefaultUILanguage() & 0x3FF) == 0x16;
}

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, PWSTR args, int show)
{
    static const wchar_t *candidates[][2] = {
        {L"%LOCALAPPDATA%\\Programs\\Python\\Python313\\pythonw.exe", L""},
        {L"%ProgramFiles%\\Python313\\pythonw.exe", L""},
        {L"%LOCALAPPDATA%\\Programs\\Python\\Launcher\\pyw.exe", L"-3.13"},
        {L"%WINDIR%\\pyw.exe", L"-3.13"},
        {L"pyw.exe", L"-3.13"},
    };
    wchar_t dir[MAX_PATH];
    wchar_t script[MAX_PATH * 2];
    wchar_t bundled[MAX_PATH * 2];
    wchar_t *slash;
    size_t i;

    GetModuleFileNameW(NULL, dir, MAX_PATH);
    slash = wcsrchr(dir, L'\\');
    if (slash)
        *slash = 0;
    swprintf(script, MAX_PATH * 2, L"%ls\\app.py", dir);
    if (!file_exists(script)) {
        MessageBoxW(NULL, portuguese()
                    ? L"Não encontrei o app.py. Deixe o Avalon Hover.exe dentro da pasta do Avalon Hover."
                    : L"I couldn't find app.py. Keep Avalon Hover.exe inside the Avalon Hover folder.",
                    L"Avalon Hover", MB_ICONWARNING);
        return 1;
    }
    swprintf(bundled, MAX_PATH * 2, L"%ls\\runtime\\pythonw.exe", dir);
    if (file_exists(bundled) && try_launch(bundled, L"", script, dir, args))
        return 0;
    for (i = 0; i < sizeof(candidates) / sizeof(candidates[0]); i++) {
        if (try_launch(candidates[i][0], candidates[i][1], script, dir, args))
            return 0;
    }
    if (MessageBoxW(NULL, portuguese()
                    ? L"O Avalon Hover precisa do Python 3.13 instalado.\n\n"
                      L"Quer abrir a página de download do Python agora?\n"
                      L"Na instalação, marque a opção \"Add python.exe to PATH\"."
                    : L"Avalon Hover needs Python 3.13 installed.\n\n"
                      L"Do you want to open the Python download page now?\n"
                      L"During setup, check \"Add python.exe to PATH\".",
                    L"Avalon Hover", MB_ICONINFORMATION | MB_YESNO) == IDYES) {
        ShellExecuteW(NULL, L"open", L"https://www.python.org/downloads/release/python-3139/", NULL, NULL, SW_SHOWNORMAL);
    }
    return 1;
}

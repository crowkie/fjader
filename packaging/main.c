#include <windows.h>
#include <shellapi.h>

__declspec(dllimport) int Py_Main(int, wchar_t **);
static wchar_t *args[32772];

int WINAPI wWinMain(HINSTANCE h, HINSTANCE prev, PWSTR cmd, int show) {
    int count = 0;
    wchar_t **argv = CommandLineToArgvW(GetCommandLineW(), &count);
    if (!argv || count < 1 || count > 32767) return 1;
    args[0] = argv[0];
    args[1] = L"-B";
    args[2] = L"-m";
    args[3] = L"fjader_desktop";
    for (int i = 1; i < count; i++) args[i+3] = argv[i];
    int result = Py_Main(count+3, args);
    LocalFree(argv);
    if (result && count == 1)
        MessageBoxW(NULL, L"Could not start Fjäder.", L"Fjäder", MB_ICONERROR);
    return result;
}

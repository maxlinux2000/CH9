/* CH9.exe: carga el Python de la carpeta y arranca CH9, sin ventana de consola. */
#include <windows.h>
#include <stdlib.h>
#include <wchar.h>

typedef int (*Py_Main_t)(int, wchar_t **);

static int aviso(const wchar_t *detalle) {
    wchar_t t[1400];
    _snwprintf(t, 1400,
        L"CH9 no ha podido arrancar. Copia la carpeta CH9 entera a un sitio donde puedas escribir.\n\n"
        L"CH9 could not start. Copy the whole CH9 folder somewhere you can write to.\n\n"
        L"CH9 n'a pas pu d\u00e9marrer. Copiez tout le dossier CH9 dans un endroit accessible en \u00e9criture.\n\n"
        L"CH9 konnte nicht starten. Kopiere den ganzen Ordner CH9 an einen beschreibbaren Ort.\n\n"
        L"CH9 non si \u00e8 avviato. Copia l'intera cartella CH9 in un posto dove puoi scrivere.\n\n%ls", detalle);
    t[1399] = 0;
    MessageBoxW(NULL, t, L"CH9", MB_ICONERROR);
    return 1;
}

int WINAPI WinMain(HINSTANCE a, HINSTANCE b, LPSTR c, int d) {
    static wchar_t dir[2048], ruta[2300];
    DWORD n = GetModuleFileNameW(NULL, dir, 2048);
    if (!n || n >= 2048) return aviso(L"GetModuleFileName");
    *wcsrchr(dir, L'\\') = 0;
    _snwprintf(ruta, 2300, L"%ls\\python", dir);
    _wputenv_s(L"PYTHONHOME", ruta);
    _wputenv_s(L"PYTHONPATH", L"");
    _wputenv_s(L"PYTHONNOUSERSITE", L"1");
    _wputenv_s(L"PYTHONDONTWRITEBYTECODE", L"1");
    _snwprintf(ruta, 2300, L"%ls\\python\\python313.dll", dir);
    HMODULE py = LoadLibraryExW(ruta, NULL, LOAD_WITH_ALTERED_SEARCH_PATH);
    Py_Main_t Py_Main = py ? (Py_Main_t)(void *)GetProcAddress(py, "Py_Main") : NULL;
    if (!Py_Main) return aviso(L"python313.dll");
    int argc = 0;
    wchar_t **dados = CommandLineToArgvW(GetCommandLineW(), &argc);
    wchar_t **argv = calloc(argc + 6, sizeof *argv);
    int k = 0;
    argv[k++] = dados[0];
    argv[k++] = L"-P"; argv[k++] = L"-X"; argv[k++] = L"utf8"; argv[k++] = L"-m"; argv[k++] = L"ch9";
    for (int i = 1; i < argc; i++) argv[k++] = dados[i];
    int fin = Py_Main(k, argv);
    return fin ? aviso(L"datos\\ch9.log") : 0;
}

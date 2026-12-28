/* Ejecutable de CH9.app. Python va dentro de este mismo proceso para que macOS pida el
   permiso del micrófono en nombre de CH9. */
#include <dlfcn.h>
#include <libgen.h>
#include <limits.h>
#include <mach-o/dyld.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    char exe[PATH_MAX], real[PATH_MAX], ruta[PATH_MAX + 64];
    uint32_t n = sizeof exe;
    if (_NSGetExecutablePath(exe, &n) || !realpath(exe, real)) return 1;
    char *contents = dirname(dirname(real));        /* .../CH9.app/Contents */
    char base[PATH_MAX];
    snprintf(base, sizeof base, "%s", contents);
    snprintf(ruta, sizeof ruta, "%s/Resources/python", base);
    setenv("PYTHONHOME", ruta, 1);
    snprintf(ruta, sizeof ruta, "%s/Resources", base);
    setenv("PYTHONPATH", ruta, 1);
    setenv("PYTHONNOUSERSITE", "1", 1);
    setenv("PYTHONDONTWRITEBYTECODE", "1", 1);      /* escribir dentro rompería la firma */
    setenv("CH9_APP", "macos", 1);
    snprintf(ruta, sizeof ruta, "%s/Resources/python/lib/libpython3.13.dylib", base);
    void *py = dlopen(ruta, RTLD_NOW | RTLD_GLOBAL);
    int (*Py_BytesMain)(int, char **) = py ? (int (*)(int, char **))dlsym(py, "Py_BytesMain") : NULL;
    if (!Py_BytesMain) { fprintf(stderr, "CH9: %s\n", dlerror()); return 1; }
    char **nuevo = calloc(argc + 6, sizeof *nuevo);
    int k = 0;
    nuevo[k++] = argv[0];
    nuevo[k++] = "-P"; nuevo[k++] = "-X"; nuevo[k++] = "utf8"; nuevo[k++] = "-m"; nuevo[k++] = "ch9";
    for (int i = 1; i < argc; i++)
        if (strncmp(argv[i], "-psn_", 5)) nuevo[k++] = argv[i];
    return Py_BytesMain(k, nuevo);
}

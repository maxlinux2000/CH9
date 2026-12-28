#!/usr/bin/env python3
"""Crea CH9 portable para Windows y los .dmg de macOS. Funciona desde Linux.

    python3 empaquetar/empaquetar.py windows | macos-arm64 | macos-x86_64  [carpeta de salida]

Necesita Python 3.13 (para compilar los .pyc de esa versión) con pip install ziglang pycdlib pillow
y, para macOS, los programas 'rcodesign' (cargo install apple-codesign) y 'dmg'
(github.com/mozilla/libdmg-hfsplus) en el PATH."""
import compileall
import email
import os
import plistlib
import py_compile
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
VERSION = re.search(r'__version__ = "(.+)"', (RAIZ / "ch9/__init__.py").read_text())[1]
PYTHON, FECHA = "3.13.14", "20260718"
BASE = "https://github.com/astral-sh/python-build-standalone/releases/download"
DESTINOS = {        # paquete de Python, plataformas de pip, destino de zig, macOS mínimo
    "windows": ("x86_64-pc-windows-msvc", ["win_amd64"], "x86_64-windows-gnu", None),
    "macos-arm64": ("aarch64-apple-darwin", [f"macosx_{v}_0_arm64" for v in (14, 13, 12, 11)]
                    + ["macosx_10_13_universal2", "macosx_10_9_universal2"], "aarch64-macos.14.0", "14.0"),
    "macos-x86_64": ("x86_64-apple-darwin", [f"macosx_{v}_x86_64" for v in
                     ("13_0", "12_0", "11_0", "10_15", "10_14", "10_13", "10_12", "10_9", "10_7")]
                     + ["macosx_10_13_universal2", "macosx_10_9_universal2"], "x86_64-macos.13.4", "13.4"),
}
SOBRA_PYTHON = ("test", "idlelib", "tkinter", "turtledemo", "ensurepip", "lib2to3", "turtle.py", "site-packages",
                "pydoc_data", "config-3.13-darwin", "venv")
SOBRA_PAQUETES = ("sympy", "mpmath", "coloredlogs", "humanfriendly", "isympy", "bin", "share", "pycparser/ply/tests",
                  "onnxruntime/tools", "onnxruntime/transformers", "onnxruntime/quantization", "onnxruntime/datasets",
                  "numpy/f2py", "numpy/_core/include", "numpy/_core/lib", "numpy/random/lib", "numpy/random/_examples", "_sounddevice_data/portaudio-binaries/.github", "piper_tts/hebrew/nakdimon.onnx",
                  "sherpa_onnx/include", "piper_tts/train")


def orden(*a, **k):
    print("+", *map(str, a[:6]), "...", flush=True)
    return subprocess.run([str(x) for x in a], check=True, **k)


def bajar_python(tripleta, cache):
    f = cache / f"{tripleta}-{PYTHON}.tar.gz"
    if not f.exists():
        nombre = f"cpython-{PYTHON}%2B{FECHA}-{tripleta}-install_only_stripped.tar.gz"
        urllib.request.urlretrieve(f"{BASE}/{FECHA}/{nombre}", f)
    return f


def dependencias(plataformas, cache, mac):
    """Las mismas del pyproject, en su versión compilada para el otro sistema."""
    import tomllib
    lista = [d.split(";")[0].strip() for d in tomllib.loads((RAIZ / "pyproject.toml").read_text())["project"]["dependencies"]
             if mac or "darwin" not in d]
    carpeta = cache / plataformas[0]
    carpeta.mkdir(exist_ok=True)
    plat = [x for p in plataformas for x in ("--platform", p)]
    orden(sys.executable, "-m", "pip", "download", "-q", "--only-binary=:all:", "--python-version", "3.13",
          "--implementation", "cp", *plat, "-d", carpeta, *lista)
    return sorted(carpeta.glob("*.whl"))


def instalar(ruedas, destino):
    """Un wheel es un zip: basta con abrirlo y colocar sus carpetas .data."""
    destino.mkdir(parents=True, exist_ok=True)
    for r in ruedas:
        with zipfile.ZipFile(r) as z:
            for i in z.infolist():
                nombre = re.sub(r"^[^/]+\.data/(platlib|purelib)/", "", i.filename)
                if i.is_dir() or re.match(r"[^/]+\.data/", nombre):
                    continue
                f = destino / nombre
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(z.read(i))
                if (i.external_attr >> 16) & 0o111:
                    f.chmod(0o755)
    for s in SOBRA_PAQUETES:
        borrar(destino / s)
    for f in list(destino.rglob("*")):
        if f.is_dir() and (f.name in ("tests", "testing") and f.parent.name != "numpy" or f.name == "__pycache__") \
                or f.suffix in (".pyi", ".pdb", ".pxd", ".h", ".hpp", ".lib", ".a"):
            borrar(f)
    for d in destino.glob("*.dist-info"):
        if re.match(r"(sympy|mpmath|coloredlogs|humanfriendly)-", d.name):
            borrar(d)


def borrar(f):
    if f.is_dir() and not f.is_symlink():
        shutil.rmtree(f)
    elif f.exists():
        f.unlink()


def compilar(carpeta):
    # Sin comprobar fechas: los .pyc valen aunque la carpeta se copie, y nunca hay que escribirlos.
    compileall.compile_dir(carpeta, quiet=2, stripdir=str(carpeta), workers=2,
                           invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)


def licencias(paquetes, python, destino):
    destino.mkdir(parents=True)
    lineas = ["CH9 incluye estos componentes / CH9 includes these components:\n"]
    for d in sorted(paquetes.glob("*.dist-info"), key=lambda p: p.name.lower()):
        m = email.message_from_string((d / "METADATA").read_text(encoding="utf-8"))
        tipo = m.get("License-Expression") or next((c.split("::")[-1].strip() for c in m.get_all("Classifier", [])
                                                    if c.startswith("License")), "") or (m.get("License") or "MPL-2.0").split("\n")[0]
        web = m.get("Home-page") or next((u.split(",")[-1].strip() for u in m.get_all("Project-URL", [])), "")
        lineas.append(f"{m['Name']} {m['Version']} - {tipo} - {web or 'https://pypi.org/project/' + m['Name']}")
        for f in d.rglob("*"):
            if f.is_file() and re.search(r"licen[sc]e|copying|notice|third", f.name, re.I):
                f.replace(destino / f"{m['Name']}-{'_'.join(f.relative_to(d).parts).removeprefix('licenses_')}")
        shutil.rmtree(d / "licenses", ignore_errors=True)
    for f in (*python.glob("LICENSE*"), *python.glob("lib/python3.13/LICENSE*")):
        shutil.copy(f, destino / f"Python-{f.name}")
    lineas.append(f"Python {PYTHON} - PSF-2.0 - https://www.python.org")
    (destino / "LEEME-README.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")


def copiar_ch9(destino):
    shutil.copytree(RAIZ / "ch9", destino / "ch9", ignore=shutil.ignore_patterns("__pycache__"))


def documentos(destino):
    for f in (*RAIZ.glob("README*.md"), RAIZ / "LICENSE"):
        shutil.copy(f, destino)


def zig(fuente, salida, objetivo, *extra):
    orden(sys.executable, "-m", "ziglang", "cc", "-target", objetivo, "-O2", "-s", "-o", salida, fuente, *extra)


def windows(trabajo, cache, salida, tripleta, plataformas, objetivo, _):
    from PIL import Image
    raiz = trabajo / "CH9"
    with tarfile.open(bajar_python(tripleta, cache)) as t:
        t.extractall(raiz, filter="data")
    py = raiz / "python"
    for s in SOBRA_PYTHON:
        borrar(py / "Lib" / s)
    for s in ("tcl", "include", "libs", "Scripts"):
        borrar(py / s)
    for patron in ("DLLs/tcl*", "DLLs/tk*", "DLLs/_tkinter*", "DLLs/_test*", "DLLs/zlib1.dll", "**/*.pdb"):
        for f in py.glob(patron):
            borrar(f)
    paquetes = py / "Lib/site-packages"
    instalar(dependencias(plataformas, cache, False), paquetes)
    # El motor de voz necesita las bibliotecas de Visual C++, que un Windows recién instalado no trae.
    vc = cache / "msvc"
    orden(sys.executable, "-m", "pip", "download", "-q", "--no-deps", "--only-binary=:all:", "--python-version", "3.13",
          "--platform", "win_amd64", "-d", vc, "msvc-runtime")
    with zipfile.ZipFile(next(vc.glob("*.whl"))) as z:
        for n in z.namelist():
            if re.search(r"/(msvcp140|msvcp140_1|vcruntime140|vcruntime140_1|concrt140)\.dll$", n, re.I):
                (py / Path(n).name.lower()).write_bytes(z.read(n))
    (paquetes / "ch9.pth").write_text("..\\..\\..\n")
    copiar_ch9(raiz)
    licencias(paquetes, py, raiz / "licencias")
    compilar(raiz)
    documentos(raiz)
    (raiz / "portable.txt").write_text(
        "ES: Mientras exista este fichero, CH9 guarda todo en la carpeta «datos».\n"
        "EN: As long as this file exists, CH9 keeps everything in the “datos” folder.\n"
        "FR : Tant que ce fichier existe, CH9 garde tout dans le dossier « datos ».\n"
        "DE: Solange es diese Datei gibt, speichert CH9 alles im Ordner „datos“.\n"
        "IT: Finché esiste questo file, CH9 salva tutto nella cartella «datos».\n", encoding="utf-8-sig")
    (raiz / "CH9-consola.bat").write_bytes(
        b'@echo off\r\nchcp 65001 >nul\r\nset PYTHONDONTWRITEBYTECODE=1\r\n"%~dp0python\\python.exe" -P -X utf8 -m ch9 %*\r\n'
        b'if "%~1"=="" pause\r\n')
    Image.open(RAIZ / "ch9/web/icono.png").convert("RGBA").save(
        trabajo / "ch9.ico", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
    v = ",".join((VERSION + ".0").split("."))
    (trabajo / "ch9.rc").write_text(
        f'1 ICON "ch9.ico"\n1 VERSIONINFO\nFILEVERSION {v}\nPRODUCTVERSION {v}\nBEGIN\nBLOCK "StringFileInfo"\nBEGIN\n'
        f'BLOCK "040904B0"\nBEGIN\nVALUE "FileDescription", "CH9"\nVALUE "ProductName", "CH9"\n'
        f'VALUE "FileVersion", "{VERSION}"\nVALUE "ProductVersion", "{VERSION}"\nEND\nEND\n'
        f'BLOCK "VarFileInfo"\nBEGIN\nVALUE "Translation", 0x0409, 1200\nEND\nEND\n')
    zig(AQUI / "windows.c", raiz / "CH9.exe", objetivo, trabajo / "ch9.rc", "-Wl,--subsystem,windows", "-lshell32", "-luser32")
    borrar(raiz / "CH9.pdb")
    final = salida / f"CH9-{VERSION}-Windows-portable.zip"
    borrar(final)
    with zipfile.ZipFile(final, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(raiz.rglob("*")):
            if f.is_file():
                z.write(f, Path("CH9") / f.relative_to(raiz))
    return final


ABRIR = """🇪🇸 ESPAÑOL
1. Arrastra CH9 a la carpeta Aplicaciones y ábrelo.
2. La primera vez, macOS lo bloqueará porque no lleva la firma de pago de Apple. Ve a
   Ajustes del Sistema > Privacidad y seguridad, baja hasta el final y pulsa «Abrir igualmente».
3. Acepta el permiso del micrófono. CH9 aparece arriba, en la barra de menús.

🇬🇧 ENGLISH
1. Drag CH9 to the Applications folder and open it.
2. The first time, macOS will block it because it does not carry Apple's paid signature. Go to
   System Settings > Privacy & Security, scroll to the bottom and click “Open Anyway”.
3. Allow microphone access. CH9 appears at the top, in the menu bar.

🇫🇷 FRANÇAIS
1. Glissez CH9 dans le dossier Applications et ouvrez-le.
2. La première fois, macOS le bloquera car il ne porte pas la signature payante d'Apple. Allez dans
   Réglages Système > Confidentialité et sécurité, descendez tout en bas et cliquez sur « Ouvrir quand même ».
3. Autorisez le micro. CH9 apparaît en haut, dans la barre des menus.

🇩🇪 DEUTSCH
1. Ziehe CH9 in den Ordner „Programme“ und öffne es.
2. Beim ersten Mal blockiert macOS die App, weil sie keine kostenpflichtige Apple-Signatur hat. Öffne
   Systemeinstellungen > Datenschutz & Sicherheit, scrolle ganz nach unten und klicke auf „Dennoch öffnen“.
3. Erlaube den Zugriff auf das Mikrofon. CH9 erscheint oben in der Menüleiste.

🇮🇹 ITALIANO
1. Trascina CH9 nella cartella Applicazioni e aprilo.
2. La prima volta macOS lo bloccherà perché non ha la firma a pagamento di Apple. Vai in
   Impostazioni di Sistema > Privacy e sicurezza, scorri fino in fondo e premi «Apri comunque».
3. Consenti l'uso del microfono. CH9 appare in alto, nella barra dei menu.
"""


def macos(trabajo, cache, salida, tripleta, plataformas, objetivo, minimo):
    from PIL import Image
    raiz = trabajo / "dmg"
    contents = raiz / "CH9.app/Contents"
    recursos = contents / "Resources"
    recursos.mkdir(parents=True)
    (contents / "MacOS").mkdir()
    with tarfile.open(bajar_python(tripleta, cache)) as t:
        t.extractall(trabajo, filter="data")
    lib = trabajo / "python/lib/python3.13"
    paquetes = recursos                 # sin otra carpeta: la imagen admite 8 niveles
    instalar(dependencias(plataformas, cache, True), paquetes)
    for f in paquetes.rglob("*.dll"):
        borrar(f)
    copiar_ch9(paquetes)
    licencias(paquetes, trabajo / "python", recursos / "licencias")
    compilar(paquetes)
    # La biblioteca estándar va en un .zip, que Python lee directamente: miles de ficheros menos.
    for s in SOBRA_PYTHON:
        borrar(lib / s)
    destino = recursos / "python/lib"
    (destino / "python3.13").mkdir(parents=True)
    shutil.move(lib / "lib-dynload", destino / "python3.13/lib-dynload")
    for f in (destino / "python3.13/lib-dynload").glob("_t[ke]*"):      # _tkinter, _test*
        borrar(f)
    shutil.copy(trabajo / "python/lib/libpython3.13.dylib", destino)
    compileall.compile_dir(lib, quiet=2, legacy=True, stripdir=str(lib), workers=2,
                           invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
    with zipfile.ZipFile(destino / "python313.zip", "w", zipfile.ZIP_STORED) as z:
        for f in sorted(lib.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts and (f.suffix == ".pyc" or f.suffix != ".py"):
                z.write(f, f.relative_to(lib))
    icono(Image.open(RAIZ / "ch9/web/icono.png").convert("RGBA"), recursos / "CH9.icns")
    permiso = {"es": "CH9 escucha la radio por la entrada de sonido.", "en": "CH9 listens to the radio through the sound input.",
               "fr": "CH9 écoute la radio par l'entrée son.", "de": "CH9 hört das Funkgerät über den Toneingang ab.",
               "it": "CH9 ascolta la radio dall'ingresso audio."}
    for idioma, texto in permiso.items():
        (recursos / f"{idioma}.lproj").mkdir()
        (recursos / f"{idioma}.lproj/InfoPlist.strings").write_text(
            f'"NSMicrophoneUsageDescription" = "{texto}";\n', encoding="utf-8")
    with open(contents / "Info.plist", "wb") as f:
        plistlib.dump({
            "CFBundleName": "CH9", "CFBundleDisplayName": "CH9", "CFBundleIdentifier": "local.ch9.monitor",
            "CFBundleExecutable": "CH9", "CFBundleIconFile": "CH9", "CFBundlePackageType": "APPL",
            "CFBundleShortVersionString": VERSION, "CFBundleVersion": VERSION, "CFBundleInfoDictionaryVersion": "6.0",
            "CFBundleDevelopmentRegion": "es", "CFBundleLocalizations": list(permiso),
            "LSMinimumSystemVersion": minimo, "LSUIElement": True, "LSAppNapIsDisabled": True,
            "NSHighResolutionCapable": True, "NSMicrophoneUsageDescription": permiso["es"]}, f)
    zig(AQUI / "macos.c", contents / "MacOS/CH9", objetivo)
    borrar(contents / "MacOS/CH9.dSYM")
    # Firma local, sin certificado: sin ella los Mac con chip de Apple no ejecutan nada.
    for f in sorted(recursos.rglob("*")):
        if f.is_file() and f.read_bytes()[:4] in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
            f.chmod(0o755)
            subprocess.run(["rcodesign", "sign", str(f)], check=True, capture_output=True)
    orden("rcodesign", "sign", raiz / "CH9.app", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (raiz / "ABRIR - OPEN ME.txt").write_text(ABRIR, encoding="utf-8-sig")
    doc = raiz / "README"
    doc.mkdir()
    documentos(doc)
    shutil.copytree(RAIZ / "ch9/web/banderas", doc / "ch9/web/banderas")
    (raiz / "Applications").symlink_to("/Applications")
    imagen = trabajo / "ch9.iso"
    iso(raiz, imagen)
    final = salida / f"CH9-{VERSION}-macOS-{'Apple-Silicon' if 'aarch64' in objetivo else 'Intel'}.dmg"
    borrar(final)
    orden("dmg", "dmg", imagen, final, stdout=subprocess.DEVNULL)
    return final


def icono(imagen, destino):
    """Un .icns es una lista de PNG con su tamaño."""
    import io
    partes = b""
    for tipo, n in ((b"ic11", 32), (b"ic12", 64), (b"ic07", 128), (b"ic08", 256), (b"ic09", 512)):
        b = io.BytesIO()
        imagen.resize((n, n), 1).save(b, "PNG")
        partes += tipo + (len(b.getvalue()) + 8).to_bytes(4, "big") + b.getvalue()
    destino.write_bytes(b"icns" + (len(partes) + 8).to_bytes(4, "big") + partes)


def iso(raiz, destino):
    """ISO 9660 con Rock Ridge (nombres largos, permisos y enlaces), que macOS monta igual que un .dmg propio."""
    import pycdlib
    disco = pycdlib.PyCdlib()
    disco.new(interchange_level=3, rock_ridge="1.09", vol_ident="CH9")
    rutas, n = {raiz: ""}, 0
    for f in sorted(raiz.rglob("*"), key=lambda p: (len(p.parts), p)):
        n += 1
        if f.is_dir() and not f.is_symlink() and len(f.relative_to(raiz).parts) > 7:
            raise SystemExit(f"Demasiadas carpetas anidadas para la imagen: {f}")
        corto = f"{rutas[f.parent]}/F{n:07d}"
        if f.is_symlink():
            disco.add_symlink(corto + ".;1", rr_symlink_name=f.name, rr_path=os.readlink(f))
        elif f.is_dir():
            rutas[f] = f"{rutas[f.parent]}/D{n:07d}"
            disco.add_directory(rutas[f], rr_name=f.name, file_mode=stat.S_IFDIR | 0o755)
        else:
            modo = 0o755 if f.stat().st_mode & 0o100 else 0o644
            disco.add_file(str(f), corto + ".;1", rr_name=f.name, file_mode=stat.S_IFREG | modo)
    disco.write(str(destino))
    disco.close()


def main():
    cual = sys.argv[1]
    salida = Path(sys.argv[2] if len(sys.argv) > 2 else "dist").resolve()
    cache, trabajo = salida / "cache", salida / f"trabajo-{cual}"
    borrar(trabajo)
    for c in (salida, cache, trabajo):
        c.mkdir(parents=True, exist_ok=True)
    final = (windows if cual == "windows" else macos)(trabajo, cache, salida, *DESTINOS[cual])
    print(f"{final} ({final.stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()

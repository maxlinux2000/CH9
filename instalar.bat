@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul || (echo Hace falta Python 3.11 o posterior, 64 bits: https://www.python.org/downloads/ & pause & exit /b 1)
py -3 -c "import sys,struct; sys.exit(not (sys.version_info[:2]>=(3,11) and struct.calcsize('P')==8))" || (echo Hace falta Python 3.11 o posterior, de 64 bits. & pause & exit /b 1)
set "DESTINO=%LOCALAPPDATA%\CH9-programa"
py -3 -m venv --clear "%DESTINO%" || goto error
"%DESTINO%\Scripts\python.exe" -m pip install --upgrade pip || goto error
"%DESTINO%\Scripts\python.exe" -m pip install . || goto error
"%DESTINO%\Scripts\ch9.exe" modelo || goto error
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\CH9.lnk'); $s.TargetPath=$env:DESTINO+'\Scripts\ch9.exe'; $s.Save()"
echo.
echo Listo. Abre CH9 desde el icono del escritorio.
pause
exit /b 0
:error
echo.
echo La instalacion ha fallado. Revisa el mensaje anterior.
pause
exit /b 1

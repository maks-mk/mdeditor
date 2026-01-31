@echo off
echo ==========================================
echo      Building MDEditor with Nuitka
echo ==========================================

REM Clean previous build
if exist dist rmdir /s /q dist
if exist *.build rmdir /s /q *.build
if exist *.dist rmdir /s /q *.dist
if exist *.onefile-build rmdir /s /q *.onefile-build

echo Starting compilation...

python -m nuitka --standalone --onefile ^
    --enable-plugin=pyside6 ^
    --windows-disable-console ^
    --include-qt-plugins=all ^
    --include-package-data=qtawesome ^
    --include-package-data=pygments ^
    --include-package=pygments.formatters ^
    --include-package=pygments.lexers ^
    --include-package=pygments.styles ^
    --include-package=markdown_it ^
    --include-package=mdurl ^
    --include-package=yaml ^
    --lto=no ^
    --jobs=4 ^
    --output-dir=dist ^
    --output-filename=MDEditor.exe ^
    main.py

if %errorlevel% equ 0 (
    echo.
    echo ==========================================
    echo      Build SUCCESSFUL!
    echo ==========================================
) else (
    echo.
    echo Build FAILED!
)
pause
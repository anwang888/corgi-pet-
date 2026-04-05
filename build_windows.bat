@echo off
chcp 65001 >nul
echo ========================================
echo   柯基桌面宠物 - Windows 构建脚本
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.8+
    echo 下载地址: https://www.python.org/downloads/
    echo 安装时勾选 "Add Python to PATH"
    pause
    exit /b 1
)

REM Check GTK3 Runtime
echo [1/5] 检查 GTK3 Runtime...
python -c "import gi; gi.require_version('Gtk', '3.0')" >nul 2>&1
if errorlevel 1 (
    echo [警告] 未检测到 GTK3 Runtime
    echo.
    echo 请先安装 GTK3 Runtime:
    echo   方法1: 从 MSYS2 安装
    echo    pacman -S mingw-w64-x86_64-gtk3 mingw-w64-x86_64-python3-gobject
    echo   方法2: 从 gvsbuild 下载预编译包
    echo    https://github.com/wingtk/gvsbuild/releases
    echo.
    echo 或者安装 PyGObject wheel:
    echo    pip install PyGObject
    echo.
    pause
    exit /b 1
)

REM Install dependencies
echo [2/5] 安装 Python 依赖...
pip install -r requirements.txt
if errorlevel 1 (
    echo [错误] 依赖安装失败
    pause
    exit /b 1
)

REM Install PyInstaller
echo [3/5] 安装 PyInstaller...
pip install pyinstaller
if errorlevel 1 (
    echo [错误] PyInstaller 安装失败
    pause
    exit /b 1
)

REM Clean old build
echo [4/5] 清理旧构建...
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build

REM Build
echo [5/5] 开始打包...
pyinstaller corgi_pet.spec
if errorlevel 1 (
    echo [错误] 打包失败
    pause
    exit /b 1
)

echo.
echo ========================================
echo   打包成功！
echo   输出文件: dist\corgi_pet.exe
echo ========================================
echo.
echo 双击 dist\corgi_pet.exe 即可运行
echo 可将 dist\corgi_pet.exe 复制到任意位置使用
echo.
pause

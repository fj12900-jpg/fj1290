@echo off
chcp 65001 >nul
echo ========================================
echo   网易云音乐下载器 - 一键打包工具
echo ========================================
echo.

REM 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到 Python，请先安装 Python 3.8 或更高版本
    echo 下载地址：https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/4] 检查 Python 环境...
python --version

echo.
echo [2/4] 安装依赖包...
pip install -r requirements.txt

echo.
echo [3/4] 安装 PyInstaller...
pip install pyinstaller

echo.
echo [4/4] 开始打包程序...
pyinstaller --onefile --windowed --name "网易云音乐下载器" --icon=NONE --add-data "README.md;." main.py

echo.
echo ========================================
echo   打包完成！
echo ========================================
echo.
echo 可执行文件位置：dist\网易云音乐下载器.exe
echo.
echo 您可以直接运行 dist 目录下的 exe 文件使用软件
echo 或者将整个 dist 文件夹复制到其他电脑使用
echo.
pause

@echo off

rem 设置环境变量
set FLASK_APP=backend/app.py
set FLASK_ENV=development

rem 检查Python是否安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Python未安装，请先安装Python 3.8+
    pause
    exit /b 1
)

rem 检查pip是否安装
pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo pip未安装，请先安装pip
    pause
    exit /b 1
)

rem 安装依赖
pip install -r requirements.txt

rem 启动应用
echo 启动项目进度督导系统...
python -m flask run --host=0.0.0.0 --port=5000

pause

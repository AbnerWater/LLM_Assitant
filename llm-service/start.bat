@echo off
REM CAE-LLM推理服务启动脚本 (Windows)

echo === CAE-LLM推理服务启动脚本 ===

REM 检查Python环境
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python 3.8+
    pause
    exit /b 1
)

REM 检查虚拟环境
if not exist "venv\" (
    echo 创建Python虚拟环境...
    python -m venv venv
)

REM 激活虚拟环境
echo 激活虚拟环境...
call venv\Scripts\activate.bat

REM 安装依赖
echo 安装Python依赖...
pip install -r requirements.txt

REM 检查配置文件
if not exist "config\default.yaml" (
    echo 错误: 未找到配置文件 config\default.yaml
    pause
    exit /b 1
)

REM 创建模型目录
if not exist "models\" mkdir models

REM 设置环境变量
set PYTHONPATH=%cd%
if "%ENVIRONMENT%"=="" set ENVIRONMENT=development

echo 配置信息:
echo - Python路径: %cd%\venv\Scripts\python.exe
echo - 工作目录: %cd%
echo - 环境: %ENVIRONMENT%

echo.
echo 正在启动LLM推理服务...
echo 服务将在 http://localhost:8000 启动
echo API文档: http://localhost:8000/docs
echo.
echo 按 Ctrl+C 停止服务
echo.

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
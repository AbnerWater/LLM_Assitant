@echo off
REM SVN智能提交助手安装脚本 (Windows)

echo === SVN智能提交助手安装脚本 ===

REM 检查Python环境
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python 3.8+
    pause
    exit /b 1
)

REM 获取当前目录
set SCRIPT_DIR=%~dp0
set SCRIPT_DIR=%SCRIPT_DIR:~0,-1%

echo 脚本目录: %SCRIPT_DIR%

REM 创建批处理启动脚本
set LAUNCHER_SCRIPT=%SCRIPT_DIR%\svn-commit-helper.bat

echo 创建启动脚本: %LAUNCHER_SCRIPT%

(
echo @echo off
echo REM SVN智能提交助手启动器
echo.
echo set SCRIPT_DIR=%SCRIPT_DIR%
echo cd /d "%%SCRIPT_DIR%%"
echo.
echo REM 检查虚拟环境
echo if not exist "venv\" ^(
echo     echo 创建Python虚拟环境...
echo     python -m venv venv
echo ^)
echo.
echo REM 激活虚拟环境
echo call venv\Scripts\activate.bat
echo.
echo REM 安装依赖
echo if not exist "venv\.deps_installed" ^(
echo     echo 安装依赖包...
echo     pip install requests PyYAML
echo     echo. ^> venv\.deps_installed
echo ^)
echo.
echo REM 运行脚本
echo python "%%SCRIPT_DIR%%\commit_helper.py" %%*
) > "%LAUNCHER_SCRIPT%"

echo ✅ 安装完成!
echo.
echo 使用方法:
echo   svn-commit-helper.bat              # 在SVN工作目录中运行
echo   svn-commit-helper.bat --help       # 查看帮助
echo   svn-commit-helper.bat --show-diff  # 显示详细变更
echo.
echo 配置文件: %SCRIPT_DIR%\config.yaml
echo.
echo 注意: 请确保LLM推理服务已启动 (默认地址: http://localhost:8000)
echo.
pause
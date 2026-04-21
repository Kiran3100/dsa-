@echo off
setlocal

:: Path variables
set ROOT_DIR=%~dp0
set VENV_DIR=%ROOT_DIR%venv
set REQUIREMENTS=%ROOT_DIR%requirements.txt

if not exist "%VENV_DIR%" (
    echo Creating Virtual Environment...
    python -m venv "%VENV_DIR%"
)

echo Activating Virtual Environment...
call "%VENV_DIR%\Scripts\activate.bat"

echo Installing Dependencies...
pip install -r "%REQUIREMENTS%"

echo Setting PYTHONPATH...
set PYTHONPATH=%ROOT_DIR%libs

echo Running Validation...
python "%ROOT_DIR%libs\common\engine\tests\validate_spark_setup.py"

endlocal

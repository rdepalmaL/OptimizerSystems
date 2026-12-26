@echo off
setlocal

cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Python nao encontrado no PATH.
    exit /b 1
)

echo Instalando/validando dependencias...
python -m pip install -r requirements.txt
if errorlevel 1 exit /b 1

echo Gerando executavel...
python -m PyInstaller --clean --noconfirm "%~dp0OptimizerSystems.spec" --workpath "%~dp0build" --distpath "%~dp0dist"
if errorlevel 1 exit /b 1

echo.
echo Executavel gerado em "%~dp0dist\OptimizerSystems\OptimizerSystems.exe"
endlocal

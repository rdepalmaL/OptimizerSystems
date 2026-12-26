@echo off
title Verificar Integridade do Sistema com SFC

echo Verificando arquivos corrompidos no Windows...
sfc /scannow

echo Iniciando reparo da imagem do Windows...
DISM /Online /Cleanup-Image /RestoreHealth

echo Verificacao concluida!
pause

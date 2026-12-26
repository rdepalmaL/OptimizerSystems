@echo off
title  Limpeza Completa do Sistema

echo Limpando arquivos temporarios...
del /s /f /q %temp%\*
del /s /f /q C:\Windows\Temp\*
del /s /f /q %SystemRoot%\Prefetch\*

echo Limpando cache de miniaturas...
del /f /s /q "%LocalAppData%\Microsoft\Windows\Explorer\thumbcache_*.db"

echo Limpando arquivos recentes e logs de erros...
del /f /s /q "%AppData%\Microsoft\Windows\Recent\*"
del /f /s /q "C:\Windows\Logs\CBS\*.log"

echo Executando limpeza do disco (modo silencioso)...
cleanmgr /sagerun:1

echo Limpeza finalizada com sucesso!
pause

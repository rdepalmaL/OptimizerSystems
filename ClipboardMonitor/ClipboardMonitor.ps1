# ClipboardMonitor.ps1
# Monitor de acessos ao clipboard usando eventos do Windows Defender
# Compatível com PowerShell 7+

Write-Host "=== Monitor de Clipboard Iniciado ==="
Write-Host "Pressione CTRL + C para parar.`n"

while ($true) {

    # Captura eventos recentes do Windows Defender relacionados ao clipboard
    $events = Get-WinEvent -LogName "Microsoft-Windows-Windows Defender/Operational" -MaxEvents 20 |
        Where-Object { $_.Id -in 1121,1125 }

    foreach ($ev in $events) {
        Write-Host "`n=== ACESSO AO CLIPBOARD DETECTADO ==="
        Write-Host "Hora: $($ev.TimeCreated)"
        Write-Host "Evento: $($ev.Id)"
        Write-Host "Detalhes:"
        Write-Host $ev.Message
    }

    Start-Sleep -Seconds 2
}
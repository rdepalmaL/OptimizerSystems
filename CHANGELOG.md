# Changelog

## [Unreleased] — 2026-12-04

### Alterado

- Adicionado dashboard de Monitor de Clipboard com PID, caminho executável,
  popup, logging e identificação de pacotes UWP.
- Backups manuais passaram a registrar valores reais de configuração; ajustes
  de memória virtual agora criam backup antes da alteração.
- Diagnósticos de armazenamento passaram a respeitar a unidade do sistema.
- Timers da tela de monitoramento são cancelados no encerramento e o CI deixou
  de ignorar falhas na instalação de dependências.
- Operações de interface passaram a compartilhar um executor controlado,
  encerrado junto com a aplicação.
- Logs em arquivo passaram a usar JSON Lines e dependências de runtime foram
  fixadas para builds reproduzíveis.

## [1.1.0.0] — 2026-11-12

### Alterado

- Projeto oficialmente focado na versão Windows.
- Ajustes legados de cache de CPU foram removidos da interface e da API de alteração do Registro.
- A tela de memória agora oferece diagnóstico somente leitura de RAM, cache L2 e cache L3.
- O executável principal deixou de exigir elevação UAC durante a inicialização.
- A manutenção segura passou a tratar ferramentas opcionais ausentes sem interromper todas as etapas.
- Perfis de jogos passaram a reconhecer mais variantes de processos.
- Backups do Registro ganharam validação estrutural, versionamento e checksum.
- O componente `EmptyStandbyList.exe` passou a ser verificado por SHA-256 antes da execução.
- O instalador verifica o .NET SDK e tenta instalá-lo pela distribuição oficial da Microsoft quando necessário.
- Adicionado build Android opcional via `mobile/build.ps1`, embora o produto distribuído agora seja somente Windows.

### Corrigido

- Serviços do Windows Update não são mais iniciados caso já estivessem parados antes da limpeza.
- A rotina de limpeza não falha integralmente quando `dotnet`, `cleanmgr` ou outra ferramenta opcional não está disponível.
- O ajuste histórico de cache não converte mais valores de KB para bytes.

### Validação

- 17 testes automatizados aprovados.
- Compilação Python validada.
- Executável PyInstaller regenerado.


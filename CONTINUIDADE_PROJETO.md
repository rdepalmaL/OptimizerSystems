# Continuidade do OptimizerSystems

Atualizado em: 2026-12-24

## Retomada em 24/12/2026 — versão desktop atual

### Correções importantes

- Corrigido o `KeyError: 'memory'` no dashboard: o monitor fornece RAM como
  `ram`, enquanto a interface usava `memory`.
- O instalador passou a perguntar antes de baixar o .NET SDK.
- Adicionado método alternativo via `winget` para instalar o .NET SDK 10 quando
  a instalação direta falha.
- O pré-diagnóstico procura o .NET também nos diretórios padrão, além do PATH.
- Saídas do DISM/SFC passaram a ser lidas em CP850, corrigindo textos como
  `Opera‡Æo` e `conclu¡da`.
- Pastas temporárias inexistentes, como `C:\Windows\Temp`, são ignoradas sem
  abrir erro; a pasta do usuário continua sendo detectada normalmente.

### Recursos de interface adicionados

- Aba Memória e recuperação com rolagem vertical.
- Resultados extensos de armazenamento em janela rolável.
- Barra de progresso indeterminada no rodapé durante operações.
- Menu `Exibição` com tema claro, escuro ou do sistema.
- Escala de fonte persistente: 90%, 100%, 115% e 130%.
- Perfis de uso persistentes: Equilibrado, Jogos, Trabalho e Economia de
  energia. Os perfis são conservadores e não aplicam alterações perigosas
  automaticamente.
- Central de Saúde no dashboard, com pontuação de 0 a 100 e recomendações
  explicáveis baseadas em CPU, memória e disco.
- Histórico recente de médias de CPU, memória e disco na aba Monitor.

### Validação e artefatos atuais

- 28 testes automatizados aprovados.
- Sintaxe dos módulos alterados validada com `py_compile`.
- Executável compilado em:
  `dist\OptimizerSystems\OptimizerSystems.exe`
- Instalador compilado em:
  `dist\OptimizerSystems-1.1.0.0-Setup.exe`
- O instalador inclui a correção do dashboard, rolagem, menu Exibição,
  perfis, Central de Saúde, histórico, correções de encoding e fallback do
  .NET SDK.

### Próxima fase recomendada

1. Classificar itens de inicialização por impacto, fabricante, caminho e
   assinatura digital, sempre com backup antes de desativar.
2. Persistir histórico de desempenho em arquivo leve, com gráficos e limite de
   retenção configurável.
3. Criar manutenção agendada opcional, com confirmação e relatório.
4. Adicionar verificação de atualização do aplicativo com changelog e
   confirmação do usuário.
5. Criar testes visuais/funcionais em VM Windows limpa e considerar assinatura
   digital do executável e instalador.

## Estado atual

O projeto foi analisado e refatorado mantendo o foco em manutenção consciente,
diagnóstico e monitoramento do Windows.

### Monitor de Clipboard

Implementado:

- Aba Monitor de Clipboard na interface principal.
- Monitoramento em segundo plano das alterações do clipboard.
- Identificação de PID, nome do processo, caminho executável e janela.
- Identificação de identidade/pacote UWP quando fornecida pelo Windows.
- Dashboard com histórico dos eventos da sessão.
- Popup visual por evento.
- Logging estruturado do evento.
- Conteúdo bruto do clipboard não é persistido por privacidade.

Arquivos principais:

- core/clipboard_monitor.py
- gui/frames/clipboard_frame.py
- gui/app.py
- gui/i18n.py

## Refatorações aplicadas

- Criado utils/task_runner.py com executor compartilhado para tarefas
  bloqueantes da interface.
- Telas de diagnóstico, memória, armazenamento, GPU e inicialização passaram a
  usar o executor compartilhado.
- Executor encerrado junto com a aplicação.
- Timers da tela de monitoramento são cancelados no encerramento.
- Backups manuais passaram a registrar valores reais do Registro.
- Alterações de memória virtual criam backup antes da execução.
- Diagnósticos de armazenamento respeitam SystemDrive, sem depender de C:.
- Logs em arquivo passaram para JSON Lines.
- Dependências de runtime fixadas em requirements.txt.
- CI deixou de ignorar falhas de instalação e passou a validar compilação Python.

## Validação concluída

- 22 testes automatizados aprovados.
- Compilação de core, gui, main.py e preflight.py aprovada.
- Importação dos novos módulos aprovada.
- Formato JSON dos logs validado.

Comando usado para validar em ambiente com restrição de temporários:

    python -m pytest -q --basetemp=F:\OptimizerSystems\.pytest-release
    python -m compileall -q core gui main.py preflight.py

## Próxima retomada recomendada

1. Executar revisão visual do aplicativo no Windows.
2. Validar o Monitor de Clipboard com Notepad, navegador, WhatsApp e Widgets.
3. Confirmar PID/caminho para processos UWP em diferentes versões do Windows.
4. Validar ações administrativas em usuário padrão e administrador.
5. Executar testes em VM Windows limpa.
6. Revisar e corrigir eventuais alertas do Ruff no CI.
7. Gerar e testar o instalador PyInstaller.
8. Preparar assinatura digital do executável e instalador quando houver
   certificado disponível.

## Retomada concluída em 04/12/2026 — APK Android

- JDK 17 confirmado em `C:\Program Files\Eclipse Adoptium\jdk-17.0.21.10002-hotspot`.
- Android CLI instalado via winget.
- Android SDK Platform 35 e Build Tools 35.0.0 instalados em `F:\Android`.
- `mobile/build.ps1` atualizado para usar Gradle 8.11.1, exigido pelo Android
  Gradle Plugin utilizado no projeto.
- APK debug compilado com sucesso:
  `mobile/app/build/outputs/apk/debug/app-debug.apk`.
- Tamanho confirmado: 14.184 bytes.

### Pendências Android restantes

- Instalar o APK em um dispositivo ou emulador para validação visual e funcional.
- Validar a interface em diferentes tamanhos de tela.
- Configurar keystore privada antes de gerar uma versão release distribuível.
- O build emitiu apenas um alerta de incompatibilidade entre versões de XML do
  SDK e das ferramentas; não impediu a compilação.

## Observações

- O arquivo ClipboardMonitor/ClipboardMonitor.ps1 é o monitor legado baseado
  em eventos do Defender; a funcionalidade oficial agora está integrada ao
  aplicativo Python.
- O conteúdo do clipboard não deve ser adicionado aos logs sem uma decisão
  explícita de privacidade.
- Testes reais de UWP, Registro, DISM, SFC e permissões ainda precisam ser
  executados em Windows/VM; os testes atuais são automatizados e unitários.

## Retomada em 04/12/2026 — módulo mobile

Foi iniciada a primeira etapa de modernização do projeto Android:

- Interface movida para `mobile/app/src/main/res/layout/activity_main.xml`.
- Textos movidos para `mobile/app/src/main/res/values/strings.xml`.
- Cores separadas em `mobile/app/src/main/res/values/colors.xml`.
- Tela principal passou a usar rolagem, cartões de métricas e recursos XML.
- Ícone próprio adicionado em `mobile/app/src/main/res/drawable/ic_app.xml`.
- Configuração inicial de build `release` adicionada em `mobile/app/build.gradle`.
- `mobile/app/proguard-rules.pro` criado.
- README mobile atualizado.
- XMLs novos validados com sucesso.

### Bloqueio atual

A compilação do APK foi tentada, mas o ambiente não possuía Java/JDK configurado:
`JAVA_HOME` ausente e nenhum comando `java` no PATH.

O JDK 17 Eclipse Temurin foi instalado com sucesso via winget.

Depois foi iniciada a instalação do Android Studio. A primeira tentativa foi
interrompida para usar o caminho solicitado `F:\AndroidStudio`. O winget passou a
reportar que o Android Studio já está instalado, e os caminhos verificados foram:

- `C:\Program Files\Android\Android Studio` — existe;
- `F:\AndroidStudio` — existe, mas ainda não foi confirmado se contém uma
  instalação completa.

### Próxima ação ao retomar

1. Inspecionar `F:\AndroidStudio` e confirmar onde está o executável/SDK.
2. Configurar `JAVA_HOME` para o JDK 17.
3. Configurar `ANDROID_HOME`/`ANDROID_SDK_ROOT` se necessário.
4. Confirmar Android SDK Platform 35 e Build Tools instalados.
5. Executar `mobile\build.ps1` e gerar o APK debug.
6. Corrigir eventuais erros de compilação e validar o APK.

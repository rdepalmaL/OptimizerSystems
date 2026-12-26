# OptimizerSystems

Aplicativo desktop para Windows com interface CustomTkinter, monitoramento de recursos e rotinas de manutencao conscientes.

## Requisitos

- Windows
- Python 3.10 ou superior
- Permissao de administrador para alteracoes em Registro, DEP, memoria virtual, limpeza de pastas do sistema e otimizacao de disco

Instalacao das dependencias:

```powershell
pip install -r requirements.txt
```

Execucao:

```powershell
python .\OptimizerSystems.py
```

O arquivo `OptimizerSystems.py` e o executavel gerado por PyInstaller usam a interface principal do projeto.

## O que o app faz

- Exibe CPU, memoria, disco do sistema e taxas de rede em tempo real.
- Audita alterações do clipboard em tempo real, mostrando PID, caminho do
  executável, janela proprietária e identidade UWP quando o Windows fornece
  esses dados. O conteúdo do clipboard não é persistido.
- Oferece uma ação manual e confirmada para liberar listas de memória standby usando `EmptyStandbyList.exe`.
- Executa um diagnostico de configuracoes e de espaco recuperavel antes de qualquer alteracao.
- Oferece temas claro, escuro e do sistema, com preferencia persistente.
- Oferece interface em Portugues (Brasil) e Ingles (Estados Unidos), com troca imediata.
- Limpa TEMP do sistema, TEMP do usuario e caches de navegadores detectados; Prefetch nao e removido.
- Mantem a manutencao em massa restrita a arquivos temporarios aprovados. Ela nao altera Registro, DEP, inicializacao nem memoria virtual.
- Permite, com confirmação explícita, diagnosticar memória, ajustar memória virtual, otimizar a unidade do sistema, configurar DEP como `OptIn` e ajustar o atraso de menus do usuário atual.
- Lista e desativa itens de inicializacao, criando backup antes da alteracao.
- Detecta GPUs NVIDIA/AMD e oferece ajustes especificos somente para adaptadores do fabricante detectado, com backup previo do Registro.
- O instalador verifica o .NET SDK e tenta baixá-lo diretamente da Microsoft quando ele não está disponível. Se a rede bloquear o download, o aplicativo continua instalável e apenas a limpeza do cache NuGet fica indisponível. O SDK é usado porque a rotina chama `dotnet nuget locals`.
- O executável auxiliar de memória é validado por SHA-256 antes da execução.
- Na inicialização, o aplicativo verifica Windows, dependências, comandos do sistema,
  memória, espaço livre, privilégios e o executável auxiliar. Falhas obrigatórias
  impedem a abertura com um relatório; recursos opcionais ausentes aparecem como aviso.

## Arquitetura atual

O código é separado em três camadas: core concentra operações Windows
testáveis, gui contém apenas a composição da interface e utils concentra
persistência, logging e helpers. Operações longas passam pelo executor
compartilhado de tarefas e retornam à thread da interface por callbacks
controlados. O monitor de clipboard usa o
contador nativo de alterações do Windows, resolve o processo proprietário e
registra somente metadados de auditoria.

As rotinas de armazenamento usam a unidade definida por SystemDrive; não há
mais dependência fixa de C:\ para diagnósticos.

O arquivo de log principal usa JSON Lines, permitindo auditoria local e
importação futura em ferramentas de análise. O conteúdo do clipboard nunca é
persistido.

## Seguranca

Antes de alterar valores de Registro nas rotinas principais, o aplicativo salva historico de backup em `Documentos\OptimizerSystems\registry_backups.json` e registra eventos em `Documentos\LogsOptimizerSystems\OptimizerSystems.log`, com fallback automatico para uma pasta local gravavel se o caminho de Documentos nao puder ser criado. A gravacao do historico e atomica para reduzir o risco de corromper os backups.

Operacoes longas rodam em segundo plano para evitar travamento da interface. Acoes administrativas ficam separadas de manutencao segura, requerem confirmacao e exibem falhas de permissao de forma clara.

## Empacotamento

Para gerar um executavel com PyInstaller:

```powershell
pyinstaller .\OptimizerSystems.spec
```

Depois de alterar o codigo, gere o executavel novamente para manter `dist\OptimizerSystems\OptimizerSystems.exe` atualizado.

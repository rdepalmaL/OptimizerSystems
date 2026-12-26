# OptimizerSystems 1.1.0.0

## Resumo

Esta versão consolida o OptimizerSystems como uma ferramenta de diagnóstico e manutenção consciente para Windows. Ajustes genéricos e legados de cache foram removidos e substituídos por diagnósticos somente leitura.

## Destaques

- Diagnóstico de memória física e caches informados pelo Windows.
- Manutenção segura com execução parcial e relatório por etapa.
- Restauração mais confiável dos serviços do Windows Update.
- Backups do Registro protegidos por validação e checksum.
- Verificação de integridade do `EmptyStandbyList.exe`.
- Instalação automática opcional do .NET SDK pelo instalador.
- Executável atualizado em `dist\OptimizerSystems\OptimizerSystems.exe`.

## Testes recomendados

Antes da distribuição, validar em uma VM Windows e depois em uma máquina real:

1. instalar sem .NET SDK;
2. testar com internet indisponível;
3. executar como usuário padrão;
4. executar como administrador;
5. criar e restaurar backup do Registro;
6. testar limpeza do cache do Windows Update;
7. executar SFC/DISM;
8. validar GPU e perfis de jogos.

## Instalação

Use o instalador gerado pelo Inno Setup. O instalador requer privilégios administrativos para instalar o aplicativo e componentes auxiliares.


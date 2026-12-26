#define MyAppName "OptimizerSystems"
#define MyAppVersion "1.1.0.0"
#define MyAppPublisher "OptimizerSystems"
#define MyAppExeName "OptimizerSystems.exe"

[Setup]
AppId={{B5E8E3C7-2F28-4F8A-9F5A-8F3F3E5A1000}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\OptimizerSystems
DefaultGroupName={#MyAppName}
OutputDir=..\dist
OutputBaseFilename=OptimizerSystems-{#MyAppVersion}-Setup
SetupIconFile=..\Imagens\app_icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
VersionInfoVersion={#MyAppVersion}
VersionInfoProductVersion={#MyAppVersion}
VersionInfoDescription=OptimizerSystems Windows maintenance tool
VersionInfoProductName={#MyAppName}
Uninstallable=yes

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na Área de Trabalho"; GroupDescription: "Atalhos adicionais:"; Flags: unchecked

[Files]
Source: "..\dist\OptimizerSystems\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "..\ArquivosOtimizacao\EmptyStandbyList.exe"; DestDir: "{sys}"
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion isreadme
Source: "..\POLITICA_PRIVACIDADE.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Executar o {#MyAppName}"; Flags: shellexec nowait postinstall skipifsilent

[Code]
const
  DotNetSdkUrl = 'https://aka.ms/dotnet-sdk-win-x64.exe';

function HasDotNetSdk(): Boolean;
var
  ResultCode: Integer;
begin
  Result := Exec(ExpandConstant('{cmd}'), '/C dotnet --version > nul 2>&1', '',
    SW_HIDE, ewWaitUntilTerminated, ResultCode) and (ResultCode = 0);
end;

function InstallDotNetViaWinget(): Boolean;
var
  ResultCode: Integer;
begin
  Result := False;
  if MsgBox(
    'A instalação direta do .NET SDK falhou.' + #13#10 +
    'Deseja tentar uma instalação alternativa pelo Windows Package Manager (winget)?',
    mbConfirmation, MB_YESNO) <> IDYES then
    exit;

  WizardForm.StatusLabel.Caption := 'Instalando o .NET SDK pelo winget...';
  Result := Exec(ExpandConstant('{cmd}'),
    '/C winget install --id Microsoft.DotNet.SDK.10 --exact --silent ' +
    '--accept-package-agreements --accept-source-agreements',
    '', SW_SHOW, ewWaitUntilTerminated, ResultCode) and
    (ResultCode = 0) and HasDotNetSdk();
end;

procedure InstallDotNetSdk;
var
  InstallerFile: String;
  ResultCode: Integer;
  Attempt: Integer;
  Downloaded: Boolean;
begin
  if HasDotNetSdk() then
    exit;

  if MsgBox(
    'O .NET SDK não foi encontrado. Deseja baixá-lo e instalá-lo agora?' + #13#10 +
    'Essa etapa requer conexão com a internet e autorização do Windows.',
    mbConfirmation, MB_YESNO) <> IDYES then begin
    MsgBox('O OptimizerSystems será instalado normalmente, mas a limpeza do cache NuGet ficará indisponível.',
      mbInformation, MB_OK);
    exit;
  end;

  InstallerFile := ExpandConstant('{tmp}\dotnet-sdk-win-x64.exe');
  Downloaded := False;
  for Attempt := 1 to 2 do begin
    WizardForm.StatusLabel.Caption := 'Baixando o .NET SDK da Microsoft (tentativa ' + IntToStr(Attempt) + ')...';
    DeleteFile(InstallerFile);
    try
      DownloadTemporaryFile(DotNetSdkUrl, 'dotnet-sdk-win-x64.exe', '', nil);
      { Evita executar uma página de erro ou download truncado como instalador. }
      if FileExists(InstallerFile) then begin
        Downloaded := True;
        break;
      end;
    except
      Downloaded := False;
    end;
  end;

  if not Downloaded then begin
    MsgBox('Não foi possível obter um instalador válido do .NET SDK. A instalação continuará normalmente, mas a limpeza do cache NuGet ficará indisponível.', mbInformation, MB_OK);
    exit;
  end;

  WizardForm.StatusLabel.Caption := 'Instalando o .NET SDK...';
  if not Exec(InstallerFile, '/install /quiet /norestart', '', SW_HIDE,
    ewWaitUntilTerminated, ResultCode) or ((ResultCode <> 0) and (ResultCode <> 3010)) then begin
    if InstallDotNetViaWinget() then
      exit;
    MsgBox('O .NET SDK não pôde ser instalado (código ' + IntToStr(ResultCode) + '). A instalação continuará normalmente, mas a limpeza do cache NuGet ficará indisponível.', mbInformation, MB_OK);
    exit;
  end;

  if (ResultCode = 3010) then
    MsgBox('O .NET SDK foi instalado, mas o Windows solicitou reinicialização para concluir a configuração.', mbInformation, MB_OK)
  else if not HasDotNetSdk() then
    MsgBox('O instalador do .NET terminou, mas o comando dotnet ainda não está disponível. Reinicie o Windows e tente novamente.', mbInformation, MB_OK);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    InstallDotNetSdk();
end;

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

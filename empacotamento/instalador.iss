; Instalador do Bússola PDV para Windows — Inno Setup 6.
;
; Gera um único `BussolaPDV-<versão>-setup.exe` que instala a pasta produzida
; pelo PyInstaller (dist\BussolaPDV), cria atalhos e registra a desinstalação em
; "Aplicativos instalados". Para instalação corporativa via Windows Installer
; (.msi), veja `empacotamento\instalador.wxs` (WiX Toolset v5).
;
; Compilar:
;   ISCC.exe /DAppVersion=0.16.0 empacotamento\instalador.iss
;
; IMPORTANTE: mantenha este arquivo salvo em UTF-8 com BOM para que o Inno
; Setup 6 exiba corretamente todos os acentos em português do Brasil.
;
; Decisões:
;  * Instalação por usuário por padrão (PrivilegesRequired=lowest): não pede
;    senha de administrador, o que é a realidade de balcão de loja. O usuário
;    pode optar por "todos os usuários" no diálogo inicial
;    (PrivilegesRequiredOverridesAllowed=dialog), e `{autopf}` se adapta
;    automaticamente (%LOCALAPPDATA%\Programs vs C:\Program Files).
;  * A pasta do programa é ESCOLHIDA na tela "Selecionar pasta de destino"
;    (DisableDirPage=no), permitindo instalar em outra unidade (ex.: D:\).
;  * Os dados NUNCA ficam na pasta do programa: ficam em %LOCALAPPDATA%\BussolaPDV
;    (ou na pasta escolhida no primeiro uso). A desinstalação não apaga a base.
;  * Sem tarefa agendada, sem serviço, sem acesso à rede: o app é offline.

#ifndef AppVersion
  #define AppVersion "0.16.0"
#endif
#define AppName "Bússola Sistema PDV"
#define AppShortName "BussolaPDV"
#define AppPublisher "Bússola Sistema PDV Open Source"
#define AppUrl "https://github.com/davidcreator/bussolapdv"
#define AppExe "BussolaPDV.exe"
#define AppConsoleExe "BussolaPDV-console.exe"

[Setup]
AppId={{5C0F1F6B-5B72-4E32-9F5E-6C31D0A4B701}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppUrl}
AppSupportURL={#AppUrl}/issues
AppUpdatesURL={#AppUrl}/releases
VersionInfoVersion={#AppVersion}
VersionInfoCompany={#AppPublisher}
VersionInfoDescription=Instalador do {#AppName}
VersionInfoCopyright=GPL-2.0-or-later
; `{autopf}` resolve para `%LOCALAPPDATA%\Programs` no modo por usuário e para
; `C:\Program Files` quando o usuário escolhe instalar para todos os usuários.
DefaultDirName={autopf}\{#AppShortName}
; Escolher onde o PROGRAMA fica é decisão de quem instala (outra unidade, por
; exemplo). Onde ficam os DADOS é escolhido no primeiro uso do app — e é lá que
; ficam base, cópias, relatórios e logs.
DisableDirPage=no
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
CloseApplications=yes
CloseApplicationsFilter=*.exe,*.dll
RestartApplications=no
OutputDir=..\dist\instalador
OutputBaseFilename={#AppShortName}-{#AppVersion}-setup
SetupIconFile=bussola.ico
UninstallDisplayIcon={app}\{#AppExe}
; Logo oficial no assistente de instalação (gerados por gerar_icone.py; o Inno
; exige BMP, então são imagens com fundo branco e o logo centralizado).
WizardImageFile=instalador_lateral.bmp
WizardSmallImageFile=instalador_pequeno.bmp
UninstallDisplayName={#AppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\LICENSE
InfoBeforeFile=AVISO.txt
; Sem assinatura digital: o SmartScreen vai avisar no primeiro uso. Ver docs.

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na &Área de Trabalho"; GroupDescription: "Atalhos:"

[Dirs]
; Garante que a pasta padrão de dados exista para o atalho do Menu Iniciar,
; mas NUNCA a remove na desinstalação.
Name: "{localappdata}\{#AppShortName}"; Flags: uninsneveruninstall

[Files]
Source: "..\dist\{#AppShortName}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "AVISO.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "LEIA-ME.txt"; DestDir: "{app}"; Flags: ignoreversion
; Ferramenta de backup que NÃO depende do programa (só biblioteca padrão do
; Python): é o caminho quando o aplicativo não abre. Ver docs/BACKUP.md.
Source: "..\ferramentas\backup_externo.py"; DestDir: "{app}\Backup"; Flags: ignoreversion
Source: "..\ferramentas\backup_externo.bat"; DestDir: "{app}\Backup"; Flags: ignoreversion
Source: "..\docs\BACKUP.md"; DestDir: "{app}\Backup"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; Comment: "Abrir o PDV"
Name: "{group}\{#AppName} (Diagnóstico)"; Filename: "{app}\{#AppConsoleExe}"; Comment: "Abrir com console para diagnóstico de erros"
Name: "{group}\Pasta de dados (banco e cópias)"; Filename: "explorer.exe"; Parameters: """{localappdata}\{#AppShortName}"""; Comment: "Abrir pasta onde ficam o banco SQLite e os backups"
Name: "{group}\Desinstalar {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Abrir o {#AppName} agora"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Nada da base do usuário é apagado aqui de propósito. Ver "Desinstalação" no
; docs/INSTALACAO_WINDOWS.md: a cópia de segurança é responsabilidade da loja.

[Code]
// Aviso honesto na primeira tela: o programa não é fiscal e não está homologado.
procedure InitializeWizard();
begin
  WizardForm.WelcomeLabel2.Caption :=
    'Este assistente instala o Bússola Sistema PDV (versão {#AppVersion}).' + #13#10 + #13#10 +
    'O programa é offline, não emite documento fiscal e está em fase beta (controle interno): ' +
    'não use como único sistema de uma loja em operação.' + #13#10 + #13#10 +
    'A base de dados fica em %LOCALAPPDATA%\BussolaPDV (ou na pasta escolhida ' +
    'no primeiro uso) e sobrevive à desinstalação.';
end;

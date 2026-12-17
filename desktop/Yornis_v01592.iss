#define MyAppName "YOM DENTAL"
#define MyAppVersion "0.16.10"
#define MyAppExeName "YOM DENTAL.exe"
#define MyAppPublisher "Yomira Salgado Martínez"
#define MyAppURL "https://yomismtz.github.io/Investigacio-analisis-cefalometricos/"
#define MyAppSupportURL "https://github.com/yomismtz/Investigacio-analisis-cefalometricos/issues"
#define MyAppUpdatesURL "https://github.com/yomismtz/Investigacio-analisis-cefalometricos/releases/latest"

[Setup]
ShowLanguageDialog=yes
AppId={{9EBE24F2-1F99-49D3-9D08-1DAB4A5E0168}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppSupportURL}
AppUpdatesURL={#MyAppUpdatesURL}
DefaultDirName={localappdata}\\Programs\\YOM DENTAL
DefaultGroupName=YOM Dental
DisableProgramGroupPage=yes
OutputDir=..\\dist-installer-yom-dental
OutputBaseFilename=YOM_Dental_Cefalometria_Setup_v0.16.10
SetupIconFile=assets\\yom_dental.ico
UninstallDisplayName={#MyAppName} {#MyAppVersion}
UninstallDisplayIcon={app}\\{#MyAppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
CloseApplications=yes
RestartApplications=no
SetupLogging=yes
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription=YOM DENTAL · Análisis clínico sin conexión
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}
VersionInfoVersion=0.16.10
VersionInfoCopyright=© 2026 Yomira Salgado Martínez

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\\Spanish.isl"

[Files]
Source: "..\\dist\\YOM DENTAL\\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\\YOM DENTAL"; Filename: "{app}\\{#MyAppExeName}"
Name: "{autodesktop}\\YOM DENTAL"; Filename: "{app}\\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Run]
Filename: "{app}\\{#MyAppExeName}"; Description: "{cm:LaunchProgram,YOM Dental}"; Flags: nowait postinstall skipifsilent

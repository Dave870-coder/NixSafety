; NixSafety Windows Installer (Inno Setup)
; Build with ISCC.exe installer\NixSafetyInstaller.iss

#define MyAppName "NixSafety Desktop"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "NixSafety"
#define MyAppExeName "NixSafetyDesktop.exe"

[Setup]
AppId={{C531D31A-8EAA-4D37-AB0D-B4D94C63A2E7}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\NixSafety
DefaultGroupName=NixSafety
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=NixSafetyDesktopInstaller
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupLogging=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "..\dist\NixSafetyDesktop.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\NixSafety Desktop"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall NixSafety Desktop"; Filename: "{uninstallexe}"
Name: "{autodesktop}\NixSafety Desktop"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional icons:"; Flags: unchecked

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch NixSafety Desktop"; Flags: nowait postinstall skipifsilent


#define MyAppName "Image to JPG Converter"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Standalone Image Tools"
#define MyAppExeName "ImageToJPG.exe"

[Setup]
AppId={{A6D24B7D-8F61-4E8B-9DA5-39C7E9E90D10}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Image to JPG Converter
DefaultGroupName={#MyAppName}
OutputDir=..\dist
OutputBaseFilename=ImageToJPG-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
UninstallDisplayIcon={app}\{#MyAppExeName}

[Files]
Source: "..\dist\ImageToJPG.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent

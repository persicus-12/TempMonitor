#ifndef AppVersion
  #define AppVersion "1.3.0"
#endif
[Setup]
AppId={{F2B8832A-F11E-4BC1-9CE6-BE0A14CE8242}
AppName=TempMonitor
AppVersion={#AppVersion}
DefaultDirName={autopf}\TempMonitor
DefaultGroupName=TempMonitor
DisableProgramGroupPage=yes
OutputDir=release
OutputBaseFilename=TempMonitor-Setup-{#AppVersion}-x64
SetupIconFile=assets\TempMonitor.ico
UninstallDisplayIcon={app}\TempMonitor.exe
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
AppMutex=TempTrayMonitorMutex

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "dist\TempMonitor\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\TempMonitor"; Filename: "{app}\TempMonitor.exe"
Name: "{autodesktop}\TempMonitor"; Filename: "{app}\TempMonitor.exe"; Tasks: desktopicon

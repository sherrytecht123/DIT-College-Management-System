#define MyAppName "National College of Science and Technology - College Management System"
#define MyAppExeName "NationalCollegeManagement.exe"
#define MyAppPublisher "National College of Science and Technology"
#define MyAppVersion "1.0.0"

[Setup]
AppId={{3D6B45A7-AC42-45F5-B02A-92F8428803E2}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\National College Management System
DefaultGroupName=National College Management System
DisableProgramGroupPage=yes
OutputDir=Output
OutputBaseFilename=NCST_Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: checkedonce

[Files]
Source: "..\dist\NationalCollegeManagement\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: ".env,__pycache__\*,*.pyc,venv\*,backups\*,*.dump,*.sql"
Source: "..\staticfiles\*"; DestDir: "{app}\staticfiles"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\static\*"; DestDir: "{app}\static"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\templates\*"; DestDir: "{app}\templates"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\.env.example"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\INSTALL_AFTER_SETUP.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\run_app.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\run_migrations.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\create_admin.bat"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\National College Management System"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{group}\Run Migrations"; Filename: "{app}\run_migrations.bat"; WorkingDir: "{app}"
Name: "{group}\Create Admin User"; Filename: "{app}\create_admin.bat"; WorkingDir: "{app}"
Name: "{autodesktop}\National College Management System"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\INSTALL_AFTER_SETUP.md"; Description: "Open setup instructions"; Flags: postinstall shellexec skipifsilent

[Code]
function WebView2RuntimeFound: Boolean;
var
  Version: String;
begin
  Result :=
    RegQueryStringValue(HKCU, 'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Version) or
    RegQueryStringValue(HKLM, 'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Version) or
    RegQueryStringValue(HKLM, 'Software\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Version);
end;

function InitializeSetup(): Boolean;
begin
  Result := True;
  if not WebView2RuntimeFound() then
  begin
    MsgBox(
      'Microsoft Edge WebView2 Runtime is required for the desktop app layout to render correctly.' + #13#10 + #13#10 +
      'Install WebView2 Runtime from Microsoft before starting the app. The browser version may work, but the desktop shortcut requires WebView2.',
      mbInformation,
      MB_OK
    );
  end;
end;

#ifndef AppVersion
  #define AppVersion "1.1.0"
#endif
[Setup]
AppId={{1641C2B1-A9CC-453C-9784-D1849EE43B1A}
AppName=ARM
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\ARM
DefaultGroupName=ARM
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=ARM-windows-setup
UninstallDisplayIcon={app}\ARM.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "..\dist\ARM-windows.exe"; DestDir: "{app}"; DestName: "ARM.exe"; Flags: ignoreversion
Source: "..\dist\ARM-windows.exe"; DestDir: "{tmp}"; Flags: dontcopy

[Icons]
Name: "{group}\ARM"; Filename: "{app}\ARM.exe"

[Code]
function InitializeSetup(): Boolean;
var
  Code: Integer;
begin
  Result := False;
  ExtractTemporaryFile('ARM-windows.exe');
  if Exec(ExpandConstant('{tmp}\ARM-windows.exe'), '--check-windscribe', '', SW_HIDE,
          ewWaitUntilTerminated, Code) then
    Result := (Code = 0);
  if not Result then
    SuppressibleMsgBox('ARM requires an official, signed Windscribe desktop installation. Install Windscribe first, then run this installer again.', mbError, MB_OK, IDOK);
end;

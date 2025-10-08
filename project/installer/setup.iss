#define MyAppName "School OCR"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "School OCR"
#define MyAppExeName "SchoolOCR.exe"

[Setup]
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\SchoolOCR
DefaultGroupName=School OCR
OutputBaseFilename=SchoolOCR_Setup
Compression=lzma
SolidCompression=yes
PrivilegesRequired=lowest

[Files]
Source: "..\dist\SchoolOCR\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\School OCR"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\School OCR"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "바탕화면 바로가기 생성"; GroupDescription: "추가 아이콘:"; Flags: unchecked

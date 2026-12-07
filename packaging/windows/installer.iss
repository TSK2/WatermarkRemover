; ============================================================
;  Watermark Remover - Windows installer (Inno Setup 6)
;  한국어 / English 설치 마법사
;
;  직접 실행하지 말고 build_windows.bat 를 쓰세요. 아래 값들을 넘겨 줍니다.
;    /DAppVersion=1.0.0  /DDistDir=...\dist\WatermarkRemover  /DOutDir=...\dist
; ============================================================

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef DistDir
  #define DistDir "..\..\dist\WatermarkRemover"
#endif
#ifndef OutDir
  #define OutDir "..\..\dist"
#endif

#define AppExe "WatermarkRemover.exe"
#define Publisher "TSK2"

[Setup]
; AppId는 절대 바꾸지 말 것: 같은 값이어야 업데이트 설치가 기존 설치를 덮어쓴다
AppId={{6B0E7C2A-4F3D-4C8E-9A51-2D7F1E5B8C34}
AppName=Watermark Remover
AppVersion={#AppVersion}
AppVerName=Watermark Remover {#AppVersion}
AppPublisher={#Publisher}
VersionInfoVersion={#AppVersion}
VersionInfoProductName=Watermark Remover
UninstallDisplayName={cm:AppDisplayName}
UninstallDisplayIcon={app}\{#AppExe}
; 관리자 권한 없이 사용자 계정에 설치 (원하면 설치 중 '모든 사용자'로 바꿀 수 있음)
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DefaultDirName={autopf}\WatermarkRemover
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
SetupIconFile=..\..\watermark_remover\assets\icon.ico
OutputDir={#OutDir}
OutputBaseFilename=WatermarkRemover-Setup-{#AppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
; 설치 언어 선택 창을 항상 보여주고, 기본값은 Windows 표시 언어
ShowLanguageDialog=yes
LanguageDetectionMethod=uilanguage
; 실행 중인 앱이 있으면 닫고 설치
CloseApplications=yes

[Languages]
Name: "korean";  MessagesFile: "compiler:Languages\Korean.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
korean.AppDisplayName=워터마크 제거기
english.AppDisplayName=Watermark Remover
korean.OpenWithPdf=PDF 파일 '연결 프로그램' 목록에 추가
english.OpenWithPdf=Add to the "Open with" list for PDF files
korean.Integration=Windows 연동:
english.Integration=Windows integration:

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "openwith";    Description: "{cm:OpenWithPdf}";       GroupDescription: "{cm:Integration}"

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[INI]
; 설치할 때 고른 언어를 앱이 읽어서 화면 언어로 쓴다 (settings.py 참고)
Filename: "{app}\setup.ini"; Section: "Setup"; Key: "Language"; String: "{language}"
Filename: "{app}\setup.ini"; Section: "Setup"; Key: "Stamp";    String: "{code:GetStamp}"

[InstallDelete]
; 다른 언어로 재설치할 때 이전 언어 이름의 바로가기가 남지 않게 먼저 지운다
Type: files; Name: "{autoprograms}\Watermark Remover.lnk"
Type: files; Name: "{autoprograms}\워터마크 제거기.lnk"
Type: files; Name: "{autodesktop}\Watermark Remover.lnk"
Type: files; Name: "{autodesktop}\워터마크 제거기.lnk"

[Icons]
Name: "{autoprograms}\{cm:AppDisplayName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{cm:AppDisplayName}";  Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
; PDF 오른쪽 클릭 → 연결 프로그램 → 워터마크 제거기
Root: HKA; Subkey: "Software\Classes\Applications\{#AppExe}"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "{cm:AppDisplayName}"; Flags: uninsdeletekey; Tasks: openwith
Root: HKA; Subkey: "Software\Classes\Applications\{#AppExe}\SupportedTypes"; ValueType: string; ValueName: ".pdf"; ValueData: ""; Tasks: openwith
Root: HKA; Subkey: "Software\Classes\Applications\{#AppExe}\DefaultIcon"; ValueType: string; ValueData: "{app}\{#AppExe},0"; Tasks: openwith
Root: HKA; Subkey: "Software\Classes\Applications\{#AppExe}\shell\open\command"; ValueType: string; ValueData: """{app}\{#AppExe}"" ""%1"""; Tasks: openwith
Root: HKA; Subkey: "Software\Classes\.pdf\OpenWithList\{#AppExe}"; ValueType: none; Flags: uninsdeletekey; Tasks: openwith

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{cm:AppDisplayName}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{app}\setup.ini"

[Code]
function GetStamp(Param: String): String;
begin
  { 설치할 때마다 바뀌는 값. 앱은 이 값이 바뀌면 설치 언어를 다시 적용한다. }
  Result := GetDateTimeString('yyyymmddhhnnss', #0, #0);
end;

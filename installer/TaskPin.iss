; Task알림 설치본 (사용자 단위 설치 - 관리자 권한 불필요)
;
; 먼저 standalone 빌드:  python -m nuitka TaskPin.py      -> build\TaskPin.dist\
; 그다음 설치본 빌드:    iscc installer\TaskPin.iss       -> dist\TaskPin-<버전>-setup.exe
;
; 버전은 빌드된 exe 의 제품 버전(version.py 의 VERSION -> --product-version)에서 읽는다.
; 사용자 데이터(%APPDATA%\TaskPin)는 제거할 때도 지우지 않는다.

#define AppName "Task알림"
#define AppExeName "Task알림.exe"
#define DistDir "..\build\TaskPin.dist"
#define AppVersion GetVersionNumbersString(AddBackslash(SourcePath) + DistDir + "\" + AppExeName)
#if AppVersion == ""
  #error "build\TaskPin.dist 에 exe 가 없습니다. 먼저 python -m nuitka TaskPin.py 를 실행하세요."
#endif
; 0.1.0.0 -> 0.1.0 (Semantic Versioning 표기)
#define AppSemVer Copy(AppVersion, 1, RPos(".", AppVersion) - 1)

[Setup]
; AppId 는 업그레이드/제거 식별자이므로 절대 바꾸지 않는다
AppId={{CE9E7FB7-A1C7-4587-B4F8-F0A289187EF7}
AppName={#AppName}
AppVersion={#AppSemVer}
AppVerName={#AppName} {#AppSemVer}
VersionInfoVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\TaskPin
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
; 실행 중인 앱(os_win.create_app_mutex)은 AppMutex 대신 [Code] 가 확인한다 - AppMutex 를 두면 우리 코드보다
; 먼저 "종료하라" 창이 뜬다. 설치 전에 앱에 "quit" 을 보내 정상 종료시키고, 켜져 있었으면 설치 뒤 다시 실행한다.
UninstallDisplayIcon={app}\{#AppExeName}
UninstallDisplayName={#AppName}
OutputDir=..\dist
OutputBaseFilename=TaskPin-{#AppSemVer}-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Registry]
; "윈도우 시작 시 실행"은 앱이 켜고 끈다. 제거할 때 그 값만 지운다 (설치 시에는 만들지 않음)
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "TaskPin"; Flags: uninsdeletevalue

[Run]
; 설치 전에 켜져 있던 앱은 저절로 다시 실행한다 (조용한 설치 포함)
Filename: "{app}\{#AppExeName}"; Flags: nowait; Check: WasRunningBefore
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent; Check: not WasRunningBefore

[Code]
const
  APP_MUTEX = 'TaskPin';
  GENERIC_WRITE = $40000000;
  OPEN_EXISTING = 3;
  QUIT_WAIT_MS = 10000;

var
  WasRunning: Boolean;

function CreateFile(lpFileName: String; dwDesiredAccess, dwShareMode, lpSecurityAttributes,
  dwCreationDisposition, dwFlagsAndAttributes: LongWord; hTemplateFile: LongInt): LongInt;
  external 'CreateFileW@kernel32.dll stdcall';
function WriteFile(hFile: LongInt; const lpBuffer: AnsiString; nNumberOfBytesToWrite: LongWord;
  var lpNumberOfBytesWritten: LongWord; lpOverlapped: LongInt): BOOL;
  external 'WriteFile@kernel32.dll stdcall';
function FlushFileBuffers(hFile: LongInt): BOOL;
  external 'FlushFileBuffers@kernel32.dll stdcall';
function CloseHandle(hObject: LongInt): BOOL;
  external 'CloseHandle@kernel32.dll stdcall';

function AppRunning: Boolean;
begin
  Result := CheckForMutexes(APP_MUTEX);
end;

{ 앱의 단일 인스턴스 서버(QLocalServer = TaskPinApp.APP_ID "<USERNAME>_TaskPin" named pipe)에
  "quit" 을 쓴다. 앱은 os_win.instance_command 로 읽고 app_close(설정 저장 / DB 닫기)로 끝난다. }
function SendQuit: Boolean;
var
  Pipe: LongInt;
  Written: LongWord;
  Data: AnsiString;
  Tries: Integer;
begin
  Result := False;
  Data := 'quit';
  for Tries := 1 to 10 do begin
    Pipe := CreateFile('\\.\pipe\' +GetEnv('USERNAME') + '_TaskPin', GENERIC_WRITE, 0, 0, OPEN_EXISTING, 0, 0);
    if (Pipe <> -1) and (Pipe <> 0) then begin
      Result := WriteFile(Pipe, Data, Length(Data), Written, 0);
      FlushFileBuffers(Pipe);  { 앱이 읽을 때까지 기다린다 (예전 앱은 읽지 않고 끊음) }
      CloseHandle(Pipe);
      Exit;
    end;
    Sleep(100);  { 다른 연결이 처리 중이면 잠깐 뒤 다시 }
  end;
end;

{ 실행 중인 앱을 정상 종료시키고 mutex 가 풀릴 때까지 기다린다. 끝나지 않으면 False. }
function CloseRunningApp: Boolean;
var
  Waited: Integer;
begin
  Result := not AppRunning;
  if Result then
    Exit;
  SendQuit;
  Waited := 0;
  while AppRunning and (Waited < QUIT_WAIT_MS) do begin
    Sleep(100);
    Waited := Waited + 100;
  end;
  Result := not AppRunning;
end;

function WasRunningBefore: Boolean;
begin
  Result := WasRunning;
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo,
  MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := '';
  if MemoDirInfo <> '' then
    Result := Result + MemoDirInfo + NewLine + NewLine;
  if MemoGroupInfo <> '' then
    Result := Result + MemoGroupInfo + NewLine + NewLine;
  if MemoTasksInfo <> '' then
    Result := Result + MemoTasksInfo + NewLine + NewLine;
  if AppRunning then
    Result := Result + '실행 중인 {#AppName}은(는) 설치하는 동안 종료했다가 설치 후 다시 실행합니다.' + NewLine;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if not AppRunning then
    Exit;
  WasRunning := True;
  if not CloseRunningApp then
    Result := '{#AppName}을(를) 종료하지 못했습니다. 트레이 아이콘 우클릭 → 종료 후 다시 시도하세요.';
end;

function InitializeUninstall: Boolean;
begin
  Result := True;
  if not AppRunning then
    Exit;
  if not UninstallSilent then
    if MsgBox('{#AppName}이(가) 실행 중입니다. 종료하고 제거할까요?', mbConfirmation, MB_OKCANCEL) <> IDOK then begin
      Result := False;
      Exit;
    end;
  if not CloseRunningApp then begin
    if not UninstallSilent then
      MsgBox('{#AppName}을(를) 종료하지 못했습니다. 트레이 아이콘 우클릭 → 종료 후 다시 시도하세요.', mbError, MB_OK);
    Result := False;
  end;
end;

; ============================================================================
;  ROYAL AI — Windows Kurulum Betiği (Inno Setup 6)
; ----------------------------------------------------------------------------
;  Derleme :  "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
;  Girdi   :  dist\BenimAI\   (build.bat ile üretilir)
;  Çıktı   :  dist\setup\ROYAL AI SETUP.exe
;
;  Özellikler:
;   - Türkçe kurulum sihirbazı
;   - Program Files\Royal AI klasörüne kurulum
;   - Masaüstü + Başlat menüsü kısayolları (isteğe bağlı görevler)
;   - Denetim Masası'ndan kaldırma (Uninstall + kayıt defteri girdileri)
;   - Kaldırmada kullanıcı sohbetlerini isteğe bağlı silme
; ============================================================================

#define MyAppName "Royal AI"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Onlyany_"
#define MyAppURL "https://royal.ai"
#define MyAppExeName "BenimAI.exe"

[Setup]
AppId={{8F3C2B71-4E5D-4A9C-9F1B-A1B2C3D4E5F6}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
VersionInfoVersion=1.0.0.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription={#MyAppName} Kurulum
VersionInfoProductName={#MyAppName}
DefaultDirName={autopf}\Royal AI
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
LicenseFile=LICENSE.txt
OutputDir=dist\setup
OutputBaseFilename=ROYAL AI SETUP
SetupIconFile=assets\royal.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
CloseApplications=yes
RestartApplications=no
AllowNoIcons=yes
DisableWelcomePage=no
SetupLogging=yes

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "Masaüstüne kısayol oluştur"; GroupDescription: "Kısayollar:"; Flags: checkedonce
Name: "quicklaunchicon"; Description: "Görev çubuğuna hızlı başlat simgesi ekle"; GroupDescription: "Kısayollar:"; Flags: unchecked

[Files]
; --- Uygulama dosyalarının tamamı (model ağırlıkları hariç: ilk açılışta indirilir) ---
Source: "dist\BenimAI\*"; DestDir: "{app}"; Excludes: "models\*.gguf,models\*.part"; Flags: ignoreversion recursesubdirs createallsubdirs
; --- Ek belgeler ---
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion isreadme

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{group}\{#MyAppName} Kaldır"; Filename: "{uninstallexe}"
Name: "{group}\README (Kullanım)"; Filename: "{app}\README.md"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: quicklaunchicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Kaldırma sırasında program klasöründe kalan geçici dosyalar
Type: filesandordirs; Name: "{app}\_internal\__pycache__"
Type: dirifempty; Name: "{app}\models"
Type: dirifempty; Name: "{app}\logs"
Type: dirifempty; Name: "{app}\chats"

[Registry]
; Denetim Masası / Uygulamalar listesi için ek bilgiler
Root: HKA; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{8F3C2B71-4E5D-4A9C-9F1B-A1B2C3D4E5F6}_is1"; ValueType: string; ValueName: "DisplayName"; ValueData: "{#MyAppName}"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{8F3C2B71-4E5D-4A9C-9F1B-A1B2C3D4E5F6}_is1"; ValueType: string; ValueName: "Publisher"; ValueData: "{#MyAppPublisher}"
Root: HKA; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{8F3C2B71-4E5D-4A9C-9F1B-A1B2C3D4E5F6}_is1"; ValueType: string; ValueName: "DisplayVersion"; ValueData: "{#MyAppVersion}"
Root: HKA; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{8F3C2B71-4E5D-4A9C-9F1B-A1B2C3D4E5F6}_is1"; ValueType: string; ValueName: "InstallLocation"; ValueData: "{app}"
Root: HKA; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{8F3C2B71-4E5D-4A9C-9F1B-A1B2C3D4E5F6}_is1"; ValueType: string; ValueName: "NoModify"; ValueData: "1"
Root: HKA; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\{{8F3C2B71-4E5D-4A9C-9F1B-A1B2C3D4E5F6}_is1"; ValueType: string; ValueName: "NoRepair"; ValueData: "1"
; Uygulama kaydı (dosya ilişkilendirmesi yok, sadece bilgi)
Root: HKA; Subkey: "Software\{#MyAppPublisher}\{#MyAppName}"; ValueType: string; ValueName: "InstallPath"; ValueData: "{app}"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\{#MyAppPublisher}\{#MyAppName}"; ValueType: string; ValueName: "Version"; ValueData: "{#MyAppVersion}"

[Code]
var
  DeleteUserDataPage: TInputOptionWizardPage;

function InitializeSetup(): Boolean;
begin
  Result := True;
end;

procedure InitializeWizard();
begin
  DeleteUserDataPage := CreateInputOptionPage(wpSelectDir,
    'Kullanıcı Verileri', 'Royal AI sohbet geçmişi ve ayarları',
    'Royal AI, sohbetlerinizi ve ayarlarınızı aşağıdaki klasörde saklar:' + #13#10 +
    ExpandConstant('{userappdata}\Royal AI') + #13#10 + #13#10 +
    'Kaldırma sırasında bu verilerin silinmesini ister misiniz?',
    False, False);
  DeleteUserDataPage.Add('Verileri koru (önerilir)');
  DeleteUserDataPage.Add('Sohbet geçmişini ve ayarları da sil');
  DeleteUserDataPage.Values[0] := True;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    if (DeleteUserDataPage <> nil) and (not DeleteUserDataPage.Values[0]) then
    begin
      DataDir := ExpandConstant('{userappdata}\Royal AI');
      if DirExists(DataDir) then
        DelTree(DataDir, True, True, True);
    end;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  DataDir: String;
begin
  if CurStep = ssPostInstall then
  begin
    DataDir := ExpandConstant('{userappdata}\Royal AI');
    if not DirExists(DataDir) then
      ForceDirectories(DataDir);
  end;
end;

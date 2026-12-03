; Installeur en un seul fichier : build\PetSoccerOnline-Setup.exe (Inno Setup 6, https://jrsoftware.org/isdl.php).
;
; Fabriqué par mods\package.ps1 -Server <adresse> -Setup, après le paquet build\PetSoccerMod. À la main :
;     ISCC.exe /DModVersion=3.2 mods\setup\PetSoccerOnline.iss
;
; Ce qu'il fait, sans fenêtre noire ni question technique :
;   - cherche Pet Soccer (registre, dossiers habituels) ;
;   - si le jeu n'est pas là, propose de l'installer depuis son image disque (.iso), choisie par le joueur ou
;     posée à côté de l'installeur, avec install-game.ps1 ;
;   - copie le paquet du mod dans Program Files\Pet Soccer Online\package et lance son install.ps1 -Quiet sur le
;     dossier du jeu (sortie gardée dans installation.log, montrée si ça échoue) ;
;   - crée le raccourci « Pet Soccer (mod) » (bureau et menu Démarrer) vers le lanceur qui met le mod à jour ;
;   - se désinstalle depuis « Ajout/suppression de programmes » : install.ps1 -Uninstall remet le jeu d'origine.
; Le jeu lui-même n'est pas dans l'installeur.

#define AppName "Pet Soccer Online"
#ifndef ModVersion
  #define ModVersion "0.0"
#endif
#define Package "..\..\build\PetSoccerMod"
; entre apostrophes pour ISPP : les "" restent tels quels, et Inno en fait des guillemets dans Parameters
#define Launch '-NoProfile -ExecutionPolicy Bypass -File ""{code:GetGameDir}\mod_maj\update.ps1""'

[Setup]
AppId={{F5BE5F43-F225-49E6-8400-FB8F841B789C}
AppName={#AppName}
AppVersion={#ModVersion}
AppVerName={#AppName} {#ModVersion}
AppPublisher=YuToutCourt
AppPublisherURL=https://petsoccer.yutoutcourt.ovh/
AppSupportURL=https://discord.gg/MKnFpeVgCv
DefaultDirName={autopf}\{#AppName}
DisableDirPage=yes
DisableProgramGroupPage=yes
; le jeu est souvent dans Program Files, et monter une image disque demande aussi les droits d'administrateur
PrivilegesRequired=admin
OutputDir=..\..\build
OutputBaseFilename=PetSoccerOnline-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName={#AppName}
CloseApplications=no

[Languages]
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"

[Files]
Source: "{#Package}\*"; DestDir: "{app}\package"; Flags: recursesubdirs ignoreversion
Source: "install-game.ps1"; Flags: dontcopy

[Registry]
; le dossier du jeu, pour la désinstallation
Root: HKLM; Subkey: "Software\{#AppName}"; ValueType: string; ValueName: "GameDir"; ValueData: "{code:GetGameDir}"; Flags: uninsdeletekey

[Icons]
; même nom que le raccourci d'install.ps1, que son -Uninstall sait retirer
Name: "{autodesktop}\Pet Soccer (mod)"; Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "{#Launch}"; WorkingDir: "{code:GetGameDir}"; IconFilename: "{code:GetGameDir}\PetSoccer.exe"; Comment: "Pet Soccer avec le mod (mise à jour automatique)"
Name: "{autoprograms}\Pet Soccer (mod)"; Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "{#Launch}"; WorkingDir: "{code:GetGameDir}"; IconFilename: "{code:GetGameDir}\PetSoccer.exe"; Comment: "Pet Soccer avec le mod (mise à jour automatique)"

[Run]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "{#Launch}"; WorkingDir: "{code:GetGameDir}"; Description: "Lancer Pet Soccer"; Flags: postinstall nowait skipifsilent runasoriginaluser runminimized

[Code]
var
  ModePage: TInputOptionWizardPage;
  IsoPage: TInputFileWizardPage;
  DirPage: TInputDirWizardPage;

function PowerShell: String;
begin
  Result := ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe');
end;

function CleanDir(Dir: String): String;
begin
  Result := RemoveBackslashUnlessRoot(RemoveQuotes(Trim(Dir)));
end;

function IsGameDir(Dir: String): Boolean;
begin
  Dir := CleanDir(Dir);
  Result := (Dir <> '') and FileExists(Dir + '\PetSoccer.exe') and FileExists(Dir + '\code.pak') and DirExists(Dir + '\Data');
end;

// Une valeur du registre (dossier, ou chemin d'un exe du jeu) : le dossier du jeu, ou ''
function GameDirFromValue(Value: String): String;
begin
  Result := '';
  Value := CleanDir(Value);
  if FileExists(Value) then Value := ExtractFileDir(Value);
  if IsGameDir(Value) then Result := Value;
end;

// Ce que l'installeur d'origine a noté dans le registre (comme Find-GameDir d'install.ps1)
function GameDirFromRegistry(RootKey: Integer): String;
var
  I: Integer;
  Name, Value: String;
begin
  Result := '';
  for I := 0 to 2 do begin
    case I of
      0: Name := 'InstallLocation';
      1: Name := 'DisplayIcon';
    else
      Name := 'UninstallString';
    end;
    if RegQueryStringValue(RootKey, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Pet Soccer', Name, Value) then begin
      Result := GameDirFromValue(Value);
      if Result <> '' then Exit;
    end;
  end;
end;

procedure TryDir(Dir: String; var Found: String);
begin
  if (Found = '') and IsGameDir(Dir) then Found := CleanDir(Dir);
end;

function DetectGame: String;
begin
  Result := GameDirFromRegistry(HKLM32);
  if (Result = '') and IsWin64 then Result := GameDirFromRegistry(HKLM64);
  TryDir('C:\Jeux\Pet Soccer', Result);
  TryDir('C:\Games\Pet Soccer', Result);
  TryDir(ExpandConstant('{commonpf32}\Pet Soccer'), Result);
  TryDir(ExpandConstant('{commonpf32}\Techland\Pet Soccer'), Result);
  if IsWin64 then TryDir(ExpandConstant('{commonpf64}\Pet Soccer'), Result);
end;

function GetGameDir(Param: String): String;
begin
  Result := CleanDir(DirPage.Values[0]);
end;

procedure InitializeWizard;
var
  Found: String;
  FindRec: TFindRec;
begin
  Found := DetectGame;

  ModePage := CreateInputOptionPage(wpWelcome, 'Le jeu Pet Soccer',
    'Le mod s''installe sur le jeu d''origine (Techland, 2002).',
    'Pet Soccer est-il déjà installé sur ce PC ?', True, False);
  ModePage.Add('Oui, Pet Soccer est déjà installé');
  ModePage.Add('Non, je l''installe maintenant depuis son image disque (.iso)');
  if Found <> '' then ModePage.SelectedValueIndex := 0 else ModePage.SelectedValueIndex := 1;

  IsoPage := CreateInputFilePage(ModePage.ID, 'Installer Pet Soccer',
    'Choisis l''image disque du jeu.',
    'En cliquant sur Suivant, l''installeur du jeu s''ouvre : suis ses étapes jusqu''au bout, puis reviens ici.');
  IsoPage.Add('Image disque de Pet Soccer (.iso) :', 'Image disque (*.iso)|*.iso|Tous les fichiers|*.*', '.iso');
  // une image disque posée à côté de l'installeur (le même dossier Téléchargements, souvent) : déjà choisie
  if FindFirst(ExpandConstant('{src}\*.iso'), FindRec) then begin
    try
      IsoPage.Values[0] := ExpandConstant('{src}\') + FindRec.Name;
    finally
      FindClose(FindRec);
    end;
  end;

  DirPage := CreateInputDirPage(IsoPage.ID, 'Dossier du jeu', 'Où Pet Soccer est-il installé ?',
    'Le dossier qui contient PetSoccer.exe. Le mod garde une copie des fichiers d''origine qu''il remplace : ' +
    'la désinstallation les remet.', False, '');
  DirPage.Add('');
  DirPage.Values[0] := Found;
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := (PageID = IsoPage.ID) and (ModePage.SelectedValueIndex = 0);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Code: Integer;
  Iso, Found: String;
begin
  Result := True;

  if CurPageID = IsoPage.ID then begin
    Iso := RemoveQuotes(Trim(IsoPage.Values[0]));
    if not FileExists(Iso) then begin
      MsgBox('Choisis le fichier .iso de Pet Soccer.', mbError, MB_OK);
      Result := False;
      Exit;
    end;
    ExtractTemporaryFile('install-game.ps1');
    if not Exec(PowerShell, '-NoProfile -ExecutionPolicy Bypass -File "' + ExpandConstant('{tmp}\install-game.ps1') +
                '" -Iso "' + Iso + '"', '', SW_HIDE, ewWaitUntilTerminated, Code) or (Code <> 0) then begin
      MsgBox('L''installeur du jeu n''a pas pu être lancé depuis cette image disque.' + #13#10#13#10 +
             'Ouvre-la toi-même (double-clic sur le .iso), installe le jeu, puis clique OK : tu pourras ensuite ' +
             'choisir le dossier du jeu.', mbError, MB_OK);
    end;
    // l'installeur du jeu peut s'être relancé en arrière-plan : on attend que le jeu soit vraiment là
    Found := DetectGame;
    while Found = '' do begin
      if MsgBox('Termine l''installation de Pet Soccer dans sa fenêtre, puis clique OK.' + #13#10#13#10 +
                'Clique Annuler si le jeu est installé et que tu préfères choisir son dossier toi-même.',
                mbInformation, MB_OKCANCEL) = IDCANCEL then Break;
      Found := DetectGame;
    end;
    if Found <> '' then DirPage.Values[0] := Found;
  end;

  if CurPageID = DirPage.ID then begin
    if not IsGameDir(DirPage.Values[0]) then begin
      MsgBox('Pet Soccer n''est pas dans ce dossier : PetSoccer.exe, code.pak et le dossier Data doivent s''y trouver.',
             mbError, MB_OK);
      Result := False;
    end;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Code, Ignored: Integer;
  Log, Params: String;
begin
  if CurStep <> ssPostInstall then Exit;
  // install.ps1 du paquet, sans question ; sa sortie va dans un fichier, pour l'aide sur Discord si ça échoue
  Log := ExpandConstant('{app}\installation.log');
  Params := '/S /C ""' + PowerShell + '" -NoProfile -ExecutionPolicy Bypass -File "' +
            ExpandConstant('{app}\package\install.ps1') + '" -Quiet -Game "' + GetGameDir('') + '" > "' + Log + '" 2>&1"';
  if not Exec(ExpandConstant('{cmd}'), Params, '', SW_HIDE, ewWaitUntilTerminated, Code) or (Code <> 0) then begin
    if MsgBox('Le mod n''a pas pu s''installer sur le jeu.' + #13#10#13#10 +
              'Le détail est dans ' + Log + ' : envoie ce fichier sur le Discord de Pet Soccer Online et on t''aidera.' +
              #13#10#13#10 + 'Ouvrir ce fichier maintenant ?', mbError, MB_YESNO) = IDYES then
      ShellExec('', Log, '', '', SW_SHOWNORMAL, ewNoWait, Ignored);
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Dir: String;
  Code: Integer;
begin
  // avant la suppression des fichiers : install.ps1 -Uninstall remet les fichiers d'origine du jeu
  if CurUninstallStep <> usUninstall then Exit;
  if RegQueryStringValue(HKLM, 'Software\{#AppName}', 'GameDir', Dir) and IsGameDir(Dir) then
    Exec(PowerShell, '-NoProfile -ExecutionPolicy Bypass -File "' + ExpandConstant('{app}\package\install.ps1') +
         '" -Uninstall -Quiet -Game "' + CleanDir(Dir) + '"', '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

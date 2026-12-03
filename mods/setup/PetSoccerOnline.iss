; Installeur en un seul fichier : build\PetSoccerOnline-Setup.exe (Inno Setup 6, https://jrsoftware.org/isdl.php).
;
; Fabriqué par mods\package.ps1 -Server <adresse> -Setup, après le paquet build\PetSoccerMod. À la main :
;     ISCC.exe /DModVersion=1.12 mods\setup\PetSoccerOnline.iss
;
; Ce qu'il fait, sans fenêtre noire ni question technique (en anglais, français ou polonais selon Windows) :
;   - cherche Pet Soccer (registre de l'installeur d'origine, dossiers habituels, sous-dossier game compris) ;
;   - si le jeu n'est pas là, l'installe depuis son image disque : pet_soccer.iso, mis dans l'exe s'il est à la racine
;     du dépôt au moment de la compilation, sinon choisi par le joueur (ou posé à côté de l'installeur) ;
;   - copie le paquet du mod dans Program Files\Pet Soccer Online\package et lance son install.ps1 -Quiet sur le
;     dossier du jeu (sortie gardée dans installation.log), puis vérifie que code.pak contient bien le mod ;
;   - crée le raccourci « Pet Soccer (mod) » (bureau et menu Démarrer) vers le lanceur mod_maj\update.ps1, qui
;     installe tout seul les versions suivantes du mod (PetSoccerMod-update.zip de la dernière release GitHub) ;
;   - se désinstalle depuis « Applications » : install.ps1 -Uninstall remet le jeu d'origine.
; Journal de l'installeur lui-même : %TEMP%\Setup Log <date>.txt (SetupLogging).

#define AppName "Pet Soccer Online"
#ifndef ModVersion
  #define ModVersion "0.0"
#endif
#define Package "..\..\build\PetSoccerMod"
#if FileExists(AddBackslash(SourcePath) + "..\..\pet_soccer.iso")
  #define BundledIso
#endif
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
DisableReadyPage=yes
; le jeu est souvent dans un dossier protégé, et monter une image disque demande les droits d'administrateur
PrivilegesRequired=admin
OutputDir=..\..\build
OutputBaseFilename=PetSoccerOnline-Setup
SetupIconFile=PetSoccer.ico
UninstallDisplayIcon={app}\PetSoccer.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName={#AppName}
CloseApplications=no
SetupLogging=yes
ShowLanguageDialog=no

[Languages]
; la langue de Windows choisit ; l'anglais sinon
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "pl"; MessagesFile: "compiler:Languages\Polish.isl"

[Messages]
en.FinishedHeadingLabel=Pet Soccer Online is ready!
en.FinishedLabel=To play, always use the "Pet Soccer (mod)" shortcut on your desktop: before starting the game, it installs the new versions of the mod by itself (a small window shows it for a few seconds).%n%nTo play online: "multiplayer" button in the game's main menu (the game's language can be changed in Options).%n%nA problem, or looking for players? Come to the Pet Soccer Online Discord.
fr.FinishedHeadingLabel=Pet Soccer Online est prêt !
fr.FinishedLabel=Pour jouer, passe toujours par le raccourci « Pet Soccer (mod) » du bureau : avant de lancer le jeu, il installe tout seul les nouvelles versions du mod (une petite fenêtre l'indique quelques secondes).%n%nPour jouer en ligne : bouton « multijoueur » au menu principal du jeu (la langue du jeu se change dans Options).%n%nUn souci, ou envie de trouver des joueurs ? Viens sur le Discord de Pet Soccer Online.
pl.FinishedHeadingLabel=Pet Soccer Online jest gotowy!
pl.FinishedLabel=Aby grać, zawsze używaj skrótu „Pet Soccer (mod)” na pulpicie: przed uruchomieniem gry sam instaluje nowe wersje moda (przez kilka sekund pokazuje to małe okno).%n%nGra online: przycisk „multiplayer” w menu głównym gry (język gry zmienisz w opcjach).%n%nProblem albo szukasz graczy? Zajrzyj na Discorda Pet Soccer Online.

[CustomMessages]
en.ModeTitle=Pet Soccer Online
en.ModeDesc=This installer sets up the game and its online mod, in two steps.
en.ModeQuestion=Pet Soccer was not found on this PC. The game is included in this installer.%n%n1. Choose "Install it now" and click Next: the game's own installer opens in a second window. Click through it (the suggested folder is fine) until it closes.%n2. Come back to this window: the mod is installed right after, with a "Pet Soccer (mod)" shortcut on your desktop.
en.ModeInstall=Install it now (recommended)
en.ModeHave=It is already installed: I will choose its folder
en.IsoTitle=Install Pet Soccer
en.IsoDesc=Choose the game's disc image.
en.IsoText=When you click Next, the game's installer opens: follow its steps to the end, then come back here.
en.IsoLabel=Pet Soccer disc image (.iso):
en.IsoFilter=Disc image (*.iso)|*.iso|All files|*.*
en.DirTitle=Game folder
en.DirDesc=Where is Pet Soccer installed?
en.DirText=Choose the folder that contains PetSoccer.exe (often a "game" subfolder of the folder you chose when installing the game).
en.FoundTitle=Pet Soccer is installed
en.FoundDesc=Last step: adding the online mod.
en.FoundText=Pet Soccer was found in the folder below. Click Install to add the mod to it.%n%nThe original files the mod replaces are kept aside: uninstalling "Pet Soccer Online" (Windows Settings > Apps) puts the game back as it was. Your saves are never touched.
en.PrepTitle=Installing Pet Soccer
en.PrepDesc=Please wait, the game's installer is starting...
en.PrepText=This can take up to a minute: nothing to do yet.%n%nWhen the game's installer window appears, click through it (the suggested folder is fine) until it closes. This window then continues on its own. No need to tick "Run Pet Soccer" at the end: the game is started with the mod once everything is done.
en.ReadyDesc=Pet Soccer is installed! The mod comes next.
en.ReadyText=The game is installed. If the game's installer window is still open, click its Finish (or Close) button.%n%nThis window then installs the online mod by itself: nothing else to do.
en.ModNext=Getting the mod installation ready...
en.InstallingMod=Installing the mod on the game, please wait...
en.ErrLaunch=The game's installer could not be started from the disc image.%n%nInstall the game yourself (double-click the .iso, then its installer), then click OK.
en.NotYet=Pet Soccer is not installed yet.%n%nFinish its installation in its own window, then click OK.%nClick Cancel if you installed it somewhere else: you will be able to choose its folder.
en.ChooseIso=Choose the Pet Soccer .iso file.
en.NotGameDir=Pet Soccer is not in this folder: PetSoccer.exe, code.pak and the Data folder must be there.%n%nTip: choose the "game" subfolder of the folder where you installed the game.
en.ModFailed=The mod could not be installed on the game.%n%nThe details are in %1: send this file on the Pet Soccer Online Discord and we will help you.%n%nOpen this file now?
en.QuitWait=Stop the installation? The game's installer keeps running in its own window.
en.ShortcutComment=Pet Soccer with the mod (automatic updates)
en.RunGame=Play Pet Soccer now

fr.ModeTitle=Pet Soccer Online
fr.ModeDesc=Cet installeur met en place le jeu et son mod en ligne, en deux étapes.
fr.ModeQuestion=Pet Soccer n'a pas été trouvé sur ce PC. Le jeu est fourni avec cet installeur.%n%n1. Choisis « Installer le jeu maintenant » et clique Suivant : l'installeur du jeu s'ouvre dans une seconde fenêtre. Clique Suivant jusqu'au bout (le dossier proposé convient), jusqu'à ce qu'elle se ferme.%n2. Reviens dans cette fenêtre-ci : le mod s'installe juste après, avec un raccourci « Pet Soccer (mod) » sur ton bureau.
fr.ModeInstall=Installer le jeu maintenant (conseillé)
fr.ModeHave=Il est déjà installé : je vais choisir son dossier
fr.IsoTitle=Installer Pet Soccer
fr.IsoDesc=Choisis l'image disque du jeu.
fr.IsoText=En cliquant sur Suivant, l'installeur du jeu s'ouvre : suis ses étapes jusqu'au bout, puis reviens ici.
fr.IsoLabel=Image disque de Pet Soccer (.iso) :
fr.IsoFilter=Image disque (*.iso)|*.iso|Tous les fichiers|*.*
fr.DirTitle=Dossier du jeu
fr.DirDesc=Où Pet Soccer est-il installé ?
fr.DirText=Choisis le dossier qui contient PetSoccer.exe (souvent un sous-dossier « game » du dossier choisi en installant le jeu).
fr.FoundTitle=Pet Soccer est installé
fr.FoundDesc=Dernière étape : le mod en ligne.
fr.FoundText=Pet Soccer a été trouvé dans le dossier ci-dessous. Clique Installer pour y ajouter le mod.%n%nLes fichiers d'origine que le mod remplace sont mis de côté : désinstaller « Pet Soccer Online » (Paramètres de Windows > Applications) remet le jeu comme avant. Tes sauvegardes ne sont jamais touchées.
fr.PrepTitle=Installation de Pet Soccer
fr.PrepDesc=Patiente, l'installeur du jeu démarre...
fr.PrepText=Ça peut prendre jusqu'à une minute : rien à faire pour l'instant.%n%nQuand la fenêtre de l'installeur du jeu apparaît, clique Suivant jusqu'au bout (le dossier proposé convient), jusqu'à ce qu'elle se ferme. Cette fenêtre-ci continue alors toute seule. Inutile de laisser cochée « Lancer Pet Soccer » à la fin : le jeu se lance avec le mod une fois tout terminé.
fr.ReadyDesc=Pet Soccer est installé ! Place au mod.
fr.ReadyText=Le jeu est installé. Si la fenêtre de l'installeur du jeu est encore ouverte, clique son bouton Terminer (ou Fermer).%n%nCette fenêtre-ci installe ensuite le mod en ligne toute seule : rien d'autre à faire.
fr.ModNext=Préparation de l'installation du mod...
fr.InstallingMod=Installation du mod sur le jeu, patiente...
fr.ErrLaunch=L'installeur du jeu n'a pas pu être lancé depuis l'image disque.%n%nInstalle le jeu toi-même (double-clic sur le .iso, puis sur son installeur), puis clique OK.
fr.NotYet=Pet Soccer n'est pas encore installé.%n%nTermine son installation dans sa fenêtre, puis clique OK.%nClique Annuler si tu l'as installé ailleurs : tu pourras choisir son dossier.
fr.ChooseIso=Choisis le fichier .iso de Pet Soccer.
fr.NotGameDir=Pet Soccer n'est pas dans ce dossier : PetSoccer.exe, code.pak et le dossier Data doivent s'y trouver.%n%nAstuce : choisis le sous-dossier « game » du dossier où tu as installé le jeu.
fr.ModFailed=Le mod n'a pas pu s'installer sur le jeu.%n%nLe détail est dans %1 : envoie ce fichier sur le Discord de Pet Soccer Online et on t'aidera.%n%nOuvrir ce fichier maintenant ?
fr.QuitWait=Arrêter l'installation ? L'installeur du jeu reste ouvert dans sa fenêtre.
fr.ShortcutComment=Pet Soccer avec le mod (mise à jour automatique)
fr.RunGame=Lancer Pet Soccer maintenant

pl.ModeTitle=Pet Soccer Online
pl.ModeDesc=Ten instalator instaluje grę i jej mod online, w dwóch krokach.
pl.ModeQuestion=Nie znaleziono gry Pet Soccer na tym komputerze. Gra jest dołączona do tego instalatora.%n%n1. Wybierz „Zainstaluj grę teraz” i kliknij Dalej: instalator gry otworzy się w drugim oknie. Klikaj Dalej do końca (proponowany folder jest dobry), aż okno się zamknie.%n2. Wróć do tego okna: mod zainstaluje się zaraz potem, ze skrótem „Pet Soccer (mod)” na pulpicie.
pl.ModeInstall=Zainstaluj grę teraz (zalecane)
pl.ModeHave=Jest już zainstalowana: wybiorę jej folder
pl.IsoTitle=Instalacja Pet Soccer
pl.IsoDesc=Wybierz obraz płyty gry.
pl.IsoText=Po kliknięciu Dalej otworzy się instalator gry: przejdź wszystkie kroki do końca, a potem wróć tutaj.
pl.IsoLabel=Obraz płyty Pet Soccer (.iso):
pl.IsoFilter=Obraz płyty (*.iso)|*.iso|Wszystkie pliki|*.*
pl.DirTitle=Folder gry
pl.DirDesc=Gdzie jest zainstalowana gra Pet Soccer?
pl.DirText=Wybierz folder, w którym jest PetSoccer.exe (często podfolder „game” folderu wybranego podczas instalacji gry).
pl.FoundTitle=Pet Soccer jest zainstalowany
pl.FoundDesc=Ostatni krok: mod online.
pl.FoundText=Gra Pet Soccer została znaleziona w folderze poniżej. Kliknij Instaluj, aby dodać do niej moda.%n%nOryginalne pliki, które mod zastępuje, są zachowane: odinstalowanie „Pet Soccer Online” (Ustawienia Windows > Aplikacje) przywraca grę do stanu sprzed instalacji. Twoje zapisy gry nie są nigdy zmieniane.
pl.PrepTitle=Instalacja Pet Soccer
pl.PrepDesc=Proszę czekać, instalator gry się uruchamia...
pl.PrepText=Może to potrwać do minuty: na razie nic nie trzeba robić.%n%nGdy pojawi się okno instalatora gry, klikaj Dalej do końca (proponowany folder jest dobry), aż okno się zamknie. To okno samo przejdzie wtedy dalej. Nie trzeba zaznaczać „Uruchom Pet Soccer” na końcu: gra uruchomi się z modem, gdy wszystko będzie gotowe.
pl.ReadyDesc=Pet Soccer jest zainstalowany! Teraz mod.
pl.ReadyText=Gra jest zainstalowana. Jeśli okno instalatora gry jest nadal otwarte, kliknij w nim Zakończ (lub Zamknij).%n%nTo okno samo zainstaluje potem mod online: nic więcej nie trzeba robić.
pl.ModNext=Przygotowanie instalacji moda...
pl.InstallingMod=Instalowanie moda w grze, proszę czekać...
pl.ErrLaunch=Nie udało się uruchomić instalatora gry z obrazu płyty.%n%nZainstaluj grę samodzielnie (dwuklik na pliku .iso, potem na instalatorze), a następnie kliknij OK.
pl.NotYet=Pet Soccer nie jest jeszcze zainstalowany.%n%nDokończ instalację w jej oknie, a potem kliknij OK.%nKliknij Anuluj, jeśli gra jest zainstalowana gdzie indziej: będzie można wybrać jej folder.
pl.ChooseIso=Wybierz plik .iso gry Pet Soccer.
pl.NotGameDir=Gry Pet Soccer nie ma w tym folderze: muszą w nim być PetSoccer.exe, code.pak i folder Data.%n%nWskazówka: wybierz podfolder „game” folderu, w którym zainstalowano grę.
pl.ModFailed=Nie udało się zainstalować moda.%n%nSzczegóły są w %1: wyślij ten plik na Discordzie Pet Soccer Online, a pomożemy.%n%nOtworzyć ten plik teraz?
pl.QuitWait=Przerwać instalację? Instalator gry nadal działa w swoim oknie.
pl.ShortcutComment=Pet Soccer z modem (automatyczne aktualizacje)
pl.RunGame=Uruchom Pet Soccer teraz

[Files]
Source: "{#Package}\*"; DestDir: "{app}\package"; Flags: recursesubdirs ignoreversion
Source: "PetSoccer.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "install-game.ps1"; Flags: dontcopy
#ifdef BundledIso
; déjà compressé (installeur NSIS) : stocké tel quel, pour qu'il sorte vite de l'exe
Source: "..\..\pet_soccer.iso"; Flags: dontcopy nocompression
#endif

[Registry]
; le dossier du jeu, pour la désinstallation
Root: HKLM; Subkey: "Software\{#AppName}"; ValueType: string; ValueName: "GameDir"; ValueData: "{code:GetGameDir}"; Flags: uninsdeletekey

[Icons]
; même nom que le raccourci d'install.ps1
Name: "{autodesktop}\Pet Soccer (mod)"; Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "{#Launch}"; WorkingDir: "{code:GetGameDir}"; IconFilename: "{code:GetGameDir}\PetSoccer.exe"; Comment: "{cm:ShortcutComment}"
Name: "{autoprograms}\Pet Soccer (mod)"; Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "{#Launch}"; WorkingDir: "{code:GetGameDir}"; IconFilename: "{code:GetGameDir}\PetSoccer.exe"; Comment: "{cm:ShortcutComment}"

[Run]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "{#Launch}"; WorkingDir: "{code:GetGameDir}"; Description: "{cm:RunGame}"; Flags: postinstall nowait skipifsilent runasoriginaluser runminimized

[Code]
var
  ModePage: TInputOptionWizardPage;
  IsoPage: TInputFileWizardPage;
  DirPage: TInputDirWizardPage;
  FoundAtStart: String;
  Waiting, AbortWait, JustInstalled: Boolean;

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

// Le dossier du jeu dans Dir ou juste en dessous, ou ''. L'installeur de l'ISO met le jeu dans
// <dossier choisi>\Pet Soccer\game, et note <dossier choisi> dans le registre.
function GameDirUnder(Dir: String): String;
var
  I: Integer;
  Candidate: String;
begin
  Result := '';
  Dir := CleanDir(Dir);
  if Dir = '' then Exit;
  for I := 0 to 3 do begin
    case I of
      0: Candidate := Dir;
      1: Candidate := Dir + '\game';
      2: Candidate := Dir + '\Pet Soccer\game';
    else
      Candidate := Dir + '\Pet Soccer';
    end;
    if IsGameDir(Candidate) then begin
      Result := Candidate;
      Exit;
    end;
  end;
end;

// Une valeur du registre (dossier, ou chemin d'un exe du jeu) : le dossier du jeu, ou ''
function GameDirFromValue(Value: String): String;
begin
  Value := CleanDir(Value);
  if FileExists(Value) then Value := ExtractFileDir(Value);
  Result := GameDirUnder(Value);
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
  if Found = '' then Found := GameDirUnder(Dir);
end;

function FindGame: String;
begin
  Result := GameDirFromRegistry(HKLM32);
  if (Result = '') and IsWin64 then Result := GameDirFromRegistry(HKLM64);
  if Result = '' then Result := GameDirFromRegistry(HKCU);
  TryDir('C:\Jeux\Pet Soccer', Result);
  TryDir('C:\Jeux', Result);
  TryDir('C:\Games\Pet Soccer', Result);
  TryDir(ExpandConstant('{commonpf32}\Pet Soccer'), Result);
  TryDir(ExpandConstant('{commonpf32}\Techland\Pet Soccer'), Result);
  if IsWin64 then TryDir(ExpandConstant('{commonpf64}\Pet Soccer'), Result);
end;

function DetectGame: String;
begin
  Result := FindGame;
  Log('Pet Soccer cherché : "' + Result + '"');
end;

function GetGameDir(Param: String): String;
begin
  Result := CleanDir(DirPage.Values[0]);
end;

function HasBundledIso: Boolean;
begin
#ifdef BundledIso
  Result := True;
#else
  Result := False;
#endif
end;

// Pendant l'attente de l'installeur du jeu : Annuler (ou la croix) demande s'il faut tout arrêter
procedure CancelButtonClick(CurPageID: Integer; var Cancel, Confirm: Boolean);
begin
  if not Waiting then Exit;
  Confirm := False;
  Cancel := MsgBox(CustomMessage('QuitWait'), mbConfirmation, MB_YESNO) = IDYES;
  if Cancel then AbortWait := True;
end;

// Monte l'ISO, lance l'installeur du jeu, attend qu'il soit fermé et que le jeu soit là, puis démonte l'ISO.
// Rend le dossier du jeu, ou ''. Le joueur a quitté si AbortWait.
function InstallGame(Iso: String; Progress: TOutputMarqueeProgressWizardPage): String;
var
  Code, Ticks: Integer;
  DoneFile, Script: String;
  DoneText: AnsiString;
  Ready: Boolean;
begin
  Result := '';
  Script := ExpandConstant('{tmp}\install-game.ps1');
  DoneFile := ExpandConstant('{tmp}\install-game.done');
  DeleteFile(DoneFile);
  ExtractTemporaryFile('install-game.ps1');
  Log('Installation du jeu depuis ' + Iso);

  // sans attendre : la fenêtre reste vivante (barre animée, réduire, annuler) pendant que le jeu s'installe
  AbortWait := False;
  if Exec(PowerShell, '-NoProfile -ExecutionPolicy Bypass -File "' + Script + '" -Iso "' + Iso + '" -Done "' + DoneFile + '"',
          '', SW_HIDE, ewNoWait, Code) then begin
    Waiting := True;
    WizardForm.CancelButton.Enabled := True;
    try
      Ticks := 0;
      Ready := False;
      while not FileExists(DoneFile) and not AbortWait do begin
        Progress.Animate;
        Sleep(50);
        // toutes les secondes : le jeu est-il déjà là ? L'installeur du jeu attend souvent un clic sur Terminer,
        // le joueur doit savoir qu'il ne reste que ça à faire
        Ticks := Ticks + 1;
        if not Ready and (Ticks mod 20 = 0) and (FindGame <> '') then begin
          Ready := True;
          Log('jeu installé, en attente de la fermeture de son installeur');
          WizardForm.PageDescriptionLabel.Caption := CustomMessage('ReadyDesc');
          Progress.SetText(CustomMessage('ReadyText'), '');
        end;
      end;
    finally
      Waiting := False;
    end;
  end;
  if AbortWait then Exit;
  WizardForm.PageDescriptionLabel.Caption := CustomMessage('ReadyDesc');
  Progress.SetText(CustomMessage('ModNext'), '');
  Progress.Animate;

  if not LoadStringFromFile(DoneFile, DoneText) or (Trim(String(DoneText)) <> '0') then begin
    Log('install-game.ps1 a échoué');
    MsgBox(CustomMessage('ErrLaunch'), mbError, MB_OK);
  end;
  Result := DetectGame;
  while Result = '' do begin
    if MsgBox(CustomMessage('NotYet'), mbInformation, MB_OKCANCEL) = IDCANCEL then Break;
    Result := DetectGame;
  end;
  // le jeu n'a pas besoin de son disque pour démarrer
  Exec(PowerShell, '-NoProfile -ExecutionPolicy Bypass -File "' + Script + '" -Iso "' + Iso + '" -Dismount',
       '', SW_HIDE, ewNoWait, Code);  // pas besoin d'attendre : le mod n'utilise pas le disque
end;

// Montre la page d'attente, sort l'ISO de l'exe s'il le faut, installe le jeu. False si le joueur a quitté.
function RunGameInstall(Iso: String): Boolean;
var
  Progress: TOutputMarqueeProgressWizardPage;
  Found: String;
begin
  Progress := CreateOutputMarqueeProgressPage(CustomMessage('PrepTitle'), CustomMessage('PrepDesc'));
  Progress.SetText(CustomMessage('PrepText'), '');
  Progress.Show;
  try
    Progress.Animate;
    if Iso = '' then begin
      ExtractTemporaryFile('pet_soccer.iso');
      Iso := ExpandConstant('{tmp}\pet_soccer.iso');
    end;
    Found := InstallGame(Iso, Progress);
  finally
    Progress.Hide;
  end;
  Result := not AbortWait;
  if Found <> '' then begin
    DirPage.Values[0] := Found;
    JustInstalled := True;
  end;
end;

procedure InitializeWizard;
var
  FindRec: TFindRec;
begin
  FoundAtStart := DetectGame;

  ModePage := CreateInputOptionPage(wpWelcome, CustomMessage('ModeTitle'), CustomMessage('ModeDesc'),
    CustomMessage('ModeQuestion'), True, False);
  ModePage.Add(CustomMessage('ModeInstall'));
  ModePage.Add(CustomMessage('ModeHave'));
  ModePage.SelectedValueIndex := 0;

  IsoPage := CreateInputFilePage(ModePage.ID, CustomMessage('IsoTitle'), CustomMessage('IsoDesc'), CustomMessage('IsoText'));
  IsoPage.Add(CustomMessage('IsoLabel'), CustomMessage('IsoFilter'), '.iso');
  // une image disque posée à côté de l'installeur (le même dossier Téléchargements, souvent) : déjà choisie
  if FindFirst(ExpandConstant('{src}\*.iso'), FindRec) then begin
    try
      IsoPage.Values[0] := ExpandConstant('{src}\') + FindRec.Name;
    finally
      FindClose(FindRec);
    end;
  end;

  DirPage := CreateInputDirPage(IsoPage.ID, CustomMessage('DirTitle'), CustomMessage('DirDesc'),
    CustomMessage('DirText'), False, '');
  DirPage.Add('');
  DirPage.Values[0] := FoundAtStart;
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := False;
  // jeu trouvé : pas de question sur le jeu, on montre directement son dossier
  if PageID = ModePage.ID then Result := FoundAtStart <> '';
  // l'ISO est dans l'exe (ou le jeu est déjà là) : pas de fichier à choisir
  if PageID = IsoPage.ID then Result := (FoundAtStart <> '') or (ModePage.SelectedValueIndex <> 0) or HasBundledIso;
  // le jeu vient d'être installé par cet installeur : pas de clic de plus, le mod s'installe aussitôt
  if PageID = DirPage.ID then Result := JustInstalled;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Iso, Found: String;
begin
  Result := True;

  if (CurPageID = ModePage.ID) and (ModePage.SelectedValueIndex = 0) and HasBundledIso then
    Result := RunGameInstall('');

  if CurPageID = IsoPage.ID then begin
    Iso := RemoveQuotes(Trim(IsoPage.Values[0]));
    if not FileExists(Iso) then begin
      MsgBox(CustomMessage('ChooseIso'), mbError, MB_OK);
      Result := False;
      Exit;
    end;
    Result := RunGameInstall(Iso);
  end;

  if CurPageID = DirPage.ID then begin
    // le dossier d'installation choisi dans l'installeur du jeu convient aussi : on descend jusqu'à « game »
    Found := GameDirUnder(DirPage.Values[0]);
    if Found = '' then begin
      MsgBox(CustomMessage('NotGameDir'), mbError, MB_OK);
      Result := False;
    end else
      DirPage.Values[0] := Found;
  end;
end;

// Page du dossier : jeu trouvé, on le dit clairement et il n'y a plus qu'à cliquer Installer ; sinon, on aide à le choisir
procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID <> DirPage.ID then Exit;
  if GameDirUnder(DirPage.Values[0]) <> '' then begin
    WizardForm.PageNameLabel.Caption := CustomMessage('FoundTitle');
    WizardForm.PageDescriptionLabel.Caption := CustomMessage('FoundDesc');
    DirPage.SubCaptionLabel.Caption := CustomMessage('FoundText');
  end else begin
    WizardForm.PageNameLabel.Caption := CustomMessage('DirTitle');
    WizardForm.PageDescriptionLabel.Caption := CustomMessage('DirDesc');
    DirPage.SubCaptionLabel.Caption := CustomMessage('DirText');
  end;
end;

// Le mod est-il dans code.pak ? Il y ajoute ses classes : code.pak est alors plus gros que l'original gardé
function ModInPlace(Dir: String): Boolean;
var
  Modded, Original: Integer;
begin
  Result := FileSize(Dir + '\code.pak', Modded) and FileSize(Dir + '\mod_backup\code.pak', Original) and (Modded > Original);
  Log(Format('code.pak : %d octets, original %d octets', [Modded, Original]));
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Code, Ignored: Integer;
  LogFile, Params: String;
  Ok: Boolean;
begin
  if CurStep <> ssPostInstall then Exit;
  // install.ps1 du paquet, sans question ; sa sortie va dans un fichier, pour l'aide sur Discord si ça échoue
  LogFile := ExpandConstant('{app}\installation.log');
  Params := '/S /C ""' + PowerShell + '" -NoProfile -ExecutionPolicy Bypass -File "' +
            ExpandConstant('{app}\package\install.ps1') + '" -Quiet -Lang ' + ActiveLanguage() + ' -Game "' + GetGameDir('') + '" > "' + LogFile + '" 2>&1"';
  Log('Installation du mod dans ' + GetGameDir(''));
  WizardForm.StatusLabel.Caption := CustomMessage('InstallingMod');
  WizardForm.FilenameLabel.Caption := GetGameDir('');
  WizardForm.ProgressGauge.Style := npbstMarquee;
  Ok := Exec(ExpandConstant('{cmd}'), Params, '', SW_HIDE, ewWaitUntilTerminated, Code) and (Code = 0);
  Log(Format('install.ps1 : code %d', [Code]));
  if Ok then Ok := ModInPlace(GetGameDir(''));
  if not Ok then begin
    if MsgBox(FmtMessage(CustomMessage('ModFailed'), [LogFile]), mbError, MB_YESNO) = IDYES then
      ShellExec('', LogFile, '', '', SW_SHOWNORMAL, ewNoWait, Ignored);
  end;
  // un ancien Installer.bat a pu créer le même raccourci sur le bureau de l'utilisateur : un seul suffit
  if CompareText(ExpandConstant('{userdesktop}'), ExpandConstant('{autodesktop}')) <> 0 then
    DeleteFile(ExpandConstant('{userdesktop}\Pet Soccer (mod).lnk'));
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

<#
  Installe le mod de Pet Soccer sur une copie du jeu déjà installée (le jeu lui-même n'est pas fourni).

  Double-clique sur Installer.bat, ou :
      powershell -ExecutionPolicy Bypass -File install.ps1 [-Game "C:\Jeux\Pet Soccer"] [-Server adresse] [-Port 7777]
      powershell -ExecutionPolicy Bypass -File install.ps1 -Uninstall

  Ce que fait l'installation :
    - garde une copie des fichiers d'origine qu'elle remplace dans <jeu>\mod_backup (une seule fois) ;
    - ajoute les classes du mod à code.pak (en repartant de l'original) et refait l'index code_inf.pak ;
    - copie les fichiers de données du mod dans Data\ ;
    - écrit l'adresse du serveur dans Data\online.scr ;
    - remet le jeu comme avant l'installation si elle échoue en cours de route (copie dans <jeu>\mod_restauration,
      retirée à la fin) : un jeu à moitié mis à jour ne se lance pas ou plante ;
    - met le lanceur en place : <jeu>\mod_maj (update.ps1 et le mod.txt de cette version), <jeu>\Jouer.bat et le
      raccourci « Pet Soccer (mod) » sur le bureau. Lancé par eux, le jeu se met à jour tout seul (voir update.ps1).
  Les sauvegardes (*.dat) ne sont jamais touchées. Relancer l'installation met le mod à jour.

  -Game      : dossier du jeu (celui de PetSoccer.exe). Sans lui, le dossier est cherché, puis demandé.
  -Server    : adresse du serveur de jeu en ligne (nom ou IP), donnée par celui qui l'héberge
  -Port      : port UDP du serveur (7777 par défaut)
  -Lang      : langue du jeu (fr, en ou pl) si le joueur n'en a pas encore choisi une (lang.dat). Sans lui : la langue
               de l'édition du jeu installée (son texts.scr d'origine), sinon le français.
  -Uninstall : remet les fichiers d'origine et retire ceux du mod
  -Quiet     : ne pose aucune question et n'attend pas à la fin (installation automatique)
#>
param([string]$Game = '', [string]$Server = '', [int]$Port = 0, [string]$Lang = '', [switch]$Uninstall, [switch]$Quiet)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem

$Here      = $PSScriptRoot
$Classes   = Join-Path $Here 'classes'
$Data      = Join-Path $Here 'data'
$Enc       = [Text.Encoding]::GetEncoding(1252)   # les .scr du jeu sont en cp1252 + CRLF
$LocalHost = '127.0.0.1'

# Copie des fichiers que l'installation va changer, pour les remettre si elle échoue en cours de route
$Restore = $null      # dossier de la copie (<jeu>\mod_restauration), une fois faite
$RestoreList = @()    # chemins relatifs au dossier du jeu
$RestoreAbsent = @()  # ceux qui n'existaient pas : retirés en cas d'échec

function Save-BeforeInstall([string]$GameDir, [string[]]$Paths) {
    $dir = Join-Path $GameDir 'mod_restauration'
    if (Test-Path -LiteralPath $dir) { Remove-Item -LiteralPath $dir -Recurse -Force }   # reste d'une installation coupée net (panne)
    New-Item -ItemType Directory -Force $dir | Out-Null
    $script:RestoreList = @($Paths | Where-Object { $_ } | Sort-Object -Unique)
    $script:RestoreAbsent = @()
    foreach ($rel in $script:RestoreList) {
        $src = Join-Path $GameDir $rel
        if (Test-Path -LiteralPath $src -PathType Leaf) {
            $dst = Join-Path $dir $rel
            New-Item -ItemType Directory -Force (Split-Path -Parent $dst) | Out-Null
            Copy-Item -LiteralPath $src -Destination $dst -Force
        } elseif (-not (Test-Path -LiteralPath $src)) {
            $script:RestoreAbsent += $rel
        }
    }
    $script:Restore = $dir
}

function Restore-BeforeInstall {
    if (-not $script:Restore) { return }
    $dir = $script:Restore
    $script:Restore = $null   # une seule fois, même si la remise échoue à son tour
    Write-Host 'Retour à la version d''avant...' -ForegroundColor Yellow
    $failed = 0
    foreach ($rel in $script:RestoreList) {
        $target = Join-Path $GameDir $rel
        try {
            if ($script:RestoreAbsent -contains $rel) {
                if (Test-Path -LiteralPath $target -PathType Leaf) { Remove-Item -LiteralPath $target -Force }
            } else {
                $saved = Join-Path $dir $rel
                if (Test-Path -LiteralPath $saved) {
                    New-Item -ItemType Directory -Force (Split-Path -Parent $target) | Out-Null
                    Copy-Item -LiteralPath $saved -Destination $target -Force
                }
            }
        } catch { $failed++ }
    }
    if ($failed -eq 0) {
        Remove-Item -LiteralPath $dir -Recurse -Force -ErrorAction SilentlyContinue
        Write-Host 'Le jeu est comme avant l''installation.'
    } else {
        Write-Host "$failed fichier(s) non remis : la copie reste dans « $dir »." -ForegroundColor Red
    }
}

function Stop-Install([string]$Message) {
    Write-Host ''
    Write-Host "ERREUR : $Message" -ForegroundColor Red
    Restore-BeforeInstall
    if (-not $Quiet) { Read-Host 'Appuie sur Entrée pour fermer' | Out-Null }
    exit 1
}

function Test-GameDir([string]$Dir) {
    return [bool]($Dir -and (Test-Path (Join-Path $Dir 'PetSoccer.exe')) -and (Test-Path (Join-Path $Dir 'code.pak')) `
        -and (Test-Path (Join-Path $Dir 'Data')))
}

# Le dossier du jeu dans $Dir ou juste en dessous, ou $null. L'installeur de l'ISO met le jeu dans
# <dossier choisi>\Pet Soccer\game, et note <dossier choisi> dans le registre.
function Resolve-GameDir([string]$Dir) {
    if (-not $Dir) { return $null }
    foreach ($sub in '', 'game', 'Pet Soccer\game', 'Pet Soccer') {
        $candidate = if ($sub) { Join-Path $Dir $sub } else { $Dir }
        if (Test-GameDir $candidate) { return $candidate }
    }
    return $null
}

# Le dossier du jeu : celui donné, sinon celui que l'installeur d'origine a noté dans le registre, sinon les
# endroits habituels, sinon on le demande.
function Find-GameDir {
    if ($Game) {
        $dir = Resolve-GameDir $Game
        if ($dir) { return (Resolve-Path $dir).Path }
        Stop-Install "Pet Soccer n'est pas dans « $Game » (PetSoccer.exe, code.pak et Data doivent s'y trouver)."
    }
    $found = @()
    foreach ($key in 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\Pet Soccer',
                     'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Pet Soccer') {
        $props = Get-ItemProperty $key -ErrorAction SilentlyContinue
        foreach ($value in @($props.InstallLocation, $props.DisplayIcon, $props.UninstallString)) {
            if (-not $value) { continue }
            $path = ([string]$value).Trim('"')
            if (Test-Path $path -PathType Leaf) { $path = Split-Path -Parent $path }
            $found += $path
        }
    }
    $found += 'C:\Jeux\Pet Soccer', 'C:\Jeux', 'C:\Games\Pet Soccer', "${env:ProgramFiles(x86)}\Pet Soccer", "$env:ProgramFiles\Pet Soccer",
              "${env:ProgramFiles(x86)}\Techland\Pet Soccer"
    foreach ($dir in $found) {
        $dir = Resolve-GameDir $dir
        if (-not $dir) { continue }
        $dir = (Resolve-Path $dir).Path
        if ($Quiet) { return $dir }
        # trouvé tout seul : on demande avant de toucher à ce dossier (il peut y avoir plusieurs copies du jeu)
        Write-Host "Pet Soccer trouvé dans : $dir"
        $verb = if ($Uninstall) { 'Retirer le mod de' } else { 'Installer le mod dans' }
        if ((Read-Host "$verb ce dossier ? (o/n)") -match '^[oOyY]') { return $dir }
        break
    }
    if ($Quiet) { Stop-Install 'Dossier du jeu introuvable : donne-le avec -Game.' }
    Write-Host 'Choisis le dossier de Pet Soccer (celui de PetSoccer.exe) dans la fenêtre qui s''ouvre.'
    Add-Type -AssemblyName System.Windows.Forms
    $dialog = New-Object System.Windows.Forms.FolderBrowserDialog
    $dialog.Description = 'Dossier où Pet Soccer est installé (celui de PetSoccer.exe)'
    $dialog.ShowNewFolderButton = $false
    if ($dialog.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) { Stop-Install 'Aucun dossier choisi.' }
    $dir = Resolve-GameDir $dialog.SelectedPath
    if (-not $dir) {
        Stop-Install "Pet Soccer n'est pas dans « $($dialog.SelectedPath) » (PetSoccer.exe, code.pak et Data doivent s'y trouver)."
    }
    return $dir
}

function Test-CanWrite([string]$Dir) {
    $probe = Join-Path $Dir ('mod_ecriture_' + [Guid]::NewGuid().ToString('N') + '.tmp')
    try {
        [IO.File]::WriteAllText($probe, 'x')
        Remove-Item $probe -Force
        return $true
    } catch {
        return $false
    }
}

function Get-RelativeFiles([string]$Root) {
    return @(Get-ChildItem $Root -Recurse -File | ForEach-Object { $_.FullName.Substring($Root.Length + 1) })
}

$ShortcutName = 'Pet Soccer (mod).lnk'

# Raccourci du bureau vers le lanceur : il met le mod à jour puis lance le jeu
function New-GameShortcut([string]$GameDir) {
    $desktop = [Environment]::GetFolderPath('Desktop')
    if (-not $desktop -or -not (Test-Path $desktop)) { return }
    $shell = New-Object -ComObject WScript.Shell
    $link = $shell.CreateShortcut((Join-Path $desktop $ShortcutName))
    $link.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $link.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$(Join-Path $GameDir 'mod_maj\update.ps1')`""
    $link.WorkingDirectory = $GameDir
    $link.IconLocation = (Join-Path $GameDir 'PetSoccer.exe') + ',0'
    $link.Description = 'Pet Soccer avec le mod (mise à jour automatique)'
    $link.Save()
}

# Raccourci du bureau retiré, s'il mène à ce dossier du jeu
function Remove-GameShortcut([string]$GameDir) {
    $path = Join-Path ([Environment]::GetFolderPath('Desktop')) $ShortcutName
    if (-not (Test-Path $path)) { return }
    $link = (New-Object -ComObject WScript.Shell).CreateShortcut($path)
    if ($link.Arguments -like "*$GameDir\mod_maj\*") { Remove-Item $path -Force }
}

# Adresse et port du serveur écrits dans un online.scr, ou $null
# Langue de l'édition du jeu installée, d'après son texts.scr d'origine (le mod ne le remplace plus, mais les
# versions d'avant la 1.12 le faisaient : l'original est alors dans mod_backup) : fr, en, pl, ou '' (autre édition).
function Get-EditionLang([string]$GameDir, [string]$BackupDir) {
    foreach ($p in (Join-Path $BackupDir 'Data\texts.scr'), (Join-Path $GameDir 'Data\texts.scr')) {
        if (-not (Test-Path $p)) { continue }
        $text = [IO.File]::ReadAllText($p, $Enc)
        $m = [regex]::Match($text, 'String\(\s*"MenuMainMatch"\s*,\s*"([^"]*)"')
        if (-not $m.Success) { continue }
        switch ($m.Groups[1].Value.Trim()) {
            'mecz'  { return 'pl' }
            'match' {
                # « match » : édition française ou anglaise
                if ($text -match 'String\(\s*"MenuMainOptions"\s*,\s*"options"' -and $text -match '"CLDefaultPlayerName"\s*,\s*"Player"') { return 'en' }
                return 'fr'
            }
            default { return '' }
        }
    }
    return ''
}

function Get-ServerLine([string]$Path) {
    if (-not (Test-Path $Path)) { return $null }
    $match = [regex]::Match([IO.File]::ReadAllText($Path, $Enc), '(?m)^Server\("([^"]*)",\s*(\d+)\)')
    if ($match.Success) { return @{ Host = $match.Groups[1].Value; Port = [int]$match.Groups[2].Value } }
    return $null
}

# ---------------------------------------------------------------------------------------------------------------

# Une erreur imprévue ne doit pas fermer la fenêtre avant qu'on ait pu la lire
trap { Stop-Install $_.Exception.Message }

Write-Host '=== Mod de Pet Soccer ==='
$modInfo = @{}
foreach ($line in [IO.File]::ReadAllLines((Join-Path $Here 'mod.txt'))) {
    $parts = $line.Split('=', 2)
    if ($parts.Count -eq 2) { $modInfo[$parts[0].Trim()] = $parts[1].Trim() }
}

$GameDir = Find-GameDir
Write-Host "Jeu : $GameDir"
if (Get-Process 'PetSoccer.bum', 'PetSoccer' -ErrorAction SilentlyContinue) {
    Stop-Install 'Pet Soccer est ouvert : ferme le jeu, puis relance l''installation.'
}

if (-not (Test-CanWrite $GameDir)) {
    # Jeu installé dans Program Files : il faut les droits d'administrateur
    $admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
        [Security.Principal.WindowsBuiltInRole]::Administrator)
    if ($admin -or $Quiet) { Stop-Install "Impossible d'écrire dans « $GameDir »." }
    Write-Host 'Ce dossier demande les droits d''administrateur : Windows va te demander de les accorder.'
    $relaunch = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"", '-Game', "`"$GameDir`"")
    if ($Server) { $relaunch += @('-Server', "`"$Server`"") }
    if ($Port -gt 0) { $relaunch += @('-Port', $Port) }
    if ($Uninstall) { $relaunch += '-Uninstall' }
    Start-Process powershell -Verb RunAs -ArgumentList $relaunch
    exit 0
}

$Backup   = Join-Path $GameDir 'mod_backup'
$ListPath = Join-Path $Backup 'fichiers_du_mod.txt'

# --- désinstallation ---
if ($Uninstall) {
    if (-not (Test-Path (Join-Path $Backup 'code.pak'))) { Stop-Install 'Le mod n''est pas installé dans ce dossier (pas de mod_backup).' }
    $installed = @()
    if (Test-Path $ListPath) { $installed = @([IO.File]::ReadAllLines($ListPath) | Where-Object { $_ }) }
    $originals = @(Get-RelativeFiles $Backup | Where-Object { $_ -ne 'fichiers_du_mod.txt' })
    $removed = 0
    foreach ($rel in $installed) {
        # fichier ajouté par le mod : retiré. Ceux qui remplaçaient un original sont remis juste après.
        $target = Join-Path $GameDir $rel
        if (($originals -notcontains $rel) -and (Test-Path $target)) { Remove-Item $target -Force; $removed++ }
    }
    foreach ($rel in $originals) {
        Copy-Item (Join-Path $Backup $rel) (Join-Path $GameDir $rel) -Force
    }
    Remove-Item $Backup -Recurse -Force
    # la langue du mod (le jeu d'origine n'a que celle de son édition)
    Remove-Item (Join-Path $GameDir 'lang.dat') -Force -ErrorAction SilentlyContinue
    # le lanceur
    Remove-Item (Join-Path $GameDir 'mod_maj') -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item (Join-Path $GameDir 'Jouer.bat') -Force -ErrorAction SilentlyContinue
    Remove-GameShortcut $GameDir
    Write-Host "Mod retiré : $($originals.Count) fichiers d'origine remis, $removed fichiers du mod supprimés." -ForegroundColor Green
    Write-Host 'Tes sauvegardes (*.dat) sont restées en place.'
    if (-not $Quiet) { Read-Host 'Appuie sur Entrée pour fermer' | Out-Null }
    exit 0
}

# --- installation ---
$classFiles = @(Get-ChildItem $Classes -Filter *.class -File)
$dataFiles  = @(Get-RelativeFiles $Data)
if ($classFiles.Count -eq 0 -or $dataFiles.Count -eq 0) { Stop-Install 'Le paquet du mod est incomplet (dossiers classes et data).' }

# Copie des originaux, une seule fois : une mise à jour du mod repart toujours du jeu d'origine
$first = -not (Test-Path (Join-Path $Backup 'code.pak'))
if ($first) {
    New-Item -ItemType Directory -Force $Backup | Out-Null
    Copy-Item (Join-Path $GameDir 'code_inf.pak') $Backup -Force
    Copy-Item (Join-Path $GameDir 'code.pak') $Backup -Force
}
$oldServer = Get-ServerLine (Join-Path $GameDir 'Data\online.scr')   # mise à jour : l'adresse déjà réglée
$known = @()
if (Test-Path $ListPath) { $known = @([IO.File]::ReadAllLines($ListPath) | Where-Object { $_ }) }
foreach ($rel in $dataFiles) {
    $target = Join-Path $GameDir $rel
    $saved  = Join-Path $Backup $rel
    # un fichier du jeu que le mod remplace : gardé, sauf s'il vient déjà d'une version précédente du mod
    if ((Test-Path $target) -and -not (Test-Path $saved) -and ($known -notcontains $rel)) {
        New-Item -ItemType Directory -Force (Split-Path -Parent $saved) | Out-Null
        Copy-Item $target $saved -Force
    }
}

$sha = (Get-FileHash (Join-Path $Backup 'code.pak') -Algorithm SHA256).Hash.ToLower()
if ($modInfo['code_pak_sha256'] -and $sha -ne $modInfo['code_pak_sha256']) {
    Write-Host ''
    Write-Host 'ATTENTION : ton code.pak n''est pas celui de la version du jeu pour laquelle ce mod est fait' -ForegroundColor Yellow
    Write-Host '(autre édition du jeu, ou fichier déjà modifié). Le jeu risque de ne pas démarrer.' -ForegroundColor Yellow
    Write-Host 'La désinstallation (Desinstaller.bat) remet tes fichiers comme avant.'
    if (-not $Quiet -and (Read-Host 'Installer quand même ? (o/n)') -notmatch '^[oOyY]') {
        if ($first) { Remove-Item $Backup -Recurse -Force }
        Stop-Install 'Installation annulée, rien n''a été changé.'
    }
}

# Ce que la suite change dans le jeu, copié avant : remis si l'installation échoue en cours de route
$touched = @('code.pak', 'code_inf.pak', 'lang.dat', 'Jouer.bat', 'mod_maj\update.ps1', 'mod_maj\mod.txt',
             'mod_backup\fichiers_du_mod.txt') + $dataFiles + $known + @($known | ForEach-Object { "mod_backup\$_" })
Save-BeforeInstall $GameDir $touched

# code.pak : l'original + les classes du mod
$pak = Join-Path $GameDir 'code.pak'
Copy-Item (Join-Path $Backup 'code.pak') $pak -Force
$zip = [IO.Compression.ZipFile]::Open($pak, 'Update')
try {
    foreach ($cls in $classFiles) {
        $old = $zip.GetEntry($cls.Name)
        if ($old) { $old.Delete() }
        [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $cls.FullName, $cls.Name) | Out-Null
    }
} finally { $zip.Dispose() }

# code_inf.pak : la liste de toutes les classes de code.pak (une par ligne, CRLF, tri sans casse). Le moteur
# s'en sert pour créer un objet par son nom : une classe absente de la liste fait planter le jeu.
$zip = [IO.Compression.ZipFile]::OpenRead($pak)
try {
    [string[]]$names = @($zip.Entries | Where-Object { $_.FullName.EndsWith('.class') } | ForEach-Object { $_.FullName })
} finally { $zip.Dispose() }
[Array]::Sort($names, [StringComparer]::OrdinalIgnoreCase)
[IO.File]::WriteAllText((Join-Path $GameDir 'code_inf.pak'), (($names | ForEach-Object { "$_`r`n" }) -join ''), [Text.Encoding]::ASCII)

# Données
foreach ($rel in $dataFiles) {
    $target = Join-Path $GameDir $rel
    New-Item -ItemType Directory -Force (Split-Path -Parent $target) | Out-Null
    Copy-Item (Join-Path $Data $rel) $target -Force
}

# Langue de l'édition installée, lue avant de remettre son texts.scr d'origine juste en dessous
$editionLang = Get-EditionLang $GameDir $Backup

# Fichiers qu'une version précédente du mod installait et que celle-ci ne livre plus (ex. Data\texts.scr, remplacé
# par Data\lang\<langue>\texts.scr en 1.12) : l'original du jeu revient, ou le fichier du mod est retiré
foreach ($rel in @($known | Where-Object { $dataFiles -notcontains $_ })) {
    $target = Join-Path $GameDir $rel
    $saved  = Join-Path $Backup $rel
    if (Test-Path $saved) {
        Copy-Item $saved $target -Force
        Remove-Item $saved -Force
    } elseif (Test-Path $target) {
        Remove-Item $target -Force
    }
}
$known = @($known | Where-Object { $dataFiles -contains $_ })

# Langue du jeu (lang.dat, réglable dans Options) : celle déjà choisie est gardée ; sinon celle de l'installeur,
# sinon celle de l'édition du jeu, sinon le français
$langPath = Join-Path $GameDir 'lang.dat'
if (-not (Test-Path $langPath)) {
    $code = if (@('fr', 'en', 'pl') -contains $Lang) { $Lang } elseif ($editionLang) { $editionLang } else { 'fr' }
    [IO.File]::WriteAllText($langPath, "$code`r`n", [Text.Encoding]::ASCII)
}
$gameLang = ([IO.File]::ReadAllText($langPath)).Trim()

New-Item -ItemType Directory -Force $Backup | Out-Null
[IO.File]::WriteAllLines($ListPath, [string[]]@(@($known + $dataFiles) | Sort-Object -Unique))

# Adresse du serveur : celle demandée ici, sinon celle du paquet, sinon celle déjà réglée dans le jeu, sinon on la demande
$onlinePath = Join-Path $GameDir 'Data\online.scr'
$packed = Get-ServerLine $onlinePath
$address = $Server
$udpPort = $Port
if (-not $address -and $packed -and $packed.Host -ne $LocalHost) { $address = $packed.Host; if ($udpPort -le 0) { $udpPort = $packed.Port } }
if (-not $address -and $oldServer -and $oldServer.Host -ne $LocalHost) { $address = $oldServer.Host; if ($udpPort -le 0) { $udpPort = $oldServer.Port } }
if (-not $address -and -not $Quiet) {
    Write-Host ''
    Write-Host 'Adresse du serveur de jeu en ligne : celui qui l''héberge te la donne (un nom ou une adresse IP).'
    $address = (Read-Host 'Adresse du serveur (Entrée pour la régler plus tard)').Trim()
}
if ($udpPort -le 0) { $udpPort = if ($packed) { $packed.Port } else { 7777 } }
if ($address) {
    if ($address -notmatch '^[A-Za-z0-9.\-]+$') { Stop-Install "« $address » n'est pas une adresse de serveur (lettres, chiffres, points et tirets)." }
    $text = [IO.File]::ReadAllText($onlinePath, $Enc)
    $text = [regex]::Replace($text, '(?m)^Server\("[^"]*",\s*\d+\)', "Server(`"$address`", $udpPort)")
    [IO.File]::WriteAllText($onlinePath, $text, $Enc)
}

# Lanceur : mod_maj\update.ps1 garde le mod.txt de cette version pour savoir s'il y en a une plus récente
$launcher = $false
if (Test-Path (Join-Path $Here 'update.ps1')) {
    $updateDir = Join-Path $GameDir 'mod_maj'
    New-Item -ItemType Directory -Force $updateDir | Out-Null
    Copy-Item (Join-Path $Here 'update.ps1'), (Join-Path $Here 'mod.txt') $updateDir -Force
    Copy-Item (Join-Path $Here 'Jouer.bat') $GameDir -Force
    # pas en mode silencieux : une mise à jour par le lanceur garde le raccourci déjà là (et les tests n'en font pas)
    if (-not $Quiet) {
        try { New-GameShortcut $GameDir } catch { Write-Host "Raccourci du bureau non créé : $($_.Exception.Message)" }
    }
    $launcher = $true
}

# installation finie : la copie d'avant ne sert plus
Remove-Item $Restore -Recurse -Force -ErrorAction SilentlyContinue
$Restore = $null

Write-Host ''
Write-Host "Mod installé (version $($modInfo['release']), version en ligne $($modInfo['version']), paquet du $($modInfo['date'])) : $($classFiles.Count) classes, $($dataFiles.Count) fichiers." -ForegroundColor Green
Write-Host "Langue du jeu : $gameLang (modifiable dans Options)"
if ($address) {
    Write-Host "Serveur en ligne : $address, port UDP $udpPort"
} else {
    Write-Host 'Serveur en ligne : pas encore réglé. Relance Installer.bat quand tu as l''adresse,'
    Write-Host 'ou écris-la dans Data\online.scr, ligne Server("adresse", 7777).'
}
if ($launcher) {
    Write-Host 'Lance le jeu avec le raccourci « Pet Soccer (mod) » du bureau (ou Jouer.bat dans le dossier du jeu) :'
    Write-Host 'il installe tout seul les nouvelles versions du mod avant de lancer le jeu.'
} else {
    Write-Host 'Lance le jeu comme d''habitude : le bouton « en ligne » est au menu principal.'
}
Write-Host 'Fichiers d''origine gardés dans mod_backup : Desinstaller.bat les remet.'
if (-not $Quiet) { Read-Host 'Appuie sur Entrée pour fermer' | Out-Null }
exit 0

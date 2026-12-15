<#
  Essai de la remise en état de install.ps1, sur un faux jeu (pas besoin de l'ISO) :
    1. installe une version 1 du mod ;
    2. installe une version 2 qui échoue en cours de route (adresse de serveur refusée, après que code.pak,
       code_inf.pak et les données ont été changés) : le jeu doit être exactement comme après la version 1 ;
    3. installe la version 2 normalement : elle est en place, sans copie de restauration qui traîne.

    powershell -ExecutionPolicy Bypass -File mods/installer/test_rollback.ps1
#>
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Installer = Join-Path $PSScriptRoot 'install.ps1'
$Work = Join-Path ([IO.Path]::GetTempPath()) ('PetSoccerMod-rollback-' + [Guid]::NewGuid().ToString('N'))
$Game = Join-Path $Work 'Pet Soccer'   # un espace dans le chemin, comme une vraie installation
$script:checks = 0

function Check([string]$What, [bool]$Ok) {
    $script:checks++
    if ($Ok) { Write-Host "OK    $What" } else { Write-Host "ECHEC $What" -ForegroundColor Red; exit 1 }
}

function Write-Text([string]$Path, [string]$Text) {
    New-Item -ItemType Directory -Force (Split-Path -Parent $Path) | Out-Null
    [IO.File]::WriteAllText($Path, $Text, [Text.Encoding]::GetEncoding(1252))
}

# Un paquet du mod comme celui de mods/package.ps1 : install.ps1, mod.txt, classes\, data\
function New-Package([string]$Name, [string]$Release, [hashtable]$Files) {
    $pkg = Join-Path $Work $Name
    New-Item -ItemType Directory -Force $pkg | Out-Null
    Copy-Item $Installer, (Join-Path $PSScriptRoot 'update.ps1'), (Join-Path $PSScriptRoot 'Jouer.bat') $pkg
    [IO.File]::WriteAllLines((Join-Path $pkg 'mod.txt'), [string[]]@("release=$Release", 'version=20', 'date=2026-12-15'))
    Write-Text (Join-Path $pkg "classes\Mod$($Release.Replace('.', '')).class") "classe $Release"
    Write-Text (Join-Path $pkg 'classes\ModCommon.class') "commune $Release"
    foreach ($rel in $Files.Keys) { Write-Text (Join-Path $pkg "data\$rel") $Files[$rel] }
    return $pkg
}

function Install([string]$Pkg, [string[]]$More = @()) {
    $cmd = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $Pkg 'install.ps1'), '-Game', $Game, '-Quiet', '-Lang', 'fr') + $More
    $out = & powershell @cmd 2>&1 | Out-String
    return @{ Code = $LASTEXITCODE; Out = $out }
}

# Noms des classes de code.pak (zip refermé tout de suite : l'installation suivante le réécrit)
function Get-PakNames {
    $z = [IO.Compression.ZipFile]::OpenRead((Join-Path $Game 'code.pak'))
    try { return @($z.Entries | ForEach-Object { $_.Name }) } finally { $z.Dispose() }
}

# Empreinte de chaque fichier du jeu (chemin relatif -> SHA-256)
function Get-State {
    $state = @{}
    foreach ($f in Get-ChildItem $Game -Recurse -File) {
        $state[$f.FullName.Substring($Game.Length + 1)] = (Get-FileHash $f.FullName -Algorithm SHA256).Hash
    }
    return $state
}

function Same-State([hashtable]$A, [hashtable]$B) {
    if ($A.Count -ne $B.Count) { return $false }
    foreach ($k in $A.Keys) { if ($B[$k] -ne $A[$k]) { return $false } }
    return $true
}

try {
    # --- le faux jeu : PetSoccer.exe, code.pak (un zip de classes), code_inf.pak, Data\
    New-Item -ItemType Directory -Force (Join-Path $Game 'Data') | Out-Null
    Write-Text (Join-Path $Game 'PetSoccer.exe') 'exe'
    $pak = Join-Path $Game 'code.pak'
    $zip = [IO.Compression.ZipFile]::Open($pak, 'Create')
    try {
        $entry = $zip.CreateEntry('Game.class')
        $w = New-Object IO.StreamWriter($entry.Open()); $w.Write('jeu'); $w.Dispose()
    } finally { $zip.Dispose() }
    Write-Text (Join-Path $Game 'code_inf.pak') "Game.class`r`n"
    Write-Text (Join-Path $Game 'Data\teams.scr') 'equipes d''origine'
    Write-Text (Join-Path $Game 'settings.dat') 'sauvegarde du joueur'

    $online = "Server(`"jeu.exemple.org`", 7777)`r`n"
    $v1 = New-Package 'v1' '3.0' @{ 'Data\teams.scr' = 'equipes 3.0'; 'Data\online.scr' = $online; 'Data\ancien.scr' = 'fichier de la 3.0' }
    $v2 = New-Package 'v2' '3.1' @{ 'Data\teams.scr' = 'equipes 3.1'; 'Data\online.scr' = $online; 'Data\nouveau.scr' = 'fichier de la 3.1' }

    # --- 1. version 1
    $r = Install $v1
    Check "version 1 installée (code $($r.Code))" ($r.Code -eq 0)
    $after1 = Get-State
    Check 'version 1 : sa classe dans code.pak' ((Get-PakNames) -contains 'Mod30.class')
    Check 'version 1 : pas de copie de restauration laissée' (-not (Test-Path (Join-Path $Game 'mod_restauration')))

    # --- 2. version 2 qui échoue après avoir changé code.pak et les données
    $r = Install $v2 @('-Server', 'adresse refusée!')
    Check "version 2 coupée : échec signalé (code $($r.Code))" ($r.Code -eq 1)
    Check 'version 2 coupée : le retour en arrière est annoncé' ($r.Out -match 'comme avant l''installation')
    $after2 = Get-State
    Check 'version 2 coupée : le jeu est exactement comme après la version 1' (Same-State $after1 $after2)
    Check 'version 2 coupée : Data\nouveau.scr retiré, Data\ancien.scr remis' (
        -not (Test-Path (Join-Path $Game 'Data\nouveau.scr')) -and (Test-Path (Join-Path $Game 'Data\ancien.scr')))
    Check 'version 2 coupée : mod_maj\mod.txt dit toujours 3.0 (le lanceur réessaiera)' (
        (Get-Content (Join-Path $Game 'mod_maj\mod.txt')) -contains 'release=3.0')
    Check 'version 2 coupée : pas de copie de restauration laissée' (-not (Test-Path (Join-Path $Game 'mod_restauration')))

    # --- 3. version 2 normale
    $r = Install $v2
    Check "version 2 installée (code $($r.Code))" ($r.Code -eq 0)
    $names = Get-PakNames
    Check 'version 2 : sa classe dans code.pak, plus celle de la 3.0' (($names -contains 'Mod31.class') -and ($names -notcontains 'Mod30.class'))
    Check 'version 2 : Data\teams.scr de la 3.1' ((Get-Content (Join-Path $Game 'Data\teams.scr') -Raw) -eq 'equipes 3.1')
    Check 'version 2 : pas de copie de restauration laissée' (-not (Test-Path (Join-Path $Game 'mod_restauration')))
    Check 'sauvegarde du joueur jamais touchée' ((Get-Content (Join-Path $Game 'settings.dat') -Raw) -eq 'sauvegarde du joueur')

    Write-Host "$script:checks vérifications réussies"
} finally {
    Remove-Item $Work -Recurse -Force -ErrorAction SilentlyContinue
}

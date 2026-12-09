<#
  Fabrique le paquet du mod à donner aux amis : build\PetSoccerMod.zip (voir notes\online.md, « Installeur »).

  Le paquet contient le mod, pas le jeu : les classes compilées, les fichiers de données de mods\data et
  l'installeur de mods\installer, qui les applique sur la copie du jeu de chacun. Rien de personnel n'y
  entre : ni sauvegardes (*.dat), ni compte en ligne (online.dat), ni debugconf.scr.

      powershell -ExecutionPolicy Bypass -File mods\package.ps1 -Server monadresse.duckdns.org

  -Server  : adresse du serveur écrite dans le online.scr du paquet (nom ou IP publique de celui qui héberge
             server\server.py). Sans elle, l'installeur la demande à chaque ami.
  -Port    : port UDP du serveur (7777 par défaut)
  -NoBuild : ne relance pas mods\build.ps1 avant (les classes de build\classes sont prises telles quelles)
  -Setup   : fabrique aussi build\PetSoccerOnline-Setup.exe, l'installeur en un seul fichier pour les nouveaux
             joueurs (mods\setup, Inno Setup 6). Si pet_soccer.iso est à la racine du dépôt, le jeu est dedans.
             Demande -Server : cet installeur ne pose pas de question au joueur.
  -Publish : publie sur GitHub (outil gh), dans la release de tag v<version> (ModVersion.RELEASE, ex. v1.12,
             titre Pet_Soccer_Online_v1.12) : PetSoccerMod-update.zip (le mod seul, sans l'ISO : c'est ce que
             télécharge le lanceur des joueurs, update.ps1, au prochain lancement). La release est créée si
             elle n'existe pas, avec mods\release-notes.md : pour écrire les notes avant, crée-la toi-même
             (gh release create v1.12 ...). L'installeur n'y va pas : il est sur le VPS (-Vps).
  -Vps     : avec -Setup, envoie PetSoccerOnline-Setup.exe sur le VPS par SSH (scp), dans ~/pet_soccer/downloads :
             le bouton du site (/api/download) le sert aussitôt (le site n'est redémarré qu'au tout premier
             envoi). Ex. -Vps ubuntu@gostycorp.dev
  -VpsDir  : dossier du dépôt sur le VPS (pet_soccer par défaut, relatif au dossier personnel)

  La version du mod (montrée au menu principal) est ModVersion.RELEASE dans mods\java\ModVersion.java :
  l'augmenter avant chaque nouveau paquet, sinon le lanceur des joueurs ne verra pas la mise à jour.
#>
param([string]$Server = '', [int]$Port = 7777, [switch]$NoBuild, [switch]$Setup, [switch]$Publish,
      [string]$Vps = '', [string]$VpsDir = 'pet_soccer')

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem

$Root     = Split-Path -Parent $PSScriptRoot
$Pristine = Join-Path $Root 'game_pristine'
$Classes  = Join-Path $Root 'build\classes'
$DataSrc  = Join-Path $PSScriptRoot 'data'
$Tools    = Join-Path $PSScriptRoot 'installer'
$Out      = Join-Path $Root 'build\PetSoccerMod'
$Zip      = Join-Path $Root 'build\PetSoccerMod.zip'
$enc      = [Text.Encoding]::GetEncoding(1252)   # les .scr sont en cp1252 + CRLF
$bom      = New-Object Text.UTF8Encoding($true)

if ($Server -and $Server -notmatch '^[A-Za-z0-9.\-]+$') { throw "« $Server » n'est pas une adresse de serveur." }
if ($Vps -and -not $Setup) { throw '-Vps envoie l''installeur : il faut aussi -Setup.' }
if ($Setup -and -not $Server) { throw '-Setup demande -Server : l''installeur en un seul fichier ne demande pas l''adresse au joueur.' }

# Garde-fou : le paquet est compilé depuis le disque, pas depuis git. Le code des vidéos (branche videos :
# ModRace, ModShots, RaceMode...) ne doit jamais partir dans une version publiée.
$branch = (& git -C $Root rev-parse --abbrev-ref HEAD).Trim()
if ($branch -ne 'master') { throw "Branche « $branch » : le paquet se fait depuis master (git checkout master)." }
$dirty = @(& git -C $Root status --porcelain --untracked-files=all -- mods/java)
if ($dirty.Count -gt 0) {
    throw "mods\java a des fichiers modifiés ou non commités : commite-les sur master ou range-les (branche videos).`n$($dirty -join "`n")"
}

if (-not $NoBuild) {
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'build.ps1') | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Le build a échoué (jeu ouvert ?) : lance mods\build.ps1 pour voir pourquoi.' }
}
$classFiles = @(Get-ChildItem $Classes -Filter *.class -File -ErrorAction SilentlyContinue)
if ($classFiles.Count -eq 0) { throw 'build\classes est vide : lance d''abord mods\build.ps1.' }
# Avec -NoBuild, build\classes peut venir d'un build fait sur la branche videos : une classe Mod* sans source
# dans mods\java (ModRace, ModShots...) le trahit.
$orphans = @($classFiles | ForEach-Object { ($_.BaseName -split '\$')[0] } | Sort-Object -Unique |
    Where-Object { $_ -like 'Mod*' -and -not (Test-Path (Join-Path $PSScriptRoot "java\$_.java")) })
if ($orphans.Count -gt 0) { throw "build\classes contient $($orphans -join ', ') sans source sur master : relance sans -NoBuild." }

if (Test-Path $Out) { Remove-Item $Out -Recurse -Force }
New-Item -ItemType Directory -Force (Join-Path $Out 'classes'), (Join-Path $Out 'data') | Out-Null

# Classes du mod
Copy-Item $classFiles.FullName (Join-Path $Out 'classes')

# Données : tout mods\data, sauf debugconf.scr (mode debug et réglages de test de ce PC)
robocopy $DataSrc (Join-Path $Out 'data') /E /XF debugconf.scr /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy a échoué ($LASTEXITCODE)" }
$dataCount = @(Get-ChildItem (Join-Path $Out 'data') -Recurse -File).Count

# online.scr du paquet : l'adresse du serveur pour les amis. Sans -Server elle reste 127.0.0.1, et
# l'installeur la demande.
$onlinePath = Join-Path $Out 'data\Data\online.scr'
$text = [IO.File]::ReadAllText($onlinePath, $enc)
$address = if ($Server) { $Server } else { '127.0.0.1' }
$text = [regex]::Replace($text, '(?m)^Server\("[^"]*",\s*\d+\)', "Server(`"$address`", $Port)")
[IO.File]::WriteAllText($onlinePath, $text, $enc)

# Installeur. PowerShell 5 et le Bloc-notes ne lisent les accents d'un fichier UTF-8 qu'avec sa marque
# d'en-tête (BOM) ; cmd.exe veut des fins de ligne CRLF dans un .bat.
foreach ($name in 'install.ps1', 'update.ps1', 'LISEZMOI.txt') {
    $content = [IO.File]::ReadAllText((Join-Path $Tools $name), [Text.Encoding]::UTF8) -replace "`r?`n", "`r`n"
    [IO.File]::WriteAllText((Join-Path $Out $name), $content, $bom)
}
foreach ($name in 'Installer.bat', 'Desinstaller.bat', 'Jouer.bat') {
    $content = [IO.File]::ReadAllText((Join-Path $Tools $name), [Text.Encoding]::ASCII) -replace "`r?`n", "`r`n"
    [IO.File]::WriteAllText((Join-Path $Out $name), $content, [Text.Encoding]::ASCII)
}

# mod.txt : ce que l'installeur doit savoir du paquet
$version = [regex]::Match([IO.File]::ReadAllText((Join-Path $PSScriptRoot 'java\ModNet.java')), '_MOD_VERSION\s*=\s*(\d+)').Groups[1].Value
$sha = (Get-FileHash (Join-Path $Pristine 'code.pak') -Algorithm SHA256).Hash.ToLower()
$release = [regex]::Match([IO.File]::ReadAllText((Join-Path $PSScriptRoot 'java\ModVersion.java')), 'RELEASE\s*=\s*"([0-9.]+)"').Groups[1].Value
if (-not $release) { throw 'Version du mod introuvable (RELEASE dans mods\java\ModVersion.java).' }
$info = @("release=$release", "version=$version", "date=$(Get-Date -Format 'yyyy-MM-dd')", "code_pak_sha256=$sha")
[IO.File]::WriteAllLines((Join-Path $Out 'mod.txt'), [string[]]$info, [Text.Encoding]::ASCII)

# Rien de personnel dans le paquet : il part chez d'autres joueurs. Les .dat de Data\Panel sont les polices du
# jeu (une par langue, voir notes\i18n.md), pas des sauvegardes.
$panel = Join-Path $Out 'data\Data\Panel\'
$leaks = @(Get-ChildItem $Out -Recurse -File | Where-Object {
    ($_.Extension -in '.log', '.db') -or $_.Name -eq 'debugconf.scr' -or
    ($_.Extension -eq '.dat' -and -not $_.FullName.StartsWith($panel, [StringComparison]::OrdinalIgnoreCase)) })
if ($leaks.Count -gt 0) { throw "Fichiers qui ne doivent pas partir : $($leaks.FullName -join ', ')" }

if (Test-Path $Zip) { Remove-Item $Zip -Force }
[IO.Compression.ZipFile]::CreateFromDirectory($Out, $Zip, [IO.Compression.CompressionLevel]::Optimal, $true)

$size = [Math]::Round((Get-Item $Zip).Length / 1MB, 1)
Write-Host "[ok] build\PetSoccerMod.zip : $size Mo, $($classFiles.Count) classes, $dataCount fichiers de données, version $release (en ligne $version)"
if ($Server) {
    Write-Host "     serveur écrit dans le paquet : $Server, port UDP $Port"
} else {
    Write-Host '     pas d''adresse de serveur dans le paquet (-Server) : l''installeur la demandera à chaque ami'
}

if ($Setup) {
    $iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
              "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $iscc) { throw 'Inno Setup 6 introuvable : installe-le (https://jrsoftware.org/isdl.php) ou retire -Setup.' }
    & $iscc /Q "/DModVersion=$release" (Join-Path $PSScriptRoot 'setup\PetSoccerOnline.iss')
    if ($LASTEXITCODE -ne 0) { throw 'La compilation de l''installeur (mods\setup\PetSoccerOnline.iss) a échoué.' }
    $exeSize = [Math]::Round((Get-Item (Join-Path $Root 'build\PetSoccerOnline-Setup.exe')).Length / 1MB, 1)
    $withIso = if (Test-Path (Join-Path $Root 'pet_soccer.iso')) { 'avec le jeu (pet_soccer.iso)' } else { 'sans le jeu : pas de pet_soccer.iso à la racine, le joueur devra choisir son .iso' }
    Write-Host "[ok] build\PetSoccerOnline-Setup.exe : $exeSize Mo, $withIso"
}

if ($Publish) {
    $tag = "v$release"
    # le nom que cherche le lanceur des joueurs (update.ps1)
    $assets = @(Join-Path $Root 'build\PetSoccerMod-update.zip')
    Copy-Item $Zip $assets[0] -Force
    # par cmd : sous PowerShell 5, rediriger la sortie d'erreur d'un programme avec « Stop » arrête le script
    & cmd /c "gh release view $tag >nul 2>&1"
    if ($LASTEXITCODE -eq 0) {
        & gh release upload $tag @assets --clobber
    } else {
        & gh release create $tag @assets --title "Pet_Soccer_Online_$tag" --notes-file (Join-Path $PSScriptRoot 'release-notes.md')
    }
    if ($LASTEXITCODE -ne 0) { throw 'La publication sur GitHub a échoué (gh auth status ?).' }
    Write-Host "[ok] publié sur GitHub : release $tag, $(($assets | ForEach-Object { Split-Path -Leaf $_ }) -join ', ')"
}

if ($Vps) {
    # envoyé sous un autre nom puis renommé : un joueur qui télécharge pendant l'envoi a l'ancien exe en entier
    $exe = Join-Path $Root 'build\PetSoccerOnline-Setup.exe'
    $dir = "$VpsDir/downloads"
    & ssh $Vps "mkdir -p '$dir'"
    if ($LASTEXITCODE -ne 0) { throw "Connexion SSH à $Vps impossible." }
    & ssh $Vps "test -f '$dir/PetSoccerOnline-Setup.exe'"
    $first = $LASTEXITCODE -ne 0
    & scp $exe "${Vps}:$dir/PetSoccerOnline-Setup.exe.part"
    if ($LASTEXITCODE -ne 0) { throw "L'envoi de l'installeur sur $Vps a échoué." }
    & ssh $Vps "mv -f '$dir/PetSoccerOnline-Setup.exe.part' '$dir/PetSoccerOnline-Setup.exe'"
    if ($LASTEXITCODE -ne 0) { throw "Le renommage de l'installeur sur $Vps a échoué." }
    if ($first) {
        # Next ne connaît les fichiers de public/ qu'à son démarrage : une seule fois, au tout premier envoi
        & ssh $Vps "cd '$VpsDir' && docker compose restart web"
        if ($LASTEXITCODE -ne 0) { Write-Warning "Premier envoi : redémarre le site à la main (docker compose restart web)." }
    }
    Write-Host "[ok] installeur envoyé sur le VPS : $Vps, ~/$dir (bouton du site : /api/download)"
}
exit 0

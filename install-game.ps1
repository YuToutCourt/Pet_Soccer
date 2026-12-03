<#
  Aide de PetSoccerOnline-Setup.exe : installe le jeu d'origine depuis son image disque (.iso).

      install-game.ps1 -Iso "C:\...\Pet Soccer.iso"

  Monte l'ISO et lance son installeur, puis attend qu'il se ferme. L'ISO reste monté ensuite (comme après un
  double-clic dessus) : les installeurs de 2002 relancent souvent une copie d'eux-mêmes qui lit encore le disque,
  et le jeu peut vouloir son disque pour démarrer. Windows le démonte au redémarrage.
  Code de sortie : 0 si l'installeur du jeu a été lancé, 1 sinon (le message est sur la sortie).
#>
param([Parameter(Mandatory = $true)][string]$Iso)

$ErrorActionPreference = 'Stop'
try {
    $image = Get-DiskImage -ImagePath $Iso
    if (-not $image.Attached) { $image = Mount-DiskImage -ImagePath $Iso -PassThru }
    $letter = ($image | Get-Volume).DriveLetter
    if (-not $letter) { throw "l'ISO est monté mais n'a pas de lettre de lecteur" }
    $root = "${letter}:\"

    # L'installeur : celui que nomme autorun.inf (ligne open=), sinon un setup.exe à la racine ou un cran plus bas
    $setup = $null
    $autorun = Join-Path $root 'autorun.inf'
    if (Test-Path $autorun) {
        $line = Select-String -Path $autorun -Pattern '^\s*open\s*=\s*(\S+)' | Select-Object -First 1
        if ($line) {
            $candidate = Join-Path $root $line.Matches[0].Groups[1].Value
            if (Test-Path $candidate -PathType Leaf) { $setup = $candidate }
        }
    }
    if (-not $setup) {
        $setup = Get-ChildItem $root -Filter 'setup.exe' -File -Recurse -Depth 1 -ErrorAction SilentlyContinue |
            Select-Object -First 1 -ExpandProperty FullName
    }
    if (-not $setup) { throw "pas d'installeur (setup.exe) dans l'ISO" }

    Start-Process -FilePath $setup -WorkingDirectory (Split-Path -Parent $setup) -Wait
    exit 0
} catch {
    Write-Output $_.Exception.Message
    exit 1
}

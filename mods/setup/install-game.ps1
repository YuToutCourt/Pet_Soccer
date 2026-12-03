<#
  Aide de PetSoccerOnline-Setup.exe : installe le jeu d'origine depuis son image disque (.iso).

      install-game.ps1 -Iso "C:\...\pet_soccer.iso" [-Done fichier]   monte l'ISO, lance son installeur, attend la fin
      install-game.ps1 -Iso "C:\...\pet_soccer.iso" -Dismount         démonte l'ISO (une fois le jeu trouvé)

  L'ISO de Pet Soccer contient un seul installeur NSIS (celui que nomme autorun.inf). Le jeu n'a pas de protection
  CD : l'ISO n'a plus besoin d'être monté une fois le jeu installé.
  -Done : fichier écrit à la fin, avec le code de sortie dedans (l'installeur Inno le guette sans geler sa fenêtre).
  Code de sortie : 0 si l'installeur du jeu a été lancé et s'est fermé (ou l'ISO démonté), 1 sinon.
#>
param([Parameter(Mandatory = $true)][string]$Iso, [string]$Done = '', [switch]$Dismount)

$ErrorActionPreference = 'Stop'
$code = 1
try {
    if ($Dismount) {
        if ((Get-DiskImage -ImagePath $Iso).Attached) { Dismount-DiskImage -ImagePath $Iso | Out-Null }
        $code = 0
    } else {
        $image = Get-DiskImage -ImagePath $Iso
        if (-not $image.Attached) { $image = Mount-DiskImage -ImagePath $Iso -Access ReadOnly -PassThru }
        # la lettre de lecteur arrive parfois une ou deux secondes après le montage
        $letter = $null
        for ($i = 0; $i -lt 40 -and -not $letter; $i++) {
            $letter = (Get-DiskImage -ImagePath $Iso | Get-Volume -ErrorAction SilentlyContinue).DriveLetter
            if (-not $letter) { Start-Sleep -Milliseconds 500 }
        }
        if (-not $letter) { throw "l'ISO est monté mais n'a pas de lettre de lecteur" }
        $root = "${letter}:\"

        # L'installeur : celui que nomme autorun.inf (ligne open=), sinon un .exe à la racine
        $setup = $null
        $autorun = Join-Path $root 'autorun.inf'
        if (Test-Path $autorun) {
            $line = Select-String -Path $autorun -Pattern '^\s*open\s*=\s*(.+?)\s*$' | Select-Object -First 1
            if ($line) {
                $candidate = Join-Path $root $line.Matches[0].Groups[1].Value.Trim('"')
                if (Test-Path $candidate -PathType Leaf) { $setup = $candidate }
            }
        }
        if (-not $setup) {
            $setup = Get-ChildItem $root -Filter '*.exe' -File -ErrorAction SilentlyContinue |
                Sort-Object { $_.Name -notmatch 'setup|install' }, { -$_.Length } |
                Select-Object -First 1 -ExpandProperty FullName
        }
        if (-not $setup) { throw "pas d'installeur (.exe) dans l'ISO" }

        Write-Output "installeur du jeu : $setup"
        $started = Get-Date
        Start-Process -FilePath $setup -WorkingDirectory (Split-Path -Parent $setup) -Wait
        # l'installeur peut se relancer (copie de lui-même, fenêtre de fin) : on attend aussi tout programme
        # lancé depuis l'ISO ou portant son nom, pour ne pas installer le mod pendant qu'il copie encore le jeu
        $name = [IO.Path]::GetFileNameWithoutExtension($setup)
        do {
            Start-Sleep -Seconds 1
            $running = @(Get-Process -ErrorAction SilentlyContinue | Where-Object {
                $_.ProcessName -eq $name -or ($_.Path -and $_.Path.StartsWith($root, [StringComparison]::OrdinalIgnoreCase))
            })
        } while ($running.Count -gt 0)
        Write-Output 'installeur du jeu fermé'
        $code = 0

        # Case « Lancer Pet Soccer » laissée cochée à la fin de l'installeur du jeu : le jeu d'origine démarre.
        # Le mod ne peut pas s'installer jeu ouvert, et ce premier lancement crée un profil (settings.dat) réglé en
        # difficulté Normal, que le mod garderait. On ferme ce jeu-là, puis on retire le profil qu'il vient de créer :
        # le jeu lancé avec le mod en crée un neuf, en difficulté Classé.
        $game = $null
        for ($i = 0; $i -lt 6; $i++) {
            $game = @(Get-Process 'PetSoccer', 'PetSoccer.bum' -ErrorAction SilentlyContinue |
                Where-Object { -not $_.StartTime -or $_.StartTime -ge $started })
            if ($game.Count -gt 0) { break }
            Start-Sleep -Seconds 1
        }
        if ($game.Count -gt 0) {
            $dirs = @($game | ForEach-Object { if ($_.Path) { Split-Path -Parent $_.Path } } | Select-Object -Unique)
            $game | Stop-Process -Force -ErrorAction SilentlyContinue
            $game | Wait-Process -Timeout 15 -ErrorAction SilentlyContinue
            Write-Output 'jeu d''origine lancé par son installeur : fermé'
            # jeu dans Program Files lancé sans droits d'administrateur : Windows redirige ses écritures vers VirtualStore
            $virtual = @($dirs | ForEach-Object { Join-Path $env:LOCALAPPDATA ('VirtualStore\' + $_.Substring(3)) })
            foreach ($dir in $dirs + $virtual) {
                foreach ($save in Get-ChildItem $dir -Filter 'settings.dat' -File -ErrorAction SilentlyContinue) {
                    if ($save.CreationTime -ge $started) {
                        Remove-Item $save.FullName -Force
                        Write-Output "profil créé par le jeu d'origine retiré : $($save.FullName)"
                    }
                }
            }
        }

        # Le raccourci de bureau que l'installeur du jeu vient de créer lance le jeu sans le lanceur, donc sans les
        # mises à jour du mod : on le retire, le joueur n'a ainsi que « Pet Soccer (mod) » sur son bureau
        try {
            $shell = New-Object -ComObject WScript.Shell
            foreach ($desktop in [Environment]::GetFolderPath('CommonDesktopDirectory'), [Environment]::GetFolderPath('Desktop')) {
                if (-not $desktop -or -not (Test-Path $desktop)) { continue }
                foreach ($lnk in Get-ChildItem $desktop -Filter '*.lnk' -File | Where-Object { $_.CreationTime -ge $started }) {
                    $target = $shell.CreateShortcut($lnk.FullName).TargetPath
                    if ($target -and (Split-Path -Leaf $target) -in 'PetSoccer.exe', 'PetSoccer.bum') {
                        Remove-Item $lnk.FullName -Force
                        Write-Output "raccourci du jeu d'origine retiré : $($lnk.Name)"
                    }
                }
            }
        } catch {
            Write-Output "raccourcis : $($_.Exception.Message)"
        }
    }
} catch {
    Write-Output $_.Exception.Message
}
if ($Done) { [IO.File]::WriteAllText($Done, [string]$code) }
exit $code

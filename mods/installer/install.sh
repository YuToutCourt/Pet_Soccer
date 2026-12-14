#!/usr/bin/env bash
# Pet Soccer — applique le mod de YuToutCourt à un dossier du jeu, sous Linux.
#
#   ./install.sh --game ~/Jeux/"Pet Soccer"          # applique le mod
#   ./install.sh                                      # demande le dossier, puis la langue
#   ./install.sh --game ... --lang fr                # sans question, langue fixée
#   ./install.sh --game ... --zip mod.zip            # depuis un zip déjà téléchargé
#   ./install.sh --game ... --uninstall              # remet le jeu d'origine
#   ./install.sh --game ... --no-shortcut            # sans entrée dans le menu d'applications
#   ./install.sh --plain ...                         # sans couleur ni caractères Unicode
#
# Le script ne touche à rien d'autre qu'au dossier du jeu : les fichiers
# d'origine sont gardés dans mod_backup et --uninstall les remet.
# Lanceur : Proton en priorité (Steam ou GE-Proton), sinon wine du système.
set -euo pipefail

# Dépôt du mod. Aucune version n'est figée ici : la dernière release publiée est
# interrogée à chaque exécution, sinon le script installerait l'avant-dernière
# version dès la sortie suivante.
REPO="YuToutCourt/Pet_Soccer"
ASSET="PetSoccerMod-update.zip"
API="https://api.github.com/repos/$REPO"
# Le patcheur vit dans le dépôt ; play.sh le rafraîchit avant de s'en servir.
PATCH_URL="https://raw.githubusercontent.com/$REPO/master/mods/installer/install.sh"

MOD_URL=""   # rempli par last_release()
MOD_VER=""   # lu dans le mod.txt du zip : il déclare sa propre release

# Archive du jeu (dossier extrait, pas l'ISO), servie par le site du mod.
# Empreinte mesurée de l'archive publiée le 2026-12-13 : 190 837 605 octets.
# Laisser vide revient à désactiver le téléchargement automatique.
GAME_URL="https://petsoccer.yutoutcourt.ovh/downloads/pet-soccer-game.tar.gz"
GAME_SHA256="959502d18ee60949bf4e494590e160fc99f39c330c2d549c42ab57c5b373f9c1"

GAME=""
ZIP=""
LANG_OPT=""
UNINSTALL=0
NO_SHORTCUT=0
SHORTCUT_OK=0
PLAIN="${PET_SOCCER_PLAIN:-0}"

usage() {
    # toutes les lignes de commentaire qui suivent le shebang
    awk 'NR > 1 { if (/^#/) { sub(/^# ?/, ""); print } else { exit } }' "$0"
}

# --- apparence -------------------------------------------------------------------
# Rien à installer : couleurs ANSI et cadre en UTF-8, avec repli ASCII quand le
# terminal ne suit pas. --plain, ou une sortie redirigée, donnent du texte brut.

TTY=0
UNI=0
COLOR=0
WIDTH=66

init_ui() {
    [ -t 1 ] && TTY=1
    case "${LC_ALL:-${LC_CTYPE:-${LANG:-}}}" in
        *UTF-8*|*utf8*|*UTF8*|*utf-8*) UNI=1 ;;
    esac
    [ "$PLAIN" = 1 ] && UNI=0
    if [ "$TTY" = 1 ] && [ "$PLAIN" != 1 ] && [ -z "${NO_COLOR:-}" ] \
       && [ "${TERM:-dumb}" != "dumb" ]; then
        COLOR=1
    fi
    local c="${COLUMNS:-0}"
    if [ "$c" -ge 40 ] 2>/dev/null; then
        [ "$c" -gt 78 ] && c=78
        WIDTH=$(( c - 2 ))
    fi
}

c_dim()   { [ "$COLOR" = 1 ] && printf '\033[2m%s\033[0m' "$1" || printf '%s' "$1"; }
c_bold()  { [ "$COLOR" = 1 ] && printf '\033[1m%s\033[0m' "$1" || printf '%s' "$1"; }
c_cyan()  { [ "$COLOR" = 1 ] && printf '\033[36m%s\033[0m' "$1" || printf '%s' "$1"; }
c_green() { [ "$COLOR" = 1 ] && printf '\033[32m%s\033[0m' "$1" || printf '%s' "$1"; }
c_yel()   { [ "$COLOR" = 1 ] && printf '\033[33m%s\033[0m' "$1" || printf '%s' "$1"; }
c_red()   { [ "$COLOR" = 1 ] && printf '\033[31m%s\033[0m' "$1" || printf '%s' "$1"; }

glyph() {
    if [ "$UNI" = 1 ]; then
        case "$1" in
            tl) printf '┌' ;; tr) printf '┐' ;; bl) printf '└' ;; br) printf '┘' ;;
            h)  printf '─' ;; v)  printf '│' ;;
            dot) printf '·' ;; ok) printf '✓' ;; bar) printf '█' ;; rest) printf '░' ;;
        esac
    else
        case "$1" in
            tl|tr|bl|br) printf '+' ;; h) printf '-' ;; v) printf '|' ;;
            dot) printf '-' ;; ok) printf 'ok' ;; bar) printf '#' ;; rest) printf '.' ;;
        esac
    fi
}

rule() {  # rule <longueur> : un trait horizontal
    if [ "$UNI" = 1 ]; then
        printf '%*s' "$1" '' | sed 's/ /─/g'
    else
        printf '%*s' "$1" '' | sed 's/ /-/g'
    fi
}

pad() {  # pad "texte" largeur
    local s="$1" n="$2" l
    l=${#s}
    [ "$l" -ge "$n" ] && { printf '%s' "$s"; return; }
    printf '%s%*s' "$s" $(( n - l )) ''
}

banner() {
    local inner=$(( WIDTH - 2 )) title
    title="PET SOCCER $(glyph dot) mod"
    printf '\n%s\n'  "$(c_dim "$(glyph tl)$(rule "$inner")$(glyph tr)")"
    printf '%s%s%s\n' "$(c_dim "$(glyph v)")" \
        "$(c_bold " $(pad "$title" $(( inner - 1 )))")" "$(c_dim "$(glyph v)")"
    printf '%s\n'   "$(c_dim "$(glyph bl)$(rule "$inner")$(glyph br)")"
}

section() {  # section "Jeu" "valeur"
    printf '\n  %s %s\n' "$(c_cyan '›')" "$(c_bold "$1")"
    printf '    %s\n' "$2"
}

# --- messages --------------------------------------------------------------------

say()  { printf '%s\n' "$*"; }
note() { printf '  %s %s\n' "$(c_dim "$(glyph dot)")" "$1"; }
ok()   { printf '  %s %s\n' "$(c_green "$(glyph ok)")" "$1"; }
warn() { printf '  %s %s\n' "$(c_yel '!')" "$1"; }
notice() { printf '  %s %s\n' "$(c_cyan '…')" "$(c_dim "$1")" >&2; }

die() {
    printf '\n  %s %s\n\n' "$(c_red 'x')" "$*" >&2
    exit 1
}

interactive() { [ -t 0 ]; }

# --- questions -------------------------------------------------------------------

ask_dir() {  # ask_dir "question" "défaut" -> chemin sur stdout
    local q="$1" def="${2:-$HOME}" ans=""
    printf '\n  %s\n' "$(c_bold "$q")" >&2
    [ -n "$def" ] && printf '  %s %s\n' "$(c_dim 'défaut :')" "$def" >&2
    printf '  %s ' "$(c_cyan '›')" >&2
    if [ "$TTY" = 1 ]; then
        read -r -e ans || return 1
    else
        read -r ans || return 1
    fi
    ans="${ans:-$def}"
    ans="${ans/#\~/$HOME}"
    [ -n "$ans" ] && [ -d "$ans" ] || return 1
    printf '%s\n' "$ans"
}

ask_lang() {  # ask_lang "défaut" -> fr|en|pl sur stdout
    local def="${1:-en}" ans="" defnum
    case "$def" in fr) defnum=1 ;; pl) defnum=3 ;; *) defnum=2 ;; esac
    printf '\n  %s\n' "$(c_bold 'Langue du jeu')" >&2
    printf '    %s\n' "1 $(glyph dot) Français" >&2
    printf '    %s\n' "2 $(glyph dot) English" >&2
    printf '    %s\n' "3 $(glyph dot) Polski" >&2
    printf '  %s %s ' "$(c_cyan '›')" "$(c_dim "[1-3] $defnum par défaut")" >&2
    read -r ans || return 1
    case "${ans:-$defnum}" in
        1|fr|Français) printf 'fr\n' ;;
        2|en|English)  printf 'en\n' ;;
        3|pl|Polski)   printf 'pl\n' ;;
        *)             printf '%s\n' "$def" ;;
    esac
}

ask_yes() {  # ask_yes "question" -> 0 = oui
    local a=""
    printf '\n  %s %s ' "$(c_bold "$1")" "$(c_dim '[o/N]')"
    read -r a || return 1
    case "$a" in o|O|oui|y|Y|yes) return 0 ;; *) return 1 ;; esac
}

# comme ask_dir, mais accepte un chemin qui n'existe pas encore et le crée
ask_new_dir() {  # ask_new_dir "question" "défaut" -> chemin sur stdout
    local q="$1" def="${2:-$HOME}" ans="" c=""
    printf '\n  %s\n' "$(c_bold "$q")" >&2
    [ -n "$def" ] && printf '  %s %s\n' "$(c_dim 'défaut :')" "$def" >&2
    printf '  %s ' "$(c_cyan '›')" >&2
    if [ "$TTY" = 1 ]; then
        read -r -e ans || return 1
    else
        read -r ans || return 1
    fi
    ans="${ans:-$def}"
    ans="${ans/#\~/$HOME}"
    ans="${ans%/}"
    [ -n "$ans" ] || return 1
    if [ ! -d "$ans" ]; then
        printf '  %s %s\n' "$(c_yel '!')" "ce dossier n'existe pas : $ans" >&2
        printf '  %s %s ' "$(c_bold 'Le créer ?')" "$(c_dim '[O/n]')" >&2
        read -r c || return 1
        case "$c" in
            n|N|non|no) return 1 ;;
        esac
        if ! mkdir -p "$ans" 2>/dev/null; then
            printf '  %s %s\n' "$(c_yel '!')" "création impossible : $ans" >&2
            return 1
        fi
        printf '  %s %s\n' "$(c_green "$(glyph ok)")" "dossier créé" >&2
    fi
    printf '%s\n' "$ans"
}

# --- barre de progression --------------------------------------------------------

human() {  # human <octets> -> "12,4 Mo"
    local b="${1:-0}"
    printf '%d,%d Mo' $(( b / 1048576 )) $(( (b % 1048576) * 10 / 1048576 ))
}

bar() {  # bar <pourcentage> <détail>
    [ "$TTY" = 1 ] || return 0
    local pct="${1:-0}" detail="${2:-}" w=34 n=0 fill rest="" i=0
    [ "$pct" -gt 100 ] && pct=100
    n=$(( pct * w / 100 ))
    fill=$(if [ "$UNI" = 1 ]; then printf '%*s' "$n" '' | sed 's/ /█/g'; else printf '%*s' "$n" '' | sed 's/ /#/g'; fi)
    if [ "$UNI" = 1 ]; then rest=$(printf '%*s' $(( w - n )) '' | sed 's/ /░/g')
    else rest=$(printf '%*s' $(( w - n )) '' | sed 's/ /./g'); fi
    printf '\r  %s%s %3d%%  %s\033[K' \
        "$(c_cyan "$fill")" "$(c_dim "$rest")" "$pct" "$(c_dim "$detail")"
    : "$i"
}

# --- téléchargement --------------------------------------------------------------

download() {  # download <url> <destination>
    local url="$1" dest="$2" total="" pid="" sz=""
    command -v curl >/dev/null || die "curl est nécessaire pour télécharger le mod"

    total=$(curl -sIL "$url" 2>/dev/null | tr -d '\r' \
            | awk 'tolower($1)=="content-length:"{v=$2} END{print v+0}')

    if [ "$TTY" != 1 ]; then
        note "téléchargement…"
        curl -fL -sS -o "$dest" "$url" || return 1
        ok "mod téléchargé ($(human "$(stat -c%s "$dest" 2>/dev/null || echo 0)"))"
        return 0
    fi

    curl -fL -s -o "$dest" "$url" &
    pid=$!
    trap 'kill '"$pid"' 2>/dev/null || true' INT TERM
    while kill -0 "$pid" 2>/dev/null; do
        sz=$(stat -c%s "$dest" 2>/dev/null || echo 0)
        if [ "${total:-0}" -gt 0 ]; then
            bar $(( sz * 100 / total )) "$(human "$sz") / $(human "$total")"
        else
            bar 0 "$(human "$sz")"
        fi
        sleep 0.2
    done
    if ! wait "$pid"; then
        printf '\n'
        trap - INT TERM
        return 1
    fi
    sz=$(stat -c%s "$dest" 2>/dev/null || echo 0)
    bar 100 "$(human "$sz")"
    printf '\n'
    trap - INT TERM
}

# --- options ---------------------------------------------------------------------

while [ $# -gt 0 ]; do
    case "$1" in
        --game)      GAME="${2:-}"; shift 2 ;;
        --zip)       ZIP="${2:-}"; shift 2 ;;
        --lang)      LANG_OPT="${2:-}"; shift 2 ;;
        --uninstall) UNINSTALL=1; shift ;;
        --no-shortcut) NO_SHORTCUT=1; shift ;;
        --plain)     PLAIN=1; shift ;;
        -h|--help)   usage; exit 0 ;;
        *)           printf 'option inconnue : %s\n' "$1" >&2; usage >&2; exit 1 ;;
    esac
done

init_ui

is_game() {
    [ -f "$1/PetSoccer.exe" ] && [ -f "$1/code.pak" ] && [ -f "$1/code_inf.pak" ] \
        && [ -d "$1/Data" ] && [ -d "$1/jre" ]
}

# langue de l'édition d'origine : le retail polonais dit « mecz » (match)
edition_lang() {
    local f="$1/Data/texts.scr"
    [ -f "$f" ] || return 1
    grep -qai 'mecz' "$f" 2>/dev/null || return 1
    printf 'pl\n'
}

# --- 1. trouver le dossier du jeu -------------------------------------------------

# emplacements connus, puis préfixes Wine et Proton : immédiat
discover_known() {
    local c root
    for c in "$PWD" "$HOME/Jeux/Pet Soccer" "$HOME/Games/Pet Soccer" \
             "$HOME/Downloads/pet_soccer_extract/Pet Soccer/game"; do
        if is_game "$c"; then printf '%s\n' "$(cd "$c" && pwd)"; fi
    done
    for root in "$HOME/.steam/steam/steamapps/compatdata" \
                "$HOME/.local/share/Steam/steamapps/compatdata" \
                "$HOME/.wine"; do
        [ -d "$root" ] || continue
        while IFS= read -r d; do
            d="$(dirname "$d")"
            if is_game "$d"; then printf '%s\n' "$d"; fi
        done < <(find "$root" -maxdepth 6 -type f -name 'PetSoccer.exe' 2>/dev/null)
    done
}

# tout le dossier personnel : 3 s mesurées sur cette machine, dossiers
# volumineux ou techniques écartés (Steam, caches, conteneurs, gestionnaires)
discover_home() {
    local d
    notice "recherche du jeu dans $HOME…"
    while IFS= read -r d; do
        d="$(dirname "$d")"
        if is_game "$d"; then printf '%s\n' "$d"; fi
    done < <(find "$HOME" -xdev \
        \( -path '*/.cache' -o -path '*/.git' -o -path '*/node_modules' \
           -o -path '*/.steam' -o -path '*/.local/share/Steam' -o -path '*/.var' \
           -o -path '*/snap' -o -path '*/.local/share/Trash' \
           -o -path '*/.hermes/cache' -o -path '*/.local/share/containers' \
           -o -path '*/.rustup' -o -path '*/.cargo' -o -path '*/.nuget' \) -prune \
        -o -type f -name 'PetSoccer.exe' -print 2>/dev/null)
}

# remplit GAME ; renvoie 1 si rien n'a été trouvé
pick_game() {
    local -a found=()
    local line n i choice
    while IFS= read -r line; do
        [ -n "$line" ] && found+=("$line")
    done < <(discover_known | awk 'NF && !seen[$0]++')

    if [ "${#found[@]}" -eq 0 ]; then
        while IFS= read -r line; do
            [ -n "$line" ] && found+=("$line")
        done < <(discover_home | awk 'NF && !seen[$0]++')
    fi

    n="${#found[@]}"
    [ "$n" -gt 0 ] || return 1
    if [ "$n" -eq 1 ] || ! interactive; then
        GAME="${found[0]}"
        return 0
    fi

    printf '\n  %s\n' "$(c_bold 'Plusieurs installations trouvées')" >&2
    i=0
    while [ "$i" -lt "$n" ]; do
        printf '    %d %s %s\n' $(( i + 1 )) "$(glyph dot)" "${found[$i]}" >&2
        i=$(( i + 1 ))
    done
    printf '  %s %s ' "$(c_cyan '›')" "$(c_dim "[1-$n]")" >&2
    read -r choice || true
    case "${choice:-}" in
        ''|*[!0-9]*) i=0 ;;
        *)           i=$(( choice - 1 )) ;;
    esac
    if [ "$i" -lt 0 ] || [ "$i" -ge "$n" ]; then i=0; fi
    GAME="${found[$i]}"
    return 0
}

# téléchargement du jeu : inactif tant que GAME_URL n'est pas renseignée
install_game() {
    local url="${GAME_URL:-}" tmp target
    if [ -z "$url" ]; then
        warn "le téléchargement du jeu n'est pas encore disponible en ligne"
        note "décompresse l'archive toi-même, puis relance avec --game <dossier>"
        return 1
    fi
    tmp="$(mktemp -d)"
    target="$( [ -d "$HOME/Games" ] && echo "$HOME/Games/Pet Soccer" \
               || { [ -d "$HOME/Jeux" ] && echo "$HOME/Jeux/Pet Soccer" \
                    || echo "$HOME/Pet Soccer"; } )"
    if interactive; then
        target=$(ask_new_dir "Où installer le jeu ?" "${PET_SOCCER_GAMES:-$target}") \
            || { rm -rf "$tmp"; return 1; }
    else
        target="${PET_SOCCER_GAMES:-$target}"
        mkdir -p "$target" 2>/dev/null || { rm -rf "$tmp"; return 1; }
    fi
    warn "une réinstallation fait perdre les sauvegardes (*.dat) de ton ancien dossier"
    note "sauvegarde-les avant : settings.dat, stats.dat, elo.dat, achievements.dat…"
    printf '\n'
    notice "téléchargement du jeu…"
    if ! download "$url" "$tmp/game.tar.gz"; then
        warn "téléchargement impossible : $url"
        rm -rf "$tmp"
        return 1
    fi
    if [ -n "${GAME_SHA256:-}" ]; then
        if ! printf '%s  %s\n' "$GAME_SHA256" "$tmp/game.tar.gz" \
             | sha256sum -c --status 2>/dev/null; then
            warn "empreinte SHA-256 incorrecte, archive rejetée"
            rm -rf "$tmp"
            return 1
        fi
    fi
    notice "extraction vers $target…"
    if ! tar -xzf "$tmp/game.tar.gz" -C "$target"; then
        warn "extraction impossible"
        rm -rf "$tmp"
        return 1
    fi
    rm -rf "$tmp"
    if is_game "$target"; then
        GAME="$target"
        return 0
    fi
    if is_game "$target/game"; then
        GAME="$target/game"
        return 0
    fi
    warn "archive extraite dans $target, mais ce n'est pas un dossier du jeu"
    return 1
}

banner

guess=""
for c in "$HOME/Jeux/Pet Soccer" "$HOME/Games/Pet Soccer" \
         "$HOME/Downloads/pet_soccer_extract/Pet Soccer/game"; do
    [ -d "$c" ] && { guess="$c"; break; }
done

if [ -z "$GAME" ]; then
    if ! pick_game && interactive; then
        while [ -z "$GAME" ]; do
            printf '\n  %s\n' "$(c_bold 'Jeu introuvable sur cette machine')" >&2
            printf '    %s\n' "1 $(glyph dot) Indiquer le dossier du jeu" >&2
            printf '    %s\n' "2 $(glyph dot) Télécharger le jeu" >&2
            printf '    %s\n' "q $(glyph dot) Quitter" >&2
            printf '  %s ' "$(c_cyan '›')" >&2
            read -r menu || die "installation annulée"
            case "${menu:-1}" in
                1)
                    d=$(ask_dir "Où est le dossier du jeu ?" "${guess:-$HOME}") \
                        || die "installation annulée"
                    if is_game "$d"; then
                        GAME="$d"
                    else
                        warn "$d n'est pas un dossier du jeu (PetSoccer.exe, code.pak, Data/, jre/)"
                    fi ;;
                2)
                    install_game || true ;;
                q|Q)
                    die "installation annulée" ;;
                *)  ;;
            esac
        done
    fi
fi

[ -n "$GAME" ] || die "dossier du jeu introuvable : indique-le avec --game « chemin »"
is_game "$GAME" || die "$GAME n'est pas un dossier de jeu (il faut PetSoccer.exe, code.pak, Data/ et jre/)"
GAME="$(cd "$GAME" && pwd)"
BACKUP="$GAME/mod_backup"
LIST="$BACKUP/fichiers_du_mod.txt"

section "Jeu" "$GAME"

# --- raccourci du menu d'applications ---------------------------------------------
# Équivalent Linux du .lnk du Bureau que posait install.ps1. On écrit une entrée
# freedesktop dans ~/.local/share/applications : pas de copie sur le Bureau, les
# bureaux modernes n'y affichent plus les fichiers de programme (et Wayland exige
# une autorisation manuelle pour lancer un .desktop depuis là).
APPS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
SHORTCUT="$APPS_DIR/pet-soccer.desktop"
ICON_THEME="applications-games"
ICON_NAME="pet-soccer"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor"

# Le jeu fournit PetSoccer.ico (32x32, 256 couleurs indexées, masque AND) : les
# bureaux ne savent pas lire ce format, d'où une case vide. On le décode en PNG
# aux tailles hicolor — pixel art agrandi en multiples entiers, donc net.
install_icon() {
    local ico="$GAME/PetSoccer.ico"
    [ -f "$ico" ] || return 1
    command -v python3 >/dev/null 2>&1 || return 1
    python3 - "$ico" "$ICON_DIR" "$ICON_NAME" <<'PY' || return 1
import os, struct, sys, zlib
src, base, name = sys.argv[1], sys.argv[2], sys.argv[3]
d = open(src, "rb").read()
w, h, _, _, _, _, size, off = struct.unpack("<BBBBHHII", d[6:22])
W, H = w or 256, h or 256
dib = d[off:off + size]
hdr, bw, bh, _, bpp, comp = struct.unpack("<IiiHHI", dib[:20])
if bpp != 8 or comp != 0:
    sys.exit(1)
pal = [(dib[hdr + i * 4 + 2], dib[hdr + i * 4 + 1], dib[hdr + i * 4]) for i in range(256)]
px, mask = hdr + 1024, hdr + 1024 + (bh // 2) * bw
stride = ((W + 31) // 32) * 4
rows = []
for y in range(H):
    sy = bh // 2 - 1 - y
    line = dib[px + sy * bw: px + sy * bw + W]
    mline = dib[mask + sy * stride: mask + sy * stride + stride]
    out = bytearray()
    for x, idx in enumerate(line):
        a = 0 if (mline[x // 8] >> (7 - x % 8)) & 1 else 255
        r, g, b = pal[idx]
        out += bytes((r, g, b, a))
    rows.append(bytes(out))

def chunk(t, data):
    return struct.pack(">I", len(data)) + t + data + struct.pack(">I", zlib.crc32(t + data) & 0xffffffff)

for scale in (1, 2, 4, 8):
    side = W * scale
    raw = b""
    for row in rows:
        line = b"".join(row[x * 4:(x + 1) * 4] * scale for x in range(W))
        raw += (b"\x00" + line) * scale
    ihdr = struct.pack(">IIBBBBB", side, side, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    dest = os.path.join(base, "%dx%d" % (side, side), "apps")
    os.makedirs(dest, exist_ok=True)
    with open(os.path.join(dest, name + ".png"), "wb") as f:
        f.write(png)
PY
}

remove_icon() {
    local s
    for s in 32 64 128 256; do
        rm -f "$ICON_DIR/${s}x${s}/apps/$ICON_NAME.png"
    done
}

remove_shortcut() {
    [ -f "$SHORTCUT" ] || return 0
    rm -f "$SHORTCUT"
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$APPS_DIR" 2>/dev/null || true
    fi
}

write_shortcut() {
    mkdir -p "$APPS_DIR" || return 1
    cat > "$SHORTCUT" <<EOF || return 1
[Desktop Entry]
Type=Application
Version=1.0
Name=Pet Soccer Online
Comment=Pet Soccer (2002) avec le mod communautaire, patch mis à jour au lancement
Exec="$GAME/play.sh"
Path=$GAME
Icon=$ICON_THEME
Terminal=true
Categories=Game;
StartupNotify=true
Keywords=soccer;football;game;pet;
EOF
    chmod +x "$SHORTCUT"
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$APPS_DIR" 2>/dev/null || true
    fi
}

# --- 2. désinstallation -----------------------------------------------------------
if [ "$UNINSTALL" -eq 1 ]; then
    [ -f "$BACKUP/code.pak" ] || die "le mod n'est pas installé ici (pas de mod_backup)"
    # fichiers ajoutés par le mod : retirés (ceux qui remplacent un original sont remis après)
    if [ -f "$LIST" ]; then
        while IFS= read -r rel; do
            [ -n "$rel" ] || continue
            if [ ! -e "$BACKUP/$rel" ] && [ -e "$GAME/$rel" ]; then rm -f "$GAME/$rel"; fi
        done < "$LIST"
    fi
    # fichiers d'origine : remis
    ( cd "$BACKUP" && find . -type f ! -name fichiers_du_mod.txt -print ) | while IFS= read -r rel; do
        mkdir -p "$GAME/$(dirname "$rel")"
        cp -a "$BACKUP/$rel" "$GAME/$rel"
    done
    rm -rf "$BACKUP"
    rm -f "$GAME/lang.dat" "$GAME/play.sh" "$GAME/mod_version.txt"
    rm -f "${XDG_DATA_HOME:-$HOME/.local/share}/pet-soccer/install.sh"
    remove_icon
    remove_shortcut
    # dossiers que le mod a créés et qui sont vides
    find "$GAME/Data" -type d -empty -delete 2>/dev/null || true
    printf '\n'
    ok "mod retiré, le jeu est revenu à son état d'origine"
    note "tes sauvegardes (*.dat) sont intactes"
    printf '\n'
    exit 0
fi

# --- 3. se procurer le paquet du mod ---------------------------------------------
# La version vient de la dernière release publiée ; le zip, lui, déclare sa
# propre release dans PetSoccerMod\mod.txt (release=2.10), qui fait foi.
last_release() {  # -> tag sur stdout
    local tag
    command -v curl >/dev/null 2>&1 || die "curl est nécessaire pour joindre GitHub"
    tag="$(curl -fsSL --max-time 15 "$API/releases/latest" 2>/dev/null \
           | sed -n 's/.*"tag_name": *"v\{0,1\}\([^"]*\)".*/\1/p' | head -1)" || true
    [ -n "$tag" ] || die "impossible de lire la dernière release de $REPO (réseau ?)"
    printf '%s\n' "$tag"
}

zip_release() {  # zip_release <zip> -> valeur de release= dans mod.txt
    python3 - "$1" <<'PY' 2>/dev/null || true
import sys, zipfile
try:
    z = zipfile.ZipFile(sys.argv[1])
except Exception:
    sys.exit(0)
for n in z.namelist():
    if n.replace("\\", "/").endswith("mod.txt"):
        for line in z.read(n).decode("utf-8", "replace").replace("\r", "").splitlines():
            if line.startswith("release="):
                print(line.split("=", 1)[1].strip())
                sys.exit(0)
PY
}

# outils utilisés pour appliquer le mod : vérifiés avant de toucher au jeu
missing=""
for tool in python3 zip unzip; do
    command -v "$tool" >/dev/null 2>&1 || missing="$missing $tool"
done
[ -z "$missing" ] || die "programmes manquants :$missing (exemple : sudo dnf install$missing, ou sudo apt install$missing)"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

if [ -z "$ZIP" ]; then
    MOD_VER="$(last_release)"
    MOD_URL="https://github.com/$REPO/releases/download/v$MOD_VER/$ASSET"
    ZIP="$WORK/$ASSET"
    printf '\n  %s %s %s\n' "$(c_cyan '›')" "$(c_bold 'Téléchargement du mod')" "$(c_dim "v$MOD_VER")"
    download "$MOD_URL" "$ZIP" || die "téléchargement impossible : $MOD_URL"
elif [ ! -f "$ZIP" ]; then
    die "zip introuvable : $ZIP"
fi

# ce que le zip annonce prime sur le nom du fichier ou la réponse de l'API
declared="$(zip_release "$ZIP")"
[ -n "$declared" ] && MOD_VER="$declared"
[ -n "$MOD_VER" ] || MOD_VER="inconnue"

section "Paquet" "$(human "$(stat -c%s "$ZIP")")  $(basename "$ZIP")  v$MOD_VER"

# les entrées du zip utilisent des '\' Windows : on les rétablit en '/' à l'extraction
python3 - "$ZIP" "$WORK/mod" <<'PY'
import os, sys, zipfile
src, dst = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(src) as z:
    for info in z.infolist():
        rel = info.filename.replace('\\', '/')
        if rel.endswith('/'):
            continue
        out = os.path.join(dst, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with z.open(info) as f, open(out, 'wb') as g:
            g.write(f.read())
PY
PKG="$WORK/mod/PetSoccerMod"
[ -d "$PKG/classes" ] || die "paquet inattendu : pas de dossier classes/"
[ -d "$PKG/data" ]    || die "paquet inattendu : pas de dossier data/"

# --- 4. sauvegarde des originaux (une seule fois) --------------------------------
if [ ! -f "$BACKUP/code.pak" ]; then
    mkdir -p "$BACKUP"
    cp -a "$GAME/code.pak" "$GAME/code_inf.pak" "$BACKUP/"
    note "originaux gardés dans mod_backup/"
fi
# fichiers posés par une version précédente du mod : ce ne sont pas des originaux,
# ils ne doivent pas finir dans mod_backup (même règle que $known dans install.ps1)
KNOWN="$WORK/known.txt"
if [ -f "$LIST" ]; then cp "$LIST" "$KNOWN"; else : > "$KNOWN"; fi

# --- 5. classes dans code.pak ----------------------------------------------------
cp -a "$BACKUP/code.pak" "$GAME/code.pak"
n_cls=0
for f in "$PKG/classes"/*.class; do
    [ -e "$f" ] || die "aucune classe .class dans le paquet"
    n_cls=$((n_cls + 1))
done
( cd "$PKG/classes" && zip -q -j "$GAME/code.pak" ./*.class )

# --- 6. code_inf.pak : la liste des classes, une par ligne, CRLF, tri sans casse --
unzip -Z1 "$GAME/code.pak" | grep '\.class$' | LC_ALL=C sort -f | sed 's/$/\r/' > "$GAME/code_inf.pak"
n_inf=$(wc -l < "$GAME/code_inf.pak")
[ "$n_inf" -ge "$n_cls" ] || die "code_inf.pak incohérent ($n_inf lignes pour $n_cls classes)"

section "Classes" "$n_cls ajoutées  $(glyph dot)  code.pak $(unzip -Z1 "$GAME/code.pak" | wc -l) entrées  $(glyph dot)  code_inf.pak $n_inf lignes"

# --- 7. données du mod -----------------------------------------------------------
# Avant d'écraser quoi que ce soit : les fichiers du jeu que le mod remplace sont
# gardés dans mod_backup (sinon --uninstall les supprimerait au lieu de les rendre).
while IFS= read -r rel; do
    t="$GAME/$rel"; s="$BACKUP/$rel"
    if [ -e "$t" ] && [ ! -e "$s" ] && ! grep -Fxq -- "$rel" "$KNOWN"; then
        mkdir -p "$(dirname "$s")"
        cp -a "$t" "$s"
    fi
done < <(cd "$PKG/data" && find . -type f -printf '%P\n')

# data/ contient Data/ et dinput.dll : on le pose à la racine du jeu
cp -a "$PKG/data/." "$GAME/"
n_data=$(cd "$PKG/data" && find . -type f | wc -l)
# la liste garde aussi les fichiers des versions précédentes, pour que --uninstall les retire
{ cat "$KNOWN"; (cd "$PKG/data" && find . -type f -printf '%P\n'); } | awk 'NF' | LC_ALL=C sort -u > "$LIST"

section "Données" "$n_data fichiers  $(glyph dot)  originaux écrasés sauvegardés"

# --- 8. langue -------------------------------------------------------------------
# règle : --lang si fourni, sinon la langue de l'édition du jeu, sinon fr
if [ ! -f "$GAME/lang.dat" ]; then
    if [ -z "$LANG_OPT" ] && interactive; then
        LANG_OPT=$(ask_lang "$(edition_lang "$GAME" || echo "${LANG_OPT:-en}")") || LANG_OPT=""
    fi
    case "${LANG_OPT:-}" in
        fr|en|pl) lang="$LANG_OPT" ;;
        *)        lang="$(edition_lang "$GAME" || echo fr)" ;;
    esac
    printf '%s\r\n' "$lang" > "$GAME/lang.dat"
else
    lang="$(tr -d '\r\n' < "$GAME/lang.dat")"
fi
section "Langue" "$lang  $(glyph dot)  modifiable dans Options du jeu"

# --- 9. lanceur ------------------------------------------------------------------
# version installée : play.sh s'en sert pour proposer les mises à jour
printf '%s\n' "$MOD_VER" > "$GAME/mod_version.txt"

# copie du patcheur dans l'état local : play.sh le rafraîchit depuis le dépôt et
# l'utilise pour appliquer les mises à jour sans redemander quelle version prendre
SELF_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/pet-soccer"
SELF="$(readlink -f "$0" 2>/dev/null || printf '%s' "$0")"
if mkdir -p "$SELF_DIR" 2>/dev/null && [ "$SELF" != "$SELF_DIR/install.sh" ]; then
    cp -f "$SELF" "$SELF_DIR/install.sh" 2>/dev/null && chmod +x "$SELF_DIR/install.sh" || true
fi

cat > "$GAME/play.sh" <<'SH'
#!/usr/bin/env bash
# Lance Pet Soccer (mod) : Proton de Steam, sinon GE-Proton, sinon wine du système.
# Aucun préfixe de Steam n'est modifié : le jeu a son propre préfixe.
set -euo pipefail
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
PREFIX="${PET_SOCCER_PREFIX:-$HOME/.local/share/pet-soccer/proton}"

# --- mise à jour du mod -----------------------------------------------------
# Le patcheur vit dans le dépôt et se rafraîchit ici : il n'est donc jamais
# périmé, contrairement à une copie figée à l'installation. Le mod, lui, vient
# de la dernière release. Vérification silencieuse : hors ligne, on lance.
REPO="YuToutCourt/Pet_Soccer"
ASSET="PetSoccerMod-update.zip"
PATCH_URL="${PET_SOCCER_PATCH_URL:-https://raw.githubusercontent.com/$REPO/master/mods/installer/install.sh}"
PATCHER="${XDG_DATA_HOME:-$HOME/.local/share}/pet-soccer/install.sh"
NO_UPDATE="${PET_SOCCER_NO_UPDATE:-0}"
[ "${1:-}" = "--no-update" ] && NO_UPDATE=1

refresh_patcher() {
    local tmp
    command -v curl >/dev/null 2>&1 || return 1
    tmp="$(mktemp)"
    if curl -fsSL --max-time 10 -o "$tmp" "$PATCH_URL" 2>/dev/null && [ -s "$tmp" ]; then
        mkdir -p "$(dirname "$PATCHER")" || { rm -f "$tmp"; return 1; }
        mv "$tmp" "$PATCHER" && chmod +x "$PATCHER"
        return 0
    fi
    rm -f "$tmp"
    [ -f "$PATCHER" ]   # à défaut, la copie locale posée à l'installation
}

check_update() {
    local loc remote tmp zip lang a
    local -a args
    loc="$(tr -d '[:space:]' < "$HERE/mod_version.txt" 2>/dev/null || true)"
    [ -n "$loc" ] || return 0
    command -v curl >/dev/null 2>&1 || return 0

    remote="$(curl -fsSL --max-time 3 "https://api.github.com/repos/$REPO/releases/latest" 2>/dev/null \
              | sed -n 's/.*"tag_name": *"v\{0,1\}\([^"]*\)".*/\1/p' | head -1)"
    [ -n "$remote" ] || return 0
    [ "$remote" = "$loc" ] && return 0
    [ "$(printf '%s\n%s\n' "$loc" "$remote" | sort -V | tail -1)" = "$remote" ] || return 0

    printf '\nMod : version %s installée, %s disponible.\n' "$loc" "$remote" >&2
    if [ ! -t 0 ]; then
        printf "Pour l'installer, lance le jeu une fois depuis un terminal.\n" >&2
        return 0
    fi
    printf 'Installer la mise à jour ? [o/N] ' >&2
    read -r a || return 0
    case "$a" in o|O|oui|y|Y) ;; *) return 0 ;; esac

    tmp="$(mktemp -d)"
    if ! refresh_patcher; then
        printf "Patcheur indisponible (réseau ?) ; rien n'a été modifié.\n" >&2
        printf 'Mets à jour avec install.sh (--game "%s").\n' "$HERE" >&2
        rm -rf "$tmp"
        return 0
    fi

    zip="$tmp/$ASSET"
    printf 'Téléchargement de %s…\n' "$remote" >&2
    if ! curl -fsSL --max-time 300 -o "$zip" \
         "https://github.com/$REPO/releases/download/v$remote/$ASSET" 2>/dev/null; then
        printf 'Téléchargement impossible ; la version installée reste utilisable.\n' >&2
        rm -rf "$tmp"
        return 0
    fi

    # la langue choisie à l'installation est conservée
    lang="$(tr -d '[:space:]' < "$HERE/lang.dat" 2>/dev/null || true)"
    args=(--game "$HERE" --zip "$zip")
    if [ -n "$lang" ]; then args+=(--lang "$lang"); fi
    if bash "$PATCHER" "${args[@]}"; then
        rm -rf "$tmp"
        printf '\nMise à jour appliquée. Relance le jeu.\n' >&2
        exit 0
    fi
    printf 'La mise à jour a échoué ; la version installée reste utilisable.\n' >&2
    rm -rf "$tmp"
}

[ "$NO_UPDATE" = "1" ] || check_update

steam_roots() {
    printf '%s\n' "$HOME/.steam/steam" "$HOME/.local/share/Steam"
}

# Proton numéroté le plus haut (Experimental écarté), puis GE-Proton
find_proton() {
    local root cand best=""
    while IFS= read -r root; do
        for cand in "$root"/steamapps/common/Proton*; do
            [ -e "$cand/proton" ] || continue
            case "${cand##*/}" in *xperimental*) continue ;; esac
            if [ -z "$best" ]; then best="$cand"; continue; fi
            if [ "$(printf '%s\n%s\n' "${best##*/}" "${cand##*/}" | sort -V | tail -1)" = "${cand##*/}" ]; then
                best="$cand"
            fi
        done
    done < <(steam_roots)
    if [ -n "$best" ]; then printf '%s\n' "$best"; return 0; fi
    while IFS= read -r root; do
        for cand in "$root"/compatibilitytools.d/*GE*; do
            [ -e "$cand/proton" ] || continue
            printf '%s\n' "$cand"; return 0
        done
    done < <(steam_roots)
    return 1
}

PROTON="$(find_proton || true)"
if [ -n "$PROTON" ]; then
    printf 'Pet Soccer — lanceur : Proton (%s)\n' "${PROTON##*/}" >&2
    export STEAM_COMPAT_CLIENT_INSTALL_PATH="$HOME/.steam/steam"
    export STEAM_COMPAT_DATA_PATH="$PREFIX"
    export WINEDLLOVERRIDES="dinput=n,b"
    mkdir -p "$STEAM_COMPAT_DATA_PATH"
    cd "$HERE"
    exec "$PROTON/proton" run PetSoccer.exe
fi

if command -v wine >/dev/null 2>&1; then
    printf 'Pet Soccer — lanceur : wine (%s)\n' "$(wine --version 2>/dev/null || echo version inconnue)" >&2
    export WINEPREFIX="${PET_SOCCER_WINEPREFIX:-$HOME/.local/share/pet-soccer/wine}"
    export WINEDLLOVERRIDES="dinput=n,b"
    mkdir -p "$WINEPREFIX"
    cd "$HERE"
    exec wine PetSoccer.exe
fi

cat >&2 <<'MSG'
Pet Soccer (mod) est installé, mais aucun environnement Windows n'est disponible.

Trois façons d'en avoir un :
  1. Steam + Proton     https://store.steampowered.com/about/   (recommandé)
  2. wine du système    sudo dnf install wine
  3. Lutris             sudo dnf install lutris

Proton passe toujours avant wine quand les deux sont présents.
Pour gérer plusieurs versions de Proton : protonplus-next (COPR wehagy/protonplus).

Une fois l'un des trois en place, relance ce lanceur.
MSG
exit 1
SH
chmod +x "$GAME/play.sh"

if [ "$NO_SHORTCUT" != 1 ]; then
    if install_icon; then
        ICON_THEME="$ICON_NAME"
        if command -v gtk-update-icon-cache >/dev/null 2>&1; then
            gtk-update-icon-cache -q -t "$ICON_DIR" 2>/dev/null || true
        fi
    fi
    if write_shortcut; then
        SHORTCUT_OK=1
    else
        warn "raccourci impossible à écrire dans $APPS_DIR"
        SHORTCUT_OK=0
    fi
fi

# --- 10. résumé ------------------------------------------------------------------
printf '\n  %s\n\n' "$(c_dim "$(rule $(( WIDTH - 4 )))")"
ok "$(c_bold "mod installé")   $n_cls classes, $n_data fichiers"
note "lanceur : $GAME/play.sh"
if [ "$SHORTCUT_OK" = 1 ]; then
    note "raccourci : menu d'applications → Pet Soccer Online"
fi

# de quoi lancer le jeu ? Proton (Steam), GE-Proton, ou wine
has_runner() {
    local root cand
    for root in "$HOME/.steam/steam" "$HOME/.local/share/Steam"; do
        for cand in "$root"/steamapps/common/Proton* "$root"/compatibilitytools.d/*GE*; do
            [ -e "$cand/proton" ] && return 0
        done
    done
    command -v wine >/dev/null 2>&1
}

printf '\n'
if has_runner; then
    if interactive && ask_yes "Lancer le jeu maintenant ?"; then
        rm -rf "$WORK"
        trap - EXIT
        exec "$GAME/play.sh"
    fi
else
    warn "aucun Proton ni wine détecté : le jeu est prêt, mais rien pour le lancer"
    note "Steam + Proton      https://store.steampowered.com/about/   (recommandé)"
    note "wine du système     sudo dnf install wine"
    note "Lutris              sudo dnf install lutris"
    note "Proton passe avant wine quand les deux sont présents"
    printf '\n'
fi
printf '\n'

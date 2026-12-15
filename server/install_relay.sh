#!/bin/sh
# Installe le relais d'appoint (relay.py) sur une machine Linux (Ubuntu, Debian), en service qui redémarre tout seul.
#
#   curl -fsSL https://raw.githubusercontent.com/YuToutCourt/Pet_Soccer/master/server/install_relay.sh | sudo sh
#   ... | sudo sh -s -- <branche> <port>      (par défaut : master 7777)
#
# Relancer la même commande met le relais à jour. Journal : journalctl -u pet-soccer-relay -f
# Sur Oracle Cloud, ouvrir aussi le port UDP dans la « security list » du sous-réseau (notes/online.md).
set -eu

BRANCH=${1:-master}
PORT=${2:-7777}
BASE="https://raw.githubusercontent.com/YuToutCourt/Pet_Soccer/$BRANCH/server"
DIR=/opt/pet-soccer-relay

if [ "$(id -u)" -ne 0 ]; then
    echo "À lancer avec sudo." >&2
    exit 1
fi

command -v python3 >/dev/null || { apt-get update -q && apt-get install -y -q python3; }

mkdir -p "$DIR"
for f in relay.py protocol.py; do
    curl -fsSL "$BASE/$f" -o "$DIR/$f.new"
    mv "$DIR/$f.new" "$DIR/$f"
done

id petsoccer >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin petsoccer

cat > /etc/systemd/system/pet-soccer-relay.service <<EOF
[Unit]
Description=Relais d'appoint Pet Soccer (UDP $PORT)
After=network-online.target
Wants=network-online.target

[Service]
User=petsoccer
WorkingDirectory=$DIR
ExecStart=/usr/bin/python3 -u $DIR/relay.py --port $PORT
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
EOF

# Pare-feu de la machine : les images Ubuntu d'Oracle refusent tout sauf SSH
if command -v iptables >/dev/null && ! iptables -C INPUT -p udp --dport "$PORT" -j ACCEPT 2>/dev/null; then
    iptables -I INPUT 1 -p udp --dport "$PORT" -j ACCEPT
    if command -v netfilter-persistent >/dev/null; then
        netfilter-persistent save >/dev/null
    fi
fi

systemctl daemon-reload
systemctl enable pet-soccer-relay >/dev/null 2>&1
systemctl restart pet-soccer-relay
sleep 1
systemctl --no-pager --lines=3 status pet-soccer-relay || true
echo
echo "Relais installé sur le port UDP $PORT."

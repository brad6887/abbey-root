#!/usr/bin/env bash
# Ubuntu Dev only. Pass an extracted nginx executable and mime.types.
# Use a unique transient unit and runtime directory, never the installed portal.
set -euo pipefail
cd "$(dirname "$0")/.."
files=ansible/roles/portal/files
unit=$files/glass-onion.service
grep -qx 'RuntimeDirectory=glass-onion' "$unit"
grep -qx 'RuntimeDirectoryMode=0750' "$unit"
grep -qx 'User=www-data' "$unit"
tmp=$(mktemp -d)
name=abbey-runtime-test-${tmp##*.}
runtime=/run/$name
cleanup() {
    if [[ ${started:-} == yes ]]; then
        sudo -n systemctl stop "$name.service" || true
    fi
    rm -rf -- "$tmp"
}
trap cleanup EXIT
test ! -e "$runtime"
install -m 755 "$1" "$tmp/nginx"
install -m 644 "$2" "$tmp/mime.types"
chmod 755 "$tmp"
port=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
sed -e "s|/usr/sbin/nginx|$tmp/nginx|g" -e "s|RuntimeDirectory=glass-onion|RuntimeDirectory=$name|" "$unit" > "$tmp/$name.service"
systemd-analyze verify "$tmp/$name.service" "$files/glass-onion-nws.service"
sed -e "s|/run/glass-onion|$runtime|g" -e "s|/etc/nginx/mime.types|$tmp/mime.types|" \
    -e "s|/srv/glass-onion/current|$tmp|" -e "s|127.0.0.1:8080|127.0.0.1:$port|" \
    -e 's|127.0.0.1:18080|127.0.0.1:1|' "$files/nginx.conf" > "$tmp/nginx.conf"
echo fixture > "$tmp/index.html"
chmod 644 "$tmp/nginx.conf" "$tmp/index.html"
props=()
while read -r line; do props+=(-p "$line"); done < <(grep -E '^(User|RuntimeDirectory|RuntimeDirectoryMode|ProtectSystem|ProtectHome|NoNewPrivileges|PrivateTmp)=' "$tmp/$name.service")
sudo -n systemd-run --collect --unit="$name" "${props[@]}" -p RuntimeMaxSec=60 \
    -p "BindReadOnlyPaths=$tmp" "$tmp/nginx" -e stderr -c "$tmp/nginx.conf" -g 'daemon off;'
started=yes
for phase in startup restart; do
    if [[ $phase == restart ]]; then sudo -n systemctl restart "$name.service"; fi
    for attempt in {1..40}; do
        if [[ $(curl -fs --max-time 1 "http://127.0.0.1:$port/index.html") == fixture ]]; then break; fi
        sleep .2
    done
    test "$(curl -fs --max-time 2 "http://127.0.0.1:$port/index.html")" = fixture
    test "$(stat -c '%U:%G:%a' "$runtime")" = www-data:www-data:750
    pid=$(systemctl show "$name" -p MainPID --value)
    test "$(sudo -n -u www-data cat "$runtime/nginx.pid")" = "$pid"
    pgrep -u www-data -P "$pid" -x nginx
    if [[ $phase == startup ]]; then
        sudo -n -u www-data touch "$runtime/sentinel"
    else
        sudo -n -u www-data test ! -e "$runtime/sentinel"
    fi
    echo "PASS $phase www-data:750, PID, worker and loopback HTTP"
done
sudo -n systemctl stop "$name.service"
started=no
test ! -e "$runtime"

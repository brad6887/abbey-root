#!/bin/bash
# Ubuntu Dev only. Run an isolated inert service with a random loopback port.
set -euo pipefail
cd "$(dirname "$0")/.."
test "$(hostname -s)" = ubuntu-dev01
test "$(id -u)" != 0
tmp=$(mktemp -d)
name=abbey-commute-test-${tmp##*.}
cleanup() {
    if [[ ${started:-no} = yes ]]; then
        sudo -n systemctl stop "$name.service" || true
    fi
    rm -rf -- "$tmp"
}
trap cleanup EXIT
files=ansible/roles/portal_commute/files
unit=$files/glass-commute.service
systemd-analyze verify "$unit"
port=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
cp "$files/runtime.py" ../glass-onion/commute/{acquisition,budget,here,service,policy,locations}.py "$tmp/"
for config in routing profiles; do
    sudo -n install -o root -g "$(id -gn)" -m 0640 "../glass-onion/commute/$config.example.json" "$tmp/$config.json"
done
sed -i -e "s|/etc/glass-commute/current|/run/$name|" -e "s/port=18081/port=$port/" "$tmp/runtime.py"
props=()
while read -r entry; do
    props+=("--property=${entry/18081/$port}")
done < <(grep -E '^(Protect|Restrict|UMask|NoNewPrivileges|Private|Capability|IPAddress|SocketBind|LimitCORE|TasksMax|MemoryMax)' "$unit")
sudo -n systemd-run --collect --unit="$name" --uid="$(id -un)" --gid="$(id -gn)" \
    -p RuntimeMaxSec=45 -p "BindReadOnlyPaths=$tmp:/run/$name" "${props[@]}" \
    /usr/bin/python3 -IB "/run/$name/runtime.py" serve
started=yes
python3 -B - "$port" <<'PY'
import http.client, json, sys, time
for _ in range(40):
    try:
        con=http.client.HTTPConnection('127.0.0.1',int(sys.argv[1]),timeout=2)
        con.request('GET','/v1/commutes')
        response=con.getresponse()
        assert response.status==200
        rows=json.loads(response.read())
        assert len(rows)==2 and all(t['source']=='traffic' and t['advice'] is None for t in rows)
        break
    except ConnectionRefusedError:
        time.sleep(.1)
else:
    raise RuntimeError('sandbox unavailable')
print('PASS inert loopback snapshots with no credential, ledger or acquisition')
PY

#!/bin/bash
# Run the real access tasks only in a disposable, disconnected contributor image.
set -euo pipefail
cd "$(dirname "$0")/.."
export_root=$(mktemp -d)
trap 'rm -rf -- "$export_root"' EXIT
scripts/portal/calendar-export ../glass-onion "$export_root"
mkdir "$export_root/units"
docker run --rm -v "$export_root/units:/units" -v "$export_root:/export:ro" -v "$PWD/ansible/vars:/vars:ro" \
  -v "$PWD/tests/clyde-managed-guest.sh:/guest.sh:ro" --network none --entrypoint /bin/bash -i \
  -v "$PWD/ansible/roles:/roles:ro" -v "$PWD/../glass-onion/voice:/voice:ro" \
  abbey-contributor-test:local -se <<'GUEST'
set -eu
export ANSIBLE_ROLES_PATH=/roles ANSIBLE_NOCOLOR=1
export ANSIBLE_PIPELINING=1 ANSIBLE_GATHERING=explicit
rev=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
exportdir=/var/lib/abbey/clyde/$rev
mkdir -p "$exportdir" /etc/clyde /opt/clyde/voice /etc/tmpfiles.d
cp /voice/{conversation,isolated_service,transport}.py "$exportdir/"
ssh-keygen -t ed25519 -N '' -f /tmp/fixture -q
cat > /tmp/inventory <<'EOF'
glass-onion ansible_host=192.0.2.10
ubuntu-dev01 ansible_host=192.0.2.20
EOF
cat > /tmp/test.yml <<'EOF'
- hosts: all
  connection: local
  gather_facts: false
  roles: [clyde_access]
EOF
python3 - <<'PY'
from pathlib import Path
import json,hashlib
d=next(Path('/var/lib/abbey/clyde').iterdir())
m={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in d.iterdir()}
json.dump(dict(access_release=d.name,access_manifest=m,clyde_generation='0'*16,
 clyde_pin=' '.join(Path('/tmp/fixture.pub').read_text().split()[:2])),open('/tmp/vars','w'))
PY
run_role(){
  ansible-playbook -i /tmp/inventory /tmp/test.yml -l "$1" -e @/tmp/vars -e "access_action=$2" "${@:3}" >/tmp/log || { tail -10 /tmp/log; exit 1; }
  tail -2 /tmp/log
}
run_role glass-onion broker --check
run_role glass-onion broker
run_role glass-onion broker
grep -q 'changed=0' /tmp/log
key=/etc/clyde-broker/0000000000000000/key
test "$(stat -c %a "$key")" = 600
grep -q '^ubuntu-dev01 ssh-ed25519 ' "$(dirname "$key")/pins"
python3 -c "import json;json.dump({'broker_public':' '.join(open('$key.pub').read().split()[:2])},open('/tmp/pub','w'))"
run_role ubuntu-dev01 relay -e @/tmp/pub --check
run_role ubuntu-dev01 relay -e @/tmp/pub
run_role ubuntu-dev01 relay -e @/tmp/pub
grep -q 'changed=0' /tmp/log
grant=/var/lib/clyde-relay/.ssh/authorized_keys
grep -q '^restrict,from="192.0.2.10",command="clyde-voice-v1" ssh-ed25519 ' "$grant"
if runuser -u clyde-relay -- /usr/local/libexec/clyde-relay/login -c id; then exit 1; fi
cp -r /export/???????????????????????????????????????? /var/lib/abbey/clyde/
source /guest.sh
run_role ubuntu-dev01 revoke
test ! -e "$grant"
GUEST
systemd-analyze verify "$export_root/units/clyde-broker.service" "$export_root/units/clyde-voice.service"

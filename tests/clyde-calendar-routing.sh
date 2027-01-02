#!/bin/bash
# Exercise the actual route transactions on a disconnected foreground nginx.
set -euo pipefail
cd "$(dirname "$0")/.."
docker run --rm -e MANAGED_ONLY --network none --entrypoint /bin/bash -i \
  -v "$PWD/ansible/roles:/source:ro" \
  -v "$(realpath -e "${1:?extracted nginx}"):/usr/sbin/nginx:ro" \
  -v "$(realpath -e "${2:?mime.types}"):/etc/nginx/mime.types:ro" \
  abbey-contributor-test:local -se <<'GUEST'
set -eu
export ANSIBLE_ROLES_PATH=/roles ANSIBLE_NOCOLOR=1
id=clyde-1234567890
portal=/opt/glass-onion
routes=$portal/clyde.enabled
web=/run/$id-web
mkdir -p /roles "$portal" /run/glass-onion /srv/glass-onion/current "$web/assets"
cp -r /source/clyde_access /roles/
ln -s /source/portal /roles/portal
cp /source/portal/files/nginx.conf "$portal/"
echo ordinary >/srv/glass-onion/current/index.html
echo calendar >"$web/index.html"
echo javascript >"$web/assets/sample.js"
chown www-data /run/glass-onion
useradd --system --no-create-home "$id-broker"
useradd --system --no-create-home clyde-broker

# No systemd in the container. Substitute only the service manager's HUP.
cat >/tmp/reload <<'SH'
if test -f /tmp/fail-managed; then
  rm /tmp/fail-managed
  exit 1
fi
if test -f /tmp/fail-page; then
  chmod 600 /run/clyde-1234567890-web/index.html
  rm /tmp/fail-page
fi
kill -HUP "$1"
SH
python3 - <<'PY'
from pathlib import Path
import yaml
for f in ('route','calendar_reload'):
    p=Path('/roles/clyde_access/tasks/'+f+'.yml')
    def adapt(tasks):
        for t in tasks:
            for key in ['block','rescue']:
                adapt(t.get(key,[]))
            if 'ansible.builtin.systemd_service' in t:
                assert t.pop('ansible.builtin.systemd_service')==dict(name='glass-onion',state='reloaded')
                t['ansible.builtin.command']='sh /tmp/reload {{ lookup("file", "/run/glass-onion/nginx.pid") }}'
    tasks=yaml.safe_load(p.read_text())
    adapt(tasks)
    p.write_text(yaml.safe_dump(tasks))
PY
cat >/tmp/respond.py <<'PY'
import http.server, os, shutil, socketserver, threading
class Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        self.send_response(400 if self.headers['Content-Length']=='2' else 204)
        self.send_header('X-Test-Route',self.server.purpose)
        self.end_headers()
    def log_message(self,*args):
        pass
for purpose,user in [('talk','clyde-broker'),('calendar','clyde-1234567890-broker'),('managed','clyde-broker')]:
    root='/run/'+user
    os.makedirs(root,0o750,exist_ok=True)
    shutil.chown(root,user,'www-data')
    path=root+('/calendar.sock' if purpose=='managed' else '/request.sock')
    server=socketserver.UnixStreamServer(path,Handler)
    server.purpose='calendar' if purpose=='managed' else purpose
    os.chmod(path,0o660)
    shutil.chown(path,user,'www-data')
    threading.Thread(target=server.serve_forever,daemon=True).start()
threading.Event().wait()
PY
python3 -B /tmp/respond.py &
cat >/tmp/probe.py <<'PY'
import http.client,sys
for purpose in ['talk','calendar']:
    for path in ['challenge','turn']:
        c=http.client.HTTPConnection('127.0.0.1',8080,timeout=3)
        c.request('POST','/api/clyde/'+path,b'',{'Sec-Fetch-Site':'same-origin',
            'Origin':'http://127.0.0.1:8080','Content-Type':'application/json','X-Clyde':purpose})
        response=c.getresponse()
        if purpose=='talk' or sys.argv[1]=='on':
            assert response.status==204 and response.getheader('X-Test-Route')==purpose,(purpose,path,response.status,response.getheaders())
        else:
            assert response.status==403
        c.close()
PY
echo 'glass-onion ansible_connection=local ansible_python_interpreter=/usr/bin/python3' >/tmp/inventory
cat >/tmp/test.yml <<'YAML'
- hosts: glass-onion
  gather_facts: false
  roles: [clyde_access]
YAML
runuser -u www-data -- /usr/sbin/nginx -e stderr -c "$portal/nginx.conf" -g 'daemon off;' &
python3 - "$web" >/tmp/manifest.json <<'PYTHON'
from pathlib import Path
import hashlib, json, sys
root=Path(sys.argv[1])
print(json.dumps(dict(calendar_files={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
                                      for p in root.rglob('*') if p.is_file()})))
PYTHON
play() {
  ansible-playbook -i /tmp/inventory /tmp/test.yml -e "access_action=$1 calendar_instance=$id" -e @/tmp/manifest.json "${@:2}" >/tmp/log 2>&1 || { tail -24 /tmp/log; return 1; }
  tail -2 /tmp/log
}
denied() {
  if play "$@" >/tmp/refused; then echo "unexpected success: $1"; exit 1; fi
  grep -q 'failed=1' /tmp/log || { tail -24 /tmp/log; exit 1; }
}
play open
# The original voice-only include must render byte for byte.
test "$(sha256sum "$routes" | cut -d' ' -f1)" = e6af3b73c171c95b4a480ed440cbd68454d0f8b5df440d1d073d43406c527b86
cp "$routes" /tmp/ordinary
for attempt in {1..30}; do
  if python3 /tmp/probe.py off 2>/dev/null; then break; fi
  sleep .1
done
python3 /tmp/probe.py off
echo fixture > /srv/glass-onion/current/release.json
sha=$(sha256sum /srv/glass-onion/current/release.json | cut -d' ' -f1)
enable() { play calendar-enable -e "calendar_manifest_sha256=$sha" "$@"; }
denied calendar-enable -e calendar_manifest_sha256=wrong
enable --check
cmp "$routes" /tmp/ordinary
enable
python3 /tmp/probe.py on
if grep -q '/clyde-calendar/' "$routes"; then exit 1; fi
grep -q '/run/clyde-broker/calendar.sock' "$routes"
enable
grep -q 'changed=0' /tmp/log
denied close
denied open
denied calendar-close
mv /run/clyde-broker/calendar.sock /run/hidden.sock
play calendar-disable
cmp "$routes" /tmp/ordinary
python3 /tmp/probe.py off
play calendar-disable
grep -q 'changed=0' /tmp/log
denied calendar-enable -e "calendar_manifest_sha256=$sha"
mv /run/hidden.sock /run/clyde-broker/calendar.sock
touch /tmp/fail-managed
denied calendar-enable -e "calendar_manifest_sha256=$sha"
grep -q 'rescued=1' /tmp/log
cmp "$routes" /tmp/ordinary
python3 /tmp/probe.py off
if test "${MANAGED_ONLY:-}" = 1; then echo 'Managed routing passed'; exit 0; fi
play calendar-open --check
cmp "$routes" /tmp/ordinary
denied calendar-open -e calendar_instance=invalid
touch "$web/.extra"
denied calendar-open --check
mv "$web/.extra" /tmp/root-extra
chmod 600 "$web/index.html"
denied calendar-open --check
chmod 644 "$web/index.html"
chmod 600 "$web/assets/sample.js"
denied calendar-open
chmod 644 "$web/assets/sample.js"
echo modified >"$web/assets/sample.js"
denied calendar-open
echo javascript >"$web/assets/sample.js"
touch "$web/assets/extra.js"
denied calendar-open
mv "$web/assets/extra.js" /tmp/extra
echo '# drift' >>"$routes"
denied calendar-open
grep -q '# drift' "$routes"
cp /tmp/ordinary "$routes"
chmod 666 "/run/$id-broker/request.sock"
denied calendar-open
chmod 660 "/run/$id-broker/request.sock"
play calendar-open
python3 /tmp/probe.py on
play calendar-open
grep -q 'changed=0' /tmp/log
denied calendar-close -e calendar_instance=clyde-aaaaaaaaaa
python3 /tmp/probe.py on
mv "/run/$id-broker" /run/offline
play calendar-close
cmp "$routes" /tmp/ordinary
python3 /tmp/probe.py off
play calendar-close
grep -q 'changed=0' /tmp/log
mv /run/offline "/run/$id-broker"
# A bad active page must trigger automatic restoration after the reload.
touch /tmp/fail-page
denied calendar-open
grep -q 'rescued=1' /tmp/log
cmp "$routes" /tmp/ordinary
python3 /tmp/probe.py off
cmp "$portal/nginx.conf" /source/portal/files/nginx.conf
echo 'Calendar check mode, guards, dispatch, repeat, withdrawal and automatic rollback passed'
GUEST

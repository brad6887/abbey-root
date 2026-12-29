#!/bin/bash
# Run from Abbey Root on Ubuntu Dev with Node 24 and contributor Python.
set -euo pipefail
base=$(mktemp -d)
image=abbey-contributor-test:local
app=$(realpath ../glass-onion/app)
slot=$base/.local/state/abbey-installed
mkdir -p "$slot" "$base/code"
cleanup(){
  if [[ -f $base/nginx.pid ]]; then kill -QUIT "$(cat "$base/nginx.pid")"; fi
  if [[ -n ${browser_pid:-} ]]; then kill "$browser_pid" 2>/dev/null || true; fi
  docker run --pull never --rm --network none -v "$slot:/slot" --entrypoint sh "$image" \
    -c 'chown "$1:$2" /slot' sh "$(id -u)" "$(id -g)"
  rm -rf -- "$base"
}
trap cleanup EXIT
cp scripts/{health_publish.py,health_receive.py,health_reader.mjs,health_validate.mjs} tests/health_delivery_lab.py "$base/code/"
cp -R ansible/roles/health_receiver "$base/code/"
node scripts/health_contract.mjs "$app/src/health" "$base/code"
export PYTHONPATH="$PWD"
runtime=(-v "$(command -v node):/usr/bin/node:ro")
if [[ -n ${HEALTH_RUNTIME_ROOT:-} ]]; then
  source tests/health_production.sh
fi
python3 -B - <<'PY' | docker run --pull never --rm -i --network none --add-host glass-onion:127.0.0.1 \
  -v "$slot:/var/lib/abbey-health" -v "$base/code:/fixture:ro" \
  "${runtime[@]}" --entrypoint /usr/bin/python3 "$image" \
  -B /fixture/health_delivery_lab.py "$(id -g)" "$(id -u)"
import sys,time
sys.path.insert(0,"tests")
from health_daily_preview import example
from scripts.health_publish import encode
from scripts.health_daily import withdrawal
fixture=example("dns",time.time_ns()//1000000-10000)
fixture["source"]="verified-handoff" # disposable transport only
fresh=example("dns",time.time_ns()//1000000)
fresh["source"]="verified-handoff"
withdraw=withdrawal(fixture["today"]["created"]+3000)
sys.stdout.buffer.write(b"["+encode(fixture)+b","+encode(fresh)+b","+encode(withdraw)+b"]")
PY

if [[ -n ${browser_pid:-} ]]; then
  wait "$browser_pid"
  unset browser_pid
  exit 0
fi
export HOME=$base
python3 -B scripts/health_snapshot.py --example recovered
cd "$app"
export ABBEY_RECEIVER_UID=31001 ABBEY_SEVEN_PREVIEW=1 ABBEY_HEALTH_PREVIEW=1
export PLAYWRIGHT_BROWSERS_PATH="$PWD/.playwright"
export LD_LIBRARY_PATH="$PLAYWRIGHT_BROWSERS_PATH/libs/usr/lib/x86_64-linux-gnu"
export npm_config_update_notifier=false
mkdir -p "$HOME/app/node_modules"
git ls-files -z |tar --null -T - -cf - |tar -xf - -C "$HOME/app"
for dep in "$PWD"/node_modules/* "$PWD"/node_modules/.bin; do ln -s "$dep" "$HOME/app/node_modules/"; done
cd "$HOME/app"
sed -i 's/5173/5174/g;s/4173/4174/g' tests/health.spec.ts playwright.config.ts healthProxy.ts vite.config.ts
sed -i "s/npm run serve'/npm run serve -- --port 4174'/;s/reuseExistingServer: true/reuseExistingServer: false/" playwright.config.ts
node_modules/.bin/playwright test tests/health.spec.ts --reporter=line

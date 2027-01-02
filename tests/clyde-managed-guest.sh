# Sourced only by clyde-access.sh in the disposable networkless guest.
test -f /.dockerenv && test "$(id -u)" = 0 && test "$(ls /sys/class/net)" = lo || exit 1
trap 'echo "Failed managed fixture line $LINENO"' ERR
# Reuse the image’s installed crypto module in the system interpreter.
ln -s /opt/ansible/lib/python3.12/site-packages/{cryptography,_cffi_backend*.so} /usr/lib/python3/dist-packages/
cp "$grant" /tmp/voice-only
run_role ubuntu-dev01 calendar-keys --check
test ! -e /etc/credstore/clyde-calendar-sign
run_role ubuntu-dev01 calendar-keys
pin=$(python3 -IB /roles/clyde_access/files/calendar_keys.py worker verify)
run_role ubuntu-dev01 calendar-keys
grep -q 'changed=0' /tmp/log
run_role glass-onion calendar-keys -e calendar_pin="$pin"
pub=$(python3 -IB /roles/clyde_access/files/calendar_keys.py broker verify "$pin")
for f in sign key verify; do test "$(stat -c %a /etc/credstore/clyde-calendar-$f)" = 600; done
python3 - "$pin" "$pub" <<'PY'
import json,sys
json.dump(dict(calendar_pin=sys.argv[1],calendar_public=sys.argv[2]),open('/tmp/calendar','w'))
PY
managed=(-e @/vars/clyde-calendar.json -e @/tmp/pub -e @/tmp/calendar)
run_role glass-onion broker "${managed[@]}" --check
run_role glass-onion broker "${managed[@]}"
grep -q 'LoadCredential=calendar-key:clyde-calendar-key' /etc/systemd/system/clyde-broker.service
run_role ubuntu-dev01 relay "${managed[@]}"
test "$(grep -c '^restrict,' "$grant")" = 2
grep -Fq 'command="clyde-calendar-v1" ' "$grant"
run_role ubuntu-dev01 relay "${managed[@]}"
grep -q 'changed=0' /tmp/log
if (run_role ubuntu-dev01 revoke) >/dev/null; then exit 1; fi
if (run_role ubuntu-dev01 relay -e @/tmp/pub) >/dev/null; then exit 1; fi
if SSH_ORIGINAL_COMMAND=clyde-voice-v1 /usr/local/libexec/clyde-relay/login -c clyde-calendar-v1; then exit 1; fi
cat >/tmp/worker.yml <<'EOF'
- hosts: ubuntu-dev01
  connection: local
  gather_facts: false
  tasks:
    - include_role:
        name: clyde_voice
        tasks_from: "{{ worker_step }}"
      loop: [identity, export, provision, release]
      loop_control:
        loop_var: worker_step
EOF
mkdir -p /opt/clyde/voice/assets/{talk,voice,base.en}
touch /opt/clyde/voice/assets/{base.en/model.bin,alan.onnx,alan.onnx.json}
for cycle in 1 2; do
  ansible-playbook -i /tmp/inventory /tmp/worker.yml -e voice_action=install "${managed[@]}" >/tmp/log || { tail -15 /tmp/log; exit 1; }
done
grep -q 'changed=0' /tmp/log
grep -q 'LoadCredential=calendar-sign:clyde-calendar-sign' /etc/systemd/system/clyde-voice.service
cp /etc/systemd/system/clyde-{broker,voice}.service /units/
run_role ubuntu-dev01 calendar-revoke "${managed[@]}" --check
grep -q 'clyde-calendar-v1' "$grant"
run_role ubuntu-dev01 calendar-revoke "${managed[@]}"
cmp "$grant" /tmp/voice-only
run_role ubuntu-dev01 calendar-revoke "${managed[@]}"
grep -q 'changed=0' /tmp/log

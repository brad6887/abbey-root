# Glass Onion display operations

**Attended procedure only.** Post-reboot permission acceptance passed.
The corrected sandbox passed ten hardware evaluations. Scheduling was
disarmed after ten unverified alert checks. Shared acquisition subsequently
passed supervised review and the schedule is active. The first automatic
night and morning passed physical review. Require separate approval for future
[relay changes](glass-onion.md#shared-alert-acquisition-acceptance) and activation.
Do not enable until restricted permissions have been physically verified. Read the [design](../architecture/GLASS_ONION_DISPLAY.md)
and [kiosk recovery plan](glass-onion-kiosk.md). Have a local observer,
keyboard, monitor controls and an independent administrator SSH session.

## Permission verification

Review the [corrected probe](../architecture/GLASS_ONION_DISPLAY.md#enablement-guard).
It runs before arming, including enable check mode. The role must reject
any read or write permission. Missing or ambiguous evidence also blocks
enablement. A successful recap alone cannot authorize hardware control.

For read-only inspection on the target as an administrator, compare the
active seat, ACLs and access checks under both accounts. These commands
do not open the monitor or issue VCP requests.

~~~bash
loginctl show-seat seat0 -p ActiveSession
getfacl -p /dev/i2c-*
for account in glass-kiosk bcooke; do
  echo "$account"
  sudo runuser -u "$account" -- python3 -IB -c '
import glob, os
nodes = sorted(glob.glob("/dev/i2c-*"))
if not nodes:
    raise SystemExit("No adapters found")
for node in nodes:
    print(node, "read", os.access(node, os.R_OK), "write", os.access(node, os.W_OK))'
done
~~~

After an authorized clean initialization compare with the pre-change
table. Stop if either desktop gains unexpected access. Repeat under both
active seats, after a reboot and on reconnect. Check the current adapter
mapping rather than assuming a stable bus number. Verify a privileged
brightness read separately during hardware acceptance.

### Repeatable development checks

On Ubuntu Dev run from the repository root. The ACL case uses the Linux
POSIX ACL xattr on a temporary regular file owned by the test runner and
requires existing noninteractive sudo to run a read-only subprocess as
nobody. Run under the normal developer account. Do not change sudoers or
substitute a real device. No attached monitor or network response is needed.

~~~bash
python3 -B tests/test-display-access.py
python3 -B tests/test-display.py
# Requires a local user bus and sudo for a transient, read-only probe.
python3 -B tests/display-sandbox.py
~~~

## First deployment

After review and synchronization use Bash on Rocky. Stop on unexpected output.

~~~bash
cd /home/bcooke/git/abbey-root/ansible
export ANSIBLE_HOST_KEY_CHECKING=True
panel=(ansible-playbook playbooks/display.yml --limit glass-onion)
"${panel[@]}" --list-hosts
"${panel[@]}" -e display_action=status
"${panel[@]}" -e display_action=provision --check
~~~

Confirm the single target, approved hardware, no unmanaged paths and no
package upgrade. Review loss of automatic raw graphics bus access for all
desktop users and the helper’s temporary group-wide reach. Confirm no
other display target is enrolled. Record the pre-change ACLs and active seat. Provision requires an inactive timer. Check mode skips
runtime files whose parent is absent and cannot verify real hardware.

~~~bash
"${panel[@]}" -e display_action=provision
"${panel[@]}" -e display_action=provision
~~~

Expect zero changes on repeat. Provision does not trigger udev. Current
ACLs may persist until a separately approved reboot. After initialization
and kiosk login, verify the kiosk cannot read or write any I2C node. Never
bypass the enable guard. Verify root ownership and absence of kiosk write
access to /opt/abbey-display, its modules, policy, unit files and rule.
Verify abbey-ddc has no login or permanent i2c membership. Stop on any
unapproved access. If access reappears after enablement, disable the timer,
investigate the rule order and ACL source and repeat verification. Verify the active seat and local time. Enable can
change brightness or put the display to sleep immediately.

~~~bash
"${panel[@]}" -e display_action=enable --check
"${panel[@]}" -e display_action=enable
"${panel[@]}" -e display_action=status
~~~

## Administrator controls

From an administrator shell on the target, status reports last observation,
current schedule and next anchor. Read queries awake hardware directly.
Select individual commands as needed. Override durations are 15, 30, 60
or 120 minutes. Brightness keeps the display awake. Wake and keep-awake
request daytime brightness. The latest override replaces the previous one.
Auto clears it. Expiry takes effect on the next evaluation.

~~~bash
displayctl=(sudo /usr/bin/python3 -IB /opt/abbey-display/display.py)
"${displayctl[@]}" status
"${displayctl[@]}" read
sudo journalctl -u abbey-display.service -n 30
"${displayctl[@]}" brightness 40 30
"${displayctl[@]}" wake 15
"${displayctl[@]}" keep-awake 120
"${displayctl[@]}" sleep 15
"${displayctl[@]}" auto
~~~

## Retrying after the sandbox failure

Use the first deployment commands above on the reviewed revision. Confirm
the timer is inactive and gate absent first. Inspect provision check mode,
then provision the corrected runtime and rendered service while disarmed.
Verify the loaded unit with systemctl cat abbey-display.service. Compare
the single optional bus bind with id -u glass-kiosk and confirm that
ProtectHome=tmpfs is in effect. Repeat the ACL checks and enable preview.
Never loosen home isolation globally to troubleshoot the bus.

After separate activation approval, observe at least ten consecutive
scheduled evaluations in daytime. Maintain an independent recovery SSH
connection. Check the seat, fresh warning status, current target and readback.
Run the observer below in an administrative target shell **before** the
Rocky enable sequence above. Keep the terminal output for the session record.
Repeat enable once to confirm zero changes. Do not apply overrides during
the sample. Stop on a missed evaluation or failed hardware check and use
the Rocky disable action. A provider failure requires investigation before
any sleep test. Do not poll the relay separately during the observation.

~~~bash
sudo /usr/bin/python3 -IB - <<'PYTHON'
import json, subprocess, time
from pathlib import Path
path = Path('/run/abbey-display/state')
last = json.loads(path.read_text()).get('observed') if path.exists() else None
fields = 'observed scheduled target hardware hardware_ok control provider provider_error critical acquired verified updated relay'.split()
props = 'ActiveState,Result,ExecMainStartTimestampMonotonic,ExecMainExitTimestampMonotonic,CPUUsageNSec,MemoryPeak'
for sample in range(1, 11):
    deadline = time.monotonic() + (240 if sample == 1 else 120)
    while time.monotonic() < deadline:
        time.sleep(2)
        if not path.exists():
            continue
        state = json.loads(path.read_text())
        if state.get('observed') == last:
            continue
        raw = subprocess.check_output(['systemctl','show','abbey-display.service','-p',props],text=True)
        unit = dict(line.split('=',1) for line in raw.splitlines())
        if unit['ActiveState'] == 'activating':
            continue
        last = state['observed']
        print(sample, {k:state.get(k) for k in fields}, unit, flush=True)
        if unit['Result'] != 'success' or not state.get('hardware_ok'):
            raise SystemExit('Stop and disarm')
        break
    else:
        raise SystemExit('Missing evaluation. Stop and disarm')
PYTHON
~~~

Cross-check the ten timestamps against journalctl -b -u abbey-display.service.
Subtract monotonic start from exit for elapsed microseconds. CPU is in
nanoseconds and peak memory in bytes when available. Record HTTP status
and retry seconds from provider_error when supplied. Verified implies HTTP
200. Missing details are unknown. The observer reads stored samples only.

Require advancing timestamps, awake control, hardware_ok true, expected
readback and verified provider health. Stop and disarm on failed control.
Defer sleep whenever alert status is uncertain or critical. Before any
sleep test verify an independent, bounded system-level recovery timer.
The supervised sleep trial and wake recovery passed. Verify expiry separately.

## Monitoring

The oneshot exits successfully for handled transient conditions so an
absent session or monitor does not cause service failure churn. Unexpected
exceptions and timeouts still fail the unit. Treat absent or stale state
as unknown. Read hardware_ok alongside control. True means the awake
target was verified or the sleep request was accepted, never proof of
physical sleep. On false check the active seat, bus visibility, Mutter,
monitor discovery and DDC backoff in that order. Check provider_error for
connection, peer, marker, HTTP status and retry delay, stale Age, invalid
body or collection. Recheck after the reported delay. The controller records control
changes and manual actions. Its provider comparison occurs after acquisition,
so a weather-only change can pass silently. The relay coalesces identical
outcomes for up to 15 minutes. For exact verification counts capture each
snapshot during observation. For historical checks report logged outcomes
separately from service completions. Correlate short intervals with notice
timestamps and manager reloads before attributing a trigger. Consult status
for changing failure details. Record relay.source, HTTP status, age,
retry delay, acquired, verified (age origin) and updated separately.
Record relay.reason when present and compare the
[relay categories](glass-onion.md#diagnosing-invalid-alert-responses).
After the timestamp correction a high change lag alone is normal for a
quiet collection. Require valid HTTP timing and decision deadlines.
Decision reads are local. Do not count them as new upstream successes.
Separate extra notification runs from timer observations. Never log the request URL or body.

Inspect the timer and service journal after at least two cycles. A successful
oneshot can be inactive between runs. The status timestamp should advance
each minute. Hardware is the last sampled value or null when unavailable.
Look for repeated DDC backoff, no active kiosk, unavailable Mutter or a
fallback schedule. During sleep the controller should skip DDC reads.
An unverified provider is not an all-clear. Check the portal separately.
The shared relay may delay warning checks. Compare service failures,
memory, CPU and local HTTP response with the pre-deployment baseline.

~~~bash
systemctl list-timers abbey-display.timer
systemctl status abbey-display.path --no-pager
journalctl -b -u glass-onion-nws.service --no-pager -n 25
systemctl show abbey-display.service -p Result -p CPUUsageNSec -p MemoryPeak
systemctl --failed
systemctl is-active glass-onion glass-onion-nws
curl -fsS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/
~~~

## Recovery

Disable stops scheduling and leaves current power alone. Verify the path
unit also stops and the enablement gate is absent. Recover also
requests awake daytime brightness with readback. Prefer recover for a dark
screen. Neither action terminates the kiosk. On Rocky choose one action.

~~~bash
"${panel[@]}" -e display_action=disable
"${panel[@]}" -e display_action=recover
~~~

Without Rocky, use administrative SSH on Glass Onion.

~~~bash
sudo systemctl disable --now abbey-display.timer
sudo /usr/bin/python3 -IB /opt/abbey-display/display.py recover
~~~

If the current ACLs are unsafe, keep scheduling disarmed. Recovery itself
uses the dedicated DDC path and requires an active kiosk for hardware work.
Keep the timer stopped and avoid manual overrides until Rocky can disarm
the startup gate. On failure check active session, HDMI and the journal.
Use physical controls as necessary. Never target another user's bus.
To roll back device policy separately, disable the timer, preserve the
managed 72-abbey-display.rules outside the rules directory and revert
only that rule during approved maintenance. Recheck ACLs at next device
initialization. Vendor defaults can expose raw bus access again.

### Device policy rollback

Under separate maintenance approval, disarm scheduling and verify that
the timer is stopped and the current evaluation has finished. Compare the
installed rule with the approved source. Stop on drift. Preserve the rule
in a new root-only backup directory outside all rules directories, moving
only the verified 72-abbey-display.rules out of /etc/udev/rules.d. Leave
60-ddcutil-i2c.rules, sudoers, user groups and other seat rules unchanged.
Do not provision again while rolled back. It would reinstall the rule.
Use the next separately authorized reboot for clean device initialization.
Repeat the permission checks and confirm vendor seat behavior before
resuming administrative desktop use. Keep automation disabled if the
kiosk can access raw devices. Reverting the file alone does not immediately
remove or restore an ACL or close existing handles.

## Physical acceptance

- [x] Prove sleep and wake on the active kiosk bus with recovery ready.
- [x] Confirm evening dimming, 22:00 display shutdown and 05:00 wake.
- [ ] Assess morning flash, OSD and evening brightness preferences.
- [ ] Verify critical wake under separately approved controlled conditions.
- [ ] Verify hardware readback at 20, 40 and 65 and no duplicate writes.
- [ ] Confirm full solar interpolation, boot and reconnect recovery with Firefox independent.
- [ ] Test override expiry, disable and recovery. Check that administrative
  escape and GDM prevent control of any other desktop.
- [ ] Verify relay socket identity, shared rate limiting, freshness and
  outages. Keep synthetic warning tests isolated from production.
- [x] Record memory, CPU, failed units, production health and SSH continuity.

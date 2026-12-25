"""Administrator CLI and one-shot policy evaluation. Run with python3 -IB."""
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import sys
import time

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.append('/opt/glass-onion')
from release import point
from schedule import validate, plan, ZONE
from hardware import brightness, discover, reconcile, session
from warnings_feed import warning

ROOT = Path('/run/abbey-display')
STATE = ROOT/'state'
LOCATION = Path('/srv/glass-onion/current/location.json')


def location():
    try:
        return point(LOCATION.read_bytes())
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
        return None


def command(args, c, state, clock):
    if args == ['auto']:
        state.pop('manual', None)
    elif args not in (['tick'], ['status'], ['recover']):
        if len(args) == 3 and args[0] == 'brightness' and args[1].isascii() and args[1].isdigit():
            level = int(args[1])
            if not c['minimum'] <= level <= c['maximum']:
                raise ValueError()
        elif len(args) == 2 and args[0] in ('wake', 'keep-awake', 'sleep'):
            level = None if args[0] == 'sleep' else c['levels'][2]
        else:
            raise ValueError()
        if args[-1] not in ('15', '30', '60', '120'):
            raise ValueError()
        state['manual'] = [clock+int(args[-1])*60, level]


def decide(c, state, scheduled, critical, clock):
    if state.get('manual', [0])[0] <= clock:
        state.pop('manual', None)
    if critical:
        return c['emergency']
    if 'manual' in state:
        return state['manual'][1]
    return scheduled


def evaluate(args, c, state):
    now = time.time()
    clock = time.clock_gettime(time.CLOCK_BOOTTIME)
    command(args, c, state, clock)
    key = location()
    coords = tuple(map(float, key.split(','))) if key else None
    local = datetime.fromtimestamp(now, ZONE)
    state.update(plan(local, c, coords))
    if args == ['status']:
        # Read-only. Report the last verified hardware observation and its time.
        print(json.dumps({k:v for k,v in state.items() if k != 'point'}, sort_keys=True))
        return
    if args == ['recover']:
        state.clear()
        target = c['levels'][2]
    else:
        critical = warning(state, key, now, c['additional_warnings'])
        target = decide(c, state, state['scheduled'], critical, clock)
        state['critical'] = critical
    old = state.get('control'), state.get('provider')
    urgent = state.get('critical', False) and state.get('target') != target
    reconcile(state, target, clock, args != ['tick'] or urgent)
    # Success means the request was evaluated. Track actuator health separately.
    state['hardware_ok'] = state['control'] in ('awake', 'sleep requested')
    state.update(target=target, observed=local.isoformat(timespec='seconds'))
    tmp = ROOT/'next'
    tmp.write_text(json.dumps(state))
    tmp.replace(STATE)
    if args != ['tick'] or old != (state['control'], state.get('provider')):
        print(state['control'], state.get('provider_error', state.get('provider', 'recovery')))
    if args == ['recover'] and state['hardware'] != target:
        sys.exit('Recovery incomplete. Check active kiosk and HDMI.')


def main(args):
    if os.geteuid() != 0:
        sys.exit('Administrator required')
    c = json.loads((BASE/'policy.json').read_text())
    validate(c)
    if args == ['read']:
        print(brightness(session(), discover()))
        return
    if args == ['validate']:
        return
    if args == ['status']:
        return evaluate(args, c, json.loads(STATE.read_text()) if STATE.exists() else {})
    ROOT.mkdir(mode=0o700, exist_ok=True)
    with (ROOT/'lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args not in (['recover'], ['status']) and not (BASE/'enabled').is_file():
            sys.exit('Display automation disabled')
        state = json.loads(STATE.read_text()) if STATE.exists() and args != ['recover'] else {}
        evaluate(args, c, state)


if __name__ == '__main__':
    main(sys.argv[1:])

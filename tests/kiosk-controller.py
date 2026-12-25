"""Exercise target guards and check-mode routing on an isolated local inventory."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def check(base):
    project = ROOT/'ansible'
    role = base/'roles/portal_kiosk'
    shutil.copytree(project/'roles/portal_kiosk', role)
    shutil.copy(project/'playbooks/kiosk.yml', base)
    (base/'inventory.yml').write_text("""all:
  children:
    kiosk_targets:
      hosts:
        fixture:
          ansible_connection: local
          ansible_become: false
""")
    (base/'ansible.cfg').write_text(
        '[defaults]\ninventory=inventory.yml\nroles_path=roles\nretry_files_enabled=False\n')
    # Never allow these tests to touch an account, SSH, GDM or a real home.
    (role/'tasks/provision.yml').write_text('- fail: {msg: unexpected provision}\n')
    (role/'files/control.py').write_text(
        'import sys\nassert sys.argv[2] == "check"\nprint("inspected", sys.argv[1])\n')

    def play(action, limit='fixture', strict=True, rejected=None):
        args = ['ansible-playbook', 'kiosk.yml', '--check', '-e', 'kiosk_action='+action]
        if limit:
            args.extend(['--limit', limit])
        result = subprocess.run(args, cwd=base, text=True, stderr=subprocess.STDOUT,
                                stdout=subprocess.PIPE, env=dict(
                                    os.environ, ANSIBLE_CONFIG=str(base/'ansible.cfg'),
                                    ANSIBLE_HOST_KEY_CHECKING=str(strict)))
        if rejected:
            assert result.returncode and rejected in result.stdout, result.stdout[-800:]
        else:
            assert result.returncode == 0 and 'changed=0' in result.stdout, result.stdout[-800:]
            assert 'inspected '+action in result.stdout

    for action in ('status','provision','enable','disable','recover'):
        play(action)
    play('enable', '', rejected='ansible_limit')
    play('enable', 'all', rejected='ansible_limit')
    play('enable', strict=False, rejected='HOST_KEY_CHECKING')
    play('bad', rejected='kiosk_action')
    subprocess.run(['ansible', 'fixture', '-m', 'template', '-a',
                    'src=roles/portal_kiosk/templates/glass-kiosk.service.j2 dest=rendered.service',
                    '-e', '@roles/portal_kiosk/defaults/main.yml'], cwd=base, check=True,
                   env=dict(os.environ, ANSIBLE_CONFIG=str(base/'ansible.cfg')))
    unit = (base/'rendered.service').read_text()
    assert all(token in unit for token in ('ConditionUser=glass-kiosk', 'RestartSec=15s',
               'RestartMaxDelaySec=120s', 'PartOf=graphical-session.target'))
    print('PASS template, explicit limit, strict SSH, five check-mode actions')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        check(Path(directory))

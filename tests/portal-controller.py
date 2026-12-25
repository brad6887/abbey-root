"""Exercise Ansible release tasks against a local fixture after retrieve."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main(rid, revision, sha):
    with tempfile.TemporaryDirectory() as scratch:
        base = Path(scratch)
        (base/'inventory.yml').write_text("""all:
  children:
    portals:
      hosts:
        fixture:
          ansible_connection: local
          ansible_become: false
    portal_deployment_targets:
      hosts:
        fixture:
""")
        (base/'ansible.cfg').write_text(
            '[defaults]\ninventory=inventory.yml\nroles_path=roles\nretry_files_enabled=False\n')
        shutil.copy(ROOT/'ansible/playbooks/portal.yml', base)
        role = base/'roles/portal'
        shutil.copytree(ROOT/'ansible/roles/portal', role)
        # Never execute provisioning. Substitute a temporary root and file-only health
        # check. The real HTTP gate is exercised by portal-http.py.
        (role/'tasks/provision.yml').write_text('- fail: {msg: forbidden}\n')
        tasks = role/'tasks/main.yml'
        tasks.write_text(tasks.read_text().replace('/opt/glass-onion', str(role/'files')))
        (role/'files/.owner').write_text('Abbey portal v1\n')
        (base/'releases').mkdir()
        tool = role/'files/activate.py'
        tool.write_text(tool.read_text().replace('/srv/glass-onion', scratch)
                        .replace('check=health', 'check=lambda files: None'))

        def play(action, *, limit=True, dry=False, bad=False, target=rid):
            options = dict(portal_action=action, portal_release=target, portal_revision=revision,
                           portal_sha256='0'*64 if bad else sha)
            args = ['ansible-playbook', 'portal.yml', '-e', json.dumps(options)]
            if limit:
                args += ['--limit', 'fixture']
            if dry:
                args.append('--check')
            result = subprocess.run(args, cwd=base, text=True, capture_output=True,
                                    env=dict(os.environ, ANSIBLE_CONFIG=str(base/'ansible.cfg')))
            if not limit or bad:
                reason = 'artifact checksum mismatch' if bad else 'ansible_limit'
                assert result.returncode and reason in result.stdout, result.stdout[-1000:]
            else:
                assert result.returncode == 0, result.stdout[-1200:]
            print(action, 'check' if dry else '', result.stdout.strip().splitlines()[-1])
            return result.stdout

        play('deploy', limit=False)
        play('deploy', bad=True)
        play('deploy', dry=True)
        assert not (base/'current').exists()
        assert 'changed=1' in play('deploy')
        assert (base/'current').resolve() == base/'releases'/rid
        assert 'changed=0' in play('deploy')
        assert rid in play('status')

        # Seed one additional validated revision only inside the fixture.
        sys.path.insert(0, str(role/'files'))
        import release
        previous = '0.0.1-'+'a'*40
        old = base/'releases'/previous
        shutil.copytree(base/'current', old)
        data = {str(p.relative_to(old)): p.read_bytes() for p in old.rglob('*')
                if p.is_file() and p.name != 'release.json'}
        manifest = release.manifest(data, '0.0.1', 'a'*40)
        (old/'release.json').write_bytes(manifest)
        ledger = base/'.history'
        history = json.loads(ledger.read_text())
        history[previous] = release.digest(manifest)
        ledger.write_text(json.dumps(history))
        play('rollback', target=previous, dry=True)
        assert (base/'current').resolve().name == rid
        play('rollback', target=previous)
        assert (base/'current').resolve() == old
        (base/'current').unlink()
        (base/'current').symlink_to('releases/'+rid)
        play('recover')
        assert (base/'current').resolve() == old
        play('status')


if __name__ == '__main__':
    main(*sys.argv[1:])

# Glass Onion kiosk operations

**Stages 1–5 physically accepted.** The accepted application already runs
locally. Kiosk provisioning and enablement are separate changes. This
procedure does not deploy the application or restart GDM.

## First installation

1. Review the [session design](../architecture/GLASS_ONION_HOSTING.md#graphical-kiosk)
   and [host record](../reference/GLASS_ONION.md). Require the approved Abbey
   revision on Rocky. Confirm the display, keyboard and mouse are available,
   test an administrative virtual console and keep a second independent SSH
   connection open. Confirm the production URL works in local Firefox.
2. On Rocky run each command in order in Bash. Stop at any failure. The
   named limit must match the one enrolled inventory alias. Check mode runs
   read-only preflight and skips account, settings and service changes. It
   cannot prove that graphical login, SSH reload or Snap startup will work.

~~~bash
cd /home/bcooke/git/abbey-root/ansible
export ANSIBLE_HOST_KEY_CHECKING=True
kiosk=(ansible-playbook playbooks/kiosk.yml --limit glass-onion)
ansible-playbook playbooks/kiosk.yml --list-hosts
ansible-playbook playbooks/portal.yml --limit glass-onion -e portal_action=status
ansible glass-onion -m ping
ansible glass-onion -b -m command -a id
"${kiosk[@]}" -e kiosk_action=status
"${kiosk[@]}" -e kiosk_action=provision --check
~~~

3. Confirm there is no foreign kiosk account, policy or home. Inspect the
   GDM daemon section for competing login policy. The source monitor file
   must match the approved single display. Do not put the file in logs or
   Git. Obtain explicit approval including the kiosk-only SSH exclusion and
   graceful SSH reload. No keys, administrative login rules or sudo grants
   are needed. Then provision while the kiosk account is offline.

~~~bash
"${kiosk[@]}" -e kiosk_action=provision
"${kiosk[@]}" -e kiosk_action=status
ansible glass-onion -b -m command -a 'id glass-kiosk'
ansible glass-onion -b -m command -a 'passwd -S glass-kiosk'
ansible glass-onion -b -m command -a '/usr/sbin/sshd -t'
ansible glass-onion -b -m command -a 'cmp /etc/gdm3/custom.conf /var/lib/abbey-kiosk/custom.conf.original'
~~~

4. Confirm private group only, password status L, sudo denied, SSH denied,
   original GDM intact and startup off. Verify fresh admin SSH from both
   the Mac and Rocky before closing either recovery connection. An
   interrupted provision may leave a locked user or dedicated exclusion.
   Inspect ownership and policy before rerunning. Do not take over a foreign
   user, weaken an existing SSH restriction or delete a profile to retry.
5. Repeat provision to check for zero changes, then enable separately. The
   enable step checks the managed tools, user settings, monitor copy and
   running portal service. It does not log out the current desktop.

~~~bash
"${kiosk[@]}" -e kiosk_action=provision
"${kiosk[@]}" -e kiosk_action=enable --check
"${kiosk[@]}" -e kiosk_action=enable
"${kiosk[@]}" -e kiosk_action=status
~~~

6. After a separately authorized reboot, expect a GNOME Wayland session
   for glass-kiosk and one Firefox window at http://127.0.0.1:8080/.
   No reboot is part of the play. Complete the physical checks below.

## Exit and administration

Press **Ctrl+Alt+Shift+K** to stop the supervised browser and log the
dedicated account out. This closes unsaved kiosk work. Expect the GDM
greeter and authenticate normally as the administrator. GDM suppresses
a second automatic login for its current manager lifetime. Restarting
GDM can reset that state. For an extended maintenance window disable
automatic login before ending the kiosk session. Never restart GDM from
an occupied desktop. Reboot only after authorization and with enablement
restored when ready to resume.

For emergency access use existing administrator SSH or Ctrl+Alt+F3
(or another free virtual console) and authenticate normally. Do not rely
on a fixed function key for the graphical session. Run these commands
on Glass Onion as an administrator. The user manager must be running for
the user service commands.

~~~bash
loginctl list-sessions
sudo systemctl --user --machine=glass-kiosk@.host status glass-kiosk.service
sudo journalctl -b _SYSTEMD_USER_UNIT=glass-kiosk.service -n 40
sudo systemctl --user --machine=glass-kiosk@.host stop glass-kiosk.service
~~~

Explicit stop suppresses restart but leaves a non-administrative desktop
accessible. Supervise it locally. To resume within that same graphical
session when enabled, run the following.

~~~bash
sudo systemctl --user --machine=glass-kiosk@.host start glass-kiosk.service
~~~

Check the display environment, service journal, local page, profile lock
and Snap revision if startup stalls. Do not kill unrelated Firefox sessions.
A missing dashboard causes a local retry every three seconds. Browser exits
use a separate systemd restart delay. Do not remove profile locks from
a running browser.

## Disable and recovery

On Rocky use the same Bash variables as above. Disable removes the startup
gate and restores the original GDM configuration for future sessions.
It leaves a running desktop alone. Recover also terminates **only** the
dedicated user's sessions. Save work and warn anyone using the kiosk first.

~~~bash
"${kiosk[@]}" -e kiosk_action=disable --check
"${kiosk[@]}" -e kiosk_action=disable
"${kiosk[@]}" -e kiosk_action=recover --check
"${kiosk[@]}" -e kiosk_action=recover
"${kiosk[@]}" -e kiosk_action=status
~~~

Recovery leaves the locked account, SSH denial, private profile and backup
in place. The portal and administrator settings are independent. If the
managed file drifted, automation refuses to replace it. Inspect the diff
and retain later unrelated edits. In an emergency without Rocky, use the
local console or SSH. Check the backup is the correct pre-kiosk file and
the difference contains only the expected automatic login directives.
A diff exit status of 1 indicates differences. Stop on unexpected changes.

~~~bash
sudo diff -u /var/lib/abbey-kiosk/custom.conf.original /etc/gdm3/custom.conf
sudo rm -f /var/lib/abbey-kiosk/enabled
sudo install -o root -g root -m 0644 /var/lib/abbey-kiosk/custom.conf.original /etc/gdm3/custom.conf.rollback
sudo mv -T /etc/gdm3/custom.conf.rollback /etc/gdm3/custom.conf
sudo cmp /var/lib/abbey-kiosk/custom.conf.original /etc/gdm3/custom.conf
sudo loginctl terminate-user glass-kiosk
~~~

Do not terminate any user if the dedicated identity cannot be verified.
The restored configuration takes effect on the next GDM start. Repeat
provision and enable with the kiosk logged out before deliberately resuming.

## Greeter and browser maintenance

On a separately authorized provision with the kiosk logged out, the role
checks /var/lib/gdm3/seat0/config/monitors.xml against the validated
administrator file entirely on the host. The seat directory must exist.
Check mode reports a match or proposed installation in the plan. As with
other preflight checks, its task change count stays zero. Provision adopts
a matching private file unchanged or creates a missing file with mode 0600
and the directory’s current UID and GID. Never record serials in logs.

Stop on drift, unsafe links, partial writes or unexpected permissions.
Inspect locally, preserve the existing file in a root-only backup and
resolve the conflict before retrying. To undo a new installation, verify
it still matches the source and move only that newly created file aside.
Restore any operator backup with the current directory ownership and 0600.
Leave an adopted file in place. Disable and recover restore custom.conf
and leave the portrait layout intact. Observe at the next planned greeter.

Firefox Snap 154.0-1 ships SessionWindowUI.sys.mjs. Its
maybeShowRestoreSessionInfoBar returns for counts of 2 or more. The
managed user.js initializes browser.startup.couldRestoreSession.count
to 2 to skip only the restore suggestion. Provision before re-enabling
after upgrading the role. Preserve prefs.js and site storage. Recheck the
guard after browser upgrades. The existing profile reached 2 naturally.
Test first crash recovery separately on a disposable fresh profile.

## Physical acceptance checklist

- [ ] Verify the administrative account still requires authentication,
  retains its display and lock settings, and is reachable by SSH and TTY.
- [ ] Verify the kiosk has no sudo, SSH or privileged group access.
- [ ] Observe unattended login, portrait orientation, full screen, no
  onboarding or restore prompt, and correct startup without public data.
- [ ] Confirm preferences survive Firefox restarts. Check only one main
  browser process launches. Renderer subprocesses are expected.
- [ ] During an approved supervised test, identify the kiosk Firefox main
  PID from the journal and confirm its UID. End only that process. Observe
  recovery, increasing delays after repeated failures and no duplicate.
- [ ] Test intentional stop, resume and the shortcut while Firefox has focus.
  Confirm GDM remains at the greeter without admitting an administrator.
- [ ] Verify no idle blanking, lock or suspend in the kiosk session.
- [ ] Prove disable, recovery, re-enable and persistence across a separately
  authorized reboot. Recheck the [portal health gates](glass-onion.md).

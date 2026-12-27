# Glass Onion

Glass Onion is a dedicated household information portal. The HP desktop runs
under the desk with an active Ubuntu graphical session. The independent application
serves the dashboard, weather and visual alerts locally. Firefox runs in kiosk mode.
Open [the production display](http://127.0.0.1:8080/) in Firefox on this host.

[Commute operations](../runbooks/glass-onion-commute.md) are enabled on the
appliance with protected household configuration. The application repository
owns feature plans and presentation preferences. [Physical voice integration](../architecture/GLASS_ONION_HOSTING.md#future-voice-service)
has not been accepted or deployed.

Only this portal is in `portal_deployment_targets`. See the
[hosting architecture](../architecture/GLASS_ONION_HOSTING.md) and
[release and recovery procedure](../runbooks/glass-onion.md).
The [first production deployment](../session-updates/2026-12-25-glass-onion-first-production.md)
passed automated acceptance on December 25, 2026. Use the runbook status
operation to identify the active revision and available recovery choices.

## Equipment and installation

| Component | Installed equipment or software |
| --- | --- |
| HP Pavilion Desktop TP01-0xxx | SKU 6YQ62AA#ABA |
| Processor and graphics | Intel Core i3-8100, four cores at 3.60 GHz, Intel UHD Graphics 630 |
| Memory and storage | 8 GB RAM, SK hynix BC501 256 GB NVMe |
| Ubuntu Desktop | 26.04.1 LTS (Resolute Raccoon), installation kernel 7.0.0-56-generic |
| Desktop stack | GNOME on Wayland, GDM and PipeWire |

The LG 27U41YA-B 27-inch monitor and Sonos Ray are wall-mounted.
The monitor uses Portrait Left at 1080 × 1920, 60 Hz and 100% scale.
Brad approved the development preview at close and medium distances
and confirmed that essential information is readable across the room.
Brad also accepted the production application on this display on December 25,
2026. The verified Mutter layout identifies HDMI-1, vendor GSM, product
LG FHD, native 1920 × 1080 at 60 Hz, scale 1 and rotation `right`.
Use the existing administrator layout as the on-host source.
This is the sole `kiosk_targets` member. [Kiosk automation](../runbooks/glass-onion-kiosk.md)
passed physical acceptance. Two supervised reboots confirmed unattended
startup and service persistence. See the [acceptance evidence](../session-updates/2026-12-25-glass-onion-display.md#kiosk-acceptance).
Glass Onion is the sole display_targets member. The installed ddcutil
2.2.5-1 and Intel i915 support the LG on HDMI. [Display policy](../architecture/GLASS_ONION_DISPLAY.md)
is active following post-reboot seat denial checks. Brad accepted the first
scheduled night and morning on December 26. See the [deployment record](../session-updates/2026-12-25-glass-onion-display-deployment.md).
Critical weather wake still requires controlled verification. Audio remains deferred.
A Yealink SP92 USB speakerphone without the Bluetooth dongle is planned.

Ubuntu was installed December 23, 2026. OS and Snap updates, OpenSSH and
key access from the Mac and Rocky were completed before onboarding.
An unattended reboot confirmed pre-login Wi-Fi and headless startup.
On December 24 the inventory and existing power policy were verified from
Rocky without applying the baseline.

## Management

Use the [inventory](../../ansible/inventory/hosts.yml) for the address and
administrator and [host metadata](../../ansible/inventory/host_vars/glass-onion/main.yml)
for the expected hardware address. NetworkManager Wi-Fi on `wlp2s0` is the
only management path. On December 24, 2026 Brad confirmed a fixed DHCP
allocation on the AT&T gateway for the inventory address and permanent
Wi-Fi MAC. The portal uses automatic IPv4 addressing. Its live address,
active MAC and permanent MAC matched inventory.

Brad registered `glass-onion.home.arpa` and its matching PTR in Technitium.
Ubuntu Dev and Rocky verified both directions and the short name
`glass-onion`. Use the [registration runbook](../runbooks/network-identity-onboarding.md)
to repeat these checks. Rocky is the verified SSH administration path.

The portal itself still uses gateway DNS. Defer the DNS client change until
a local display and keyboard are available and Wi-Fi rollback has been tested.

Use Rocky’s Ansible directory with a verified known-hosts entry.

```sh
export ANSIBLE_HOST_KEY_CHECKING=True
ansible glass-onion -m ping
ansible glass-onion -b -m command -a 'id'
ansible glass-onion -m setup -a 'filter=ansible_distribution*'
ansible-playbook playbooks/lab-check.yml --limit glass-onion
ansible-playbook playbooks/system-sleep.yml --limit glass-onion --check
```

The [sleep playbook](../../ansible/playbooks/docs/system-sleep.md) reproduces
`/etc/systemd/sleep.conf.d/90-glass-onion.conf`. It blocks suspend,
hibernation, hybrid sleep and suspend-then-hibernate independently of display blanking.

## Ubuntu 26.04 privilege escalation

The default sudo-rs 0.2.13-0ubuntu1.3 timed out waiting for the Ansible
password prompt. Selecting traditional `/usr/bin/sudo.ws` for this host
resolved the prompt issue. The shared password was rejected separately.
The [host Vault override](../../ansible/README.md#host-credential-overrides)
worked without changing global alternatives or shared credentials.

Core 2.16.16 passed ping, distribution facts and privileged execution with
Python 3.14.4. Managed Python 3.14 is outside that controller’s supported
range. Validate a supported pinned controller before wider adoption.

## Integration limits

- The portal is outside `baseline_targets`, `git_sync_targets` and
  `ssh_trust_members`. Inventory visibility and manual controller access
  remain available. Follow the [enrollment guide](../../ansible/README.md#infrastructure-enrollment)
  before changing any membership. Desktop baseline review is pending.
  The site play includes DNS. Its NetworkManager path can reactivate the
  default connection and restart resolved. Arrange console recovery first.
- Review common packages, admin Bash changes, Git settings, timezone and
  chrony management before applying. Chrony was active at onboarding.
  MOTD and issue manage text login files, separate from GDM.
- Leave monthly patch membership disabled until controller, APT, health
  gates and unattended reboot recovery are validated. Review Snap maintenance
  separately. The legacy update play excludes portals.
- Use the lab check for host health. Docker and AI checks are unnecessary.
  Define ongoing monitoring and backup of any future local state before use.
  Proxmox VM backups do not cover this physical machine.

The [Calendar reader](../runbooks/glass-onion-calendar.md) is active. See the
[deployment record](../session-updates/2026-12-27-calendar-deployment.md#production-activation).

# Abbey Root Ansible

Run commands from this directory:

cd ~/git/abbey-root/ansible

## Helper Scripts

Run from the repository root.

abbey-ansible-site
abbey-ansible-facts
abbey-ansible-docker

Linux patching is performed through:

    abbey lab patch

## Network Interface Expectations

`abbey lab check` validates stable network hardware identities declared in a
managed host’s `inventory/host_vars/<host>.yml` or `inventory/host_vars/<host>/main.yml` file:

```yaml
expected_network_interfaces:
  - role: primary lab network
    mac_address: "00:11:22:33:44:55"
```

Declarations are opt-in because interface identity is hardware-specific. The
check compares normalized MAC addresses with gathered Ansible facts, reports a
missing or replaced interface as a warning, includes the interfaces it did
observe for diagnosis, and continues reporting health for every reachable
host. Hosts without authoritative expectations are reported as skipped.

## Contributor Accounts

Use `abbey contributor` for dedicated, host-specific contributor account policy.
See [Contributor Workflow](../docs/runbooks/CONTRIBUTOR_WORKFLOW.md) for the data
format, public-key handoff, plan/apply/status/revoke/purge lifecycle, and validation.

## Host credential overrides

Use one host variable layout per host. Keep ordinary metadata in the directory’s
`main.yml` when a sibling `vault.yml` supplies an encrypted
`ansible_become_password`. Host scope overrides the shared group value.
Ansible loads both files automatically. Restrict the local Vault file to 0600
after checkout because Git does not preserve owner-only permissions.
Keep the controller password file outside the repository.

Use `ansible-inventory --graph` without variables and named assertions with
`no_log: true` for sensitive comparisons. Avoid inventory dumps and verbose
output. See [Glass Onion](../docs/reference/GLASS_ONION.md) for a desktop example.

## Infrastructure enrollment

Register a host for visibility first. Authorize each operation separately in
[hosts.yml](inventory/hosts.yml) by adding its existing hostname under the
appropriate group's `hosts` mapping. Keep address and connection settings in
one place. Group membership is a targeting rule, not an access control boundary
against a controller operator running arbitrary commands.

| Membership or setting | Effect |
| --- | --- |
| Main inventory (`all`) | Facts, lab health checks, metadata validation and reports |
| `baseline_targets` | Common packages, shell, time and banners in both baseline plays. The site play also manages DNS. |
| `kiosk_targets` | Separate [graphical kiosk](../docs/runbooks/glass-onion-kiosk.md) actions for one named target. Does not deploy releases or enroll hosts in other workflows. |
| `portal_deployment_targets` | Dedicated [portal hosting and release management](../docs/runbooks/glass-onion.md) with a single named target. |
| `display_targets` | Independent [display policy](../docs/runbooks/glass-onion-display.md) for one explicitly limited host. |
| `patch_targets` | Monthly preflight and permission to patch. Keep the ordered controller list synchronized per the [patch runbook](../docs/runbooks/linux-monthly-patching.md). |
| `ssh_trust_members` | Mutual node public-key distribution and audit |
| `git_sync_targets` | Git audit and sync, including GitHub host trust. The common play installs Git policy only on hosts also enrolled in the baseline. |
| Platform groups | Review each play before adding a host. For example, `sensors` configures sensors, `web` configures hosting and `infrastructure:ai` selects Docker checks. |
| Host capabilities | Opt in separately, for example [system sleep](playbooks/docs/system-sleep.md). Inventory health flags do not authorize application deployment. |

**Legacy exception.** Direct execution of `update.yml` still selects every
non-portal, including new hosts outside monthly patch enrollment. Avoid that
playbook. The old wrapper is disabled. Use `abbey lab patch`.

### Onboarding and changing membership

1. Register the host with a descriptive group that has no unreviewed plays.
   Verify the SSH host key, controller access, required host metadata and
   network identity. For an unclassified device use a neutral inventory group.
2. Inspect `ansible-inventory --graph` and `ansible-playbook playbooks/site.yml --list-hosts`
   from this directory. Check facts and run the lab check playbook with a host limit.
3. Evaluate packages, network recovery, privilege escalation and backup scope.
   For desktops or household portals verify Wi-Fi recovery before baseline DNS
   changes. For Raspberry Pis, sensors and appliances review architecture,
   storage, hardware access and purpose-specific roles. Review infrastructure
   servers for platform plays separately from baseline membership.
4. Add only approved memberships, inspect target lists again and preview the
   affected workflows. Review module check-mode behavior before a live preview.
   Update enrollment expectations in `tests/test-enrollment.py` for approved
   changes and regenerate infrastructure reports.
5. Removing membership stops future targeting. It does not revert settings
   or revoke keys already installed. Plan explicit cleanup when retiring access.

### Controller access and mutual trust

A controller may log into a device without granting that device access to any
other machine. Keep manual administration keys outside the managed block.
Only enroll nodes that may authenticate to **every** other trust member.
Review their ED25519 public keys independently before enrollment.

Use `abbey ssh audit` and `abbey ssh sync --check --limit HOST` on Rocky.
The Abbey limit selects one enrolled host or a group containing only enrolled
destinations. All trust members still supply keys. A missing group, failed
collection or malformed source key stops synchronization before replacement.
Do not use native Ansible host limits to narrow source collection.

### Git workstations

The Git wrapper combines the main inventory with
[workstations.yml](inventory/workstations.yml). Declare workstation Git
membership there without adding the workstation to the main fleet.
Use `abbey git audit` or `abbey git sync --check --limit HOST` for enrolled
hosts. Both commands accept a single enrolled host or wholly enrolled group.
Use facts and lab checks for general host diagnostics. Git enrollment does
not grant inter-host SSH access.

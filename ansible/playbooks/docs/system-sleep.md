# System sleep

Disable system sleep on explicitly opted-in systemd hosts.

Set `disable_system_sleep: true` in host variables. An optional single-line
`system_sleep_comment` labels the policy. Preview from the Ansible directory
with `ansible-playbook playbooks/system-sleep.yml --limit glass-onion --check`.
The policy leaves display settings alone and requires no service restart.
Removing the opt-in stops management and leaves the existing drop-in in place.

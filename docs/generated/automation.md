# Abbey Root Automation

Generated automatically by Ansible.

## Playbooks

| Playbook | Description |
|----------|-------------|
| common.yml | Applies common configuration to baseline_targets. |
| commute.yml | Manage one explicitly enrolled commute host without granting acquisition. |
| contributor.yml | No documentation found |
| display.yml | Manages explicitly enrolled kiosk displays independently of browser startup. |
| docker.yml | Installs and configures Docker on Docker-capable hosts. |
| docs.yml | Generates Abbey Root project documentation. |
| facts.yml | Gathers and displays Ansible facts from managed hosts. |
| git-audit.yml | No documentation found |
| git-sync.yml | No documentation found |
| kiosk.yml | Manages an explicitly enrolled graphical kiosk without changing the application release. |
| lab-check.yml | No documentation found |
| patch-host.yml | No documentation found |
| patch-preflight.yml | No documentation found |
| portal.yml | Provisions, verifies, activates and rolls back explicitly enrolled portal releases. |
| sensors.yml | No documentation found |
| site.yml | Applies the enrolled baseline and runs platform-specific plays. |
| ssh-audit.yml | No documentation found |
| ssh-sync.yml | No documentation found |
| static-sites.yml | No documentation found |
| system-sleep.yml | Disable system sleep on explicitly opted-in systemd hosts. |
| umami.yml | No documentation found |
| update.yml | Applies package updates to managed hosts outside the portals group. |
| validate.yml | No documentation found |

## Roles

| Role | Description |
|------|-------------|
| common | Applies baseline Linux configuration shared by all managed hosts. |
| contributor | Dedicated contributor account lifecycle, invoked by `abbey contributor` through |
| dns_client | Configures managed Abbey lab hosts to use the authoritative internal DNS |
| docker | Installs and configures Docker for hosts that run containers. |
| documentation | Generates Abbey Root Markdown documentation from Ansible inventory, variables, roles, and playbooks. |
| facts | No README found |
| git_config | Installs the authoritative global Git policy for the managed Abbey user. |
| homepage | Deploys and manages the Homepage dashboard and its generated configuration files. |
| issue | Manages the system login banner in /etc/issue. |
| labtest | Deploys an Ansible-managed nginx test container. |
| motd | Manages the message of the day shown after login. |
| portal | Manages dedicated loopback nginx, the NWS relay and verified local releases. |
| portal_commute | Installs the independent, default-off commute snapshot service and verifies versioned code. |
| portal_display | Schedules kiosk monitor power, brightness and warning wake. |
| portal_kiosk | Configures a dedicated GNOME Wayland session and supervised Firefox Snap. |
| sensor | Configures Abbey environmental sensor nodes for USB serial sensors. |
| static_site_host | Configures internal Rocky Linux hosts for static website hosting with native |
| time | Configures system timezone and time synchronization. |
| umami | Deploys Umami and PostgreSQL as a private Docker Compose project on `ubuntu-dev01`. |
| update | No README found |

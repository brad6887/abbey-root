# Abbey Root Architecture

Generated automatically by Ansible.

## Lab Summary

| Item | Count |
|------|------:|
| Hosts | 7 |
| Docker Hosts | 2 |
| Homepage Servers | 5 |
| Inventory Groups | 15 |

---

## Platform Overview

| Component | Description |
|-----------|-------------|
| Hypervisor | Proxmox |
| Source Control | Git / GitHub |
| Configuration Management | Ansible |
| Documentation | Generated from inventory and host variables |
| Managed Hosts | 7 |

---

## Hosts

### ai-worker01

**Description**

AI experimentation and Docker services

**IP Address**

192.168.1.87

**Purpose**

- AI experimentation
- Docker host

**Capabilities**

| Capability | Value |
|------------|-------|
| Docker Host | Yes |
| Homepage Visible | Yes |

**Inventory Groups**

- ai
- baseline_targets
- ssh_trust_members
- git_sync_targets
- patch_targets

**Services Provided**

#### AI

- Open WebUI
- Ollama
- Portainer Agent


---

### edge01

**Description**

Internal DNS and edge services

**IP Address**

192.168.1.221

**Purpose**

- Internal DNS
- Foundational network services
- Edge infrastructure

**Capabilities**

| Capability | Value |
|------------|-------|
| Docker Host | No |
| Homepage Visible | Yes |

**Inventory Groups**

- edge_services
- baseline_targets
- ssh_trust_members
- git_sync_targets
- patch_targets

**Services Provided**

#### Infrastructure

- Technitium DNS


---

### glass-onion

**Description**

Glass Onion home dashboard

**IP Address**

192.168.1.242

**Purpose**

- Household dashboard
- Clyde voice interface
- Sonos integration

**Capabilities**

| Capability | Value |
|------------|-------|
| Docker Host | No |
| Homepage Visible | No |

**Inventory Groups**

- portals
- portal_deployment_targets
- commute_targets
- display_targets
- kiosk_targets


---

### rocky-ansible01

**Description**

Ansible control node

**IP Address**

192.168.1.88

**Purpose**

- Ansible Control Node
- Git Repository
- Automation

**Capabilities**

| Capability | Value |
|------------|-------|
| Docker Host | No |
| Homepage Visible | Yes |

**Inventory Groups**

- automation
- baseline_targets
- ssh_trust_members
- git_sync_targets


---

### sensor01

**Description**

Temperature and humidity sensor

**IP Address**

192.168.1.222

**Purpose**

- Environmental monitoring
- Temperature sensing
- Humidity sensing

**Capabilities**

| Capability | Value |
|------------|-------|
| Docker Host | No |
| Homepage Visible | No |

**Inventory Groups**

- sensors
- baseline_targets
- ssh_trust_members
- git_sync_targets
- patch_targets


---

### sites01

**Description**

Static website hosting

**IP Address**

192.168.1.84

**Purpose**

- Static website hosting
- Production web content

**Capabilities**

| Capability | Value |
|------------|-------|
| Docker Host | No |
| Homepage Visible | Yes |

**Inventory Groups**

- web
- baseline_targets
- ssh_trust_members
- git_sync_targets
- patch_targets


---

### ubuntu-dev01

**Description**

Infrastructure and Docker services

**IP Address**

192.168.1.86

**Purpose**

- Infrastructure services
- Docker host

**Capabilities**

| Capability | Value |
|------------|-------|
| Docker Host | Yes |
| Homepage Visible | Yes |

**Inventory Groups**

- infrastructure
- baseline_targets
- ssh_trust_members
- git_sync_targets
- patch_targets

**Services Provided**

#### Infrastructure

- Proxmox
- Portainer
- Homepage
- Nginx Proxy Manager

#### Lab Tests

- Nginx Lab Test

#### Monitoring

- Uptime Kuma
- Umami

#### Development

- GitHub
- BradCooke.com
- ChatGPT


---


## Design Principles

Abbey Root follows these design principles:

- Inventory is the source of truth.
- Each server owns its own metadata.
- Homepage is generated from host metadata.
- Documentation is generated from the same metadata.
- Configuration is managed with Ansible.
- Infrastructure is maintained as code.

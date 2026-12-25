---
title: "Glass Onion Deployment Automation"
description: "Verified a controller-mediated portal release in isolated environments."
date: 2026-12-25
status: pending
reviewed: false
session: glass-onion-deployment
journal: "content/journal/2026/2026-12-25-glass-onion-deployment.md"
tags:
  - Abbey Root
---

# Glass Onion Deployment Automation

## Objective

Prepare repeatable Glass Onion hosting without changing the physical machine.

## Definition of Done

- Build an identified release, verify it on the controller and demonstrate
  local serving, safe failure, repeat activation and recovery in isolation.
- Document the separate physical approval and acceptance boundary.

## Summary

Developed the [hosting workflow](../runbooks/glass-onion.md) on Ubuntu Dev.
The separate application remained at 094ab6603578bd4f2efb1fb4227065696d0be457.
Recovered the original work and matching artifact after the development VM
interruption. Restored the loopback preview.

## Accomplishments

- Added portal-only enrollment and guarded provisioning, status, deployment,
  recovery and rollback actions. Preserved the existing exclusions.
- Added controller transfer, release validation and a narrow alert relay.
- Captured sudoers enrollment and transient post-reboot health checks as
  separate backlog items.

## Impact

The application requires no source changes. No physical provisioning,
deployment, kiosk or network changes took place.

## Validation

- Rebuilt with one worker. All 88 unit/component and 84 browser tests passed.
  The ZIP matched the prior SHA-256. The minimum sampled available memory
  was 5524 MiB with no swap use.
- Rocky retrieved the artifact with strict host checking. Syntax, enrollment,
  limited trust, checksum rejection and local fixture checks passed.
  Check mode, first activation and repeat reported zero, one and zero changes.
  Controller fixture rollback and interrupted-link recovery also passed.
- Nine offline release and relay tests passed. An extracted nginx binary
  served the package to Chromium and Firefox with both providers isolated.
  Unit verification used the extracted executable path. No live systemd
  starts or target package tests were attempted.
- Regenerated inventory and automation reports on the isolated controller.
  The second pass reported zero changes.

## Lessons Learned

The operator reported hypervisor memory exhaustion. This session did not
establish a process-level cause. Limit workers, sample available memory
and transfer only the controller inputs instead of exporting the entire
repository. Distinguish a local relay failure from an upstream outage.

## Next Steps

- Review the deployment changes and approve a separate first installation
  with console recovery available. Verify package masking, browser health,
  outgoing NWS access, rollback and reboot behavior on the physical host.

## Notes

The alert relay uses the selected release's configuration. The standalone
browser preview remains independent. Refer to the runbook for operator steps.

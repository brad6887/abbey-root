---
title: "Abbey Health Phase 3 — Authoritative Observation Export"
description: "Inventory evidence, schedules and limits for a daily household report."
date: 2026-12-27
status: complete
reviewed: false
session: health-evidence
journal: "content/journal/2026/2026-12-27-health-evidence.md"
tags:
  - Abbey Root
---

# Abbey Health Phase 3 — Authoritative Observation Export

## Objective

Identify evidence that can support the [household health contract](../architecture/HEALTH_SNAPSHOT.md) without querying infrastructure.

## Definition of Done

- Distinguish historical schedules from available checks, identify gaps and choose a first offline export test.

## Summary

Pushed accepted Glass Onion commits 083eeae and c60c0ce and Abbey Root 9a4d3b0. Both main branches matched GitHub before capture. No live report exists. No host state can be inferred from this review.

## Accomplishments

### Collection evidence on December 27

Paths below are relative to Abbey Root. Unless specifically noted, these are on-demand observations. No recurring health invocation, durable normalized history or portable measurement timestamp was established from tracked definitions. Operator logs and session narratives are insufficient for daily comparison. External schedules remain unverified.

| Source and execution | Evidence and timing | Safe use and gaps |
| --- | --- | --- |
| tools/doctor/checks/04-system.sh and 05-hosts.sh on the invoking host | Local disk, load, uptime and inventory ping at invocation. Text and severity counts. Session and end workflows can invoke Doctor. | Separate local resource observations from reachability. Repeated inventory groups can override target selection. Record vantage and target resolution. No reply does not prove shutdown. |
| Doctor 09-dns.sh on the designated development host | Internal and external resolution at invocation. Other hosts can skip. | Resolution from one client only. No assertion about the specific DNS server without resolver evidence. |
| tools/bin/abbey-lab and [lab play](../../ansible/playbooks/lab-check.yml) from Rocky | All seven inventory hosts in scope. Facts, filesystem, load, blocked processes, network validation and failed units. Registered task results precede debug text. Use command end times where available, separately from fact gathering. | Check actual task return code, parse success, completeness, skips and unreachable hosts. Several tasks suppress failure. Empty output can conceal a failed command. Never export process listings. |
| Same play, conditional Docker and AI tasks | Development and AI hosts have Docker checks. AI worker has GPU, Ollama service and model/process checks. Task results are transient. | Distinguish command failure from a measured unhealthy container. Check expected membership and health probe coverage. Active Ollama does not prove successful inference. |
| tools/status/checks and tools/bin/abbey-ai on caller | Local Docker listing, project diagnostics and Open WebUI HTTP/config check. Human output and intermediate JSON, including a temporary config file. | No household history. Config reachability alone cannot certify AI. Exclude project metrics and raw config. Homepage links including Uptime Kuma do not establish monitor enrollment or cadence. |
| ansible/tasks/patch-health-gate.yml on selected maintenance targets | Assertions during patch work, including unit and storage checks. Also refreshes package metadata. | Maintenance evidence only. Never invoke for reporting. |
| Portal roles on Glass Onion via Rocky | Release verifier checks selected files and served content. Calendar operator reads local snapshot state and age from acquisition time. Commute status checks HTTP when active. Status calls are operator driven. | Calendar refreshes independently every 15 minutes. Commute has conditional weekday windows. Neither is a report schedule. Preserve loading, stale, provider error and scheduled suppression separately. HTTP success alone cannot certify routing, weather, NWS, display or kiosk. No provider calls for health. |

### Backup evidence

- [Strategy](../reference/BACKUP_STRATEGY.md) lists daily protection for three VMs. The [September review](2026-09-03-abbey-lab-healthcheck.md) recorded Proxmox jobs at 02:30 and 22:30 for VMs 102–105 including Sites, keeping seven. Confirm timezone, current membership, task history retention and job results before relying on those times.
- Doctor 03-storage and 06-backups run their checks only on the hypervisor. Mount evidence matters after the [July storage incident](2026-07-12-infrastructure-health-review.md). The latest matching archive mtime across all VMs and an integer age warning above 36 hours cannot establish per-VM success. Verify storage identity and directory readability before reporting a missing copy.
- July also records a nightly AI worker systemd job for Open WebUI with remote SHA-256 verification. September saw a copy. Current timer time, retained job and checksum results and recovery are unconfirmed. Never trigger the backup for monitoring because it cycles the application.
- Track job completion and exit, expected archive existence, archive time, integrity result and isolated restore test independently with source times and protected artifact linkage. [June evidence](../reference/BACKUPS.md) records one controller VM restore, boot and login prompt despite the strategy's pending field. It cannot verify other copies or application recovery. Require timely matching evidence including successful restore for a verified claim. Otherwise show unverified, or the specific proven deficiency.

## Impact

Proposed initial IDs and labels for review are screen (Glass Onion), controller (Automation), dev (Development) and ai (AI Worker). Start with host evidence and failed units, then separately qualify dashboard release and service checks. Later consider edge (Network Services), sensor (Sensors) and sites (Web Hosting). These seven unique [inventory members](../../ansible/inventory/hosts.yml) are candidates only. The hypervisor needs separate authorized evidence. Keep mappings server-side. Do not remap synthetic IDs or imply whole-lab coverage.

## Validation

- Reviewed tracked sources and historical records offline. Verified fast-forward pushes, commit scope, whitespace, connectivity, sensitive patterns and remote heads.
- Use repository validation, backlog checks, draft linkage and offline review. Doctor, session context and end can initiate network probes and were excluded.

## Lessons Learned

- Healthy requires complete current positive evidence. Degraded indicates a verified impairment such as overdue work. Failed requires a verified failed check such as a missing required copy after successful enumeration. Unknown covers skipped, incomplete, unverified or inconclusive measurements. Stale means evidence aged out. Unavailable means no usable report or transport. Preserve collector failure separately from target failure, including any still-valid last measurement.
- Keep original measurement time, collection outcome, evidence source and coverage revision internally. Reject future times. Never advance measurement times on publication. Compare only consecutive Central dates with identical expected IDs, checks and semantics and complete fresh observations at their respective evaluations.
- Glass Onion currently expires operational evidence at four hours, release and backup observations at 24 hours and the daily report at Central date rollover or 24 hours. At 07:45 a check expires at 11:45. Keep that honest cutoff initially. If full-window coverage is required, evaluate a five-hour morning assessment for observations after 07:00 with explicit approval. Keep the 24-hour assessment limit separate from backup due time and restore policy. Age provider snapshots by their own deadlines.

## Next Steps

1. First test an optional structured export at the failed-unit registration in the lab play using saved synthetic task shapes only. Cover zero, positive count, nonzero command exit, malformed, skipped, missing and unreachable cases. Preserve original time and report partial coverage. Avoid parsing console summaries. Doctor could later emit typed per-check outcomes before formatting.
2. Confirm existing scheduler ownership, clock synchronization, critical service expectations and source retention. If no suitable job exists, propose a separately approved Rocky one-shot after the traffic observation window and before 08:00 America/Chicago, for example 07:55 with a hard publication deadline. Consume existing evidence, mark late inputs unknown and never run checks from a browser.
3. Extend the [single producer](../../scripts/health_snapshot.py) only after approving live provenance and cohort. Version 2 accepts simulation only, four fixed aliases and 4096 bytes. Test two days against that bound. Keep only current and compatible previous summaries, atomically replace a protected file and authenticate delivery to a restricted read-only consumer. Exclude raw names, diagnostics and secrets. No database or polling service required.

## Notes

No live collection, timer, delivery, dashboard or production change. This inventory remains a proposal for review.

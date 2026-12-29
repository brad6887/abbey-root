---
title: "Managed Clyde integration"
description: "Prepare the approved household push-to-talk profile for the regular kiosk through restricted managed services."
date: 2026-12-29
status: pending
reviewed: false
session: clyde-managed
journal: "content/journal/2026/2026-12-29-clyde-managed.md"
tags:
  - Abbey Root
---

# Managed Clyde integration

## Objective

Make Shift+C available in the regular kiosk with the accepted second audition profile and no temporary forwards.

## Definition of Done

- Verify managed inference, recovery and dashboard isolation. Require Brad’s audible acceptance on the production kiosk.

## Summary

Brad approved local deployment without a push after the release and rollback review.
Rocky used a clean detached Abbey Root 944d63f checkout. The active portal is
0.1.0-dev-77ffd7e9ac5bc99dbb907baed3ab7316d578a155. The original six managed modules
came from Glass Onion 718783342ad29481ca989f8b05cac4d8a1a09c68. The later
commit corrects the speech-only Sergeant expansion and adds a regression.
The final voice worker uses Glass Onion 0a9a51401c92c10392dea221aa4fa44e88b0ea61.
Only model_turn.py changed on the host. Its speech projection removes paired
emphasis around text before pronunciation. Conversation history remains intact.
The kiosk and both SSH endpoints retain their original reviewed code.
On Rocky the clean controller checkout is `~/clyde-managed-944d63f/src`.
Use its protected sibling inputs speech for current worker operations,
worker for the previous worker, access for broker and relay, and dialogue
for the AI worker. Never add those inputs to Git.

## Accomplishments

- Verified both LAN source addresses and target host keys. Scoped host mappings to the system services.
- Added the restricted appliance broker, voice relay and two loopback routes with separate release and installation controls.
- Recorded the existing permanent private package approval in Glass Onion. Retained base.en, Alan at 1.1×, the accepted idle lead and pronunciation, and Qwen with thinking off and 160 output tokens.
- Installed and enabled the appliance broker and Ubuntu Dev worker. The source-bound relay and dialogue grants each allow one original command. No SSH forward or developer service is needed.
- Verified the approved archive before expansion. Removed the temporary staging copy and preserved the original private bundle.

## Impact

No shared Ollama changes, wake word, unattended listening or additional access to household data.

## Validation

- Voice tests passed (45 after the speech correction), application tests passed (206), and the focused browser run passed 36 with four optional auditions skipped.
- Confirmed the default bundle excludes capture. The managed browser test used fictional input and restricted SSH. Disposable Ansible provisioning repeated without drift and revoked the grant.
- All four playbooks passed syntax checks. Both service units passed verification. The socket ownership check covered both modes and rejected unexpected groups.
- The clean release passed 218 browser tests with 14 opt-in cases skipped. Eleven portal tests, the archive verifier, asset screening, Abbey validation, backlog and review passed.
- Both service keys rejected an unrelated command. Repeat checks of broker, relay, dialogue and worker reported zero drift. Each socket has mode 0660 with peer UID validation.
- In-memory speech traversed both real hops. Paris and the Seine returned in 9.73 and 4.63 seconds with non-silent WAVs. Worker withdrawal returned 503. After start and a controlled restart, recovery took 4.77 seconds. The nginx path returned the correct answer in 4.31 seconds. These timings exclude physical playback.
- Verified loopback-only nginx, denied GET and untrusted POST, and HTTP 200 for the dashboard, Calendar, Commute and Abbey Health. The Traffic runtime, protected configuration and process were unchanged. NWS, Firefox and the display timer remained active.
- PipeWire showed one Firefox capture stream and then no capture streams with the SP92 suspended. No household audio was retained for validation.
- Brad confirmed audible production replies and accepted pronunciation and delay. The first album answer spoke the asterisks around an emphasized title.
- The final worker passed a real nginx turn in 4.64 seconds after withdrawal and reactivation. The role reported a single changed Python file. The emphasis tests cover paired markers, unmatched markers, multiplication and literal asterisks.
- Brad confirmed no clipping, correct Sergeant Pepper pronunciation without spoken asterisks, and successful interruption and mute on the regular kiosk. A short burst of static remained on first activation. The duration of idle before this test was not measured.
- Clyde incorrectly placed “Lovely Rita” on A Hard Day’s Night. It belongs on Sgt. Pepper’s Lonely Hearts Club Band. Record this for factual benchmarking without adding a scripted answer.

## Lessons Learned

A valid host key can coexist with a different source address than the one the server allows. Verify both ends before granting access.

## Next Steps

- Next plan local Hey Clyde with a clear listening indicator, reliable mute, playback suppression, timeout and a manual fallback. Follow with approved project awareness and then curated personal knowledge.
- Monitor first-activation static after a measured long idle. Keep factual accuracy, humour originality and latency on the evaluation backlog.

## Notes

Use the [commissioning and withdrawal procedure](../runbooks/clyde-dialogue.md#managed-appliance-admission-and-rollback). Retain the previous 45cd8f38e41224fee02c8d8a9f5439a3606e6218 release and matching protected configuration.

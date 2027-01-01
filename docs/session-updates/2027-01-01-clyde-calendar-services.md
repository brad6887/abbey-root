---
title: "Clyde calendar synthetic service rehearsal"
description: "Verify a signed fictional calendar turn from the kiosk to the worker and remove the temporary services."
date: 2027-01-01
status: pending
reviewed: false
session: clyde-calendar-services
journal: "content/journal/2027/2027-01-01-clyde-calendar-services.md"
tags:
  - Abbey Root
---

# Clyde calendar synthetic service rehearsal

## Objective

Run the [synthetic rehearsal](../runbooks/clyde-calendar-synthetic.md)
for Glass Onion acc4cd2c0259760311f756529568e8454a5ed9ba under Silent Running.

## Definition of Done

Prove local service separation and authenticated text admission, render both
host layouts and require separate approval before a temporary cross-host
trial. Verify one signed fictional turn, denial cases and complete cleanup.

## Summary

Both GitHub heads matched the local checkouts at startup. The production
kiosk is the only inventory calendar target. Neither its short name nor
inventory address had a trusted SSH pin for this operator. Strict verification
stopped the initial direct checks. After explicit approval, strict SSH
through the trusted Rocky controller confirmed its saved kiosk Ed25519
pin against the kiosk host public key. No trust entry changed. Service
metadata confirmed active glass-calendar and clyde-broker, the www-data
0600 calendar socket and 0750 broker directory with 0660 request socket. On Ubuntu Dev, NTP synchronization, the active voice identity,
restricted source and voice command, directory and socket modes were verified.

## Accomplishments

- Extended only the disposable fixture role and test harness. Rendered the
  inventory-based worker and kiosk units separately. First tested private
  loopback units with temporary users, fresh SSH keys and a worker-only signer.
- Used the application's committed broker, adapter, worker and synthetic build.
  A random marker appeared in the expected browser answer. The Work event
  was suppressed on vacation and the private event became a busy period.
- One approved split rehearsal used headless Chromium, the isolated proxy
  and broker on glass-onion, then pinned OpenSSH directly to the temporary
  relay and worker on ubuntu-dev01. Rocky handled management only.
  The installed dashboard, reader and voice path were outside the trial.

## Impact

No changes to Glass Onion, production units, reader polling, installed grants
or clocks. No provider, personal data, audio or inference. No publication.

## Validation

- Six Abbey service scenarios passed with real loopback OpenSSH. Wrong pin
  and client denied, signed Chromium turn succeeded and repeat returned 403,
  replacement broker could not reuse the worker, frozen worker timed out,
  absent worker denied. Fresh full runs recovered. Checked socket ownership,
  synthetic bundle, exact request fields, console, browser storage, history
  state and scoped journals. No marker leakage observed in those checks.
- Pinned temporary export passed 34 Python checks (calendar transport,
  transport, calendar socket and turn), 67 calendar and integration Vitest
  checks and six calendar transport Playwright checks across Chromium and
  Firefox. Focused ESLint passed. Cancellation, expiry, restart and replay
  include simulated faults. SSH interruption used the shared transport.
- Ansible syntax and rendering, systemd verification, clyde-access.sh in
  the disconnected contributor image and clyde-policy.py passed. Eight
  ordinary fixture outputs in each of two modes matched Abbey HEAD byte
  for byte. The existing reserved Ansible variable name warning remains.
- All six split scenarios passed. A wrong server pin and an unauthorized
  client each returned 503. One synthetic browser turn produced the
  expected filtered, masked answer and its second attempt returned 403.
  Replacing the broker could not reuse the spent worker. Freezing the
  temporary worker produced an empty error within the 4.8–6.5 second
  test window. Stopping it produced an empty 503.
- Both clocks reported synchronization. Nine bracketed SSH timestamp
  observations bounded kiosk minus worker time to −1.66 through +0.39 ms
  just before the browser test and −1.73 through +0.76 ms after teardown.
  Verified inventory source restrictions, attached ingress and egress
  filters, peer socket owners and modes and the 0400 broker key.
- Verified transferred code and build hashes, no live route in the bundle,
  zero live browser requests, exact synthetic request fields and no event
  marker in inspected browser storage, console, history state or scoped
  service journals on either machine. Only the worker held the signer.
- After teardown, the kiosk dashboard, broker, reader and proxy service and
  socket, plus development voice and SSH services retained their active
  states, start times and restart counts where applicable. The temporary
  listener, units, identities, sockets, credential mounts, grants, browser
  runtime and both staging directories were gone.

## Lessons Learned

The first application SSH test under /tmp failed. A private home under
the operator home passed without relaxing strict modes. Systemd credential
ACLs reported 0440. Mirroring the managed broker's owner-only runtime key
preserved the application's permission checks. Waiting for Dismiss alone
was premature because it is available while authorization is pending.

The kiosk cleared its per-login workspace between management sessions.
A private staging directory directly under /run survived the trial. The
first split unit verification needed copies of the remote UID holder
definitions on the rendering host. Both preflight issues were resolved
before the relay started. Neither consumed an authorization.

## Next Steps

- Review the separate privacy and authorization conditions for a single
  read-only live text trial. Silent Running continues. No further trial
  is authorized by this record.

## Notes

The split run exercised an isolated browser on the physical kiosk host.
It did not test the installed browser profile, production proxy routing,
a third source address, live data or audio. Journal checks covered the
named trial units. Evidence remains local and uncommitted.

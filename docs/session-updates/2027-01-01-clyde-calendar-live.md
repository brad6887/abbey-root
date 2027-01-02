---
title: "Clyde live calendar text rehearsal"
description: "Verify two signed read-only text answers on the kiosk and restore the previous routing."
date: 2027-01-01
status: pending
reviewed: false
session: clyde-calendar-live
journal: "content/journal/2027/2027-01-01-clyde-calendar-live.md"
tags:
  - Abbey Root
---

# Clyde live calendar text rehearsal

## Objective

Run the approved temporary [calendar trial](../runbooks/clyde-calendar-routing.md)
on the shared Glass Onion calendar. Keep Silent Running active. Test repeated
questions and withdraw the temporary access.

## Definition of Done

Two independently authorized questions match the filtered view using one
normal snapshot. Restore the ordinary routes and verify removal of temporary
services, grants, credentials and browser files.

## Summary

Passed on the physical kiosk host through the installed nginx service and
a temporary signed text path to Ubuntu Dev. The installed Firefox window
remained open. A separate headless Firefox session on the kiosk used the
saved calendar options and vacation flag read locally from the existing
profile. No physical screen or interaction with the installed window was
tested.

## Accomplishments

- Verified the Rocky controller checkout at 136004f, the kiosk SSH host key,
  the deployed reader code and the baseline portal and voice include hashes.
  The reader uses the read-only events scope. No provider credentials were
  passed to the rehearsal.
- Staged the live kiosk build and split services from Glass Onion 387aab6
  with fresh SSH keys and a worker-only signer. Verified package hashes,
  peer permissions, source restrictions and attached network filters.
- Used the controller's calendar-open check mode and activation, then
  calendar-close. Both changes used the existing portal reload path.

## Impact

Only the approved temporary routing and services were active during the
test. The normal release and reader were unchanged. No calendar writes,
personal calendar queries, microphone use, speech, playback or inference.
No event details or answer text are retained in this record.

## Validation

- Both questions succeeded with two distinct client IDs, two challenges
  and two turns. All four POSTs returned 200. The browser accepted one
  live dashboard snapshot and no additional read during the questions.
  Each displayed answer matched the expected text computed independently
  on the kiosk from that snapshot and the saved filters.
- Dismissed the first answer and observed automatic clearing of the second.
  The browser was restricted to the local portal. Calendar turn bodies
  contained only the fixed question, source and client ID.
- Confirmed synchronized clocks and bracketed clock differences under
  2 ms before and after. Checked the named temporary service journals for
  generic payload markers without printing their contents. None matched.
- Restored both original nginx file hashes. The root page returned 200
  to HEAD, the calendar marker disappeared and both calendar POST paths
  returned 403. The portal, voice broker, reader and proxy retained their
  prior service start times and restart counts. The installed Firefox
  process remained running.
- Removed the temporary browser, broker, relay, worker, identity holders,
  credentials, SSH grant, sockets, web files and controller manifest.
  Checked for residual accounts, units, runtime paths, credential mounts
  and the temporary listener. The prepared Rocky checkout remains clean.

## Lessons Learned

The installed Firefox session uses --no-remote. A disposable session
allowed verification of the real route without restarting the display.
The temporary browser needed a traversable runtime directory. Its initial
launch failed before navigation. Correcting access to the browser runtime
resolved that issue without changing the installed profile.

## Next Steps

Review the result before deciding on persistent text integration.
The calendar route remains withdrawn. Silent Running continues.

## Notes

The comparison covered the shared snapshot available during this test.
Other event combinations remain covered by synthetic tests. This rehearsal
does not establish physical screen acceptance or continued availability.

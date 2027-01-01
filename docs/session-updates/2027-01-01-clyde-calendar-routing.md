---
title: "Clyde calendar kiosk routing and rollback"
description: "Verify repeat questions and reversible calendar routing through isolated kiosk nginx."
date: 2027-01-01
status: pending
reviewed: false
session: clyde-calendar-routing
journal: "content/journal/2027/2027-01-01-clyde-calendar-routing.md"
tags:
  - Abbey Root
---

# Clyde calendar kiosk routing and rollback

## Objective

Implement [calendar routing and withdrawal](../runbooks/clyde-calendar-routing.md)
for repeated Clyde questions. Keep Silent Running active throughout.

## Definition of Done

Serve the rehearsal under the kiosk origin while retaining ordinary dashboard
and voice routes. Verify repeated synthetic answers on the same services.
Recover the original include on withdrawal or failed activation.

## Summary

The access role now renders the existing voice include and its optional
calendar variant from one template. The original output remains identical.
The new calendar-open and calendar-close actions manage only that include.
The temporary calendar page has a separate asset path. No portal release
switch or reader change is needed.

## Accomplishments

- Validated the current include, broker ownership, web files and reviewed
  asset hashes before enabling the calendar route. Added a non-executing
  HEAD check so an ordinary fallback page cannot pass as the calendar.
- Extended the isolated rehearsal to serve the real application build
  through nginx. A fresh challenge permits another question on the same
  broker and worker. Reused credentials across turns within the test run.
- Kept the static release and installed voice command independent of
  calendar routing. The calendar page disables microphone permission.

## Impact

Local development only. No kiosk connections, live snapshots, provider
requests, audio, inference or production changes. No generated documents or
publication. The application commit is recorded below.

## Validation

- Nine local nginx scenario checks passed with Ubuntu nginx 1.24 in an
  isolated network. Verified initial voice routing, activation, incorrect
  host pin and client denial, Chromium, Firefox, timeout, unavailable
  worker and final voice-only routing. Each browser obtained two signed
  answers with distinct client IDs from one fictional snapshot. The
  second browser reused the worker with a replacement broker. Scoped
  journal and browser marker checks passed.
- Sixteen access role invocations in a disconnected container exercised
  the original opening action, calendar check mode, repeat opening and
  closing, nine rejected input or drift cases and automatic rollback
  after a page became unreadable at reload. The voice-only include matched
  its original SHA-256. Voice and calendar socket stand-ins confirmed
  dispatch for both POST paths. The container used HUP in place of
  systemd reload. Withdrawal worked with the calendar socket gone.
- Six direct proxy scenarios, eleven portal tests and the existing
  disconnected access regression passed. Ansible syntax and rendering,
  systemd unit verification, JavaScript and shell syntax, Git whitespace
  and Abbey review covered the changed scope.

### Pinned package follow-up

- Reviewed and committed the six repeated-question files in Glass Onion
  as local commit `387aab60cc4871035b31cbbf66c0388e2ba94dd9`.
  Repeated 36 Python, 264 Vitest and 16 Chromium and Firefox checks,
  lint and the ordinary build. No push. Removed the Abbey Root working
  file override. The browser, broker and worker now use one Git revision.
- Prepared an ignored synthetic package with disposable public keys.
  Verified code against Git, manifest digests, web modes, matching public
  verification bytes, absence of private keys and systemd unit syntax.
  Fixed temporary credential paths and group-writable package files
  identified by these checks.
- Verified the packaged broker's directory and socket ownership and modes
  and a www-data challenge in a private network with a loopback destination
  and dummy client credential. The package itself has no usable grant.
  Repeated all nine isolated nginx scenarios and the disconnected routing
  suite against the updated work. No physical kiosk or live testing.

### Integration review

- Enforced mode 0644 for the index as well as assets. Rejected unexpected
  files anywhere under the web root before activation. Both new check-mode
  regressions passed. The separate post-switch failure still exercised rescue.
- Rechecked isolated nginx, the access role and portal tests. Added the
  [proposed live text trial](../runbooks/clyde-calendar-routing.md#proposed-live-text-trial).
  The existing package and service entry points remain synthetic only.

## Lessons Learned

A directory alias failed to serve the page at the trailing slash URL.
An explicit index lookup fixed it. The first container probe raced the
nginx reload, so the test now waits for the voice baseline. A newer
container nginx binary required different host libraries. Extracting
the Ubuntu packages allowed testing without installing a service.

## Next Steps

- Prepare and verify explicit live source selection offline. Obtain
  approval for temporary host changes and live reads before activation.

## Notes

The earlier [cross-host evidence](2027-01-01-clyde-calendar-services.md)
covers the previous application revision. No production Firefox profile,
installed systemd reload, actual kiosk routing or live calendar was tested
in this session. The existing Ansible reserved variable warning remains.

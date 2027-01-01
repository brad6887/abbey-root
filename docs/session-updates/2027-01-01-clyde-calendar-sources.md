---
title: "Clyde calendar source selection"
description: "Verify source selection for the temporary worker, broker and kiosk offline."
date: 2027-01-01
status: pending
reviewed: false
session: clyde-calendar-sources
journal: "content/journal/2027/2027-01-01-clyde-calendar-sources.md"
tags:
  - Abbey Root
---

# Clyde calendar source selection

## Objective

Implement Phase 1 of the [calendar trial](../runbooks/clyde-calendar-routing.md#proposed-live-text-trial)
without opening the live dashboard or changing either managed host.

## Definition of Done

The kiosk bundle and temporary services select the same source. An
inconsistent source or key must fail. Synthetic operation stays the default.

## Summary

Abbey Root selects the existing Glass Onion source modes at pinned
revision 387aab6. A single kiosk option controls the Vite build, broker
and manifest. The worker takes the matching render input. Silent Running
remained active.

## Accomplishments

- Restricted live selection to split worker and portal broker layouts.
  Kept the synthetic proxy separate.
- Added a repeatable offline check for both builds, the provider's
  fixture handling and signed permissions. Neither service needs events.

## Impact

No change to the installed dashboard, voice grant, reader, production hosts
or Glass Onion repository. No real calendar, audio or inference. No push or
deployment. The earlier synthetic package was preserved.

## Validation

- In a disconnected network namespace, rendered and verified worker and
  broker units for both modes. Checked the public pin, manifest, bundle
  label, exclusive endpoint and hashes. Confirmed the default CLI build
  stays synthetic. Removed both disposable CLI outputs.
- Compiled the pinned provider with an in-memory fetch replacement.
  Live accepted unmarked fictional data and rejected a fixture. Synthetic
  accepted only the marked fixture. No browser opened a live bundle.
- In each mode, wrong request source, worker source and verification key
  failed. Two subsequent fresh signed turns passed using an in-memory hop.
  Missing and unknown service sources failed. Invalid CLI options and
  key length failed. Ansible refused live local and isolated kiosk layouts
  and an unknown worker source before writing units.
- All six synthetic loopback scenarios and scoped journal checks passed.
  The pre-existing Ansible reserved variable warning for name remains.

## Lessons Learned

The browser can fetch a snapshot before asking a question. Signed source
checks protect the turn. The operator must also check the build selection
before opening the page.

## Next Steps

Use a clean approved checkout and
fresh verified runtime keys for any authorized trial. Obtain approval for
host changes and live read-only access before activation.

## Notes

The offline checks did not exercise installed Firefox, a physical kiosk,
a cross-host live connection or a real snapshot.

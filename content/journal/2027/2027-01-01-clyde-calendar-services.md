---
title: "Clyde calendar synthetic service rehearsal"
description: "A fictional calendar question tested Clyde’s permission checks across separate service accounts."
date: 2027-01-01
session_update: "docs/session-updates/2027-01-01-clyde-calendar-services.md"
draft: true
tags:
  - Abbey Root
---

# Clyde calendar synthetic service rehearsal

## Summary

A fictional appointment helped answer a design question. Can the kiosk
ask Clyde for permission to read tomorrow’s schedule without sending
the schedule along? The first test across separate service accounts
worked on one development machine. After approval, a temporary browser
on the kiosk asked the worker on a second machine the same question.
The worker signed one permission and the kiosk assembled the answer.

## Accomplishments

- The browser verified the worker’s signature and applied the display’s
  filters locally. It kept the private appointment’s title out of the answer.
- A second request failed even after the broker was replaced. The worker
  remembered that it had already granted permission.

## Lessons Learned

- A failed request is weak evidence on its own. We saw the expected
  denials before we had a working positive test. The successful turn
  showed that the same route could admit a properly authenticated request.

## Next Steps

- Review what the kiosk may display before deciding whether to allow a
  single read-only text test with a real calendar. Audio stays off.

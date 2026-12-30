---
title: "Clyde project coverage and conversation"
description: "Review fresh evidence for short follow-up questions in the development client."
date: 2026-12-29
status: pending
reviewed: false
session: clyde-coverage
journal: "content/journal/2026/2026-12-29-clyde-coverage.md"
tags:
  - Abbey Root
---

# Clyde project coverage and conversation

## Objective

Keep project answers current across short conversations without granting Clyde access to arbitrary files.

## Definition of Done

- Exercise approval, withdrawal, topic changes and evidence quality under Silent Running.

## Summary

Clyde can follow up on approved project topics in the text-only development client.

## Accomplishments

- Separated Git revision approval from conversation code. The review tool can propose a replacement or withdrawal without writing to either repository.
- Distinguished kiosk acceptance from planning, expanded roadmap coverage and retained the original question set.
- Used the two project descriptors and existing session records. No parallel project inventory was needed.

## Impact

The production kiosk still uses Shift+C without project retrieval. No audio, microphone, private profile or external AI access during Silent Running.

## Validation

The 33 text tests passed, including changed blobs, stale and conflicting evidence, withdrawal and timeout. The original Qwen comparison matched 1 of 12 markers unaided and 12 of 12 with retrieval. All 11 project answers had references. Median retrieval took 106 ms. Median model round trip fell from 1,075 to 570 ms because ranking requires very little output. Median input grew from 393 to 514 of 2,048 tokens. A separate 16-turn exercise passed with the candidate record, including a subject change and a refused private request. These are development checks against selected facts, not a general accuracy estimate.

## Lessons Learned

A stale answer spoken in a shared room could mislead someone even after a record was withdrawn.

## Next Steps

- For project awareness, review which facts are safe to say aloud before connecting the kiosk.
- Test withdrawal and expiry with a service that cannot read the development repositories.

## Notes

See the Glass Onion Clyde voice guide for the operator workflow and deployment gates.

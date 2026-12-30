---
title: "When Clyde should listen"
description: "A trial in which silence matters as much as speech."
date: 2026-12-29
session_update: "docs/session-updates/2026-12-29-clyde-wake.md"
draft: true
tags:
  - Abbey Root
---

# When Clyde should listen

## Summary

A keyboard shortcut makes the decision to speak quite clear. A voice trigger asks the computer to decide whether someone meant to address it. The television gets a vote unless we design and test carefully.

## Accomplishments

We tried a small local matcher with synthetic speech. During setup it learns three examples. A pause separates the greeting from the question. The browser releases the microphone before asking for a reply.

## Lessons Learned

The display could say Clyde was ready while the microphone was still settling. Waiting five seconds gave us about five first-try activations in a row. That made the timing of the indicator worth investigating before turning up sensitivity again.

In the living room the first acknowledgement could disappear while the speaker woke up. The answer came through clearly. We kept the visual cue and made room for the question after the greeting.

A second detector heard more greetings over competing speech. It also woke up for Clive, and widening the search invited Glide into the conversation. We kept the tests and left the keyboard shortcut in place.

## Next Steps

Everyday use should eventually be keyboard-free. A dedicated classifier is worth testing once the data and training plan are approved. First we can work quietly on helping Clyde answer questions from approved project records.

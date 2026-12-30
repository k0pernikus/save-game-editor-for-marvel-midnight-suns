---
name: linux-build-is-untested
description: Windows is the target of the save editor; the Linux build is provided but declared untested, so no Linux test items or test rounds
metadata:
  type: feedback
---

The save editor targets Windows. A Linux build is provided and described as untested.

**Why:** the maintainer rejected "test the Linux build" items (2026-12-30).

**How to apply:** never list Linux testing as a to-do or as a condition for a merge or release, and run no Linux test rounds for features. README, release notes and web page say that the Linux build is untested; claim no tested distributions.

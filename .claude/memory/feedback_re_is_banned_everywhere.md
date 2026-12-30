---
name: re-is-banned-everywhere
description: Never use Python's re or any other regular expression, scratch scripts and one-off probes included
metadata:
  type: feedback
---

`re` is banned in every script written for this project, not only in committed code. Scratch scripts, one-off probes and memory scans count too.

**Why:** ruff (TID251) bans it in the packages, and the maintainer extended the ban to everything beyond the repository (2026-12-29).

**How to apply:** use `bytes.find`, `str.partition`, `split`, the format's own parser or a character check. Where a file lives is no excuse.

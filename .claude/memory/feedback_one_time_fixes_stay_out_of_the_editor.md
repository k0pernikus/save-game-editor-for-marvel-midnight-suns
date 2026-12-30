---
name: one-time-fixes-stay-out-of-the-editor
description: Damage that an old editor bug left in a save is repaired by a one-off script, never by a button, option or README text of the editor
metadata:
  type: feedback
---

The editor assumes sound saves and must write sound saves. Damage that an earlier bug of the editor left in a save is fixed once, with a separate script that writes a new save.

**Why:** a "Repair modifications" button, a command line option and README text for cards damaged by version 1.1.0 were added and removed again on 2026-12-30. They put the history of a bug in front of every user.

**How to apply:** fix the cause in the editor, repair the save separately, and keep old bugs out of the interface and the README. A sanity check when a save is loaded is allowed but not a primary goal, so do not build one unasked.

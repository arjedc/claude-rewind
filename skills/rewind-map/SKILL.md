---
name: rewind-map
description: Show a visual timeline of the user's Claude Code prompts and git checkpoints and say exactly which prompt to pick in /rewind. Use when the user types /rewind-map, asks where to rewind to, or says something broke and wants to undo it.
---

# rewind-map

Run the script that sits next to this file, from the user's project folder:

```sh
python <this skill's base directory>/rewind_map.py
```

Show the user its output as it is, in a code block. Then add one line saying which prompt to pick in `/rewind` and whether a git safe point exists. Do not rewind or run git restore/reset yourself. The user picks the prompt in the rewind menu, and any git restore is their call.

If it prints "No checkpoint commit found", offer the safety commit from the `rewind` skill.

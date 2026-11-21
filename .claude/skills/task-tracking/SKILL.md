---
name: task-tracking
description: Maintain this project's task list and dev log. Use at the start of each development session, when a new task comes up or a task looks finished during discussion, and before every commit / push.
---

# Task Tracking

## Files

- `tracking/TASKS.md`: task list
- `tracking/DEVLOG.md`: dev log, append-only; never modify past entries (except today's entry, see below)
- `tracking/render_logs.py`: renders the two .md files into `TASKS.html` and `DEVLOG.html` in the same directory
- `TASKS.html` and `DEVLOG.html` are generated; never edit them by hand

## TASKS.md format

Starts with: "Rules: see `.claude/skills/task-tracking/SKILL.md`. Task IDs only increase and are never reused."

Split into "## To Do" and "## Done". To Do may be grouped by category: `### Category name`, followed by one sentence on what the category covers. Ask the user before adding a new category.

```
- [ ] T<id> <description> (added <YYYY-MM-DD>)
- [x] T<id> <description> (added <YYYY-MM-DD>, done <YYYY-MM-DD>)
```

- IDs only increase and are never reused; a new task gets the current max ID + 1 (check both To Do and Done).
- The description says what to do, why, and any decisions already made; later additions go in parentheses with a date (e.g. "2026-11-10 update: xxx").
- Tasks paused but kept stay in To Do, marked in parentheses with "on hold: <reason>".
- When tasks are merged / split, note it in parentheses (e.g. "split from T12", "merged into T12").
- On completion, write the final conclusion, then move the task to the top of "Done".

## DEVLOG entry format

One entry per day; pushing again on the same day updates that day's entry. Keep the body high-level: what was done, why, and what it enables now. Do not list every file changed. Append new entries at the end of the file.

```
## <YYYY-MM-DD> · <one-line summary>

**What was done**
- ...

**Purpose**

...

**What it enables**
- ...

**Tasks:** Added <IDs or "none">; completed <IDs or "none">.
```

## Workflow

1. **At the start:** read `tracking/TASKS.md` and the last entry of `tracking/DEVLOG.md`, and briefly tell the user what was done last time and what is still open.
2. **A new task comes up:** first check the list for something similar, then ask the user: add it, merge it into an existing task, or skip it. Edit only after the user agrees.
3. **A task looks finished:** ask the user whether it counts as done; once confirmed, move it to the top of "Done" with the completion date and final conclusion.
4. **Before push:**
   1. Update `tracking/TASKS.md`
   2. Append / update today's entry in `tracking/DEVLOG.md`
   3. Run `python3 tracking/render_logs.py` to generate the HTML
   4. Show the user all changes; commit and push only after the user agrees

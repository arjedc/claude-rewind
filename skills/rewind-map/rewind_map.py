"""Print a timeline of your Claude Code prompts and git checkpoints, and say where to rewind to.

usage: python rewind_map.py [project_dir]
"""
import datetime as dt, glob, json, os, re, subprocess, sys

SKIP = ("<task-notification", "<system-reminder", "<local-command", "[Request interrupted", "<command-name", "Caveat:")


def git(args, cwd):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.rstrip() if r.returncode == 0 else None


def prompts(cwd, limit=12):
    key = re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(cwd))
    files = glob.glob(os.path.join(os.path.expanduser("~"), ".claude", "projects", key, "*.jsonl"))
    if not files:
        return []
    seen, out = set(), []
    for line in open(max(files, key=os.path.getmtime), encoding="utf-8", errors="replace"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") != "user" or d.get("isMeta") or d.get("promptId") in seen:
            continue
        c = d.get("message", {}).get("content")
        text = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
        text = " ".join(text.split())
        if not text or text.startswith(SKIP):
            continue
        seen.add(d.get("promptId"))
        ts = dt.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).timestamp()
        out.append((ts, "prompt", text))
    return out[-limit:]


def main():
    cwd = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    events = prompts(cwd)
    dirty = git(["status", "--porcelain"], cwd)
    log = git(["log", "-8", "--format=%ct|%h|%s"], cwd)
    commits = []
    for l in (log or "").splitlines():
        t, h, s = l.split("|", 2)
        commits.append((float(t), "commit", f"{h}  {s}"))
    if events:  # only show commits from the window the prompts cover
        start = events[0][0]
        commits = [c for c in commits if c[0] >= start]
    events = sorted(events + commits, key=lambda e: e[0])
    checkpoint = next((e for e in reversed(events) if e[1] == "commit" and e[2].split("  ", 1)[1].lower().startswith("checkpoint")), None)
    target = next((e for e in events if e[1] == "prompt" and checkpoint and e[0] > checkpoint[0]), None)
    n_prompts = [e for e in events if e[1] == "prompt"]

    print("REWIND MAP  (newest first)\n")
    if dirty:
        files = [l[3:] for l in dirty.splitlines()]
        print(f" NOW  * {len(files)} uncommitted file(s): {', '.join(files[:4])}{' ...' if len(files) > 4 else ''}")
        print("      git has no copy of these. Rewind or git can lose them.\n")
    else:
        print(" NOW  * working tree clean\n")
    for i, (ts, kind, text) in enumerate(reversed(events)):
        when = dt.datetime.fromtimestamp(ts).strftime("%b %d %H:%M")
        if kind == "commit":
            tag = "  <- git safe point" if (checkpoint and (ts, kind, text) == checkpoint) else ""
            print(f"      | [git]    {when}  {text[:60]}{tag}")
        else:
            num = n_prompts.index((ts, kind, text)) + 1
            mark = "   <== PICK THIS" if target and (ts, kind, text) == target else ""
            print(f"      | [prompt {num:>2}] {when}  {text[:55]}{mark}")
    print("\nHOW TO UNDO")
    if target:
        print(" 1. Press Esc twice (or /rewind) and pick the prompt marked above.")
        print("    That restores files edited by Claude's edit tools to before that prompt.")
    else:
        print(" 1. Press Esc twice (or /rewind) and pick the first prompt of the bad change.")
    if checkpoint:
        h = checkpoint[2].split()[0]
        print(f" 2. Shell-command changes (rm, mv, sed -i) are NOT restored by rewind. Use git:")
        print(f"      git restore --source={h} --staged --worktree .   (restore tracked files)")
        print(f"      git clean -fd -n    (preview untracked files the change added, drop -n to delete)")
    else:
        print(" 2. No checkpoint commit found. Make one before the next big change:")
        print('      git add -A && git commit -m "checkpoint before <task>"')


if __name__ == "__main__":
    main()

# rewind

Two Claude Code skills that make big changes safe to undo:

- `rewind`: Claude checks your git state before a big refactor and offers a safety commit.
- `rewind-map`: type `/rewind-map` and get a timeline of your prompts and git checkpoints, with the prompt to pick in `/rewind` marked.

```
      | [prompt  5] Dec 10 15:54  why is the build failing
      | [prompt  4] Dec 10 15:46  now rename everything to camelCase   <== PICK THIS
      | [git]    Dec 10 15:31  0a1e873  checkpoint before auth refactor  <- git safe point
      | [prompt  3] Dec 10 15:26  refactor the auth module, don't break anything
```

Claude Code already has rewind built in: press `Esc` twice (or `/rewind`) and pick the prompt before things went wrong. It restores your files from a local snapshot, so it costs zero tokens.

But rewind doesn't track files changed by shell commands (`rm`, `mv`, `sed -i`...), and it can't help if you never committed. This skill teaches Claude to:

- offer a safety commit before big refactors
- edit with tracked tools instead of shell commands
- tell you exactly how to rewind when something breaks

`/rewind-map` also lists the files Claude edited under each prompt, and flags prompts where Claude ran shell commands that rewind can't undo (`rm`, `mv`, `sed -i`, `git reset`, `git checkout`, `git restore`, `git clean`...):

```
      | [prompt  1] Dec 10 22:01  refactor the parser
      |    edited: parser.ts, lexer.ts
      |    ! shell changes (git reset, rm): rewind can't undo these
```

## When Claude runs git itself

Rewind only restores files that Claude's edit tools changed. Git commands run in the shell are invisible to it. Tested on a scratch repo:

- `git reset --hard` wipes every uncommitted change, including your own work Claude never touched. Rewind has no copy of that.
- `git checkout -- file`, `git restore` and `git clean -fd` do the same for their files.
- A commit Claude makes mid-refactor is not undone by rewind. Use `git reset` or `git revert`.

What helps, strongest first:

1. Run the refactor in a separate worktree: `git worktree add ../myapp-refactor`. A bad run is a folder you delete.
2. Make a checkpoint commit first (the `rewind` skill offers one).
3. Deny the destructive commands in the project's `.claude/settings.json`:

```json
{
  "permissions": {
    "deny": [
      "Bash(rm:*)",
      "Bash(git reset --hard:*)",
      "Bash(git checkout -- :*)",
      "Bash(git restore:*)",
      "Bash(git clean:*)"
    ]
  }
}
```

Deny rules match the command text, so `find -delete` or a Python `os.remove` still get through. Treat them as a guardrail, not a guarantee.

## Install

```bash
git clone https://github.com/arjedc/claude-rewind ~/.claude/skills-src/rewind
cp -r ~/.claude/skills-src/rewind/skills/rewind ~/.claude/skills-src/rewind/skills/rewind-map ~/.claude/skills/
```

On Windows (PowerShell):

```powershell
git clone https://github.com/arjedc/claude-rewind $HOME\.claude\skills-src\rewind
Copy-Item -Recurse $HOME\.claude\skills-src\rewind\skills\rewind $HOME\.claude\skills\
```

`rewind-map` needs Python 3 and a git repo. It reads the prompt list from Claude Code's local session file, so it only works for sessions on your machine.

Then in Claude Code, run `/rewind-map` any time something breaks, or: "refactor the auth module" and it will check your git state first.

Docs: https://code.claude.com/docs/en/checkpointing

## License

MIT

# Agent Skills

Single source of truth for personal agent skills in `~/.agents/skills`.

## Current Skills

- `caveman`
- `t3code-usage-export`

## Syncing with GNU Stow

- **Codex** reads `~/.agents/skills` natively.
- **Claude Code** (`~/.claude/skills`) and **Antigravity** (`~/.gemini/config/skills` and T3 Code's Antigravity `config/skills`) are linked via GNU Stow.

Run after adding or removing skills:

```bash
~/.agents/stow.sh
```

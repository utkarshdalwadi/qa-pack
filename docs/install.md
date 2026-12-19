# Install QA Pack without overwriting project files

From an authorized, local QA Pack checkout, preview an install into an existing project. The installer is Python 3.9+ and needs no network, npm, API key, or package manager.

```bash
python tools/install.py --project "/path/to/project" --agent codex
python tools/install.py --project "/path/to/project" --agent codex --apply
```

On Windows, use a quoted directory such as `"C:\Projects\Storefront"`; use `py -3` if that is how you launch Python. The agent values are `codex`, `claude-code`, and `opencode`. Codex and OpenCode share the project `.agents/skills/` path; Claude Code uses `.claude/skills/`. Repeat `--skill` to choose a subset. Omitting it includes all three skills.

The JSON preview lists the target and distinguishes new skills, identical packaged files, and conflicts. A reported conflict prevents **all writes** during preflight. If an installed skill differs, compare it with the checkout and preserve your edits before deciding how to proceed; there is no force flag or automatic uninstall. Extra files in already installed skills are left alone. Do not concurrently edit the installed folders during apply. In case of a mid-copy disk or permission error, review the named folder for partial new files; the installer does not delete or overwrite existing files.

Only files in `tools/skill-files.json` are copied. When adding a distributed file, update that manifest and run the installer tests. Package links and runtime imports are exercised from copied skills, not only the checkout.

After installation, open the coding agent inside the **target project** and ask for a scoped check with `qa-session-lead`. Keep `.qa/` and `.qa-agent/` out of git. The installer copies skill files only. It does not modify agent settings or GitHub access, activate the agent, run tests for you, or enable GitHub Pages.

## Verified in this sprint

The installer was exercised on Linux with Python 3.12 in project paths containing spaces. Preview did not create files; applying a preview installed complete skills; an existing conflicting file was left unchanged; copied workbench scripts started and generated a valid starter profile. Codex and OpenCode share the supported directory, so the second install was a no-op. Host discovery inside the agent UI and Windows execution were not tested.

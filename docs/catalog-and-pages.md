# QA Pack for GitHub Pages

The catalog combines nine workflows with thirteen target choices. It builds prompts in the browser without uploading project data. A visitor needs an agent and authorized access to the skills to run checks.

## Preview

Run `python -m http.server 8000 --directory site` from the repository and visit http://localhost:8000/. Opening the HTML directly also works. Where clipboard access is denied, use the selected text and your system copy command.

Select Queues & workers, search for retry and open Failure and recovery. Change the target to Databases & migrations and check that the open prompt updates. Switch the installer to Claude Code and confirm both the command and destination change.

Run `node tests/catalog-smoke.cjs` for the dependency-free interaction test. It uses a simulated DOM. Check narrow screens, keyboard focus and clipboard permissions separately in a real browser.

## Publishing boundary

Only the contents of `site/` belong at the approved publishing root. Keep the directory structure and include the empty `.nojekyll` file. All asset links are relative so a repository subpath works. Keep project data, evidence, source history and credentials private. This checkout does not deploy automatically. A public catalog does not grant access to the skills.

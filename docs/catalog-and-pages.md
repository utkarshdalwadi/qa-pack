# QA Pack catalog and GitHub Pages

The catalog makes the three existing skills easier to discover. Its five cards are starter recipes, not five new skills. Search and filters run locally in the browser; viewing the site does not install a skill, run a test, sign a user in, or send telemetry. There are no runtime dependencies, API keys, database, or paid services.

## Local preview

From this repository's root:

```sh
python -m http.server 8000 --directory site
```

Open http://localhost:8000/. Search for smoke, filter to Report a bug, preview and copy a prompt, then switch the setup selector from Codex to Claude Code. Copy is supported on HTTPS or localhost in browsers with clipboard access; otherwise the prompt is selected for manual copy.

Run the dependency-free catalog regression check with `node tests/catalog-smoke.cjs`. It tests the interaction logic, not the visual layout.

## Free GitHub Pages, without exposing this repository

On GitHub Free, Pages needs a public source repository. Do not change the visibility of QA Pack or fork its private history into a public repo merely to host the catalog. The catalog is designed to work as a separate public site, but publishing it is a separate approval.

1. After approving the files for public release, create a new public repository for the site with a fresh history, such as `qa-pack-site`.
2. Copy only `site/index.html`, `site/styles.css`, `site/catalog.js`, and `site/.nojekyll` into its root. Review that exact file list. Do not include private skills, workbench state, test evidence, or project history.
3. Open that public repository's **Settings → Pages**. Select **Deploy from a branch**, then `main` and `/ (root)`. No custom workflow or paid hosting is required. See [GitHub's publishing-source guide](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).
4. Open the resulting Pages URL signed out. Test the five cards, search, category filter, prompt copy, and mobile layout. The live catalog does not imply public access to install the private skills.

If QA Pack itself is intentionally made public later, keep the static folder and choose the appropriate approved Pages publishing source. Do not make visibility changes as part of updating catalog copy.

## Suggested next improvements

- **Install with confidence.** Verify per-agent install/uninstall in clean projects on Windows and Unix, add a preview or dry run, and never silently overwrite an existing skill. Keep private-repo access separate from the catalog.
- **Show proof.** Publish a synthetic sample handoff and add one real product pilot, comparing the same task with and without the pack. Report exact build, elapsed time, evidence quality, and untested scope; obtain approval before publishing any project evidence.
- **Use GitHub where it earns its keep.** Add versioned Releases and feedback templates after publishing is approved. Use standard GitHub Actions runners for lightweight checks on the public site, or keep private checks local/manual to avoid consuming a private-repo allowance. Add Discussions only once there is a community to support.

Inspired by the discovery, preview, and clear setup flow of [Claude Code Templates](https://github.com/davila7/claude-code-templates). QA Pack keeps its own workflows, design, and cross-agent setup.

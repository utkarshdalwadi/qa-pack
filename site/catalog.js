"use strict";

const workflows = [
  {id:"smoke", type:"Run a check", title:"10-minute smoke test", skill:"qa-session-lead",
   info:"Verify the main user journey on a named build without turning a quick check into a full audit.",
   prompt:"Use qa-session-lead for a 10-minute smoke check of [build] in [local/staging]. Use [role] and synthetic data. Verify [main user journey] with available tools. Record expected and actual behavior, evidence, blockers, and what you didn’t reach. Make no production changes."},
  {id:"change", type:"Run a check", title:"Change verification", skill:"qa-session-lead",
   info:"Start from a change, cover the important adjacent paths, and show what you did not reach.",
   prompt:"Use qa-session-lead to verify [change/PR] on [build] in [local/staging]. Identify affected roles and the smallest useful regression scope. Test critical paths first with synthetic records. Report check IDs, evidence, failures, blocked paths, and untested areas. Do not fix code or change shared data."},
  {id:"retest", type:"Run a check", title:"Fix retest", skill:"qa-session-lead",
   info:"Replay the original conditions on a new build. Record any differences before calling it fixed.",
   prompt:"Use qa-session-lead to retest [defect ID] on [replacement build]. Start from [original evidence] and replay the same role, data, and expected behavior using a test environment. Record any changed conditions separately. Save a separate retest record and state whether the original symptom was reproduced."},
  {id:"issue", type:"Report a bug", title:"Reproducible defect", skill:"qa-issue-report",
   info:"Turn one observation into a useful draft without inventing steps or a root cause.",
   prompt:"Use qa-issue-report to draft one defect from [observation/evidence]. Include build, environment, role, steps, expected and actual results, reproducibility, impact, and missing facts. Distinguish observed, reported, and inferred material. Draft only; do not file or assign a ticket."},
  {id:"release", type:"Review a release", title:"Release evidence review", skill:"qa-release-call",
   info:"Review evidence from the shipping build and make the decision, conditions, and unknowns clear.",
   prompt:"Use qa-release-call to review [run IDs/evidence] for [shipping build]. Separate verified passes, defects, blocked or inconclusive checks, and unreached coverage. Recommend GO, CONDITIONAL GO, or HOLD with reasoning, remaining conditions, and rollback concerns. Do not deploy anything."},
];

const byId = (id) => document.getElementById(id);
const make = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const cards = new Map(workflows.map((w) => {
  const card = make("article", "", "card");
  card.id = w.id;
  card.setAttribute("aria-labelledby", w.id + "-title");
  const title = make("h3", w.title);
  title.id = w.id + "-title";
  const skill = make("p", "", "skill");
  skill.append(make("code", w.skill));
  const details = make("details");
  const summary = make("summary", "Preview prompt");
  summary.setAttribute("aria-label", "Preview prompt: " + w.title);
  const prompt = make("textarea", "", "prompt");
  prompt.readOnly = true;
  prompt.value = w.prompt;
  prompt.setAttribute("aria-label", w.title + " prompt");
  const copy = make("button", "Copy prompt");
  copy.type = "button";
  copy.setAttribute("aria-label", "Copy prompt: " + w.title);
  const status = make("span", "", "copy-status");
  status.setAttribute("role", "status");
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(w.prompt);
      status.textContent = "Copied to clipboard.";
    } catch {
      prompt.focus();
      prompt.select();
      status.textContent = "Prompt selected. Use your device’s Copy command.";
    }
  });
  details.append(summary, prompt, copy, status);
  card.append(make("p", w.type, "eyebrow"), title, make("p", w.info), skill, details);
  return [w.id, card];
}));

const pathFor = {codex:".agents/skills/", claude:".claude/skills/", opencode:".agents/skills/"};
byId("agent").addEventListener("change", () => {
  byId("install-path").textContent = pathFor[byId("agent").value] || pathFor.codex;
});

function render() {
  const tokens = byId("search").value.toLowerCase().trim().split(/\s+/).filter(Boolean);
  const type = byId("category").value;
  const shown = workflows.filter((w) => {
    const searchable = [w.title, w.skill, w.type, w.info].join(" ").toLowerCase();
    return (!type || w.type === type) && tokens.every((t) => searchable.includes(t));
  });
  byId("results").replaceChildren(...shown.map((w) => cards.get(w.id)));
  byId("count").textContent = shown.length
    ? shown.length + (shown.length === 1 ? " workflow" : " workflows")
    : "No matches. Try a different search or workflow type.";
}
byId("search").addEventListener("input", render);
byId("category").addEventListener("change", render);
byId("filters").hidden = false;
render();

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
  {id:"contract", type:"Run a check", title:"Interface contract", skill:"qa-session-lead",
   info:"Check a boundary between components with valid, missing and unexpected inputs.",
   prompt:"Use qa-session-lead on [build] to compare [interface] against [contract]. Exercise valid, missing, malformed and boundary values in a disposable environment. Check returned values and side effects."},
  {id:"recovery", type:"Run a check", title:"Failure and recovery", skill:"qa-session-lead",
   info:"Verify retry behavior after an interruption and look for duplicate or lost work.",
   prompt:"Use qa-session-lead for [build]. In an isolated fixture simulate [interruption], restore normal operation and retry once. Compare final state to a clean control and check for missing or duplicate effects."},
  {id:"journey", type:"Run a check", title:"End-to-end flow", skill:"qa-session-lead",
   info:"Trace one synthetic transaction across systems and verify the final state.",
   prompt:"Use qa-session-lead for [build]. Follow [synthetic input] through [components]. Record each observable transition and verify the final output against [expected result]. Identify gaps in visibility."},
  {id:"baseline", type:"Run a check", title:"Performance comparison", skill:"qa-session-lead",
   info:"Compare a repeatable workload against a known baseline with the same resources.",
   prompt:"Use qa-session-lead to compare [build] with [baseline] on an isolated fixture. Use [approved bounded workload], fixed resources, warmup and repeated measurements. Report sample counts, variation and deviations from [budget]."},
];

const targets = [
  ["Any system", "Identify the project’s existing test tools and the main observable behavior."],
  ["Web & browser", "Check keyboard navigation, validation, responsive layout and state after reload in a real browser."],
  ["Mobile · Android & iOS", "Check cold start, offline state, permissions and resume. Identify the device or simulator and distinguish widget tests from device results."],
  ["APIs & services", "Check request and response contracts, error handling and idempotency on a test endpoint."],
  ["Desktop apps", "Check window focus, file handling, keyboard shortcuts and restart on the target OS."],
  ["CLI & libraries", "Check valid and invalid arguments, output, exit status and compatibility with existing callers."],
  ["Databases & migrations", "Use a disposable database. Compare row counts, constraints, rollback and repeated migration behavior."],
  ["Queues & workers", "Check ordering, redelivery, timeout and duplicate handling with an isolated queue."],
  ["Data & ML pipelines", "Use fixed inputs. Verify schema, missing values, reproducibility and agreed quality thresholds."],
  ["Cloud & infrastructure", "Use an approved sandbox or a dry run. Check configuration and health signals without deploying."],
  ["Hardware & embedded", "Identify the board, firmware and test harness. Check safe input limits and recovery. Do not flash firmware."],
  ["Games & simulations", "Check controls, save and restore, frame pacing and repeatable state using a fixed seed."],
  ["Custom system", "Document [target], [runner or operator], [input], [expected behavior] and [evidence source]. Use the project’s own verification procedure."],
];

const byId = (id) => document.getElementById(id);
const make = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const target = byId("target");
targets.forEach(([label], index) => {
  const option = make("option", label);
  option.value = String(index);
  target.append(option);
});
const prompts = new Map(), statuses = new Map();
function tailor() {
  const [label, hint] = targets[Number(target.value)];
  byId("hint").textContent = hint;
  workflows.forEach(w => {
    const context = w.type === "Run a check"
      ? hint + " Use authorized test data only. Leave source and shared state unchanged. Record evidence, distinguish prior results from new checks and mark missing tools blocked."
      : "Review existing evidence only. Consider this scope without running new checks: " + hint;
    prompts.get(w.id).value = w.prompt + "\n\nTarget: " + label + ". " + context;
    statuses.get(w.id).textContent = "";
  });
}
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
  prompts.set(w.id, prompt);
  prompt.setAttribute("aria-label", w.title + " prompt");
  const copy = make("button", "Copy prompt");
  copy.type = "button";
  copy.setAttribute("aria-label", "Copy prompt: " + w.title);
  const status = make("span", "", "copy-status");
  statuses.set(w.id, status);
  status.setAttribute("role", "status");
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(prompt.value);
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

target.addEventListener("change", tailor);
tailor();

const pathFor = {codex:".agents/skills/", claude:".claude/skills/", opencode:".agents/skills/"};
byId("agent").addEventListener("change", () => {
  const agent = byId("agent").value;
  byId("command").textContent = 'python tools/install.py --project "/path/to/project" --agent ' + (agent === "claude" ? "claude-code" : agent);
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

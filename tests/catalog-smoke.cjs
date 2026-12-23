"use strict";
// Dependency-free checks for the catalog's DOM interactions. Not a browser layout test.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

class Element {
  constructor(tag) {
    this.tag = tag;
    this.children = [];
    this.events = {};
    this.attributes = {};
    this.value = "";
    this.textContent = "";
  }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  setAttribute(key, value) { this.attributes[key] = value; }
  addEventListener(name, callback) { this.events[name] = callback; }
  focus() { this.focused = true; }
  select() { this.selected = true; }
}

async function main() {
  const ids = ["hint","target","command","search","category","agent","install-path","count","results","filters"];
  const nodes = Object.fromEntries(ids.map((name) => [name, new Element(name)]));
  const scripts = path.join(__dirname, "../site");
  const html = fs.readFileSync(path.join(scripts,"index.html"), "utf8");
  for (const id of ids) assert.equal((html.match(new RegExp(' id="' + id + '"', "g")) || []).length, 1);
  for (const file of ["styles.css","catalog.js"]) assert.ok(fs.statSync(path.join(scripts,file)).size > 0);
  const document = {getElementById: (name) => nodes[name], createElement: (tag) => new Element(tag)};
  const navigator = {clipboard: {writeText: async (text) => {navigator.copied = text;}}};
  vm.runInNewContext(fs.readFileSync(path.join(scripts,"catalog.js"),"utf8"), {document,navigator});
  const set = (key,val,event) => {nodes[key].value = val; nodes[key].events[event]();};
  assert.equal(nodes.filters.hidden,false);
  assert.equal(nodes.results.children.length,9);
  assert.equal(new Set(nodes.results.children.map((card) => card.id)).size,9);
  set("search","SMOKE","input");
  assert.deepEqual(nodes.results.children.map((card) => card.id),["smoke"]);
  set("category","Report a bug","change");
  assert.equal(nodes.results.children.length,0);
  assert.match(nodes.count.textContent,/No matches/);
  set("search","","input");
  assert.deepEqual(nodes.results.children.map((card) => card.id),["issue"]);
  const details = nodes.results.children[0].children.find((n) => n.tag === "details");
  const [,prompt,button,status] = details.children;
  set("target","7","change");
  assert.match(prompt.value,/redelivery/);
  await button.events.click();
  assert.equal(navigator.copied,prompt.value);
  assert.match(status.textContent,/Copied/);
  navigator.clipboard.writeText = async () => {throw new Error("denied");};
  await button.events.click();
  assert.equal(prompt.selected,true);
  assert.match(status.textContent,/selected/);
  set("agent","claude","change");
  assert.equal(nodes["install-path"].textContent,".claude/skills/");
  assert.match(nodes.command.textContent,/claude-code/);
  set("agent","opencode","change");
  assert.equal(nodes["install-path"].textContent,".agents/skills/");
  set("agent","codex","change");
  assert.equal(nodes["install-path"].textContent,".agents/skills/");
  console.log("Passed: nine cards, search, category intersection, no results, copy, manual-copy fallback, and agent paths.");
}

main().catch((error) => { console.error(error); process.exitCode = 1; });

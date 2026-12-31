import { api, button, el, message, run, show } from "./common.js";

const FORMS = { dev: 1, rom_human: 2, codemix: 1 };
const FILES = ["human_queries.jsonl", "judgements.tsv", "settled.tsv", "qrels.tsv"];

const table = (columns, rows) =>
  el(
    "div",
    { className: "scroll" },
    el(
      "table",
      {},
      el("thead", {}, el("tr", {}, ...columns.map((name) => el("th", {}, name)))),
      el(
        "tbody",
        {},
        ...rows.map((row) => el("tr", {}, ...row.map((cell) => el("td", {}, cell)))),
      ),
    ),
  );

const newCode = (person_id) =>
  run(async () => {
    const { code } = await api("/api/admin/people", { person_id });
    await refresh(
      el(
        "p",
        { className: "card" },
        `Code for ${person_id}: `,
        el("code", {}, code),
        ". It is shown only once. Send it to that person privately.",
      ),
    );
  });

function status(person) {
  if (person.withdrawn_at) return "withdrawn";
  if (person.consented_at) return "agreed";
  return person.has_code ? "invited" : "no code";
}

function peopleSection(people) {
  const id = el("input", { placeholder: "w1", required: true, pattern: "[a-z]{1,2}[0-9]{1,3}" });
  return el(
    "section",
    {},
    el("h2", {}, "People"),
    table(
      ["ID", "Status", "Queries", "Judgements", ""],
      people.map((p) => [
        p.person_id,
        status(p),
        `${p.written} / ${p.to_write}`,
        `${p.judged} / ${p.to_judge}`,
        button(
          "New code",
          (event) => {
            const question = `Replace the code of ${p.person_id}? The old one stops working.`;
            if (!p.has_code || confirm(question)) newCode(p.person_id)(event);
          },
          "quiet",
        ),
      ]),
    ),
    el(
      "form",
      { className: "row", onsubmit: (event) => newCode(id.value)(event) },
      el("label", {}, "Pseudonym (never a real name)", id),
      el("button", {}, "Add person"),
    ),
  );
}

function filesSection() {
  const act = (path) =>
    run(async () => {
      const result = await api(path, {});
      await refresh(el("p", { className: "card" }, result.message));
    });
  return el(
    "section",
    {},
    el("h2", {}, "Files"),
    el(
      "div",
      { className: "row" },
      button("Load tasks from data/benchmark", act("/api/admin/load")),
      button("Write exports to data/benchmark", act("/api/admin/export")),
      ...FILES.map((name) => el("a", { href: `/api/admin/files/${name}` }, name)),
    ),
    el("p", { className: "en" }, "Exports are also written every night at 01:00 Nepal time."),
  );
}

function writingSection(rows) {
  const needs = new Map();
  for (const row of rows) {
    const need = needs.get(row.need_id) ?? { text: row.description_np, done: {}, flags: 0 };
    if (row.status === "done") need.done[row.form] = row.n;
    if (row.status === "skipped" || row.status === "unclear") need.flags += row.n;
    needs.set(row.need_id, need);
  }
  return el(
    "section",
    {},
    el("h2", {}, "Queries written per need"),
    needs.size
      ? table(
          ["Need", "Description", ...Object.keys(FORMS), "Skipped or unclear"],
          [...needs].map(([id, need]) => [
            id,
            need.text,
            ...Object.entries(FORMS).map(([form, wanted]) => `${need.done[form] ?? 0} / ${wanted}`),
            need.flags || "",
          ]),
        )
      : el("p", {}, "No writing tasks yet."),
  );
}

function judgingSection(rows, agreement) {
  const settle = (pair, grade) =>
    run(async () => {
      await api("/api/admin/settle", { need_id: pair.need_id, pid: pair.pid, grade });
      await refresh();
    });
  const kappa = agreement.kappa === null ? "not defined yet" : agreement.kappa.toFixed(3);
  return el(
    "section",
    {},
    el("h2", {}, "Judging"),
    rows.length
      ? table(["Need", "Judged"], rows.map((row) => [row.need_id, `${row.done} / ${row.total}`]))
      : el("p", {}, "No judging tasks yet."),
    el("p", {}, `Judged by two people: ${agreement.double_judged}. Cohen's kappa: ${kappa}.`),
    el("h2", {}, `Disagreements to settle: ${agreement.open.length}`),
    agreement.open.length
      ? el("p", {}, "Agree on a grade together. Kappa keeps the first grades.")
      : null,
    ...agreement.open.map((pair) =>
      el(
        "article",
        { className: "card" },
        el("p", { className: "need" }, pair.description_np),
        el("p", {}, el("strong", {}, pair.title), ` (${pair.pid})`),
        el("p", {}, pair.text),
        el(
          "div",
          { className: "row" },
          "Agreed grade:",
          ...[0, 1, 2].map((grade) => button(String(grade), settle(pair, grade))),
        ),
      ),
    ),
  );
}

async function refresh(note = null) {
  const data = await api("/api/admin/overview");
  show(
    note,
    filesSection(),
    peopleSection(data.people),
    writingSection(data.writing),
    judgingSection(data.judging, data.agreement),
  );
}

refresh().catch((error) => message(error.message));

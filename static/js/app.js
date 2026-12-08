"use strict";
const byId = (id) => document.getElementById(id);
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const money = (amount) => "PKR " + amount.toLocaleString("en-US");
let result = null;
let pending = false;

function view(trace) {
  byId("plans").hidden = trace;
  byId("trace").hidden = !trace;
  byId("showPlans").setAttribute("aria-pressed", String(!trace));
  byId("showTrace").setAttribute("aria-pressed", String(trace));
}
byId("showPlans").onclick = () => view(false);
byId("showTrace").onclick = () => view(true);
function empty(title, detail) {
  const box = el("div", null, "empty");
  box.append(el("h3", title), el("p", detail));
  return box;
}
function card(plan) {
  const box = el("article", null, "card");
  const photo = el("div", null, "photo");
  const img = el("img");
  img.alt = "Illustrative hotel photograph";
  img.onerror = () => img.remove();
  img.src = plan.hotel.image;
  photo.append(img, el("span", plan.hotel.category, "badge"));
  const body = el("div", null, "cardbody");
  body.append(
    el("span", plan.region, "region"),
    el("h3", plan.destination),
    el(
      "p",
      [
        plan.days + " days",
        plan.people + " guest(s)",
        plan.rooms + " room(s)",
      ].join(" · "),
    ),
    el("h4", plan.hotel.name),
    el(
      "p",
      "★ " +
        plan.hotel.rating +
        " · " +
        money(plan.hotel.price_per_night) +
        " / night",
    ),
  );
  const costs = el("dl", null, "cost");
  for (const key of ["hotel", "food", "transport", "total", "remaining"]) {
    const title = key[0].toUpperCase() + key.slice(1);
    costs.append(el("dt", title, key), el("dd", money(plan.cost[key]), key));
  }
  const details = el("details");
  details.append(el("summary", "Day-by-day itinerary"));
  for (const day of plan.itinerary)
    details.append(el("p", "Day " + day.day + " · " + day.activity));
  body.append(costs, details);
  box.append(photo, body);
  return box;
}
function renderPlans() {
  const category = byId("category").value;
  const plans = (result?.plans || []).filter(
    (p) => category === "any" || category === p.hotel.category,
  );
  byId("cards").replaceChildren(...plans.map(card));
  if (!plans.length)
    byId("cards").append(
      empty(
        result?.ok ? "No matching recommendations" : "Try another trip request",
        result?.ok
          ? "Choose All categories or include your preferred category in the query."
          : "Try “Naran 3 days budget 25000”.",
      ),
    );
}
byId("category").onchange = renderPlans;
function panel(title, content) {
  const details = el("details", null, "panel");
  details.append(el("summary", title), content);
  return details;
}
function renderTrace() {
  const trace = byId("trace");
  trace.replaceChildren();
  if (!result) {
    trace.append(
      empty(
        "Compiler view",
        "Submit a trip request to inspect the six compiler phases.",
      ),
    );
    return;
  }
  const table = el("table");
  const header = table.createTHead().insertRow();
  ["Lexeme", "Type", "Value", "Line", "Column"].forEach((v) =>
    header.append(el("th", v)),
  );
  const tbody = table.createTBody();
  for (const t of result.tokens || []) {
    const row = tbody.insertRow();
    [t.lexeme, t.type, t.value, t.line, t.column].forEach((v) =>
      row.append(el("td", v)),
    );
  }
  const scroll = el("div", null, "scroll");
  scroll.append(table);
  trace.append(panel("1 · Lexical analysis", scroll));
  const phases = [
    [
      "2 · Syntax analysis",
      { matches: result.grammar_matches, ast: result.ast },
    ],
    ["3 · Semantic analysis", result.symbol_table],
    ["4 · Intermediate code", result.tac_before],
    [
      "5 · Optimization",
      { changes: result.optimization_log, optimized_tac: result.tac_after },
    ],
    [
      "6 · Execution and plan selection",
      { selection: result.selection, plans: result.plans },
    ],
  ];
  phases.forEach(([name, data]) =>
    trace.append(panel(name, el("pre", JSON.stringify(data, null, 2)))),
  );
  if (result.raw_attempt)
    trace.append(
      panel(
        "Original input trace",
        el("pre", JSON.stringify(result.raw_attempt, null, 2)),
      ),
    );
}
renderTrace();
byId("search").onsubmit = async (event) => {
  event.preventDefault();
  if (pending) return;
  pending = true;
  const status = byId("status");
  status.className = "busy";
  status.textContent = "Compiling your trip request…";
  byId("submit").disabled = true;
  byId("normal").textContent = "";
  try {
    const response = await fetch("/api/compile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: byId("query").value }),
    });
    result = await response.json();
    status.textContent = result.ok
      ? result.plans.length +
        " recommendations · Budget " +
        money(result.symbol_table.budget.value) +
        (result.symbol_table.budget.source === "default"
          ? " (demo default)"
          : "")
      : result.message;
    if (result.gemini_used && result.normalized_query)
      byId("normal").textContent =
        "We understood your request as: " + result.normalized_query;
  } catch {
    result = null;
    status.textContent = "The planner could not connect. Please try again.";
  } finally {
    status.className = "";
    pending = false;
    byId("submit").disabled = false;
    byId("category").value = "any";
    byId("filters").hidden = !result?.ok;
    renderPlans();
    renderTrace();
    byId("workspace").scrollIntoView({ block: "start" });
  }
};
document.querySelectorAll("[data-query]").forEach(
  (button) =>
    (button.onclick = () => {
      if (pending) return;
      byId("query").value = button.dataset.query;
      byId("search").requestSubmit();
    }),
);

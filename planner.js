"use strict";

const aiProviders = ["ChatGPT", "Claude", "Gemini"];
const hostingPaths = {"cPanel / WHM":"cpanel", "Laravel Forge":"forge"};
const sources = [...aiProviders, ...Object.keys(hostingPaths), "Social networks", "Cloud storage", "Developer platforms", "Publishing", "Commerce", "Other"];
const destinations = ["Portable archive", "Another AI", "Self-hosted", "Parallax", "Different platform", "Not sure yet"];

function buildPlan(sources, destinations) {
  const aiOnly = sources.every(source => aiProviders.includes(source));
  const scope = sources.map(source => aiProviders.includes(source) ? "AI conversation and context" : source);
  const checklist = aiOnly ? [
    "Request the available account data export from each source provider.",
    "Inventory conversations, instructions, memories, attachments, and project context included in the export.",
    "Normalize supported content into portable records and keep the original source references.",
    "Record missing items and provider-specific features, including any behavior the destination cannot reproduce.",
    "Open the archive or import compatible content at each destination. Verify conversation and project coverage."
  ] : [
    "Find each provider’s supported export or API access options.",
    "Inventory files, records, relationships, and source metadata.",
    "Keep a copy of each original export and make an archive you can inspect.",
    "Identify unsupported fields and any accounts, credentials, or connections that cannot move.",
    "Open the archive or move compatible records to each destination and verify the results."
  ];

  return {
    product: "PARACHUTE",
    mode: "GTFO",
    status: "preview_only",
    sources,
    destinations,
    routes: sources.flatMap(source => destinations.map(destination => ({
      source, destination, status: "requires_compatibility_review"
    }))),
    scope: [...new Set(scope)],
    ...(sources.some(source => hostingPaths[source]) && {
      hostingInventories: sources.filter(source => hostingPaths[source]).map(source => ({
        source, planner: "hosting.html#" + hostingPaths[source], requiresLocalInventory: true
      }))
    }),
    createdAt: new Date().toISOString(),
    checklist,
    limitations: "This checklist describes a planned move. Export coverage and destination compatibility need to be verified."
  };
}

const form = document.querySelector("form");
const panels = ["sources", "destinations", "result"].map(id => document.getElementById(id));
const back = document.getElementById("back");
const next = document.getElementById("next");
const restart = document.getElementById("restart");
let step = 0;
let plan;

function addChoices(field, values) {
  const container = document.querySelector("#" + field + " .choices");
  for (const value of values) {
    const input = document.createElement("input");
    input.type = "checkbox";
    input.name = field;
    input.value = value;
    const label = document.createElement("label");
    label.append(input, value);
    container.append(label);
  }
}

function updateNextButton() {
  next.disabled = step < 2 && !panels[step].querySelector("input:checked");
}

function showStep(number) {
  step = number;
  panels.forEach((panel, index) => { panel.hidden = index !== step; });
  back.hidden = step === 0;
  restart.hidden = step !== 2;
  next.textContent = ["Choose destinations", "Build exit plan", "Download JSON"][step];
  updateNextButton();
  panels[step].querySelector("input, h2").focus();
}

addChoices("sources", sources);
addChoices("destinations", destinations);
form.hidden = false;
updateNextButton();
form.addEventListener("change", updateNextButton);
back.addEventListener("click", () => showStep(step - 1));
form.addEventListener("reset", event => {
  event.preventDefault();
  for (const input of form.querySelectorAll("input")) input.checked = false;
  plan = undefined;
  showStep(0);
});

form.addEventListener("submit", event => {
  event.preventDefault();
  if (next.disabled) return;
  if (step === 0) {
    showStep(1);
  } else if (step === 1) {
    const selections = new FormData(form);
    plan = buildPlan(selections.getAll("sources"), selections.getAll("destinations"));
    document.getElementById("route").textContent = plan.sources.join(" + ") + " → " + plan.destinations.join(" + ");
    const list = document.getElementById("checklist");
    list.replaceChildren();
    for (const item of plan.checklist) {
      const row = document.createElement("li");
      row.textContent = item;
      list.append(row);
    }
    const hosting = document.getElementById("hosting-links");
    hosting.replaceChildren();
    for (const inventory of plan.hostingInventories ?? []) {
      const link = document.createElement("a");
      link.href = inventory.planner;
      link.textContent = "Build a " + inventory.source + " migration manifest";
      hosting.append(link);
    }
    showStep(2);
  } else {
    const file = new Blob([JSON.stringify(plan, null, 2)], {type: "application/json"});
    const link = document.createElement("a");
    const slug = plan.sources.join("-").toLowerCase().replace(/[^a-z0-9]+/g, "-");
    link.download = "parachute-gtfo-" + slug + ".json";
    link.href = URL.createObjectURL(file);
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 2000);
  }
});

/**
 * Drive the parallel-demo page script and print one JSON result per case.
 * Usage: node parallel_demo_runner.mjs <html-path> '<json cases>'
 * Cases are {count, parallel, duration} with string or number values.
 */
import fs from "node:fs";

const htmlPath = process.argv[2];
const cases = JSON.parse(process.argv[3]);
const html = fs.readFileSync(htmlPath, "utf8");
const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>/);
if (!scriptMatch) {
  console.error("parallel demo has no script");
  process.exit(2);
}

const elements = new Map();

function element(id) {
  return {
    id,
    value: "",
    min: "",
    max: "",
    hidden: false,
    textContent: "",
    className: "",
    children: [],
    style: { setProperty() {} },
    setAttribute() {},
    append(...nodes) {
      this.children.push(...nodes);
    },
    replaceChildren() {
      this.children = [];
    },
    addEventListener() {},
  };
}

function ensure(id) {
  if (!elements.has(id)) elements.set(id, element(id));
  return elements.get(id);
}

const inputPattern = /<input id="(count|parallel|duration)"[^>]*>/g;
for (const match of html.matchAll(inputPattern)) {
  const tag = match[0];
  const input = ensure(match[1]);
  const attr = (name) => (tag.match(new RegExp(`${name}="([^"]*)"`)) || [])[1] || "";
  input.value = attr("value");
  input.min = attr("min");
  input.max = attr("max");
}
for (const id of ["total", "summary", "batches", "error"]) ensure(id);

const document = {
  getElementById(id) {
    return ensure(id);
  },
  createElement() {
    return element("");
  },
};

const update = new Function(
  "document",
  `${scriptMatch[1]}\nreturn update;`,
)(document);

const results = cases.map((item) => {
  for (const key of ["count", "parallel", "duration"]) {
    if (Object.prototype.hasOwnProperty.call(item, key)) {
      ensure(key === "count" ? "count" : key === "parallel" ? "parallel" : "duration").value =
        String(item[key]);
    }
  }
  update();
  return {
    total: ensure("total").textContent,
    errorHidden: ensure("error").hidden,
    error: ensure("error").textContent,
    batches: ensure("batches").children.length,
  };
});

process.stdout.write(JSON.stringify(results));

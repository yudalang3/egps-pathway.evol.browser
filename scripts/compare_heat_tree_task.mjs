import {readFile, writeFile} from "node:fs/promises";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {createRequire} from "node:module";

const logs = resolve(process.argv[2]);
const installed = resolve("temp/tool_tasks/vendor/heat-node");
const require = createRequire(resolve(installed, "package.json"));
const {JSDOM} = require("jsdom");
const {heatTree} = await import(pathToFileURL(resolve(
  installed, "node_modules/@grunwaldlab/heat-tree/dist/heat-tree.es.min.js")));
const source = await readFile("data/case_study/human_cyp57/human_cyp57_bionj.nwk", "utf8");
const baseline = (await readFile(resolve(logs, "cyp57-input.tsv"), "utf8")).replace(/^name\t/, "node_id\t");
const update = (await readFile(resolve(logs, "cyp57-updated.tsv"), "utf8")).replace(/^name\t/, "node_id\t");
const names = baseline.trim().split(/\r?\n/).slice(1).map(line => line.split("\t")[0]);

function render(metadata, aesthetic, layout) {
  const {window} = new JSDOM('<div id="tree" style="width:1600px;height:1400px"></div>', {pretendToBeVisual: true});
  globalThis.window = window;
  globalThis.document = window.document;
  globalThis.getComputedStyle = window.getComputedStyle.bind(window);
  globalThis.HTMLElement = window.HTMLElement;
  globalThis.SVGElement = window.SVGElement;
  // jsdom does not lay out SVG. These stand-ins allow structural label/color checks only.
  globalThis.ResizeObserver = class {
    observe() {}
    disconnect() {}
  };
  window.SVGElement.prototype.getBBox = function () {
    const fontSize = Number.parseFloat(this.style.fontSize) || 12;
    return {x: 0, y: 0, width: this.textContent.length * fontSize * .6 || 1, height: fontSize};
  };
  const target = window.document.querySelector("#tree");
  Object.defineProperties(target, {clientWidth: {value: 1600}, clientHeight: {value: 1400}});
  heatTree("#tree", {name: "CYP57", tree: source.trim(),
    metadata: [{name: "CYP57 input", data: metadata}], aesthetics: {tipLabelColor: aesthetic}},
    {layout, isolation: "none", autoZoom: "None", autoPan: "None",
      manualZoomAndPanEnabled: false, transitionDuration: 0});
  const labels = [...target.querySelectorAll("svg text")];
  const map = new Map(labels.filter(label => names.includes(label.textContent.trim()))
    .map(label => [label.textContent.trim(), label.style.fill || label.getAttribute("fill")]));
  if (map.size !== 57) throw new Error("Expected 57 tip labels, found " + map.size);
  const tree = labels.find(label => names.includes(label.textContent.trim())).ownerSVGElement;
  const artifact = tree.outerHTML;
  window.close();
  return {map, artifact};
}

const category = render(baseline, "Clan", "rectangular");
const before = render(baseline, "Liver", "rectangular");
const after = render(update, "Liver", "rectangular");
const circle = render(update, "Liver", "circular");
const changed = names.filter(name => before.map.get(name) !== after.map.get(name));
for (const [name, evidence] of Object.entries({category, before, after, circle})) {
  await writeFile(resolve(logs, "heat-tree-" + name + ".svg"), evidence.artifact);
}
const evidence = {version: "0.3.1", dom: "jsdom 26.1.0", labels: category.map.size,
  categoricalColors: new Set(category.map.values()).size, liverColors: new Set(before.map.values()).size,
  changedLiverLabelColors: changed, CYP2E1ColorChanged: changed.includes("CYP2E1"),
  circularLabels: circle.map.size};
await writeFile(resolve(logs, "heat-tree-results.json"), JSON.stringify(evidence, null, 2));
console.log(evidence);
if (evidence.categoricalColors <= 1 || evidence.liverColors <= 1 || !changed.includes("CYP1A1"))
  throw new Error("Requested metadata aesthetic was not verified");

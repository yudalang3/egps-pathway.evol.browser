const fs = require("node:fs");
const vm = require("node:vm");

// The bundled browser parser expects DOMPurify. Validate this authored diagram's
// small text-only grammar before parsing it in Node, where there is no DOM.
async function main() {
  const bundle = fs.readFileSync(process.argv[2], "utf8");
  const source = fs.readFileSync(process.argv[3], "utf8");
  const grammar = /^(flowchart LR|\w+\["[\w ·+-]+<br\/>[\w +]+"\]|\w+ -->\|[\w ]+\| \w+|classDef \w+ fill:#[0-9A-F]{6},stroke:#[0-9A-F]{6},color:#[0-9A-F]{6}|class [\w,]+ \w+)$/;
  if (source.trim().split(/\r?\n/).some(line => !grammar.test(line.trim()))) {
    throw new Error("Expected the fixed Mermaid text, rectangles and labelled arrows");
  }
  const browserHook = "P4=lBe()";
  if (bundle.split(browserHook).length !== 2) throw new Error("Unrecognized Mermaid bundle");
  const sandbox = {window: {}};
  vm.runInNewContext(bundle.replace(browserHook, browserHook + ",P4.sanitize=(s)=>s"), sandbox);
  const mermaid = sandbox.window.mermaid;
  mermaid.initialize({securityLevel: "loose"});
  const {db} = await mermaid.mermaidAPI.getDiagramFromText(source);
  process.stdout.write(JSON.stringify({
    nodes: Object.fromEntries(db.getVertices()),
    edges: db.getEdges(),
    styles: Object.fromEntries(db.getClasses()),
  }));
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});

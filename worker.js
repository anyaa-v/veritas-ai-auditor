// Only the fixed adapter and the repository's engine module are executable.
let ready;
async function boot() {
  postMessage({ progress: "Loading Python in this browser…" });
  const indexURL = new URL("./runtime/", self.location.href).href;
  importScripts(indexURL + "pyodide.js");
  const py = await loadPyodide({ indexURL });
  postMessage({ progress: "Loading pandas and NumPy locally…" });
  const [engine] = await Promise.all([
    fetch("./engine.py"),
    py.loadPackage(["pandas", "numpy"]),
  ]);
  if (!engine.ok) throw Error("Missing engine");
  py.FS.writeFile("engine.py", await engine.text());
  py.runPython(`
import engine, json, csv, io, re
def verify(payload):
    obj=json.loads(payload)
    raw,report=obj["csv"],obj["report"]
    if len(report)>5000:
        raise ValueError("Shorten the report.")
    n=width=0
    for row in csv.reader(io.StringIO(raw),strict=True):
        if not row:
            continue
        width=width or len(row)
        n+=1
        if len(row)!=width or width>100 or max(map(len,row))>4096:
            raise ValueError("Use a rectangular CSV with at most 100 columns and 4,096 characters per field.")
        if n>50001 or n*width>500000:
            raise ValueError("Use up to 50,000 rows and 500,000 cells.")
    parts=re.split(r"[;\\n]+|\\.\\s+|\\s+and\\s+",report,flags=re.I)
    if len(parts)>40 or len(parts)*n>250000 or any(len(s)>700 for s in parts):
        raise ValueError("Split the report into smaller batches.")
    d=engine.read(raw)
    return json.dumps(dict(mode="offline",execution="V1 in browser · Pyodide 0.27.7",profile=engine.profile(d),claims=engine.audit(d,report)),allow_nan=False)
`);
  return py.globals.get("verify");
}
onmessage = async ({ data }) => {
  let verify;
  try {
    ready ??= boot();
    verify = await ready;
  } catch (e) {
    ready = null;
    postMessage({
      error:
        "Python could not load. Check your connection and retry. The archived investigation and research remain available.",
    });
    return;
  }
  try {
    postMessage({ progress: "Reconstructing calculations on this device…" });
    postMessage({ result: JSON.parse(verify(data)) });
  } catch (e) {
    const msg = String(e).match(
      /ValueError: ((?:Use |Require |Shorten |Split )[^\n]+)/,
    );
    postMessage({
      error:
        msg?.[1] ||
        "Check CSV headers, values and report syntax. No data was sent.",
    });
  }
};

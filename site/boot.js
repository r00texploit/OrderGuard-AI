"use strict";
const bridge = (async () => {
  const note = document.getElementById("boot-note");
  const py = await loadPyodide({
    indexURL: "https://cdn.jsdelivr.net/pyodide/v0.29.3/full/",
  });
  note.textContent = "Starting the local SQLite ledger…";
  await py.loadPackage("sqlite3");
  for (const dir of ["data", "orderguard"])
    py.FS.mkdirTree("/home/pyodide/" + dir);
  for (const [file, data] of Object.entries(window.projectFiles)) {
    py.FS.writeFile("/home/pyodide/" + file, data);
  }
  py.runPython(window.clientCode);
  const invoke = py.globals.get("route_json");
  note.parentElement.hidden = true;
  return invoke;
})();
window.orderApi = async (path, body) => {
  if (path === "evaluation") return window.savedEvaluation;
  try {
    const invoke = await bridge;
    return JSON.parse(invoke(path, JSON.stringify(body || {})));
  } catch (err) {
    console.error(err);
    throw new Error(
      "Could not start or run this session. Refresh or use the downloadable Python app.",
    );
  }
};

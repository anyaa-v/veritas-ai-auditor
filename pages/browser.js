// The static build has no audit endpoint. Never send an uploaded file to HTTP.
let runtimeWorker;
window.browserAudit = (body, signal, progress) =>
  new Promise((resolve, reject) => {
    const worker = (runtimeWorker ??= new Worker("./worker.js"));
    function stop(msg) {
      worker.terminate();
      runtimeWorker = null;
      reject(new Error(msg));
    }
    signal.onabort = () =>
      stop("Browser verification timed out. Retry or use a smaller dataset.");
    worker.onerror = () =>
      stop(
        "Could not start the browser worker. Please retry in a recent browser.",
      );
    worker.onmessage = ({ data }) => {
      if (data.progress) {
        progress(data.progress);
        return;
      }
      signal.onabort = null;
      worker.onmessage = null;
      if (data.error) reject(new Error(data.error));
      else resolve(data.result);
    };
    worker.postMessage(body);
  });

// Static release only. Coalesce cold-start requests without transferring obsolete inputs.
let session;
window.preparePython = (progress) => {
  if (session) return session.ready;
  const worker = new Worker("./worker.js");
  const active = { worker, progress };
  session = active;
  active.ready = new Promise((resolve, reject) => {
    const timeout = setTimeout(
      () =>
        fail(
          "Python took too long to load. Check your connection, then retry.",
        ),
      240000,
    );
    function fail(message) {
      clearTimeout(timeout);
      worker.terminate();
      if (session === active) {
        session = null;
        progress(message);
      }
      clearTimeout(active.pending?.timer);
      const error = new Error(message);
      reject(error);
      active.pending?.reject(error);
    }
    worker.onerror = () =>
      fail(
        "The browser worker stopped. Retry with a smaller file or reload the page.",
      );
    worker.onmessage = ({ data }) => {
      if (data.progress) {
        progress(data.progress);
        return;
      }
      if (data.ready) {
        clearTimeout(timeout);
        progress("Python ready · Runs on this device");
        resolve(active);
        return;
      }
      if (data.bootError) {
        fail(data.bootError);
        return;
      }
      const job = active.pending;
      if (!job || data.id !== job.id) return;
      clearTimeout(job.timer);
      active.pending = null;
      if (data.error) job.reject(new Error(data.error));
      else job.resolve(data.result);
    };
    active.fail = fail;
    worker.postMessage({ init: true });
  });
  return active.ready;
};
window.browserAudit = async (body, id, progress, isCurrent) => {
  const active = await window.preparePython(progress);
  if (!isCurrent()) return;
  return new Promise((resolve, reject) => {
    if (active.pending) {
      clearTimeout(active.pending.timer);
      active.pending.resolve();
    }
    const timer = setTimeout(
      () =>
        active.fail(
          "This calculation timed out. Use fewer claims or a smaller table.",
        ),
      30000,
    );
    active.pending = { id, resolve, reject, timer };
    active.worker.postMessage({ id, body });
  });
};

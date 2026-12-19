// Simulate redelivery after losing an acknowledgement. No external broker.
const { Worker, isMainThread, parentPort } = require('node:worker_threads');
if (isMainThread) {
  const worker = new Worker(__filename);
  let verified = false;
  worker.on('message', count => { verified = count === 2; });
  worker.on('exit', code => { process.exitCode = code ? 2 : verified ? 0 : 10; });
  worker.postMessage(['A', 'A', 'B']);
} else {
  const delivered = new Set();
  parentPort.once('message', ids => {
    for (const id of ids) delivered.add(id);
    parentPort.postMessage(delivered.size);
  });
}

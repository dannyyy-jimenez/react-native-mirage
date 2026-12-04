// SPDX-License-Identifier: MIT

const readline = require('node:readline');
const {spawnSession} = require('./session-client.cjs');

function reply(value) {
  return new Promise((resolve, reject) => {
    process.stdout.write(JSON.stringify(value) + '\n', error => error ? reject(error) : resolve());
  });
}

async function main() {
  const [size, output, fixture] = process.argv.slice(2);
  const workerCount = Number(size);
  if (!Number.isSafeInteger(workerCount) || workerCount < 1 || workerCount > 8) {
    throw new Error('Pool size must be an integer between 1 and 8');
  }
  const workers = Array.from({length: workerCount}, () => spawnSession(output, fixture));
  const running = new Set();
  const activeIds = new Set();
  let abort = true;
  try {
    const ready = await Promise.all(workers.map(worker => worker.ready()));
    await reply({type: 'ready', workers: ready});
    const available = workers.slice();
    const input = readline.createInterface({input: process.stdin, crlfDelay: Infinity});
    let nextSequence = 0;
    try {
      for await (const line of input) {
        const sequence = nextSequence++;
        let request;
        try {
          request = JSON.parse(line);
          if (typeof request?.id !== 'string' || !/^[A-Za-z0-9_-]{1,80}$/.test(request.id) ||
              (request.type ?? 'render') !== 'render') {
            throw new Error('Pool requests must specify a valid id and use render');
          }
          if (activeIds.has(request.id)) throw new Error('Request id is already active');
          while (!available.length && running.size) await Promise.race(running);
          const worker = available.shift();
          if (!worker) throw new Error('No live Fantom pool workers');
          activeIds.add(request.id);
          const operation = worker.send(request).then(
            response => reply({...response, sequence, worker: workers.indexOf(worker)}),
            error => reply({type: 'error', id: request.id, sequence, message: error.message}),
          ).finally(() => {
            running.delete(operation);
            activeIds.delete(request.id);
            if (worker.alive) available.push(worker);
          });
          running.add(operation);
        } catch (error) {
          const id = typeof request?.id === 'string' ? request.id : null;
          await reply({type: 'error', id, sequence, message: error.message});
        }
      }
      await Promise.all(running);
      abort = false;
    } finally {
      input.close();
    }
  } finally {
    const stopped = await Promise.allSettled(workers.map(worker => worker.close(abort)));
    if (!abort) {
      const failure = stopped.find(result => result.status === 'rejected');
      if (failure) throw failure.reason;
    }
  }
}

main().catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});

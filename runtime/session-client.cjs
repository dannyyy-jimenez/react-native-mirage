// SPDX-License-Identifier: MIT

const {spawn} = require('node:child_process');
const path = require('node:path');
const readline = require('node:readline');

function spawnTransport(args, env = process.env) {
  const script = path.resolve(__dirname, '../scripts/render.sh');
  const child = spawn(script, args, {
    env, stdio: ['pipe', 'pipe', 'inherit'],
  });
  let processError;
  child.on('error', error => { processError = error; });
  child.stdin.on('error', error => { processError = error; });
  const closed = new Promise(resolve => child.once('close', (code, signal) => resolve({code, signal})));
  const input = readline.createInterface({input: child.stdout, crlfDelay: Infinity});
  const lines = input[Symbol.asyncIterator]();
  let busy = false;

  async function receive() {
    const {value, done} = await lines.next();
    if (done) throw processError ?? new Error('Fantom session closed before responding');
    return JSON.parse(value);
  }

  return {
    get alive() {
      return processError == null && child.exitCode == null && child.signalCode == null;
    },
    async ready() {
      const response = await receive();
      if (response.type !== 'ready') throw new Error('Fantom session failed to start');
      return response;
    },
    receive,
    write(request) {
      child.stdin.write(JSON.stringify(request) + '\n');
    },
    async send(request) {
      if (busy) throw new Error('A Fantom session request is already active');
      busy = true;
      try {
        this.write(request);
        return await receive();
      } finally {
        busy = false;
      }
    },
    async close(abort = false) {
      child.stdin.end();
      if (abort && this.alive) child.kill();
      const {code, signal} = await closed;
      input.close();
      if (code !== 0 && !abort) {
        throw processError ?? new Error(`Fantom session exited with ${signal ?? code}`);
      }
    },
  };
}

exports.spawnSession = (directory, fixture, env) => spawnTransport(['--session', directory, fixture], env);
exports.spawnPool = (workers, directory, fixture, env) =>
  spawnTransport(['--pool', String(workers), directory, fixture], env);

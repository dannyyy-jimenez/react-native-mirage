exports.record = function record(phase, action) {
  const start = performance.now();
  const result = action();
  const durationMs = performance.now() - start;
  console.log('MIRAGE_BENCHMARK ' + JSON.stringify({phase, durationMs}));
  return result;
};

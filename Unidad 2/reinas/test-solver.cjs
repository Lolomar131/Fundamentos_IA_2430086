const assert = require('node:assert/strict');
const { solve } = require('./solver.js');
const safe = (v, row, col) => v.slice(0, row).every((c, r) => c !== col && Math.abs(c - col) !== row - r);
for (let n = 1; n <= 14; n++) {
  let previous = Array(n).fill(-1), outcome, events = 0;
  for (const e of solve(n)) {
    events++; assert.equal(e.vector.length, n);
    if (e.type === 'try') {
      assert.deepEqual(e.vector, previous);
      const expected = [];
      for (let r = 0; r < e.row; r++) if (previous[r] === e.col || Math.abs(previous[r] - e.col) === e.row - r) expected.push(r);
      assert.deepEqual(e.conflicts, expected);
    }
    if (e.type === 'place') {
      assert(safe(previous, e.row, e.col));
      const expected = [...previous]; expected[e.row] = e.col;
      assert.deepEqual(e.vector, expected);
    }
    if (e.type === 'remove') {
      assert.equal(previous[e.row], e.col);
      const expected = [...previous]; expected[e.row] = -1;
      assert.deepEqual(e.vector, expected);
    }
    for (let row = 0; row < n; row++) if (e.vector[row] >= 0) assert(safe(e.vector, row, e.vector[row]));
    previous = e.vector; outcome = e;
  }
  assert.equal(outcome.type, n === 2 || n === 3 ? 'exhausted' : 'solution');
  if (outcome.type === 'solution') assert(outcome.vector.every(v => v >= 0 && v < n));
  else assert(outcome.vector.every(v => v === -1));
  console.log(`N=${n}: ${outcome.type}, ${events} eventos correctos`);
}
for (const invalid of [0, 15, -1, 3.5, NaN, '8']) assert.throws(() => solve(invalid).next(), RangeError);
console.log('Todas las comprobaciones pasaron.');

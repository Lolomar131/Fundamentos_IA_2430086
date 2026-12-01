/* x[fila] = columna (índices internos desde 0). Un -1 es una fila vacía. */
(function (root) {
  function* solve(n) {
    if (!Number.isInteger(n) || n < 1 || n > 14) throw new RangeError('El tamaño debe estar entre 1 y 14.');
    const vector = Array(n).fill(-1);
    function* visit(row) {
      if (row === n) { yield { type: 'solution', vector: [...vector] }; return true; }
      for (let col = 0; col < n; col++) {
        const conflicts = [];
        for (let r = 0; r < row; r++) {
          if (vector[r] === col || Math.abs(vector[r] - col) === row - r) conflicts.push(r);
        }
        yield { type: 'try', row, col, conflicts, vector: [...vector] };
        if (conflicts.length) continue;
        vector[row] = col;
        yield { type: 'place', row, col, vector: [...vector] };
        if (yield* visit(row + 1)) return true;
        vector[row] = -1;
        yield { type: 'remove', row, col, vector: [...vector] };
      }
      return false;
    }
    if (!(yield* visit(0))) yield { type: 'exhausted', vector: [...vector] };
  }
  root.QueensSolver = { solve };
  if (typeof module !== 'undefined') module.exports = { solve };
})(globalThis);

'use strict';
const $ = id => document.getElementById(id);
let n = 8, iterator, current, running = false, finished = false, fast = false;
let attempts = 0, backs = 0, lastTime = 0, generation = 0;
const delays = [1000, 550, 220, 60, 0];
const names = ['Muy lenta', 'Lenta', 'Normal', 'Rápida', 'Máxima'];
function draw() {
  const board = $('board');
  board.style.setProperty('--n', n);
  const cells = [];
  const vector = current.vector;
  for (let row = 0; row < n; row++) for (let col = 0; col < n; col++) {
    const cell = document.createElement('div');
    cell.className = 'square' + ((row + col) % 2 ? ' dark' : '');
    const occupied = vector[row] === col;
    const trial = current.type === 'try' && current.row === row && current.col === col;
    const conflict = current.type === 'try' && current.conflicts.length &&
      (trial || (current.conflicts.includes(row) && occupied));
    if (occupied) cell.classList.add('occupied');
    if (trial) cell.classList.add('candidate');
    if (conflict) cell.classList.add('conflicting');
    if (occupied && current.type === 'solution') cell.classList.add('solved');
    if (occupied || trial) cell.textContent = '♛';
    if (col === 0 || row === n - 1) {
      const coord = document.createElement('span'); coord.className = 'coord';
      coord.textContent = col === 0 ? row + 1 : col + 1; cell.append(coord);
    }
    cells.push(cell);
  }
  board.replaceChildren(...cells);
  board.setAttribute('aria-label', `Tablero ${n} por ${n}. Columnas por fila: ${vector.map(v => v < 0 ? 'vacía' : v + 1).join(', ')}.`);
  $('vector').replaceChildren(...vector.map((col, row) => {
    const item = document.createElement('div'); item.className = 'vector-item';
    const value = document.createElement('span'); value.className = 'vector-value' + (col >= 0 ? ' filled' : '');
    value.textContent = col >= 0 ? col + 1 : '—';
    const index = document.createElement('span'); index.className = 'vector-index'; index.textContent = `f${row + 1}`;
    item.append(value, index); return item;
  }));
  $('queens').textContent = `${vector.filter(v => v >= 0).length} / ${n}`;
  $('attempts').textContent = attempts.toLocaleString('es-MX');
  $('backs').textContent = backs.toLocaleString('es-MX');
  let message = 'Todo comienza con la primera reina. Pulsa Iniciar o Paso.';
  if (current.type === 'try') message = current.conflicts.length
    ? `Fila ${current.row + 1}, columna ${current.col + 1}: conflicto con ${current.conflicts.length > 1 ? 'las filas' : 'la fila'} ${current.conflicts.map(r => r + 1).join(', ')}. Esta posición se descarta.`
    : `Fila ${current.row + 1}, columna ${current.col + 1}: posición segura. El siguiente paso coloca la reina.`;
  if (current.type === 'place') message = `Reina colocada en fila ${current.row + 1}, columna ${current.col + 1}. Avanzamos a la siguiente fila.`;
  if (current.type === 'remove') message = `Retroceso: retiramos la reina de la fila ${current.row + 1}, columna ${current.col + 1}, para probar otra posición.`;
  if (current.type === 'solution') message = `¡Solución encontrada! Las ${n} reinas están colocadas sin compartir filas, columnas ni diagonales.`;
  if (current.type === 'exhausted') message = `Búsqueda completa: no existe una solución para un tablero de ${n} × ${n}. Prueba otro tamaño.`;
  $('message').textContent = message;
  $('badge').textContent = finished ? (current.type === 'solution' ? 'Solución encontrada' : 'Sin solución') : fast ? 'Buscando solución…' : running ? 'Explorando…' : current.type === 'ready' ? 'Listo para explorar' : 'En pausa';
  $('play').textContent = running ? 'Ⅱ Pausar' : current.type === 'ready' ? '▶ Iniciar' : '▶ Continuar';
  $('play').disabled = finished || fast;
  $('step').disabled = finished || fast;
  $('finish').disabled = finished || fast;
}
function advance() {
  if (finished) return;
  const next = iterator.next();
  if (next.done) { finished = true; running = false; return; }
  current = next.value;
  if (current.type === 'try') attempts++;
  if (current.type === 'remove') backs++;
  if (current.type === 'solution' || current.type === 'exhausted') { finished = true; running = false; fast = false; }
}
function reset() {
  generation++; running = false; finished = false; fast = false;
  attempts = 0; backs = 0; lastTime = 0;
  n = Number($('size').value); iterator = QueensSolver.solve(n);
  current = { type: 'ready', vector: Array(n).fill(-1) };
  $('size-label').textContent = `${n} × ${n}`;
  $('board-title').textContent = `Tablero ${n} × ${n}`;
  draw();
}
function frame(time) {
  if (running && !fast && time - lastTime >= delays[Number($('speed').value) - 1]) {
    const batch = Number($('speed').value) === 5 ? 40 : 1;
    for (let i = 0; i < batch && !finished; i++) advance();
    lastTime = time; draw();
  }
  requestAnimationFrame(frame);
}
$('play').addEventListener('click', () => { running = !running; lastTime = 0; draw(); });
$('step').addEventListener('click', () => { running = false; advance(); draw(); });
$('reset').addEventListener('click', reset);
$('size').addEventListener('input', reset);
$('speed').addEventListener('input', () => { $('speed-label').textContent = names[Number($('speed').value) - 1]; });
$('finish').addEventListener('click', () => {
  running = false; fast = true; const token = generation; draw();
  function chunk() {
    if (token !== generation) return;
    for (let i = 0; i < 2000 && !finished; i++) advance();
    draw();
    if (!finished) setTimeout(chunk, 0);
  }
  setTimeout(chunk, 0);
});
reset(); requestAnimationFrame(frame);

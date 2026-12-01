"""Interfaz PyQt6: edición, arrastrar y soltar, exploración y recorrido."""
import sys
import os
import math
from copy import deepcopy
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal, QMimeData, QRectF, QPointF
from PyQt6.QtGui import QColor, QPainter, QPen, QDrag, QFont, QPolygonF
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QComboBox, QSlider, QMessageBox, QFrame, QDialog,
    QLineEdit, QFormLayout, QDialogButtonBox, QScrollArea)
from search import Board, mission
from configuration import load_environment, validate_llm, friendly_error


STYLE = """
QMainWindow, QDialog { background: #eff3fb; }
QWidget { color: #202d4b; font-family: 'DejaVu Sans'; font-size: 12px; }
QLabel { background: transparent; }
QLabel#brand { font-size: 28px; font-weight: 800; letter-spacing: -2px; }
QLabel#heading { font-size: 26px; font-weight: 700; letter-spacing: -1px; }
QLabel#section { font-size: 18px; font-weight: 700; }
QLabel#badge { background: #e0e7ff; color: #4338ca; border-radius: 6px; padding: 12px 18px; font-size: 10px; font-weight: 700; }
QFrame#card { background: #ffffff; border: 1px solid #d8e0ee; border-radius: 8px; }
QLabel#caption { color: #566783; font-size: 10px; font-weight: 700; margin-top: 8px; margin-bottom: 4px; }
QLabel#muted { color: #566783; font-size: 11px; }
QLabel#phase { background: #eef2ff; border-radius: 7px; padding: 10px; }
QScrollArea#sidebarScroll { background: transparent; }
QLabel#stat { font-size: 27px; font-weight: 700; color: #4338ca; }
QComboBox, QLineEdit { background: #f8faff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 10px; }
QComboBox::drop-down { border: 0; width: 22px; }
QComboBox QAbstractItemView { background: #ffffff; color: #202d4b; selection-background-color: #dbeafe; selection-color: #202d4b; }
QPushButton { background: #e7edfb; border: 1px solid #cbd5e1; border-radius: 9px; padding: 11px 17px; font-weight: 600; }
QPushButton:hover { background: #dbe4ff; border-color: #a5b4fc; }
QPushButton:pressed { background: #c7d2fe; }
QPushButton#primary { background: #4338ca; color: #ffffff; border: 0; padding: 14px 25px; }
QPushButton#primary:hover { background: #3730a3; }
QPushButton:disabled, QComboBox:disabled { color: #71809a; background: #f1f5f9; border-color: #e2e8f0; }
QSlider::groove:horizontal { background: #dbe3f4; height: 6px; border-radius: 3px; }
QSlider::handle:horizontal { background: #6366f1; width: 16px; margin: -5px 0; border-radius: 8px; }
QToolTip { background: #4338ca; color: white; padding: 5px; }
"""

class Worker(QThread):
    done = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, board, algorithm, crew):
        super().__init__()
        self.board, self.algorithm, self.crew = board, algorithm, crew

    def run(self):
        try:
            if self.crew:
                from crew_agents import run_crew
                result = run_crew(self.board, self.algorithm)
            else:
                result = mission(self.board, self.algorithm)
            self.done.emit(result)
        except Exception as exc:
            self.failed.emit(friendly_error(exc))

class Grid(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.setMinimumSize(640, 480)
        self.setAcceptDrops(True)

    def geometry_info(self):
        b = self.window.board
        size = min(self.width() / b.cols, self.height() / b.rows)
        return size, (self.width() - size*b.cols)/2, (self.height()-size*b.rows)/2

    def cell(self, pos):
        size, x, y = self.geometry_info()
        cell = (int((pos.y()-y)//size), int((pos.x()-x)//size))
        b = self.window.board
        return cell if 0 <= cell[0] < b.rows and 0 <= cell[1] < b.cols else None

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, b = self.window, self.window.board
        size, ox, oy = self.geometry_info()
        for r in range(b.rows):
            for c in range(b.cols):
                cell = (r, c)
                color = '#f1f5ff' if (r+c) % 2 == 0 else '#e5eafb'
                if cell in w.visited: color = '#bae6fd'
                if cell in w.path: color = '#c4b5fd'
                if cell == b.start: color = '#ddd6fe'
                if cell == b.food and not w.collected: color = '#fde1b4'
                if cell == b.goal: color = '#bfdbfe'
                x, y = ox+c*size, oy+r*size
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(color))
                p.drawRoundedRect(QRectF(x+2, y+2, size-4, size-4), 7, 7)
                p.save(); p.translate(x+size/2, y+size/2); p.scale(size/48, size/48)
                if cell in b.walls:
                    p.setBrush(QColor('#829080'))
                    p.drawRoundedRect(QRectF(-18, -16, 36, 33), 9, 9)
                    p.setBrush(QColor('#a8b19b'))
                    p.drawRoundedRect(QRectF(-15, -15, 29, 23), 8, 8)
                    p.setPen(QPen(QColor('#c3c9b5'), 2))
                    p.drawLine(-10, -8, -1, -11)
                if cell == b.start:
                    p.setPen(QPen(QColor('#7b995d'), 1.5, Qt.PenStyle.DashLine))
                    p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(QRectF(-16,-16,32,32))
                if cell == b.food and not w.collected:
                    p.setPen(QPen(QColor('#568459'), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                    p.drawLine(0,-8,-5,-16); p.drawLine(0,-8,5,-18)
                    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#ed9052'))
                    p.drawPolygon(QPolygonF([QPointF(-10,-8),QPointF(10,-8),QPointF(1,17)]))
                    p.setPen(QPen(QColor('#ca6c37'),1.5)); p.drawLine(-6,-1,0,0); p.drawLine(-2,6,3,7)
                if cell == b.goal:
                    p.setPen(QPen(QColor('#356052'), 2.5)); p.drawLine(-7,-16,-7,16)
                    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#2563eb'))
                    p.drawPolygon(QPolygonF([QPointF(-6,-16),QPointF(13,-10),QPointF(-6,-3)]))
                    p.setBrush(QColor('#729b80')); p.drawEllipse(QRectF(-13,14,14,4))
                if cell == w.ant:
                    p.setPen(QPen(QColor('#3d332c'), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                    for dy in (-6,0,6):
                        for side in (-1,1):
                            p.drawPolyline(QPolygonF([QPointF(0,dy),QPointF(side*9,dy-3),QPointF(side*15,dy+3)]))
                    p.drawLine(-3,-11,-8,-18); p.drawLine(3,-11,8,-18)
                    p.setBrush(QColor('#59463a')); p.setPen(Qt.PenStyle.NoPen)
                    p.drawEllipse(QRectF(-6,4,12,15)); p.drawEllipse(QRectF(-4,-5,8,12))
                    p.setBrush(QColor('#3d332c')); p.drawEllipse(QRectF(-7,-16,14,13))
                    p.setBrush(QColor('#fff7de')); p.drawEllipse(QRectF(-4,-13,2.4,2.4)); p.drawEllipse(QRectF(2,-13,2.4,2.4))
                p.restore()
        p.end()

    def mousePressEvent(self, event):
        w = self.window
        if w.busy: return
        cell = self.cell(event.position())
        if cell is None: return
        if cell == w.ant and event.button() == Qt.MouseButton.LeftButton:
            drag = QDrag(self)
            mime = QMimeData(); mime.setData('application/x-hormiga', b'ant'); drag.setMimeData(mime)
            drag.exec(Qt.DropAction.MoveAction)
            return
        if event.button() == Qt.MouseButton.RightButton:
            w.board.walls.discard(cell)
        elif w.tool.currentIndex() == 0:
            if cell not in (w.board.start, w.board.food, w.board.goal):
                if cell in w.board.walls: w.board.walls.remove(cell)
                else: w.board.walls.add(cell)
        else:
            attr = ['walls', 'food', 'goal', 'start'][w.tool.currentIndex()]
            others = [getattr(w.board, a) for a in ('start', 'food', 'goal') if a != attr]
            if cell in others or cell in w.board.walls: return
            setattr(w.board, attr, cell)
        w.clear_visual()

    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat('application/x-hormiga') and not self.window.busy:
            event.acceptProposedAction()

    def dropEvent(self, event):
        w = self.window
        cell = self.cell(event.position())
        if w.busy or cell is None or cell in w.board.walls or cell in (w.board.food, w.board.goal): return
        w.board.start = cell
        w.clear_visual()
        event.acceptProposedAction()

class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        load_environment()
        self.setWindowTitle('Misión Hormiga | 2430086')
        self.resize(1260, 880)
        self.setMinimumSize(1080, 800)
        self.board = Board(walls={(r, 4) for r in range(2, 10) if r != 6} | {(8,c) for c in range(7,13) if c != 10})
        self.busy = False
        self.worker = None
        self.timer = QTimer(self); self.timer.timeout.connect(self.step)
        root = QWidget(); self.setCentralWidget(root)
        layout = QVBoxLayout(root); layout.setContentsMargins(30,24,30,20); layout.setSpacing(18)
        header = QHBoxLayout()
        brand = QLabel('misión hormiga<span style="color:#6366f1">.</span>'); brand.setObjectName('brand')
        header.addWidget(brand); header.addStretch()
        header.addWidget(QLabel('Jose Oswaldo Tienda Mendoza  /  2430086'))
        layout.addLayout(header)
        intro = QHBoxLayout()
        text = QVBoxLayout(); text.setSpacing(6)
        heading = QLabel('Encuentra alimento. Traza la ruta.'); heading.setObjectName('heading')
        text.addWidget(heading); text.addWidget(QLabel('Diseña un mundo, elige una búsqueda y sigue el viaje de tu hormiga.'))
        intro.addLayout(text); intro.addStretch()
        self.badge = QLabel('●  LISTO PARA EXPLORAR'); self.badge.setObjectName('badge'); intro.addWidget(self.badge)
        layout.addLayout(intro)
        body = QHBoxLayout(); body.setSpacing(20); layout.addLayout(body,1)
        canvas = QFrame(); canvas.setObjectName('card'); cl = QVBoxLayout(canvas); cl.setContentsMargins(18,16,18,16)
        top = QHBoxLayout(); label = QLabel('Mapa de exploración'); label.setObjectName('section'); top.addWidget(label)
        top.addStretch(); top.addWidget(QLabel('12 × 16  /  192 CELDAS')); cl.addLayout(top)
        self.grid = Grid(self); cl.addWidget(self.grid,1)
        legend = QLabel('● Inicio    <font color="#cf7e45">● Alimento</font>    <font color="#2563eb">● Meta</font>    <font color="#0284c7">● Exploradas</font>    <font color="#8b5cf6">● Ruta</font>')
        legend.setAlignment(Qt.AlignmentFlag.AlignCenter); cl.addWidget(legend)
        note = QLabel('Arrastra la hormiga · Clic para colocar · Clic derecho para borrar'); note.setObjectName('muted')
        note.setAlignment(Qt.AlignmentFlag.AlignCenter); cl.addWidget(note)
        body.addWidget(canvas,1)
        side = QFrame(); side.setObjectName('card'); side.setFixedWidth(292)
        sl = QVBoxLayout(side); sl.setContentsMargins(22,20,22,20); sl.setSpacing(7)
        def caption(text):
            label = QLabel(text); label.setObjectName('caption'); sl.addWidget(label)
        caption('01  CONFIGURA TU EXPLORACIÓN')
        self.algorithm = QComboBox(); self.algorithm.addItems(['Anchura · BFS', 'Profundidad · DFS'])
        sl.addWidget(QLabel('Algoritmo')); sl.addWidget(self.algorithm)
        self.explainer = QLabel(); self.explainer.setWordWrap(True); self.explainer.setObjectName('muted'); sl.addWidget(self.explainer)
        self.algorithm.currentIndexChanged.connect(self.algorithm_hint); self.algorithm_hint()
        self.mode = QComboBox(); self.mode.addItems(['Local · sin API', 'CrewAI · agentes con LLM'])
        sl.addWidget(QLabel('Motor de búsqueda')); sl.addWidget(self.mode)
        self.config_button = QPushButton('Configurar LLM  ↗'); self.config_button.clicked.connect(self.configure_llm); sl.addWidget(self.config_button)
        caption('02  DISEÑA EL TERRENO')
        self.tool = QComboBox(); self.tool.addItems(['Roca / obstáculo', 'Zanahoria / alimento', 'Bandera / meta', 'Hormiga / inicio']); sl.addWidget(self.tool)
        self.clear_button = QPushButton('Limpiar obstáculos'); self.clear_button.clicked.connect(self.clear_walls); sl.addWidget(self.clear_button)
        caption('03  SIGUE LA MISIÓN')
        self.phase_food = QLabel('01   Encontrar alimento'); self.phase_food.setObjectName('phase'); sl.addWidget(self.phase_food)
        self.phase_goal = QLabel('02   Llegar a la meta'); self.phase_goal.setObjectName('phase'); sl.addWidget(self.phase_goal)
        stats = QHBoxLayout()
        self.explored_stat = QLabel('0'); self.frontier_stat = QLabel('0'); self.moves_stat = QLabel('0')
        for value, label in [(self.explored_stat,'Exploradas'),(self.frontier_stat,'Frontera'),(self.moves_stat,'Pasos')]:
            col = QVBoxLayout(); value.setMinimumHeight(38); value.setObjectName('stat'); col.addWidget(value); col.addWidget(QLabel(label)); stats.addLayout(col)
        sl.addLayout(stats); sl.addStretch()
        sl.addWidget(QLabel('Ritmo de la animación'))
        self.speed = QSlider(Qt.Orientation.Horizontal); self.speed.setRange(20,500); self.speed.setValue(80)
        self.speed.valueChanged.connect(lambda value: self.timer.setInterval(value)); sl.addWidget(self.speed)
        speedlabels = QHBoxLayout(); speedlabels.addWidget(QLabel('Rápido')); speedlabels.addStretch(); speedlabels.addWidget(QLabel('Pausado')); sl.addLayout(speedlabels)
        scroll = QScrollArea(); scroll.setObjectName('sidebarScroll'); scroll.setWidget(side)
        scroll.setWidgetResizable(True); scroll.setFixedWidth(294); scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body.insertWidget(0, scroll)
        controls = QHBoxLayout(); controls.setSpacing(10)
        self.run_button = QPushButton('▶   Iniciar exploración'); self.run_button.setObjectName('primary'); self.run_button.clicked.connect(self.start)
        self.pause_button = QPushButton('Pausar'); self.pause_button.clicked.connect(self.pause); self.pause_button.setEnabled(False)
        self.step_button = QPushButton('Paso →'); self.step_button.clicked.connect(self.step); self.step_button.setEnabled(False)
        self.reset_button = QPushButton('↺  Reiniciar'); self.reset_button.clicked.connect(self.reset)
        for button in (self.run_button,self.pause_button,self.step_button,self.reset_button): controls.addWidget(button)
        controls.addStretch(); self.status = QLabel(); self.status.setWordWrap(True); self.status.setMaximumWidth(540); controls.addWidget(self.status,1)
        layout.addLayout(controls)
        self.setStyleSheet(STYLE)
        self.clear_visual()

    def algorithm_hint(self):
        self.explainer.setText('Explora por niveles usando una cola. Encuentra la ruta más corta.' if self.algorithm.currentIndex() == 0 else 'Explora una rama a la vez usando una pila. La ruta puede ser más larga.')

    def configure_llm(self):
        dialog = QDialog(self); dialog.setWindowTitle('Configurar LLM'); dialog.setMinimumWidth(460)
        form = QFormLayout(dialog); form.setSpacing(16)
        description = QLabel('Conecta los agentes de CrewAI con OpenAI.\nLa clave se utiliza solo durante esta sesión.'); description.setWordWrap(True); form.addRow(description)
        key = QLineEdit(os.getenv('OPENAI_API_KEY','')); key.setEchoMode(QLineEdit.EchoMode.Password); key.setPlaceholderText('Introduce tu clave de API')
        model = QLineEdit(os.getenv('CREWAI_MODEL','openai/gpt-4o-mini'))
        form.addRow('Clave de API',key); form.addRow('Modelo',model)
        note = QLabel('Requiere conexión y saldo del proveedor. También puedes\nconfigurar OPENAI_API_KEY y CREWAI_MODEL en un archivo .env.'); note.setWordWrap(True); form.addRow(note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText('Usar en esta sesión')
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Cancelar')
        def apply():
            if not key.text().strip() or not model.text().strip().startswith('openai/'):
                QMessageBox.information(dialog,'Revisa la configuración','Introduce una clave y un modelo con formato openai/nombre-del-modelo.'); return
            os.environ['OPENAI_API_KEY'] = key.text().strip(); os.environ['CREWAI_MODEL'] = model.text().strip(); dialog.accept()
        buttons.accepted.connect(apply); buttons.rejected.connect(dialog.reject); form.addRow(buttons)
        return dialog.exec() == QDialog.DialogCode.Accepted

    def clear_visual(self):
        self.visited, self.path = set(), set()
        self.ant, self.collected = self.board.start, False
        self.events = iter(())
        self.status.setText('Diseña el tablero y selecciona un algoritmo. BFS usa cola; DFS usa pila.')
        self.moves = 0
        for label in (self.explored_stat, self.frontier_stat, self.moves_stat): label.setText('0')
        self.phase_food.setText('01   Encontrar alimento'); self.phase_goal.setText('02   Llegar a la meta')
        self.badge.setText('●  LISTO PARA EXPLORAR')
        self.grid.update()

    def lock(self, busy):
        self.busy = busy
        for widget in [self.run_button, self.algorithm, self.mode, self.tool, self.clear_button, self.config_button]: widget.setEnabled(not busy)

    def start(self):
        if self.worker and self.worker.isRunning(): return
        if self.mode.currentIndex():
            try: validate_llm()
            except ValueError:
                if not self.configure_llm(): return
        self.clear_visual(); self.lock(True)
        self.reset_button.setEnabled(False)
        self.status.setText('Calculando con CrewAI…' if self.mode.currentIndex() else 'Calculando búsqueda…')
        self.badge.setText('●  PREPARANDO MISIÓN')
        self.worker = Worker(deepcopy(self.board), ['BFS', 'DFS'][self.algorithm.currentIndex()], bool(self.mode.currentIndex()))
        self.worker.done.connect(self.ready); self.worker.failed.connect(self.error)
        self.worker.start()

    def ready(self, results):
        events = []
        for i, result in enumerate(results):
            events.append(('phase', i))
            events.extend(('visit', (cell, n+1, result.frontier[n])) for n, cell in enumerate(result.visited))
            events.extend(('move', cell) for cell in result.path)
            if not result.path:
                events.append(('failure', 'No existe camino al alimento.' if i == 0 else 'Alimento recogido, pero no existe camino a la meta.'))
                break
            events.append(('collected' if i == 0 else 'success', len(result.path)-1))
        self.events = iter(events)
        self.badge.setText('●  EXPLORACIÓN EN CURSO')
        self.reset_button.setEnabled(True)
        self.pause_button.setEnabled(True); self.pause_button.setText('Pausar')
        self.step_button.setEnabled(False)
        self.timer.start(self.speed.value())

    def step(self):
        try: kind, data = next(self.events)
        except StopIteration:
            self.timer.stop(); self.lock(False)
            self.pause_button.setEnabled(False); self.step_button.setEnabled(False)
            return
        if kind == 'phase':
            self.visited.clear(); self.path.clear()
            self.phase = 'alimento' if data == 0 else 'meta'
            (self.phase_food if data == 0 else self.phase_goal).setText('●   Buscando ' + self.phase)
            self.status.setText(f'Explorando hacia {self.phase}…')
        elif kind == 'visit':
            cell, count, frontier = data; self.visited.add(cell)
            self.explored_stat.setText(str(count)); self.frontier_stat.setText(str(frontier))
            self.status.setText(f'Buscando {self.phase} | Exploradas: {count} | Frontera: {frontier} | Celda: {cell}')
        elif kind == 'move':
            if self.ant != data: self.moves += 1
            self.ant = data; self.path.add(data); self.moves_stat.setText(str(self.moves))
        elif kind == 'collected':
            self.phase_food.setText('✓   Alimento recogido')
            self.collected = True; self.status.setText(f'Alimento recogido en {data} movimientos. Ahora buscará la meta.')
        elif kind == 'success':
            self.phase_goal.setText('✓   Meta alcanzada'); self.badge.setText('●  MISIÓN COMPLETADA')
            self.status.setText(f'¡Meta alcanzada después del alimento! Segundo tramo: {data} movimientos.')
        elif kind == 'failure':
            self.badge.setText('●  DESTINO INACCESIBLE'); self.status.setText(data)
        self.grid.update()

    def pause(self):
        if self.timer.isActive():
            self.timer.stop(); self.pause_button.setText('Continuar'); self.step_button.setEnabled(True)
        else:
            self.timer.start(self.speed.value()); self.pause_button.setText('Pausar'); self.step_button.setEnabled(False)

    def reset(self):
        self.timer.stop(); self.lock(False); self.clear_visual()
        self.pause_button.setEnabled(False); self.step_button.setEnabled(False)

    def clear_walls(self):
        self.board.walls.clear(); self.clear_visual()

    def error(self, message):
        self.lock(False); self.reset_button.setEnabled(True)
        self.badge.setText('●  REQUIERE ATENCIÓN')
        self.status.setText('Error del motor. Revisa dependencias y configuración de API.')
        QMessageBox.warning(self, 'No se pudo realizar la búsqueda', message)

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            QMessageBox.information(self, 'Agentes trabajando', 'Espera a que termine la consulta antes de cerrar.')
            event.ignore()
        else: event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setFont(QFont('DejaVu Sans', 10))
    window = Window(); window.show()
    sys.exit(app.exec())

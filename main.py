"""Uruchom: python main.py. Interfejs Qt, bez obliczeń fizycznych."""
import sys
from pathlib import Path
import numpy as np
from PySide6.QtCore import Qt, QTimer, QRectF, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QFont, QShortcut, QKeySequence
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton,
                               QVBoxLayout, QHBoxLayout, QFrame, QSlider)
from symulacja import Symulacja
from geometria_ui import Panel, miekki_prostokat


class Zbiornik(QWidget):
    klik = Signal(float, float)

    def __init__(self, model):
        super().__init__()
        self.model = model
        self.setMinimumSize(450, 340)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setAccessibleName('Zbiornik fal. Kliknij, aby dodać impuls.')
        self.siatka = False
        self.pole = QRectF()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        ratio = (self.model.u.shape[1]-1)/(self.model.u.shape[0]-1)
        w = min(self.width()-4, (self.height()-4)*ratio)
        h = w/ratio
        self.pole = QRectF((self.width()-w)/2, (self.height()-h)/2, w, h)
        # Stała skala kolorów: porównywalna amplituda między klatkami.
        v = np.tanh(self.model.u/0.009)[..., None]
        neutral = np.array([205, 208, 206])
        high, low = np.array([255, 255, 255]), np.array([28, 32, 30])
        rgb = np.ascontiguousarray(np.where(v >= 0, neutral+(high-neutral)*v,
                                             neutral+(low-neutral)*(-v)).astype(np.uint8))
        image = QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.strides[0], QImage.Format.Format_RGB888)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        obrys = miekki_prostokat(self.pole)
        p.save()
        p.setClipPath(obrys)
        p.drawImage(self.pole, image)
        if self.siatka:
            p.setPen(QPen(QColor(30, 34, 32, 25), 1))
            for i in range(1, 11):
                x = self.pole.left()+w*i/11
                p.drawLine(int(x), int(self.pole.top()), int(x), int(self.pole.bottom()))
            for i in range(1, 8):
                y = self.pole.top()+h*i/8
                p.drawLine(int(self.pole.left()), int(y), int(self.pole.right()), int(y))
        p.restore()
        p.setPen(QPen(QColor('#d1d6d3'), 1))
        p.drawPath(obrys)
        p.setPen(QColor('#4e5651'))
        p.setFont(QFont('Segoe UI', 10))
        p.drawText(self.pole.adjusted(18, 14, -18, -14), Qt.AlignmentFlag.AlignTop,
                   'WIDOK Z GÓRY  /  8,8 × 6,0 m')
        if not np.any(self.model.u):
            p.setPen(QColor('#343b36'))
            p.setFont(QFont('Segoe UI', 17))
            p.drawText(self.pole, Qt.AlignmentFlag.AlignCenter, 'Kliknij na wodę, aby wywołać falę')
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and miekki_prostokat(self.pole).contains(event.position()):
            x = (event.position().x()-self.pole.left())/self.pole.width()*8.8
            y = (event.position().y()-self.pole.top())/self.pole.height()*6
            self.klik.emit(x, y)


def etykieta(tekst, nazwa=None):
    label = QLabel(tekst)
    if nazwa:
        label.setObjectName(nazwa)
    label.setWordWrap(True)
    return label


class Okno(QWidget):
    def __init__(self):
        super().__init__()
        self.model = Symulacja()
        self.pauza = False
        self.setWindowTitle('Fale • Laboratorium falowe')
        self.resize(1200, 790)
        self.setMinimumSize(980, 710)
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 24, 32, 22)
        root.setSpacing(12)
        root.addWidget(etykieta('LABORATORIUM FALOWE     /     EKSPERYMENT 01', 'brand'))
        root.addWidget(etykieta('Od jednego impulsu.', 'title'))
        root.addWidget(etykieta('Dotknij powierzchni. Obserwuj rozchodzenie się fali i zachowanie na brzegach.', 'muted'))
        body = QHBoxLayout()
        body.setSpacing(24)
        root.addLayout(body, 1)
        left = QVBoxLayout()
        body.addLayout(left, 1)
        self.zbiornik = Zbiornik(self.model)
        self.zbiornik.klik.connect(self.impuls)
        left.addWidget(self.zbiornik, 1)
        left.addWidget(etykieta('Ciemny: dolina     /     Szary: równowaga     /     Jasny: grzbiet', 'muted'))
        bar = QHBoxLayout()
        left.addLayout(bar)
        self.play = QPushButton('Wstrzymaj')
        self.play.setObjectName('primary')
        self.play.clicked.connect(self.przelacz)
        bar.addWidget(self.play)
        clear = QPushButton('Wyczyść')
        clear.clicked.connect(self.wyczysc)
        bar.addWidget(clear)
        self.status = etykieta('', 'muted')
        bar.addWidget(self.status, 1)
        panel = Panel()
        panel.setObjectName('panel')
        panel.setFixedWidth(280)
        body.addWidget(panel)
        controls = QVBoxLayout(panel)
        controls.setContentsMargins(22, 24, 22, 24)
        controls.setSpacing(10)
        controls.addWidget(etykieta('01   BRZEGI ZBIORNIKA', 'section'))
        self.absorb = QPushButton('Pochłanianie')
        self.reflect = QPushButton('Odbijanie')
        for button, value in [(self.absorb, True), (self.reflect, False)]:
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, v=value: self.brzegi(v))
            controls.addWidget(button)
        self.opis = etykieta('', 'muted')
        controls.addWidget(self.opis)
        controls.addSpacing(12)
        controls.addWidget(etykieta('02   IMPULS', 'section'))
        self.amplituda = etykieta('Amplituda: 2,0 cm')
        controls.addWidget(self.amplituda)
        self.suwak = QSlider(Qt.Orientation.Horizontal)
        self.suwak.setRange(5, 40)
        self.suwak.setValue(20)
        self.suwak.setAccessibleName('Amplituda impulsu w milimetrach')
        self.suwak.valueChanged.connect(lambda v: self.amplituda.setText(f'Amplituda: {v/10:.1f} cm'.replace('.', ',')))
        controls.addWidget(self.suwak)
        controls.addWidget(etykieta('Zmienia siłę kolejnego impulsu. Kliknięcia można łączyć.', 'muted'))
        center = QPushButton('Impuls na środku')
        center.clicked.connect(lambda: self.impuls(4.4, 3.0))
        controls.addWidget(center)
        controls.addSpacing(12)
        controls.addWidget(etykieta('03   WIDOK', 'section'))
        grid = QPushButton('Siatka pomocnicza')
        grid.setCheckable(True)
        grid.toggled.connect(self.siatka)
        controls.addWidget(grid)
        controls.addStretch()
        controls.addWidget(etykieta('SPACJA   pauza / wznowienie\nR   wyczyść zbiornik\nENTER   impuls na środku', 'muted'))
        root.addWidget(etykieta('MODEL LINIOWY 2D     •     Prędkość fali 1,5 m/s     •     Kolor oznacza wychylenie powierzchni', 'muted'))
        for key, action in [('Space', self.przelacz), ('R', self.wyczysc), ('Return', lambda: self.impuls(4.4, 3))]:
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(action)
        self.brzegi(True)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(16)
        self.odswiez()

    def brzegi(self, pochlanianie):
        self.model.ustaw_brzegi(pochlanianie)
        self.absorb.setChecked(pochlanianie)
        self.reflect.setChecked(not pochlanianie)
        self.opis.setText('Fala stopniowo wygasa w pasie przy brzegu. Pochłanianie jest przybliżone.' if pochlanianie
                          else 'Fala odbija się od ścian i wraca do wnętrza zbiornika.')

    def impuls(self, x, y):
        self.model.dodaj_impuls(x, y, self.suwak.value()/1000)
        self.odswiez()

    def siatka(self, value):
        self.zbiornik.siatka = value
        self.zbiornik.update()

    def przelacz(self):
        self.pauza = not self.pauza
        self.play.setText('Wznów' if self.pauza else 'Wstrzymaj')
        self.odswiez()

    def wyczysc(self):
        self.model.wyczysc()
        self.odswiez()

    def tick(self):
        if not self.pauza:
            self.model.krok()
        self.odswiez()

    def odswiez(self):
        self.status.setText(f'{"Pauza" if self.pauza else "Symulacja"}   ·   {self.model.czas:.1f} s')
        self.zbiornik.update()


def utworz_aplikacje():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setStyleSheet(Path(__file__).with_name('styl.qss').read_text(encoding='utf-8'))
    return app


if __name__ == '__main__':
    app = utworz_aplikacje()
    window = Okno()
    window.show()
    sys.exit(app.exec())

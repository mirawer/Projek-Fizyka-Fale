"""Uruchom: python main.py. Interfejs Qt, bez obliczeń fizycznych."""
import sys
from time import perf_counter
from pathlib import Path
import numpy as np
from PySide6.QtCore import Qt, QTimer, QRectF, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QFont, QShortcut, QKeySequence
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton,
                               QVBoxLayout, QHBoxLayout, QSlider, QComboBox, QCheckBox, QScrollArea)
from symulacja import Symulacja
from geometria_ui import Panel, Suwak, miekki_prostokat


class Zbiornik(QWidget):
    klik = Signal(float, float)

    def __init__(self, model):
        super().__init__()
        self.model = model
        self.setMinimumSize(450, 340)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setAccessibleName('Zbiornik fal. Kliknij, aby dodać impuls.')
        self.siatka = False
        self.jasnosc = 1.0
        self.pole = QRectF()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        ratio = (self.model.u.shape[1]-1)/(self.model.u.shape[0]-1)
        w = min(self.width()-4, (self.height()-4)*ratio)
        h = w/ratio
        self.pole = QRectF((self.width()-w)/2, (self.height()-h)/2, w, h)
        # Stała skala kolorów: porównywalna amplituda między klatkami.
        v = np.tanh(self.model.u*self.jasnosc/0.009)[..., None]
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
        if self.model.zrodlo is not None:
            sx, sy = self.model.zrodlo
            px, py = self.pole.left()+sx/8.8*w, self.pole.top()+sy/6*h
            p.setPen(QPen(QColor('#202522'), 2))
            p.drawEllipse(QRectF(px-5, py-5, 10, 10))
        if not np.any(self.model.u) and self.model.zrodlo is None:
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
        self.tempo = 1.0
        self.budzet_czasu = 0.0
        self.ostatnia_klatka = perf_counter()
        self.setWindowTitle('Fale • Laboratorium falowe')
        self.resize(1320, 850)
        self.setMinimumSize(960, 620)
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 10)
        root.setSpacing(8)
        body = QHBoxLayout()
        body.setSpacing(14)
        root.addLayout(body, 1)
        self.zbiornik = Zbiornik(self.model)
        self.zbiornik.klik.connect(self.impuls)
        body.addWidget(self.zbiornik, 1)

        panel = Panel()
        panel.setObjectName('panel')
        panel.setFixedWidth(266)
        body.addWidget(panel)
        shell = QVBoxLayout(panel)
        shell.setContentsMargins(14, 18, 14, 18)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        shell.addWidget(scroll)
        content = QWidget()
        content.setObjectName('controls')
        scroll.setWidget(content)
        controls = QVBoxLayout(content)
        controls.setContentsMargins(4, 0, 4, 0)
        controls.setSpacing(7)

        controls.addWidget(etykieta('Źródło', 'section'))
        self.tryb = QComboBox()
        self.tryb.addItems(['Pojedynczy impuls', 'Źródło ciągłe'])
        self.tryb.setAccessibleName('Tryb źródła')
        controls.addWidget(self.tryb)
        controls.addWidget(etykieta('Brzegi zbiornika', 'section'))
        self.wybor_brzegu = QComboBox()
        self.wybor_brzegu.addItems(['Pochłanianie', 'Odbijanie'])
        self.wybor_brzegu.setAccessibleName('Warunek brzegowy')
        self.wybor_brzegu.setToolTip('Pochłanianie wygasza fale w pasie przy brzegach; jest przybliżone.')
        self.wybor_brzegu.currentIndexChanged.connect(lambda i: self.model.ustaw_brzegi(i == 0))
        controls.addWidget(self.wybor_brzegu)
        actions = QHBoxLayout()
        self.play = QPushButton('Wstrzymaj')
        self.play.setObjectName('primary')
        self.play.clicked.connect(self.przelacz)
        self.clear = QPushButton('Wyczyść')
        self.clear.clicked.connect(self.wyczysc)
        actions.addWidget(self.play)
        actions.addWidget(self.clear)
        controls.addLayout(actions)
        center = QPushButton('Źródło na środku')
        center.clicked.connect(lambda: self.impuls(4.4, 3))
        controls.addWidget(center)
        self.grid = QCheckBox('Siatka pomocnicza')
        self.grid.toggled.connect(self.siatka)
        controls.addWidget(self.grid)
        controls.addSpacing(8)

        self.szybkosc, _ = self.dodaj_suwak(controls, 'Tempo symulacji', 25, 300, 100,
            lambda v: f'{v/100:.2f}×', self.ustaw_tempo)
        self.rozdzielczosc, _ = self.dodaj_suwak(controls, 'Rozdzielczość', 0, 3, 1,
            lambda v: ['111 × 76', '221 × 151', '331 × 226', '441 × 301'][v], self.rozdzielczosc_zmieniona)
        self.rozdzielczosc.setTracking(False)
        self.rozdzielczosc.setToolTip('Zmiana siatki czyści fale i zeruje czas. Źródło i inne ustawienia pozostają.')
        self.tlumienie, _ = self.dodaj_suwak(controls, 'Tłumienie', 0, 150, 0,
            lambda v: f'{v/100:.2f} s⁻¹', lambda v: self.model.ustaw_tlumienie(v/100))
        self.czestotliwosc, self.czestotliwosc_etykieta = self.dodaj_suwak(controls, 'Częstotliwość źródła', 3, 25, 12,
            lambda v: f'{v/10:.1f} Hz', lambda v: setattr(self.model, 'czestotliwosc', v/10))
        self.czestotliwosc.setToolTip('Dotyczy źródła ciągłego. Wyższa częstotliwość daje krótsze fale.')
        self.suwak, self.amplituda = self.dodaj_suwak(controls, 'Amplituda', 5, 40, 20,
            lambda v: f'{v/10:.1f} cm', lambda v: setattr(self.model, 'amplituda', v/1000))
        self.jasnosc, _ = self.dodaj_suwak(controls, 'Jasność fal', 25, 300, 100,
            lambda v: f'{v}%', self.ustaw_jasnosc)
        self.jasnosc.setToolTip('Wzmocnienie kontrastu obrazu; nie zmienia fizyki ani amplitudy.')
        controls.addStretch()
        self.status = etykieta('', 'muted')
        controls.addWidget(self.status)
        controls.addWidget(etykieta('Spacja: pauza  ·  R: wyczyść\nEnter: źródło na środku', 'muted'))

        self.instrukcja = etykieta('', 'muted')
        root.addWidget(self.instrukcja)
        root.addWidget(etykieta('Ciemny: dolina  /  szary: równowaga  /  jasny: grzbiet     ·     Zbiornik 8,8 × 6 m     ·     c = 1,5 m/s', 'muted'))
        self.tryb.currentIndexChanged.connect(self.zmien_tryb)
        self.zmien_tryb(0)
        for key, action in [('Space', self.przelacz), ('R', self.wyczysc), ('Return', lambda: self.impuls(4.4, 3))]:
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(action)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(16)
        self.odswiez()

    def dodaj_suwak(self, layout, nazwa, minimum, maksimum, start, format_wartosci, callback):
        label = etykieta('', 'controlLabel')
        layout.addWidget(label)
        slider = Suwak(Qt.Orientation.Horizontal)
        slider.setRange(minimum, maksimum)
        slider.setValue(start)
        slider.setAccessibleName(nazwa)
        def zmiana(value):
            label.setText(f'{nazwa}: {format_wartosci(value)}'.replace('.', ','))
            callback(value)
        slider.valueChanged.connect(zmiana)
        label.setText(f'{nazwa}: {format_wartosci(start)}'.replace('.', ','))
        layout.addWidget(slider)
        return slider, label

    def zmien_tryb(self, index):
        ciagle = index == 1
        self.model.ustaw_zrodlo((4.4, 3) if ciagle else None)
        self.czestotliwosc.setEnabled(ciagle)
        self.czestotliwosc_etykieta.setEnabled(ciagle)
        self.instrukcja.setText('Kliknij na planszę, aby przenieść źródło ciągłe. Częstotliwość zmienia odstępy między falami.' if ciagle
                               else 'Kliknij na planszę, aby wywołać impuls. Obserwuj rozchodzenie się fali i zachowanie na brzegach.')
        self.odswiez()

    def impuls(self, x, y):
        if self.tryb.currentIndex() == 1:
            self.model.ustaw_zrodlo((x, y))
        else:
            self.model.dodaj_impuls(x, y, self.model.amplituda)
        self.odswiez()

    def siatka(self, value):
        self.zbiornik.siatka = value
        self.zbiornik.update()

    def ustaw_jasnosc(self, value):
        self.zbiornik.jasnosc = value/100
        self.zbiornik.update()

    def ustaw_tempo(self, value):
        self.tempo = value/100
        self.budzet_czasu = 0.0
        self.ostatnia_klatka = perf_counter()

    def rozdzielczosc_zmieniona(self, value):
        self.model.ustaw_rozdzielczosc(value)
        self.budzet_czasu = 0.0
        self.ostatnia_klatka = perf_counter()
        self.odswiez()

    def przelacz(self):
        self.pauza = not self.pauza
        self.play.setText('Wznów' if self.pauza else 'Wstrzymaj')
        self.budzet_czasu = 0.0
        self.ostatnia_klatka = perf_counter()
        self.odswiez()

    def wyczysc(self):
        self.model.wyczysc()
        self.budzet_czasu = 0.0
        self.ostatnia_klatka = perf_counter()
        self.odswiez()

    def tick(self):
        teraz = perf_counter()
        uplynelo = min(teraz-self.ostatnia_klatka, 0.1)
        self.ostatnia_klatka = teraz
        self.przesun_czas(uplynelo)
        self.odswiez()

    def przesun_czas(self, sekundy):
        if self.pauza:
            return
        self.budzet_czasu += sekundy*self.tempo
        kroki = min(int((self.budzet_czasu+1e-12)/self.model.dt), 32)
        for _ in range(kroki):
            self.model.krok()
        self.budzet_czasu = min(self.budzet_czasu-kroki*self.model.dt, self.model.dt)

    def odswiez(self):
        self.status.setText(f'{"Pauza" if self.pauza else "Symulacja"}   ·   {self.model.czas:.1f} s')
        self.zbiornik.update()


def utworz_aplikacje():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle('Fusion')
    style = Path(__file__).with_name('styl.qss').read_text(encoding='utf-8')
    style = style.replace('url(chevron.svg)', f'url("{Path(__file__).with_name("chevron.svg").as_posix()}")')
    app.setStyleSheet(style)
    return app


if __name__ == '__main__':
    app = utworz_aplikacje()
    window = Okno()
    window.show()
    if '--smoke-test' in sys.argv:
        window.timer.stop()
        window.impuls(4.4, 3)
        window.model.krok()
        app.processEvents()
        if window.grab().isNull():
            raise RuntimeError('Nie udało się wyrenderować okna EXE.')
        window.close()
        sys.exit(0)
    sys.exit(app.exec())



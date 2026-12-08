"""Uruchom: python main.py. Interfejs Qt, bez obliczeń fizycznych."""
import sys
from time import perf_counter
from pathlib import Path
import numpy as np
from PySide6.QtCore import Qt, QTimer, QRectF, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QFont, QShortcut, QKeySequence
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton,
                               QVBoxLayout, QHBoxLayout, QComboBox, QCheckBox, QScrollArea, QMessageBox, QFileDialog)
from symulacja import Symulacja
from geometria_ui import Panel, Suwak, miekki_prostokat
import doswiadczenia


class Zbiornik(QWidget):
    klik = Signal(float, float)
    wysokosc_planszy = Signal(int)

    def __init__(self, model):
        super().__init__()
        self.model = model
        self.setMinimumSize(450, 340)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setAccessibleName('Zbiornik fal. Kliknij, aby dodać impuls.')
        self.siatka = False
        self.jasnosc = 1.0
        self.mapa_drgan = False
        self.pole = QRectF()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Panel ma wysokość faktycznego obrazu, nie pustego pola wokół niego.
        ratio = 8.8/6
        h = min(self.height()-4, (self.width()-4)/ratio)
        self.wysokosc_planszy.emit(round(h))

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
        if self.mapa_drgan:
            poziom = np.tanh(np.sqrt(self.model.mapa)*self.jasnosc/0.009)[..., None]
            rgb = np.ascontiguousarray((245-215*poziom)*np.ones(3)).astype(np.uint8)
        rgb[self.model.sciany] = [48, 53, 50]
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
        for sx, sy in self.model.punkty_zrodel:
            px, py = self.pole.left()+sx/8.8*w, self.pole.top()+sy/6*h
            p.setPen(QPen(QColor('#202522'), 2))
            p.drawEllipse(QRectF(px-5, py-5, 10, 10))
        if self.model.scena >= 3:
            px = self.pole.left()+0.96/8.8*w
            p.setPen(QPen(QColor('#59645c'), 2, Qt.PenStyle.DashLine))
            p.drawLine(int(px), int(self.pole.top()+30), int(px), int(self.pole.bottom()-15))
        if not np.any(self.model.u) and not self.model.maski:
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
        self.resize(1360, 820)
        self.setMinimumSize(960, 620)
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(8)
        body = QHBoxLayout()
        body.setSpacing(16)
        root.addLayout(body, 1)
        self.zbiornik = Zbiornik(self.model)
        self.zbiornik.klik.connect(self.impuls)
        body.addWidget(self.zbiornik, 1)

        panel = Panel()
        self.panel = panel
        panel.setObjectName('panel')
        panel.setFixedWidth(266)
        body.addWidget(panel, 0, Qt.AlignmentFlag.AlignVCenter)
        self.zbiornik.wysokosc_planszy.connect(panel.setFixedHeight)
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
        controls.setSpacing(5)

        controls.addWidget(etykieta('Doświadczenie', 'section'))
        self.tryb = QComboBox()
        self.tryb.addItems(['Impuls', 'Jedno źródło', 'Dwa źródła', 'Fala płaska', 'Jedna szczelina', 'Dwie szczeliny', 'Przeszkoda'])
        self.tryb.setAccessibleName('Wybór doświadczenia')
        controls.addWidget(self.tryb)
        opis = QPushButton('Co obserwować?')
        opis.clicked.connect(self.wyjasnij)
        controls.addWidget(opis)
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
        self.center = QPushButton('Źródło na środku')
        self.center.clicked.connect(lambda: self.impuls(4.4, 3))
        controls.addWidget(self.center)

        self.odstep, self.odstep_label = self.dodaj_suwak(controls, 'Odległość źródeł', 12, 32, 18,
            lambda v: f'{v/10:.1f} m', lambda v: self.zmien_geometrie('odstep', v/10))
        self.faza, self.faza_label = self.dodaj_suwak(controls, 'Przesunięcie fazy', 0, 360, 0,
            lambda v: f'{v}°', lambda v: setattr(self.model, 'roznica_faz', v))
        self.szczelina, self.szczelina_label = self.dodaj_suwak(controls, 'Szerokość szczeliny', 2, 10, 6,
            lambda v: f'{v/10:.1f} m', lambda v: self.zmien_geometrie('szerokosc', v/10))
        self.przeszkoda, self.przeszkoda_label = self.dodaj_suwak(controls, 'Rozmiar przeszkody', 5, 40, 24,
            lambda v: f'{v/10:.1f} m', lambda v: self.zmien_geometrie('przeszkoda', v/10))
        for slider in [self.odstep, self.szczelina, self.przeszkoda]:
            slider.setTracking(False)
            slider.setToolTip('Zmiana geometrii czyści fale i zeruje czas.')

        self.czestotliwosc, self.czestotliwosc_etykieta = self.dodaj_suwak(controls, 'Częstotliwość', 3, 25, 12,
            lambda v: f'{v/10:.1f} Hz', self.zmien_czestotliwosc)
        self.suwak, self.amplituda = self.dodaj_suwak(controls, 'Amplituda', 5, 40, 20,
            lambda v: f'{v/10:.1f} cm', lambda v: setattr(self.model, 'amplituda', v/1000))
        self.falowe = etykieta('', 'muted')
        controls.addWidget(self.falowe)
        self.widok = QComboBox()
        self.widok.addItems(['Wychylenie powierzchni', 'Mapa drgań (średnia)'])
        self.widok.setAccessibleName('Rodzaj wizualizacji')
        self.widok.currentIndexChanged.connect(self.zmien_widok)
        controls.addWidget(self.widok)

        rozwin = QPushButton('Ustawienia symulacji  ▾')
        rozwin.setCheckable(True)
        controls.addWidget(rozwin)
        advanced = QWidget()
        advanced.setStyleSheet('background: transparent;')
        ustawienia = QVBoxLayout(advanced)
        ustawienia.setContentsMargins(0, 0, 0, 0)
        ustawienia.setSpacing(5)
        controls.addWidget(advanced)
        advanced.hide()
        rozwin.toggled.connect(advanced.setVisible)
        self.grid = QCheckBox('Siatka pomocnicza')
        self.grid.toggled.connect(self.siatka)
        ustawienia.addWidget(self.grid)

        self.szybkosc, _ = self.dodaj_suwak(ustawienia, 'Tempo symulacji', 25, 300, 100,
            lambda v: f'{v/100:.2f}×', self.ustaw_tempo)
        self.rozdzielczosc, _ = self.dodaj_suwak(ustawienia, 'Rozdzielczość', 0, 3, 1,
            lambda v: ['111 × 76', '221 × 151', '331 × 226', '441 × 301'][v], self.rozdzielczosc_zmieniona)
        self.rozdzielczosc.setTracking(False)
        self.rozdzielczosc.setToolTip('Zmiana siatki czyści fale i zeruje czas. Źródło i inne ustawienia pozostają.')
        self.tlumienie, _ = self.dodaj_suwak(ustawienia, 'Tłumienie', 0, 150, 0,
            lambda v: f'{v/100:.2f} s⁻¹', lambda v: self.model.ustaw_tlumienie(v/100))
        self.czestotliwosc.setToolTip('Dotyczy źródła ciągłego. Wyższa częstotliwość daje krótsze fale.')
        self.jasnosc, _ = self.dodaj_suwak(ustawienia, 'Jasność fal', 25, 300, 100,
            lambda v: f'{v}%', self.ustaw_jasnosc)
        self.jasnosc.setToolTip('Wzmocnienie kontrastu obrazu; nie zmienia fizyki ani amplitudy.')
        zapisz = QPushButton('Zapisz obraz PNG')
        zapisz.clicked.connect(self.zapisz_obraz)
        ustawienia.addWidget(zapisz)
        controls.addStretch()
        self.status = etykieta('', 'muted')
        controls.addWidget(self.status)
        controls.addWidget(etykieta('Spacja: pauza  ·  R: wyczyść\nEnter: impuls / źródło', 'muted'))

        self.instrukcja = etykieta('', 'muted')
        root.addWidget(self.instrukcja)
        self.legenda = etykieta('', 'muted')
        root.addWidget(self.legenda)
        self.tryb.currentIndexChanged.connect(self.zmien_tryb)
        self.zmien_tryb(0)
        self.zmien_widok(0)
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
        self.model.ustaw_scene(index)
        # Gotowe sceny zaczynają z czytelnymi ustawieniami; pauza pozostaje.
        self.wybor_brzegu.setCurrentIndex(0)
        self.model.ustaw_brzegi(True)
        self.tlumienie.setValue(0)
        self.czestotliwosc.setValue(20 if index >= 4 else 12)
        self.suwak.setValue(20)
        self.odstep.setValue(18)
        self.szczelina.setValue(6)
        self.przeszkoda.setValue(24)
        self.faza.setValue(0)
        ciagle = index != 0
        self.czestotliwosc.setEnabled(ciagle)
        self.czestotliwosc_etykieta.setEnabled(ciagle)
        self.center.setVisible(index <= 1)
        self.center.setText('Impuls na środku' if index == 0 else 'Wyśrodkuj źródła')
        self.odstep_label.setText(f'{"Odległość szczelin" if index == 5 else "Odległość źródeł"}: {self.model.odstep:.1f} m'.replace('.', ','))
        for slider, label, visible in [(self.odstep, self.odstep_label, index in (2, 5)),
                                       (self.faza, self.faza_label, index == 2),
                                       (self.szczelina, self.szczelina_label, index in (4, 5)),
                                       (self.przeszkoda, self.przeszkoda_label, index == 6)]:
            slider.setVisible(visible)
            label.setVisible(visible)
        self.instrukcja.setText(doswiadczenia.OPISY[index])
        self.budzet_czasu = 0.0
        self.ostatnia_klatka = perf_counter()
        self.odswiez()

    def impuls(self, x, y):
        if self.tryb.currentIndex() in (1, 2):
            self.model.ustaw_zrodlo((x, y))
        elif self.tryb.currentIndex() == 0:
            self.model.dodaj_impuls(x, y, self.model.amplituda)
        self.odswiez()

    def zmien_geometrie(self, nazwa, wartosc):
        setattr(self.model, nazwa, wartosc)
        self.model.odbuduj_geometrie()
        if nazwa == 'odstep':
            podpis = 'Odległość szczelin' if self.model.scena == 5 else 'Odległość źródeł'
            self.odstep_label.setText(f'{podpis}: {wartosc:.1f} m'.replace('.', ','))
        self.budzet_czasu = 0.0
        self.ostatnia_klatka = perf_counter()
        self.odswiez()

    def zmien_czestotliwosc(self, value):
        self.model.czestotliwosc = value/10
        self.odswiez()

    def zmien_widok(self, index):
        self.zbiornik.mapa_drgan = index == 1
        tekst = ('Mapa ⟨u²⟩: ciemny = silne drgania, jasny = słabe. Średnia ustala się przez kilka okresów.' if index
                 else 'Wychylenie: ciemny = dolina, szary = równowaga, jasny = grzbiet.')
        self.legenda.setText(tekst+'   ·   c = 1,5 m/s')
        self.zbiornik.update()

    def wyjasnij(self):
        index = self.tryb.currentIndex()
        QMessageBox.information(self, doswiadczenia.NAZWY[index], doswiadczenia.WYJASNIENIA[index]+
            '\n\nModel: uₜₜ + γuₜ = c²∇²u. Obliczamy go na siatce różnicami skończonymi. '
            'Ściany odbijają fale; pochłanianie jest przybliżone. To model liniowy bez dyspersji, nie pełna hydrodynamika wody.')

    def zapisz_obraz(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Zapisz widok doświadczenia', 'fale.png', 'Obraz PNG (*.png)')
        if path:
            if not path.lower().endswith('.png'):
                path += '.png'
            if not self.grab().save(path, 'PNG'):
                QMessageBox.warning(self, 'Błąd zapisu', 'Nie udało się zapisać obrazu w wybranym miejscu.')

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
        self.falowe.setText((f'λ = {self.model.dlugosc:.2f} m' +
            (f'   ·   a/λ = {self.model.szerokosc/self.model.dlugosc:.2f}' if self.model.scena in (4, 5) else '')).replace('.', ',')
            if self.model.scena else 'Impuls zawiera wiele częstotliwości.')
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
        for scena in range(len(doswiadczenia.NAZWY)):
            window.tryb.setCurrentIndex(scena)
            window.impuls(4.4, 3)
            for _ in range(3):
                window.model.krok()
            window.odswiez()
            app.processEvents()
            if window.grab().isNull() or not np.isfinite(window.model.u).all():
                raise RuntimeError('Nie udało się uruchomić doświadczenia w EXE.')
        window.close()
        sys.exit(0)
    sys.exit(app.exec())

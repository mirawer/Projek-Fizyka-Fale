"""Narożniki G2: Bézier stopnia 5, renderowany jako 32 krótkie odcinki.

Pierwsze i ostatnie trzy punkty kontrolne leżą na prostych bokach:
krzywizna na obu końcach wynosi zero. Własne przybliżenie stylu
continuous corners, nie kopia geometrii Apple.
"""
from math import comb
from PySide6.QtCore import QRectF
from PySide6.QtGui import QPainterPath, QPainter, QColor, QPen
from PySide6.QtWidgets import QFrame, QSlider, QStyle, QStyleOptionSlider


def miekki_prostokat(rect, promien=42):
    r = min(promien, rect.width()/2, rect.height()/2)
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    path = QPainterPath()
    path.moveTo(x+r, y)
    punkty = [(0, 0), (.5, 0), (.8, 0), (1, .2), (1, .5), (1, 1)]
    for ox, oy, ax, ay, bx, by in [
        (x+w-r, y, 1, 0, 0, 1), (x+w, y+h-r, 0, 1, -1, 0),
        (x+r, y+h, -1, 0, 0, -1), (x, y+r, 0, -1, 1, 0),
    ]:
        path.lineTo(ox, oy)
        for i in range(1, 33):
            t = i/32
            weights = [comb(5, k)*t**k*(1-t)**(5-k) for k in range(6)]
            u = sum(a*p[0] for a, p in zip(weights, punkty))*r
            v = sum(a*p[1] for a, p in zip(weights, punkty))*r
            path.lineTo(ox+ax*u+bx*v, oy+ay*u+by*v)
    path.closeSubpath()
    return path


class Panel(QFrame):
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor('#e1e4e2'), 1))
        p.setBrush(QColor('#ffffff'))
        p.drawPath(miekki_prostokat(QRectF(self.rect()).adjusted(1, 1, -1, -1)))
        p.end()


class Suwak(QSlider):
    """Standardowe sterowanie Qt; własny rysunek usuwa systemową ramkę toru."""
    def paintEvent(self, event):
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)
        handle = self.style().subControlRect(QStyle.ComplexControl.CC_Slider, opt,
                                             QStyle.SubControl.SC_SliderHandle, self)
        x, y = handle.center().x(), self.height()/2
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor('#e2e5e3'), 4))
        p.drawLine(9, int(y), self.width()-9, int(y))
        color = QColor('#252a27' if self.isEnabled() else '#b8bfba')
        p.setPen(QPen(color, 4))
        p.drawLine(9, int(y), x, int(y))
        p.setPen(QPen(QColor('#939d96') if self.hasFocus() else color, 2))
        p.setBrush(color)
        p.drawEllipse(QRectF(x-7, y-7, 14, 14))
        p.end()

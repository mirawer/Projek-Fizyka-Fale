"""Narożniki G2: Bézier stopnia 5, renderowany jako 32 krótkie odcinki.

Pierwsze i ostatnie trzy punkty kontrolne leżą na prostych bokach:
krzywizna na obu końcach wynosi zero. Własne przybliżenie stylu
continuous corners, nie kopia geometrii Apple.
"""
from math import comb
from PySide6.QtCore import QRectF
from PySide6.QtGui import QPainterPath, QPainter, QColor, QPen
from PySide6.QtWidgets import QFrame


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

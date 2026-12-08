"""Stan symulacji; wszystkie wzory znajdują się w fizyka.py."""
import numpy as np
import fizyka


class Symulacja:
    def __init__(self):
        self.c = 1.5
        self.pochlanianie = True
        self.tlumienie = 0.0
        self.czestotliwosc = 1.2
        self.amplituda = 0.02
        self.zrodlo = None
        self.ustaw_rozdzielczosc(1)

    def ustaw_rozdzielczosc(self, poziom):
        """Stałe wymiary fizyczne; gęstsza siatka wymaga krótszego dt."""
        nx, ny = [(111, 76), (221, 151), (331, 226), (441, 301)][poziom]
        self.dx = 8.8/(nx-1)
        self.dt = fizyka.krok_czasu(self.dx, self.c)
        self.u = np.zeros((ny, nx))
        self.poprzedni = self.u.copy()
        self.wyczysc()
        self.ustaw_brzegi(self.pochlanianie)

    def ustaw_tlumienie(self, wartosc):
        self.tlumienie = wartosc
        self.ustaw_brzegi(self.pochlanianie)

    def ustaw_brzegi(self, pochlanianie):
        self.pochlanianie = pochlanianie
        self.gamma = (fizyka.tlumienie_brzegow(self.u.shape, self.dx, self.c)
                      if pochlanianie else np.zeros_like(self.u))
        self.gamma += self.tlumienie

    def ustaw_zrodlo(self, pozycja):
        self.zrodlo = pozycja
        self.faza = self.wiek_zrodla = 0.0
        if pozycja is not None:
            self.maska = fizyka.maska_zrodla(self.u.shape, *pozycja, self.dx)

    def dodaj_impuls(self, x, y, amplituda):
        zmiana = fizyka.impuls(self.u.shape, x, y, self.dx, amplituda)
        # Wychylenie o zerowej prędkości początkowej. Korekta pół kroku
        # zapewnia poprawny pierwszy krok schematu centralnego.
        self.u += zmiana
        self.poprzedni += zmiana + 0.5*(self.c*self.dt)**2*fizyka.laplasjan(zmiana, self.dx)

    def krok(self):
        nowe = fizyka.nastepny_stan(self.u, self.poprzedni, self.c,
                                  self.dt, self.dx, self.gamma)
        if self.zrodlo is not None:
            self.faza = fizyka.faza_zrodla(self.faza, self.czestotliwosc, self.dt)
            self.wiek_zrodla += self.dt
            nowe[self.maska] = fizyka.wychylenie_zrodla(self.amplituda, self.faza, self.wiek_zrodla)
        self.poprzedni, self.u = self.u, nowe
        self.czas += self.dt

    def wyczysc(self):
        self.u.fill(0)
        self.poprzedni.fill(0)
        self.czas = 0.0
        self.ustaw_zrodlo(self.zrodlo)

"""Stan symulacji i wywoływanie wzorów z fizyka.py."""
import numpy as np
import fizyka
import doswiadczenia


class Symulacja:
    def __init__(self):
        self.c = 1.5
        self.pochlanianie = True
        self.tlumienie = 0.0
        self.czestotliwosc = 1.2
        self.amplituda = 0.02
        self.scena = 0
        self.zrodlo = None
        self.odstep = 1.8
        self.szerokosc = 0.6
        self.przeszkoda = 2.4
        self.roznica_faz = 0.0
        self.ustaw_rozdzielczosc(1)

    @property
    def dlugosc(self):
        return fizyka.dlugosc_fali(self.c, self.czestotliwosc)

    def ustaw_rozdzielczosc(self, poziom):
        """Stałe wymiary fizyczne; gęstsza siatka wymaga krótszego dt."""
        nx, ny = [(111, 76), (221, 151), (331, 226), (441, 301)][poziom]
        self.dx = 8.8/(nx-1)
        self.dt = fizyka.krok_czasu(self.dx, self.c)
        self.u = np.zeros((ny, nx))
        self.poprzedni = self.u.copy()
        self.mapa = self.u.copy()
        self.odbuduj_geometrie()
        self.ustaw_brzegi(self.pochlanianie)

    def ustaw_scene(self, index):
        self.scena = index
        self.roznica_faz = 0.0
        self.odstep = 1.8
        self.szerokosc = 0.6
        self.przeszkoda = 2.4
        self.zrodlo = (4.4, 3) if index == 1 else ((2.2, 3) if index == 2 else None)
        self.odbuduj_geometrie()

    def odbuduj_geometrie(self):
        self.sciany = doswiadczenia.sciany(self.scena, self.u.shape, self.dx,
                                          self.szerokosc, self.odstep, self.przeszkoda)
        self.sasiedzi = doswiadczenia.sasiedzi_scian(self.sciany)
        self.wyczysc()

    def ustaw_tlumienie(self, wartosc):
        self.tlumienie = wartosc
        self.ustaw_brzegi(self.pochlanianie)

    def ustaw_brzegi(self, pochlanianie):
        self.pochlanianie = pochlanianie
        self.gamma = (fizyka.tlumienie_brzegow(self.u.shape, self.dx, self.c)
                      if pochlanianie else np.zeros_like(self.u))
        self.gamma += self.tlumienie

    def ustaw_zrodlo(self, pozycja):
        if pozycja is not None:
            x, y = pozycja
            margines = self.odstep/2+0.12 if self.scena == 2 else 0
            self.zrodlo = (float(np.clip(x, 0, 8.8)), float(np.clip(y, margines, 6-margines)))
        else:
            self.zrodlo = None
        self.faza = self.wiek_zrodla = 0.0
        self.maski = []
        self.punkty_zrodel = []
        if self.scena >= 3:
            maska = np.zeros_like(self.u, dtype=bool)
            maska[:, round(0.96/self.dx)] = True
            self.maski = [maska]
        elif self.zrodlo is not None:
            x, y = self.zrodlo
            self.punkty_zrodel = [(x, y)] if self.scena != 2 else [
                (x, y-self.odstep/2), (x, y+self.odstep/2)]
            self.maski = [fizyka.maska_zrodla(self.u.shape, *p, self.dx) for p in self.punkty_zrodel]
        self.maska = self.maski[0] if self.maski else np.zeros_like(self.u, dtype=bool)

    def dodaj_impuls(self, x, y, amplituda):
        zmiana = fizyka.impuls(self.u.shape, x, y, self.dx, amplituda)
        zmiana[self.sciany] = 0
        self.u += zmiana
        self.poprzedni += zmiana + 0.5*(self.c*self.dt)**2*fizyka.laplasjan(zmiana, self.dx, self.sasiedzi)
        self.poprzedni[self.sciany] = 0

    def krok(self):
        nowe = fizyka.nastepny_stan(self.u, self.poprzedni, self.c,
                                  self.dt, self.dx, self.gamma, self.sasiedzi)
        if self.maski:
            self.faza = fizyka.faza_zrodla(self.faza, self.czestotliwosc, self.dt)
            self.wiek_zrodla += self.dt
            for index, maska in enumerate(self.maski):
                przesuniecie = fizyka.faza_w_radianach(self.roznica_faz) if index == 1 else 0
                nowe[maska] = fizyka.wychylenie_zrodla(self.amplituda, self.faza+przesuniecie, self.wiek_zrodla)
        nowe[self.sciany] = 0
        self.poprzedni, self.u = self.u, nowe
        self.czas += self.dt
        self.mapa = fizyka.sredni_kwadrat(self.mapa, self.u, self.dt, 1/self.czestotliwosc)

    def wyczysc(self):
        self.u.fill(0)
        self.poprzedni.fill(0)
        self.mapa.fill(0)
        self.czas = 0.0
        self.ustaw_zrodlo(self.zrodlo)

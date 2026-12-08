"""Stan symulacji; wszystkie wzory znajdują się w fizyka.py."""
import numpy as np
import fizyka


class Symulacja:
    def __init__(self):
        self.dx = 0.04
        self.c = 1.5
        self.dt = fizyka.krok_czasu(self.dx, self.c)
        self.u = np.zeros((151, 221))
        self.poprzedni = self.u.copy()
        self.czas = 0.0
        self.ustaw_brzegi(True)

    def ustaw_brzegi(self, pochlanianie):
        self.pochlanianie = pochlanianie
        self.gamma = (fizyka.tlumienie_brzegow(self.u.shape, self.dx, self.c)
                      if pochlanianie else np.zeros_like(self.u))

    def dodaj_impuls(self, x, y, amplituda):
        zmiana = fizyka.impuls(self.u.shape, x, y, self.dx, amplituda)
        # Wychylenie o zerowej prędkości początkowej. Korekta pół kroku
        # zapewnia poprawny pierwszy krok schematu centralnego.
        self.u += zmiana
        self.poprzedni += zmiana + 0.5*(self.c*self.dt)**2*fizyka.laplasjan(zmiana, self.dx)

    def krok(self):
        nowe = fizyka.nastepny_stan(self.u, self.poprzedni, self.c,
                                  self.dt, self.dx, self.gamma)
        self.poprzedni, self.u = self.u, nowe
        self.czas += self.dt

    def wyczysc(self):
        self.u.fill(0)
        self.poprzedni.fill(0)
        self.czas = 0.0

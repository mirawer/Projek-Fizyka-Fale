"""Wzory używane przez symulację liniowej fali 2D (jednostki SI).

u [m] – wychylenie, c [m/s] – prędkość, gamma [1/s] – tłumienie.
Model: u_tt + gamma*u_t = c²*(u_xx + u_yy).
Źródło okresowe ma zadane wychylenie u_s = A*r(t)*sin(phi).
To uproszczona, niedyspersyjna fala; nie pełna hydrodynamika wody.
"""
import numpy as np


def krok_czasu(dx, c):
    """CFL: c*dt/dx <= 1/sqrt(2). Zapas stabilności: 0.9."""
    return 0.9 * dx / (c * np.sqrt(2))


def laplasjan(u, dx, sasiedzi_scian=None):
    """∇²u ≈ (u_lewo + u_prawo + u_góra + u_dół - 4u) / dx².

    Odbicie: du/dn = 0. Lustrzane komórki poza siatką realizują
    centralną różnicę na brzegu (brzeg przechodzi przez węzły).
    """
    p = np.pad(u, 1, mode='reflect')
    sasiedzi = [p[1:-1, :-2], p[1:-1, 2:], p[:-2, 1:-1], p[2:, 1:-1]]
    if sasiedzi_scian is not None:
        # Wewnętrzna ściana leży na granicy komórek: brak strumienia
        # przez jej powierzchnię, czyli (u_sąsiada-u)/dx = 0.
        sasiedzi = [np.where(blokada, u, s) for s, blokada in zip(sasiedzi, sasiedzi_scian)]
    return (sum(sasiedzi) - 4*u) / dx**2


def nastepny_stan(u, poprzedni, c, dt, dx, gamma, sasiedzi_scian=None):
    """Centralne różnice w czasie i przestrzeni:

    u[n+1] = (2u[n] - (1-gamma*dt/2)u[n-1]
              + c²dt²∇²u[n]) / (1+gamma*dt/2).
    """
    g = gamma * dt / 2
    return (2*u - (1-g)*poprzedni + (c*dt)**2*laplasjan(u, dx, sasiedzi_scian))/(1+g)


def impuls(ksztalt, x, y, dx, amplituda, sigma=0.12):
    """Gładkie wychylenie: A exp(-((x-x0)²+(y-y0)²)/(2 sigma²))."""
    yy, xx = np.indices(ksztalt)
    return amplituda * np.exp(-((xx*dx-x)**2+(yy*dx-y)**2)/(2*sigma**2))


def tlumienie_brzegow(ksztalt, dx, c, szerokosc=0.9):
    """Warstwa pochłaniająca: gamma = 6c/w * max(0, 1-d/w)².

    d to odległość od najbliższego brzegu, w to szerokość warstwy.
    Jest to przybliżony absorber (sponge), możliwe są małe odbicia.
    """
    yy, xx = np.indices(ksztalt)
    d = np.minimum.reduce([xx, yy, ksztalt[1]-1-xx, ksztalt[0]-1-yy])*dx
    return 6*c/szerokosc * np.maximum(0, 1-d/szerokosc)**2


def faza_zrodla(faza, czestotliwosc, dt):
    """phi[n+1] = phi[n] + 2π f dt; zmiana f nie przerywa fazy."""
    return (faza + 2*np.pi*czestotliwosc*dt) % (2*np.pi)


def wychylenie_zrodla(amplituda, faza, wiek):
    """u_s = A*r(t)*sin(phi); r(t) = (1-cos(π min(t/0.5, 1)))/2.

    Łagodne włączenie w 0,5 s ogranicza nagły impuls startowy.
    A [m], faza [rad], wiek [s]. Źródło narzuca wychylenie małego dysku.
    """
    rampa = (1-np.cos(np.pi*min(wiek/0.5, 1)))/2
    return amplituda*rampa*np.sin(faza)


def maska_zrodla(ksztalt, x, y, dx):
    """Dysk źródła: (x-x_s)² + (y-y_s)² <= (0,08 m)²."""
    yy, xx = np.indices(ksztalt)
    maska = (xx*dx-x)**2 + (yy*dx-y)**2 <= 0.08**2 + 1e-12
    maska[round(y/dx), round(x/dx)] = True
    return maska


def dlugosc_fali(c, f):
    """λ = c/f [m]. Dla ustalonego c wzrost f skraca falę."""
    return c/f


def faza_w_radianach(stopnie):
    """Δφ [rad] = Δφ [°] π/180; 180° oznacza przeciwne fazy."""
    return stopnie*np.pi/180


def sredni_kwadrat(stary, u, dt, okres):
    """M ← M + α(u²-M), α = 1-exp(-dt/T), T=okres.

    Wygładzona czasowo mapa <u²> [m²] pomaga dostrzec węzły interferencji.
    Nie jest pełną gęstością energii ani natężeniem w W/m².
    """
    return stary + (-np.expm1(-dt/okres))*(u*u-stary)

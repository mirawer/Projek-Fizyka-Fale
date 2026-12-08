"""Wzory używane przez symulację liniowej fali 2D (jednostki SI).

u [m] – wychylenie, c [m/s] – prędkość, gamma [1/s] – tłumienie.
Model: u_tt + gamma*u_t = c²*(u_xx + u_yy).
To uproszczona, niedyspersyjna fala; nie pełna hydrodynamika wody.
"""
import numpy as np


def krok_czasu(dx, c):
    """CFL: c*dt/dx <= 1/sqrt(2). Zapas stabilności: 0.9."""
    return 0.9 * dx / (c * np.sqrt(2))


def laplasjan(u, dx):
    """∇²u ≈ (u_lewo + u_prawo + u_góra + u_dół - 4u) / dx².

    Odbicie: du/dn = 0. Lustrzane komórki poza siatką realizują
    centralną różnicę na brzegu (brzeg przechodzi przez węzły).
    """
    p = np.pad(u, 1, mode='reflect')
    return (p[1:-1, :-2] + p[1:-1, 2:] + p[:-2, 1:-1]
            + p[2:, 1:-1] - 4*u) / dx**2


def nastepny_stan(u, poprzedni, c, dt, dx, gamma):
    """Centralne różnice w czasie i przestrzeni:

    u[n+1] = (2u[n] - (1-gamma*dt/2)u[n-1]
              + c²dt²∇²u[n]) / (1+gamma*dt/2).
    """
    g = gamma * dt / 2
    return (2*u - (1-g)*poprzedni + (c*dt)**2*laplasjan(u, dx))/(1+g)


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

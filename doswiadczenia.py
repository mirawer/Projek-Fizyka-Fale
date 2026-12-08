"""Gotowe doświadczenia, geometria ścian i objaśnienia dla użytkownika."""
import numpy as np


NAZWY = ['Impuls', 'Jedno źródło', 'Dwa źródła — interferencja',
         'Fala płaska', 'Jedna szczelina — dyfrakcja',
         'Dwie szczeliny — interferencja', 'Przeszkoda — cień falowy']

OPISY = [
    'Kliknij na planszę, aby dodać impuls. Zmień brzegi na odbijające i obserwuj powracającą falę.',
    'Kliknij, aby przenieść źródło. Zwiększ częstotliwość: odstępy między grzbietami maleją (λ = c/f).',
    'Dwa spójne źródła: fale sumują się (u = u₁ + u₂). Zmień fazę z 0° na 180° i obserwuj oś symetrii.',
    'Źródło liniowe po lewej tworzy falę płaską. Grzbiety wędrują w prawo; kierunek jest prostopadły do grzbietów.',
    'Fala ugina się za otworem. Porównaj szerokość a z długością λ: dla a zbliżonego do λ dyfrakcja jest wyraźna.',
    'Obie szczeliny emitują fale, które się nakładają. Zobacz pasma wzmocnień i wygaszeń za ścianą.',
    'Za przeszkodą powstaje cień falowy. Fala ugina się na krawędziach, więc cień nie jest całkowicie pusty.',
]

WYJASNIENIA = [
    'Impuls to krótkie wychylenie powierzchni. Zaburzenie rozchodzi się, a nie przesuwa całej wody wraz z falą. '
    'W 2D energia rozkłada się na coraz większym obwodzie, więc amplituda może maleć nawet bez tłumienia. '
    'Ściana odbija falę; warstwa pochłaniająca stopniowo ją wygasza.',
    'Źródło drga sinusoidalnie: uₛ = A sin(2πft + φ), po łagodnym włączeniu. '
    'A to amplituda, f to liczba drgań na sekundę. Długość fali λ = c/f jest odległością między grzbietami. '
    'Zmiana amplitudy nie zmienia prędkości fali w tym modelu liniowym.',
    'Zasada superpozycji: u = u₁ + u₂. Dla źródeł o tej samej częstotliwości różnica faz zależy od '
    'przesunięcia źródeł oraz różnicy dróg Δr. Zgodność faz daje wzmocnienie; przeciwne fazy i równe '
    'amplitudy dają wygaszenie. Przy zgodnych fazach źródeł: Δr = mλ to wzmocnienia, '
    'Δr = (m + ½)λ to wygaszenia. Ustaw 180°, by uzyskać węzeł na osi między symetrycznymi źródłami.',
    'Wzdłuż całej pionowej linii zadane jest jednakowe drganie. Daleko od jej końców powstają '
    'proste, równoległe grzbiety — fala płaska. Używamy jej jako fali padającej na szczeliny i przeszkodę. '
    'Przy krawędziach skończonego zbiornika mogą pojawić się odchylenia od idealnej fali płaskiej.',
    'Dyfrakcja to uginanie i rozchodzenie się fali za otworem. Gdy szczelina jest wąska względem λ, '
    'fala za nią rozchodzi się na boki. Szeroka szczelina przepuszcza bardziej płaski front. '
    'Zmieniaj a/λ, obserwując zmianę kształtu grzbietów. Geometria jest przybliżona na siatce.',
    'Fala płaska dociera do obu szczelin w tej samej fazie. Za nimi powstają dwa rozchodzące się fronty. '
    'Ich interferencja daje pasma silnych i słabych drgań. Odległość szczelin zmienia rozstaw pasm; '
    'szerokość każdej szczeliny wpływa też na dyfrakcję. Widok „Mapa drgań” ułatwia zobaczenie węzłów '
    'po kilku sekundach. Ciemny punkt pojedynczej klatki nie musi być trwałym węzłem.',
    'Przeszkoda odbija falę. Bezpośrednio za nią drgania są słabsze — to cień falowy. '
    'Fale ugięte na obu końcach docierają również do cienia i nakładają się. '
    'Porównaj rozmiar przeszkody z λ: mała przeszkoda daje mniej wyraźny cień.',
]


def sciany(scena, ksztalt, dx, szerokosc, odstep, przeszkoda):
    """Ściana x=3,52 m; otwory symetrycznie wokół y=3 m."""
    yy, xx = np.indices(ksztalt)
    x, y = xx*dx, yy*dx
    pas = np.abs(x-3.52) <= max(dx/2, 0.06)+1e-9
    if scena == 4:
        return pas & (np.abs(y-3) > szerokosc/2)
    if scena == 5:
        otwory = (np.abs(y-(3-odstep/2)) <= szerokosc/2) | (np.abs(y-(3+odstep/2)) <= szerokosc/2)
        return pas & ~otwory
    if scena == 6:
        return pas & (np.abs(y-3) <= przeszkoda/2)
    return np.zeros(ksztalt, dtype=bool)


def sasiedzi_scian(maska):
    """Bufor blokad dla laplasjanu; liczony tylko po zmianie geometrii."""
    if not maska.any():
        return None
    p = np.pad(maska, 1, mode='edge')
    return (p[1:-1, :-2], p[1:-1, 2:], p[:-2, 1:-1], p[2:, 1:-1])

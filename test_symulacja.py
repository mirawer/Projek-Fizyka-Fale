"""Testy modelu oraz obsługi UI. Uruchom: python -m unittest -v."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import unittest
import numpy as np
import fizyka
import doswiadczenia
from symulacja import Symulacja


class FizykaTest(unittest.TestCase):
    def test_spoczynek_i_stala_wysokosc(self):
        s = Symulacja()
        for _ in range(10):
            s.krok()
        np.testing.assert_array_equal(s.u, 0)
        s.u.fill(0.02)
        s.poprzedni.fill(0.02)
        s.krok()
        np.testing.assert_allclose(s.u, 0.02)

    def test_symetria_i_stabilnosc(self):
        s = Symulacja()
        s.ustaw_brzegi(False)
        s.dodaj_impuls(4.4, 3, 0.04)
        for _ in range(900):
            s.krok()
        self.assertTrue(np.isfinite(s.u).all())
        self.assertLess(np.max(np.abs(s.u)), 0.04)
        np.testing.assert_allclose(s.u, s.u[::-1], atol=1e-12)
        np.testing.assert_allclose(s.u, s.u[:, ::-1], atol=1e-12)

    def test_pochlanianie(self):
        amplitudy = []
        for absorb in [False, True]:
            s = Symulacja()
            s.ustaw_brzegi(absorb)
            s.dodaj_impuls(4.4, 3, 0.02)
            for _ in range(700):
                s.krok()
            amplitudy.append(float(np.linalg.norm(s.u-s.u.mean())))
        self.assertLess(amplitudy[1], amplitudy[0]*0.15)

    def test_predkosc_fazy(self):
        # Analityczny mod cos(kx): omega=c*k przy odbijających brzegach.
        s = Symulacja()
        s.ustaw_brzegi(False)
        x = np.arange(s.u.shape[1])*s.dx
        profil = np.broadcast_to(np.cos(np.pi*x/8.8), s.u.shape).copy()
        omega = s.c*np.pi/8.8
        s.u = profil.copy()
        s.poprzedni = profil*np.cos(omega*s.dt)
        for _ in range(150):
            s.krok()
        np.testing.assert_allclose(s.u, profil*np.cos(omega*s.czas), atol=0.001)


class InterfejsTest(unittest.TestCase):
    def test_przelaczanie_doswiadczen(self):
        from main import utworz_aplikacje, Okno
        app = utworz_aplikacje()
        w = Okno()
        w.timer.stop()
        w.show()
        for scena in range(7):
            w.tryb.setCurrentIndex(scena)
            app.processEvents()
            self.assertEqual(w.model.scena, scena)
            self.assertEqual(w.model.czas, 0)
            self.assertEqual(w.faza.isHidden(), scena != 2)
            self.assertEqual(w.szczelina.isHidden(), scena not in (4, 5))
            w.impuls(4.4, 3)
            w.model.krok()
            w.widok.setCurrentIndex(1)
            self.assertTrue(w.zbiornik.mapa_drgan)
            w.widok.setCurrentIndex(0)
            w.wyczysc()
            self.assertFalse(w.model.u.any())
        w.tryb.setCurrentIndex(2)
        w.odstep.setValue(32)
        w.impuls(1, .1)
        self.assertTrue(all(0 <= y <= 6 for _, y in w.model.punkty_zrodel))
        w.tryb.setCurrentIndex(5)
        w.szczelina.setValue(10)
        w.odstep.setValue(12)
        self.assertGreater(w.model.odstep, w.model.szerokosc)
        for size in [(960, 620), (1360, 820)]:
            w.resize(*size)
            for _ in range(3):
                app.processEvents()
            r = w.zbiornik.pole
            self.assertAlmostEqual(r.width()/r.height(), 8.8/6)
            self.assertLess(abs(w.zbiornik.y()+r.top()-w.panel.y()), 2)
        w.close()

    def test_obsluga(self):
        from main import utworz_aplikacje, Okno
        from PySide6.QtTest import QTest
        from PySide6.QtCore import Qt
        app = utworz_aplikacje()
        w = Okno()
        w.timer.stop()
        w.show()
        app.processEvents()
        QTest.mouseClick(w.zbiornik, Qt.MouseButton.LeftButton,
                         pos=w.zbiornik.pole.center().toPoint())
        self.assertGreater(w.model.u.max(), 0)
        w.wybor_brzegu.setCurrentIndex(1)
        self.assertFalse(w.model.pochlanianie)
        w.play.click()
        old = w.model.czas
        w.tick()
        self.assertEqual(w.model.czas, old)
        w.suwak.setValue(35)
        self.assertIn('3,5', w.amplituda.text())
        w.wyczysc()
        self.assertFalse(w.model.u.any())
        self.assertFalse(w.czestotliwosc.isEnabled())
        w.tryb.setCurrentIndex(1)
        self.assertTrue(w.czestotliwosc.isEnabled())
        self.assertIsNotNone(w.model.zrodlo)
        w.czestotliwosc.setValue(20)
        self.assertEqual(w.model.czestotliwosc, 2)
        before = w.model.u.copy()
        w.jasnosc.setValue(250)
        np.testing.assert_array_equal(w.model.u, before)
        w.rozdzielczosc.setValue(0)
        self.assertEqual(w.model.u.shape, (76, 111))
        self.assertEqual(w.model.czas, 0)
        w.przelacz()
        w.szybkosc.setValue(200)
        for _ in range(10):
            w.przesun_czas(.05)
        self.assertAlmostEqual(w.model.czas, 1, delta=w.model.dt)
        self.assertGreater(np.max(np.abs(w.model.u)), 0)
        w.close()


class NoweSterowanieTest(unittest.TestCase):
    def test_rozdzielczosc_i_zrodlo(self):
        for level in range(4):
            s = Symulacja()
            s.ustaw_zrodlo((4.4, 3))
            s.ustaw_rozdzielczosc(level)
            s.czestotliwosc = 2.5
            s.ustaw_tlumienie(1.5)
            self.assertLessEqual(s.c*s.dt/s.dx, 1/np.sqrt(2))
            self.assertAlmostEqual((s.u.shape[0]-1)*s.dx, 6)
            for _ in range(200):
                s.krok()
            self.assertTrue(np.isfinite(s.u).all())
            self.assertLess(np.abs(s.u).max(), .1)
            np.testing.assert_allclose(s.u[s.maska],
                fizyka.wychylenie_zrodla(s.amplituda, s.faza, s.wiek_zrodla))
            s.wyczysc()
            self.assertFalse(s.u.any())
            self.assertEqual(s.faza, 0)
            self.assertEqual(s.zrodlo, (4.4, 3))

    def test_tlumienie_objetosciowe(self):
        wyniki = []
        for damping in [0, 1.5]:
            s = Symulacja()
            s.ustaw_brzegi(False)
            s.ustaw_tlumienie(damping)
            s.dodaj_impuls(4.4, 3, .02)
            for _ in range(300):
                s.krok()
            wyniki.append(np.linalg.norm(s.u-s.u.mean()))
        self.assertLess(wyniki[1], .1*wyniki[0])


class DoswiadczeniaTest(unittest.TestCase):
    def test_sciana_blokuje_fale_a_szczelina_przepuszcza(self):
        normy = []
        for otwor in [False, True]:
            s = Symulacja()
            s.ustaw_scene(4)
            s.ustaw_zrodlo(None)
            s.maski = []
            if not otwor:
                s.sciany[:, round(3.52/s.dx)] = True
                s.sasiedzi = doswiadczenia.sasiedzi_scian(s.sciany)
            s.dodaj_impuls(2, 3, .02)
            # Gauss ma nieskończony ogon: test startuje z dokładnie pustą
            # prawą stroną, żeby mierzyć przenikanie, nie początkowy ogon.
            s.u[:, round(3.52/s.dx)+1:] = 0
            s.poprzedni[:, round(3.52/s.dx)+1:] = 0
            for _ in range(260):
                s.krok()
            self.assertFalse(s.u[s.sciany].any())
            normy.append(np.linalg.norm(s.u[:, round(4/s.dx):]))
        self.assertEqual(normy[0], 0)
        self.assertGreater(normy[1], .005)

    def test_dwa_zrodla_wygaszenie_na_osi(self):
        s = Symulacja()
        s.ustaw_scene(2)
        s.roznica_faz = 180
        for _ in range(350):
            s.krok()
        self.assertLess(np.abs(s.u[75]).max(), 1e-10)
        self.assertGreater(np.abs(s.u).max(), .001)
        np.testing.assert_allclose(s.u, -s.u[::-1], atol=1e-10)

    def test_cien_za_przeszkoda(self):
        drgania = []
        for scena in [3, 6]:
            s = Symulacja()
            s.ustaw_scene(scena)
            s.czestotliwosc = 2
            for _ in range(400):
                s.krok()
            drgania.append(s.mapa[70:81, 96:103].mean())
        self.assertLess(drgania[1], .2*drgania[0])

    def test_geometria_i_stabilnosc_wszystkich_scen(self):
        for scena in range(7):
            for poziom in [0, 3]:
                s = Symulacja()
                s.ustaw_scene(scena)
                s.ustaw_rozdzielczosc(poziom)
                for _ in range(80):
                    s.krok()
                self.assertTrue(np.isfinite(s.u).all())
                self.assertFalse(s.u[s.sciany].any())
                self.assertGreaterEqual(s.mapa.min(), 0)
                if scena in [4, 5]:
                    kolumna = s.sciany[:, round(3.52/s.dx)]
                    otwory = ~kolumna
                    grupy = np.count_nonzero(np.diff(otwory.astype(int)) == 1)
                    self.assertEqual(grupy, 1 if scena == 4 else 2)

    def test_szczeliny_ugiecie_i_interferencja(self):
        s = Symulacja()
        s.ustaw_scene(5)
        s.czestotliwosc = 2
        for _ in range(600):
            s.krok()
        # Pole jest symetryczne, lecz niejednorodne wzdłuż ekranu za ścianą.
        np.testing.assert_allclose(s.mapa, s.mapa[::-1], atol=1e-10)
        profil = s.mapa[35:116, round(6/s.dx)]
        self.assertGreater(profil.max(), 3*profil.min())
        self.assertGreater(s.mapa[40:55, 110:130].mean(), 1e-8)


if __name__ == '__main__':
    unittest.main()

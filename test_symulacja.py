"""Testy modelu oraz obsługi UI. Uruchom: python -m unittest -v."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import unittest
import numpy as np
import fizyka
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
        w.reflect.click()
        self.assertFalse(w.model.pochlanianie)
        w.play.click()
        old = w.model.czas
        w.tick()
        self.assertEqual(w.model.czas, old)
        w.suwak.setValue(35)
        self.assertIn('3,5', w.amplituda.text())
        w.wyczysc()
        self.assertFalse(w.model.u.any())
        w.close()


if __name__ == '__main__':
    unittest.main()

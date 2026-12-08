# Biblioteki zewnętrzne

Licencja MIT w pliku LICENSE dotyczy kodu tego projektu.
Biblioteki dołączone do wersji Windows zachowują własne licencje:

- Python: PSF License — https://docs.python.org/3/license.html
- NumPy: BSD-3-Clause oraz licencje składników — https://numpy.org/doc/stable/license.html
- PySide6 / Shiboken6 / Qt: LGPL-3.0 i licencje poszczególnych składników —
  https://doc.qt.io/qtforpython-6/licenses.html
  Źródła: https://code.qt.io/cgit/pyside/pyside-setup.git/ i https://code.qt.io/cgit/qt/
- PyInstaller: GPL z wyjątkiem pozwalającym dystrybuować zbudowaną aplikację
  na jej własnej licencji — https://pyinstaller.org/en/stable/license.html

Wersja Windows jest pakietem katalogowym: biblioteki Qt są oddzielnymi plikami
w `_internal`, a nie częścią pliku wykonywalnego aplikacji.
Dołączone teksty licencji zależności znajdują się w `licenses` oraz metadanych
pakietów w `_internal`. Kod referencyjny Falstada nie jest częścią dystrybucji.

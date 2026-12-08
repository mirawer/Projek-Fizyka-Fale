# Projek-Fizyka-Fale

Pierwsza część projektu: interaktywna symulacja liniowej fali w dwóch wymiarach.
Python 3.11+; NumPy liczy fizykę, Qt (PySide6 Essentials) obsługuje interfejs.

## Uruchomienie

Windows: kliknij dwukrotnie **uruchom.bat**. Pierwsze uruchomienie tworzy lokalne
środowisko `.venv` i pobiera zależności (potrzebny internet i Python w PATH).

Można też uruchomić ręcznie:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

Kliknięcie na zbiorniku dodaje gładki impuls. W trybie „Źródło ciągłe” kliknięcie
przenosi źródło sinusoidalne, które początkowo znajduje się na środku.
Panel po prawej pozwala wybrać odbijanie / pochłanianie. Spacja zatrzymuje czas,
R czyści zbiornik, Enter ustawia źródło / impuls w środku (również przyciskiem).
Na pauzie można przygotować kilka impulsów, a potem wznowić animację.
Czyszczenie zeruje pole i czas, zachowując ustawienia oraz stan pauzy.
W trybie ciągłym źródło pozostaje i ponownie emituje fale po wznowieniu.

## Sterowanie

- Tempo: 0,25–3× względem czasu rzeczywistego; nie zmienia prędkości fizycznej.
- Rozdzielczość: 111 × 76, 221 × 151, 331 × 226 lub 441 × 301 punktów.
  Zwolnienie suwaka czyści pole i czas; zachowuje położenie źródła i ustawienia.
- Tłumienie: 0–1,5 s⁻¹ w całym zbiorniku, dodatkowo do absorbera brzegowego.
- Częstotliwość: 0,3–2,5 Hz; dostępna dla źródła ciągłego.
- Amplituda: 0,5–4 cm dla impulsu i zadanych drgań źródła ciągłego.
- Jasność fal: 25–300%; wzmacnia kontrast kolorów, nie zmienia pola fizycznego.

Plansza zajmuje główną część okna. Zachowuje proporcje, aby kołowe fale nie
stawały się elipsami. W małym oknie panel można przewijać.

## Pliki

- `fizyka.py` — używane wzory, objaśnienia symboli i jednostek.
- `symulacja.py` — stan pola, wywoływanie obliczeń i zerowanie.
- `main.py` — interfejs, sterowanie, wizualizacja.
- `styl.qss` — wygląd interfejsu.
- `geometria_ui.py` — gładkie narożniki panelu i zbiornika (krzywa G2,
  renderowana w przybliżeniu odcinkami); przyciski mają kształt kapsułek.
- `test_symulacja.py` — testy fizyki i obsługi interfejsu.

## Model i ograniczenia

Rozwiązujemy u_tt + gamma u_t = c² ∇²u metodą centralnych różnic skończonych.
Domyślna siatka ma 221 × 151 punktów, odstęp 0,04 m; zbiornik 8,8 × 6 m.
Prędkość wynosi 1,5 m/s, krok czasu spełnia warunek CFL z zapasem 10%.
Impuls to gaussowskie wychylenie o zerowej prędkości początkowej.
Odbijanie realizuje warunek Neumanna (zerowa pochodna normalna).
Pochłanianie to warstwa tłumiąca o szerokości 0,9 m; nie jest idealnie bezodbiciowa.
Kolory oznaczają wychylenie, z niezmienną, nieliniową skalą kontrastu.
Wyświetlany czas jest czasem modelu. Kroki obliczeń są dostosowane do czasu
rzeczywistego i wybranego tempa, z limitem pracy na klatkę; przy przeciążeniu
komputera animacja zwalnia zamiast blokować interfejs.
To uproszczony model niedyspersyjny, nie pełna symulacja hydrodynamiki wody.
Źródło okresowe narzuca sinusoidalne wychylenie dysku o promieniu 0,08 m,
z łagodnym startem przez 0,5 s. Zmiana częstotliwości zachowuje fazę.
Przeszkody i szczeliny należą do kolejnych etapów.

## Sprawdzenie

```powershell
.venv\Scripts\python -m unittest -v
```

Testy sprawdzają spoczynek, symetrię, stabilność, zgodność z analitycznym modem
falowym, ograniczenie fali przez absorber i podstawową obsługę okna.

## Materiały i pochodzenie

Repozytorium Falstada sklonowano jako lokalną referencję do `falstad-reference/`
(pomijane przez Git). Wersja: `4c9f7fc6c2c7e865bfef2173bd8c637c027b41f5`.
Nie jest zależnością aplikacji. Python stanowi nową, uproszczoną implementację
równania falowego, nie mechaniczny port całego programu TypeScript/WebGL.
Oryginalny kod referencyjny zachowuje własne warunki GPL-2.0-or-later opisane
w swoim README; nie skopiowano jego kodu do modułów Pythona.

- Falstad: https://github.com/pfalstad/ripplegl-ts
- Metoda numeryczna: https://hplgit.github.io/fdm-book/doc/pub/wave/html/._wave-solarized005.html
- UI, film: https://www.youtube.com/watch?v=zsCGS-Yzjnw
- Odczytana transkrypcja filmu: https://sozai.app/transcript/ui-libraries-claude-code-ban-ai-look/
- Qt: https://doc.qt.io/qtforpython-6/tutorials/basictutorial/widgetstyling.html

Z filmu wykorzystano zasady: gotowe komponenty z obsługą klawiatury, własna
typografia i paleta, ograniczenie efektów do głównej wizualizacji. Biblioteki
React wymienione w filmie nie są zależnościami aplikacji Python.

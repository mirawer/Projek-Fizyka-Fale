# Laboratorium falowe — dokumentacja

## Zakres
Siedem gotowych doświadczeń: impuls, jedno źródło, dwa źródła, fala płaska,
jedna szczelina, dwie szczeliny, przeszkoda. Zakres obejmuje rozchodzenie,
odbicie, interferencję, dyfrakcję oraz cień falowy. Prezentację i film
z wyjaśnieniem algorytmu oraz zjawisk przygotowuje się osobno.

## Obsługa
Wybierz doświadczenie w panelu po prawej. „Co obserwować?” wyjaśnia zjawisko.
Zmiana sceny czyści pole i przywraca parametry źródła i geometrii do wartości
demonstracyjnych oraz włącza pochłanianie bez tłumienia objętościowego.
Stan pauzy, rozdzielczość, tempo, jasność i rodzaj wizualizacji pozostają.

- Impuls: kliknięcie dodaje gaussowskie wychylenie.
- Jedno źródło: kliknięcie przenosi źródło okresowe.
- Dwa źródła: kliknięcie przesuwa środek pary; odległość i fazę zmieniają suwaki.
- Fala płaska, szczeliny i przeszkoda: źródło liniowe po lewej jest stałe.
  Kliknięcie planszy nie zmienia tych scen.
- Spacja zatrzymuje / wznawia czas. R zeruje pole i czas.
- Enter dodaje impuls lub centruje źródło/parę w pierwszych trzech scenach.
- Zmiana szerokości otworów, ich odległości, rozmiaru przeszkody lub
  rozdzielczości zeruje pole. Faza i częstotliwość mogą zmieniać się na żywo.
- Rozwinięcie „Ustawienia symulacji” daje tempo, rozdzielczość, tłumienie,
  jasność, siatkę i zapis obrazu PNG do późniejszego wykorzystania.
- W małym oknie panel można przewijać. Proporcje planszy są zachowane.

## Propozycja sprawdzenia doświadczeń
1. Impuls: kliknij i porównaj pochłanianie z odbijaniem.
2. Jedno źródło: podnieś f; grzbiety zbliżają się, zgodnie z λ=c/f.
3. Dwa źródła: porównaj fazę 0° i 180°. Przy 180° na poziomej osi symetrii
   powstaje węzeł. Zmień odległość źródeł i włącz mapę drgań.
4. Fala płaska: zobacz proste grzbiety przed dodaniem przeszkód.
5. Jedna szczelina: porównaj wąski i szeroki otwór; obserwuj a/λ.
6. Dwie szczeliny: poczekaj około 6–10 sekund czasu modelu, przełącz na mapę
   drgań i zmieniaj odległość szczelin. Za ścianą pojawią się pasma.
7. Przeszkoda: obserwuj osłabienie drgań tuż za środkiem przeszkody i uginanie
   frontów na końcach. Zmień jej rozmiar.

Mapa drgań potrzebuje kilku okresów do ustalenia się; po zmianie fazy lub
częstotliwości obraz przechodzi płynnie do nowego stanu. „Wyczyść” pozwala
zacząć doświadczenie od nowa, zachowując położenie źródeł i parametry.

## Model fizyczny i numeryczny
Wzory implementuje fizyka.py. Równanie:
u_tt + gamma*u_t = c²*(u_xx + u_yy).
Centralne różnice skończone dają schemat drugiego rzędu w obszarze płynu.
Krok dt=0,9*dx/(c*sqrt(2)) spełnia warunek stabilności CFL.
Zbiornik ma 8,8 × 6 m, prędkość c=1,5 m/s.
Siatki: 111 × 76, 221 × 151, 331 × 226, 441 × 301 punktów.

Brzegi zewnętrzne odbijające: du/dn=0 przez lustrzane punkty pomocnicze.
Ściany wewnętrzne: brak przepływu między komórką płynu a komórką ściany.
W laplasjanie wychylenie zablokowanego sąsiada zastępujemy wychyleniem
bieżącej komórki. Ściana leży na granicy komórek; jej geometria jest
przybliżona na siatce. Wnętrza ścian nie są częścią obszaru falowego.

Pochłanianie: warstwa 0,9 m z tłumieniem rosnącym kwadratowo w kierunku
zewnętrznego brzegu. To przybliżony absorber, nie idealny warunek bezodbiciowy.
Osobny suwak gamma (0–1,5 s⁻¹) dodaje tłumienie w całym zbiorniku.
W scenach ze ścianą fala odbita może tworzyć falę stojącą po stronie źródła.

Źródła punktowe są małymi dyskami (promień 0,08 m) o zadanym wychyleniu
A*r(t)*sin(phi). Rampa r(t) włącza je łagodnie w 0,5 s. Źródło płaskie
narzuca takie samo drganie w całej pionowej kolumnie x≈0,96 m.
Druga faza źródła może być przesunięta o 0–360°.
Faza jest całkowana w czasie, więc zmiana f nie przerywa jej ciągłości.
Ściana z otworami / przeszkoda znajduje się przy x≈3,52 m.

Wartości geometrii na suwakach to wymiary docelowe; otwory i ściany
są rasteryzowane z dokładnością rzędu dx. Zmiana siatki zmienia błąd
dyskretyzacji. Źródło liniowe jest skończone, więc przy górnym i dolnym
brzegu nie tworzy idealnej nieskończonej fali płaskiej.

## Interpretacja obrazu
Wychylenie: dolina ciemna, równowaga szara, grzbiet jasny.
Mapa drgań: ciemne obszary mają większe wygładzone w czasie <u²>.
Aktualizacja M += (1-exp(-dt/T))*(u²-M), T=1/f.
To miara siły drgań w m², nie pełna energia ani natężenie w W/m².
Nieliniowa skala barw poprawia czytelność; suwak jasności zmienia tylko obraz.

Fizyczne związki użyte do interpretacji:
- λ=c/f;
- superpozycja u=u₁+u₂;
- dla źródeł w fazie: wzmocnienia przy Δr=mλ, wygaszenia przy Δr=(m+½)λ
  (pełne wygaszenie wymaga także równych amplitud);
- silne ugięcie dla otworu o rozmiarze porównywalnym z λ.

To liniowy model niedyspersyjny, nie pełna hydrodynamika wody.
Nie obejmuje załamania w zmiennym ośrodku ani Dopplera; nie są konieczne
do wybranego zakresu projektu. Wysokie tempo i rozdzielczość zwiększają
koszt obliczeń; aplikacja ogranicza liczbę kroków na klatkę i przy
przeciążeniu zwalnia zamiast blokować sterowanie.

## Pliki i testy
- fizyka.py — równania i schemat numeryczny.
- symulacja.py — stan, źródła i wykonywanie kroków.
- doswiadczenia.py — geometria scen i opisy fizyczne.
- main.py — interfejs i wizualizacja.
- geometria_ui.py / styl.qss — miękkie narożniki i wygląd.
- test_symulacja.py — testy fizyki i obsługi.
- .github/workflows/windows.yml — testy, budowanie i sprawdzenie EXE.

Testy: python -m unittest -v.
Sprawdzają rozwiązanie analityczne, stabilność, symetrię, pochłanianie,
tłumienie, brak przenikania przez ścianę, transmisję przez szczelinę,
cień przeszkody, węzeł dwóch źródeł, wzór interferencji i obsługę UI.
GitHub Actions testuje też uruchomienie każdej sceny w zbudowanym EXE.

## Źródła i pochodzenie
- Referencja: https://github.com/pfalstad/ripplegl-ts
- Przykłady: https://www.falstad.com/ripple/directions.html
- Metoda: https://hplgit.github.io/fdm-book/doc/pub/wave/html/._wave-solarized005.html
- Warunek odbicia: https://hplgit.github.io/num-methods-for-PDEs/doc/pub/wave/html/._wave003.html
- Inspiracja UI: https://www.youtube.com/watch?v=zsCGS-Yzjnw
- Odczytana transkrypcja: https://sozai.app/transcript/ui-libraries-claude-code-ban-ai-look/

Kod Python jest nową, uproszczoną implementacją. Lokalna kopia Falstada
(falstad-reference, commit 4c9f7fc6c2c7e865bfef2173bd8c637c027b41f5)
jest pomijana przez Git i dystrybucję. Zachowuje własną licencję GPL.
Nasz kod jest na MIT; biblioteki mają licencje opisane w THIRD_PARTY.md.

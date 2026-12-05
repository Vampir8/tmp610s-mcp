# FNIRSI TMP-610S MCP

Lokalny serwer MCP łączy się z multimetrem TMP-610S przez Bluetooth LE. Klient MCP komunikuje się z serwerem przez stdio. Każde wywołanie zajmuje miernik na czas operacji, a kolejne wywołania czekają na zwolnienie połączenia.

## Podgląd WWW i nakładka OBS

Podgląd korzysta z tego samego sterownika Bluetooth co MCP. W katalogu repozytorium po instalacji zależności uruchom go w osobnym terminalu.

```powershell
.\.venv\Scripts\python.exe viewer.py
```

Na Linuksie uruchom `.venv/bin/python viewer.py`. Użyj `--demo`, aby wypróbować układ z symulowanym napięciem, albo `--port 8766`, aby zmienić port. Opcja `--address` lub zmienna `TMP610S_ADDRESS` pozwala wybrać konkretny miernik.

- **Panel** pod adresem <http://127.0.0.1:8765/> pokazuje bieżące wskazanie, skalę łukową względem minimum i maksimum z ostatnich 60 sekund oraz wykres z tego samego okresu. Wykres zaczyna nową serię po zmianie funkcji lub jednostki.
- **Nakładka** pod adresem <http://127.0.0.1:8765/obs> pokazuje wskazanie na przezroczystym tle. W OBS na tym samym komputerze dodaj źródło **Przeglądarka / Browser**, wpisz ten URL i zacznij od rozmiaru **640 × 220**. Aby pokazać cały panel wraz z wykresem, jako adres źródła podaj stronę główną i ustaw np. **960 × 1050**.

**Sterowanie w panelu.** Wybierz funkcję i zakres, a następnie kliknij **Zastosuj**. Przyciski **HOLD** i **REL** wysyłają polecenia przez tę samą sesję BLE. Panel pokazuje stan zgłoszony przez miernik oraz odniesienie REL, jeśli urządzenie je zwróciło. Przed zmianą funkcji sprawdź gniazda i podłączenie sond. Zakresy ręczne zależą od wybranej funkcji.

**Zapis.** Przycisk **Zapisz wskazanie** dopisuje bieżący odczyt do listy w otwartej karcie. **Pobierz CSV** eksportuje listę z czasem UTC, trybem, jednostką oraz flagami przeciążenia i REL. Pobierz plik przed zamknięciem karty. Demo pozwala sprawdzić sterowanie bez miernika.

Panel obsługuje funkcje multimetru dostępne w opisanym protokole BLE. Funkcje konta FNIRSI, historia chmurowa, firmware, oscyloskop i generator są poza zakresem programu. Widok `/obs` pokazuje wyłącznie odczyt. Sterowanie jest dostępne w głównym panelu lokalnym.

Panel i OBS korzystają z jednej sesji BLE utrzymywanej przez skrypt. Zamknij aplikację FNIRSI na telefonie i zakończ trwające odczyty MCP przed uruchomieniem podglądu. Gdy zechcesz wrócić do sterowania przez MCP, zatrzymaj podgląd w terminalu przez Ctrl+C. Jeśli widzisz komunikat „Czekam na pomiar”, przełącz urządzenie na ekran multimetru i zwolnij HOLD. Serwer nasłuchuje na adresie lokalnym komputera.


## Narzędzia

| Narzędzie | Wynik lub działanie |
|---|---|
| `read_measurement()` | Świeży wynik, jednostka, tekst wyświetlacza, funkcja, zakres, REL, przeciążenie i czas. Przy OL wartość wynosi null. |
| `get_status()` | Ostatnie wskazanie, tryb, zakres, HOLD, REL oraz wartość odniesienia REL, jeśli miernik ją udostępnia. |
| `record_measurements(duration_s)` | Zapisuje powiadomienia z jednej sesji do nowego CSV. Zwraca ścieżkę na komputerze serwera, liczbę próbek i przeciążeń oraz min/średnią/max. |
| `watch_threshold(duration_s, direction, threshold, unit)` | Obserwuje wskazania do pierwszej próbki ściśle poniżej (`below`) lub powyżej (`above`) progu. Obsługuje V, A, Ω i F, z przeliczeniem przedrostków. |
| `set_mode(function, range_code="auto")` | Ustawia na mierniku funkcję i zakres. Zakresy: `auto`, `auto+`, indeks ręczny od `0` do `6` jako tekst, zależnie od funkcji. |
| `set_hold(enabled)` | Zamraża lub zwalnia wskazanie. Włączony HOLD może wstrzymać transmisję nowych pomiarów. |
| `set_relative(enabled)` | Włącza pomiar względem bieżącego wskazania albo wyłącza REL. |

Przykłady poleceń dla klienta MCP:

- „Zapisuj wskazania przez 60 sekund. Podaj plik CSV i średnie napięcie”.
- „Przez 120 sekund obserwuj, czy napięcie spadnie poniżej 4,8 V”. Ustaw limit czasu wywołania w kliencie dłuższy od czasu obserwacji i nawiązania połączenia.
- „Sprawdź, czy miernik ma włączony HOLD i jaki ma zakres”.

**Funkcje**: `dcv`, `acv`, `acdcv` (napięcie), `dca`, `aca`, `acdca` (prąd), `ohm`, `ohm_online`, `cap`, `diode`, `continuity`, `freq`, `temp`. Przed zmianą funkcji sprawdź podłączenie sond. Jednostki częstotliwości i temperatury wymagają weryfikacji. Polecenia sterujące zwracają potwierdzenie odbioru z miernika. Stan po zmianie sprawdzisz przez `get_status()`.

**Rejestracja i próg**. Czas wynosi od 1 do 3600 sekund. CSV domyślnie trafia do katalogu `recordings` obok server.py. Ścieżkę zmienisz przez `TMP610S_RECORD_DIR`. Każdy wiersz zawiera czas odbioru UTC, tryb, zakres, stan REL i wskazanie. Statystyki grupują wartości według funkcji, jednostki bazowej i stanu REL, pomijając OL. Powiadomienia mogą powtarzać tę samą wartość. Krótkie zdarzenie między próbkami może pozostać niewykryte. Obserwacja progu zgłasza błąd, gdy przez cały okres brakuje porównywalnych próbek.

![Widok miernika FNIRSI TMP-610S](https://www.fnirsi.com/cdn/shop/files/FNIRSI_TMP-610S_3-in-1_Digital_Multimeter_DSO_DDS_Generator_60_000_Counts_TRMS_Bluetooth_App_Sync_main.webp?v=1781784173&width=800)

![TMP-610S obok telefonu z aplikacją producenta](https://www.fnirsi.com/cdn/shop/files/FNIRSI_TMP-610S_3-in-1_Digital_Multimeter_DSO_DDS_Generator_60_000_Counts_TRMS_Bluetooth_App_Sync_1.webp?v=1781784173&width=800)

Zdjęcia produktowe pochodzą z [galerii FNIRSI](https://www.fnirsi.com/products/tmp-610s).

## Zgodność

| Model | Wynik |
|---|---|
| FNIRSI TMP-610S | Odczyt MCP sprawdzony na Windows przez ASUS USB-BT500. Próba napięcia stałego zwróciła 0,12 mV. Do sprawdzenia na Linuksie. |
| FNIRSI TMP-600 | Producent opisuje Bluetooth dla tej samej rodziny. Zgodność ramek i odczyt przez ten serwer wymagają próby na egzemplarzu TMP-600. |

[Opis protokołu BLE i kryteria zgodności kolejnego modelu](PROTOCOL.md)

## Instalacja na innym komputerze

Wymagane są Python 3.11 lub nowszy, Git i adapter BLE. Na Linuksie potrzebny jest działający BlueZ. Zamknij połączenie aplikacji telefonu z miernikiem. Polecenia wykonaj w katalogu zawierającym ten plik.

Windows (PowerShell)

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
codex mcp add tmp610s -- (Resolve-Path .venv/Scripts/python.exe).Path (Resolve-Path server.py).Path
```

Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
codex mcp add tmp610s -- "$PWD/.venv/bin/python" "$PWD/server.py"
```

W innym kliencie MCP wybierz transport stdio, jako polecenie podaj pełną ścieżkę do Pythona ze środowiska, a jako argument pełną ścieżkę do server.py. Gdy w pobliżu działa kilka mierników TMP-610S, ustaw zmienną środowiskową serwera `TMP610S_ADDRESS` na adres wybranego miernika.

Sterownik BLE pochodzi z [projektu fnirsi-remote](https://gitlab.com/geckopebble/fnirsi-remote). Wersję przypięto w requirements.txt.

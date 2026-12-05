# FNIRSI TMP-610S MCP

Lokalny serwer MCP łączy się z multimetrem TMP-610S przez Bluetooth LE. Klient MCP komunikuje się z serwerem przez stdio. Każde wywołanie zajmuje miernik na czas operacji, a kolejne wywołania czekają na zwolnienie połączenia.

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

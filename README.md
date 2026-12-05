# FNIRSI TMP-610S MCP

Lokalny serwer MCP przez stdio. Narzędzie `read_measurement()` otwiera połączenie BLE na czas odczytu. Zwraca wskazanie w jednostce miernika, tryb, zakres, stan REL, czas odczytu i flagę przeciążenia. Gdy miernik wskazuje OL, pole `value` ma wartość `null`. W trybie HOLD świeży pomiar może być niedostępny.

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


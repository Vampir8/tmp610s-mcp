# Protokół BLE multimetru TMP-610S

Poniższy przebieg sesji sprawdzono na fizycznym TMP-610S. Przykład ramki i pomiaru pochodzi z sesji BLE na Windows. Znaczenie pozostałych pól opisano na podstawie [kodu sterownika w wersji używanej przez serwer](https://gitlab.com/geckopebble/fnirsi-remote/-/blob/b4c26ab786aa70ac6d0fc6d1e97fb18665e2b6bf/tmp610s/protocol.py).

## Połączenie i pierwszy pomiar

1. Wyszukaj nazwę BLE `TMP-610S`. Miernik rozgłasza UUID `0xCCFE`.
2. Połącz się i włącz powiadomienia na charakterystyce `0xFFE4` w usłudze `0xFFCC`.
3. Przez charakterystykę `0xFFE9` w usłudze `0xFFE5` wyślij zapis z odpowiedzią GATT. Pierwsze żądanie zapisuje sześć bajtów ASCII `FNIRSI` do rejestru `0x0011`.
4. Sterownik odczytuje kolejno grupy rejestrów `0015, 0016, 1006` oraz `1001, 1002, 1008, 1003`. Miernik zwraca tryb i pomiary. Odpowiedź protokołu z flagą `A0` wymaga ACK z tym samym numerem sekwencji.
5. Kolejne wyniki przychodzą w powiadomieniach jako rejestr `0x1002`. Buforuj strumień i wydzielaj ramki według długości. W jednym powiadomieniu mogą przyjść dwie ramki.

## Format na przewodzie

| Pole | Rozmiar | Interpretacja |
|---|---|---|
| Początek | 2 bajty | `AA 55` |
| Adres, flagi, komenda | po 1 bajcie | Adres `10`. Flagi hex: `20` żądanie hosta, `00` ACK hosta, `80` transmisja miernika, `A0` odpowiedź wymagająca ACK. Komendy: `01` ACK, `02` odczyt/zapis, `03` dane. |
| Sekwencja, długość danych | po 2 bajty | Liczby big-endian. ACK powtarza numer potwierdzanej ramki. |
| Dane | według długości | Rekordy TLV: numer rejestru i długość po 2 bajty big-endian, następnie wartość. |
| CRC | 2 bajty | CRC-16/MODBUS od adresu do końca danych, zapis big-endian. Dla ACK miernika sterownik uwzględnia wariant CRC obliczany tylko po bajtach o indeksach 2–11. |

Pierwsza ramka z udanej sesji (zapis rejestru identyfikującego sesję, sekwencja 1):

```text
AA 55 10 20 02 00 01 00 0A 00 11 00 06 46 4E 49 52 53 49 46 4F
```

## Dekodowanie pomiaru

Przykładowy rekord z odpowiedzi miernika:

```text
10 02 00 0A | 01 01 07 00 | 3D BE F1 61 | 02 01
```

Rejestr `1002` niesie 10 bajtów wartości. W tym przykładzie funkcja to napięcie stałe (`01`), a zakres to AUTO (`07`). Bajty 4–7 kodują liczbę zmiennoprzecinkową IEEE 754 big-endian. Bajt 8 określa liczbę miejsc po przecinku, a bajt 9 jednostkę. Tu `02 01` oznacza dwa miejsca i mV. Wynik na wyświetlaczu to **0,09 mV**. Wzorzec `7F 7F FF FF` oznacza przeciążenie (OL), dla którego MCP zwraca `value: null`.

Sterownik odczytuje stan HOLD i REL z odpowiedzi miernika. Żądanie o zerowej długości dla rejestrów `1005` (HOLD) i `1007` (REL) może przełączyć te funkcje. [Opis obserwacji autora sterownika](https://gitlab.com/geckopebble/fnirsi-remote/-/blob/b4c26ab786aa70ac6d0fc6d1e97fb18665e2b6bf/docs/PROTOCOL.md)

## Jak potwierdzić kolejny model

FNIRSI wymienia TMP-600 i TMP-610S w jednej rodzinie z obsługą aplikacji Bluetooth. Nie znaleziono potwierdzonego odczytu rejestru `1002` z TMP-600 tym sterownikiem. Aby dopisać zgodny model, zanotuj wersję firmware, potwierdź usługi GATT oraz inicjalizację sesji i porównaj dwa różne odczyty MCP z wyświetlaczem, wraz z jednostką i pozycją przecinka. Przy innej nazwie reklamowej można wskazać adres przez `TMP610S_ADDRESS`. [Dane producenta](https://www.fnirsi.com/products/tmp-610s)

## Sterowanie multimetrem

| Rejestr | Operacja sterownika |
|---|---|
| `1004` | Zapis dwóch bajtów: kod funkcji, kod zakresu. Napięcie stałe w AUTO ma wartość `01 07`. |
| `1005` | HOLD. Jawny zapis `01` zamraża wskazanie, `00` je zwalnia. |
| `1007` | REL. Zapis `01` ustala odniesienie, `00` wyłącza pomiar względny. |
| `1003` | Wartość odniesienia REL: float32 big-endian, liczba miejsc po przecinku, jednostka. |

Serwer oblicza statystyki i sprawdza próg na komputerze na podstawie powiadomień z rejestru `1002`. Zegar komputera nadaje próbkom czas odbioru. [Implementacja sterownika](https://gitlab.com/geckopebble/fnirsi-remote/-/blob/b4c26ab786aa70ac6d0fc6d1e97fb18665e2b6bf/tmp610s/client.py)

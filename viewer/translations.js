const translations = {
  en: {
    name: "English",
    title: "TMP-610S dashboard", language: "Language", overlay: "OBS overlay ↗",
    reading: "Meter reading", multimeter: "Multimeter", extremaLabel: "Minimum and maximum over the last 60 seconds",
    controls: "Meter controls", function: "Function", range: "Range", manual: "Manual {index}",
    apply: "Apply", probeHint: "Check the probe jacks and connections before changing the function.",
    save: "Save reading", export: "Download CSV", saved: "Saved readings",
    chart: "Measurement trend", window: "Last 60 s", chartLabel: "Chart of readings over the last 60 seconds",
    now: "Now", noSamples: "No samples", extrema: "Min {min} · Max {max} {unit} / 60 s",
    reference: "REL reference: {value}", sending: "Sending command…", demoAck: "Command completed in demo mode.",
    meterAck: "Meter acknowledged the command.", failed: "Command failed.",
    errors: {
      local_only: "Send commands from the local dashboard.",
      invalid_command: "Invalid command.", disconnected: "Meter is disconnected.",
      no_ack: "The meter did not acknowledge the command."
    },
    status: {
      connecting: "Connecting…", disconnected: "Looking for the meter…", waiting: "Waiting for a reading",
      hold: "HOLD · last reading", live: "Live", demo: "Demo · simulated readings", offline: "Server unavailable"
    },
    modes: {
      dcv: "DC voltage", acv: "AC voltage", acdcv: "AC+DC voltage", dca: "DC current",
      aca: "AC current", acdca: "AC+DC current", ohm: "Resistance", ohm_online: "In-circuit resistance",
      cap: "Capacitance", diode: "Diode test", continuity: "Continuity", freq: "Frequency", temp: "Temperature"
    }
  },
  pl: {
    name: "Polski",
    title: "Podgląd TMP-610S", language: "Język", overlay: "Widok OBS ↗",
    reading: "Odczyt miernika", multimeter: "Multimetr", extremaLabel: "Minimum i maksimum z ostatnich 60 sekund",
    controls: "Sterowanie multimetrem", function: "Funkcja", range: "Zakres", manual: "Ręczny {index}",
    apply: "Zastosuj", probeHint: "Przed zmianą funkcji sprawdź gniazda i podłączenie sond.",
    save: "Zapisz wskazanie", export: "Pobierz CSV", saved: "Zapisane wskazania",
    chart: "Przebieg pomiaru", window: "Ostatnie 60 s", chartLabel: "Wykres odczytów z ostatnich 60 sekund",
    now: "Teraz", noSamples: "Brak próbek", extrema: "Min {min} · Maks {max} {unit} / 60 s",
    reference: "Odniesienie REL: {value}", sending: "Wysyłam polecenie…", demoAck: "Polecenie wykonane w demo.",
    meterAck: "Miernik potwierdził odbiór polecenia.", failed: "Polecenie nie powiodło się.",
    errors: {
      local_only: "Wyślij polecenie z lokalnego panelu.",
      invalid_command: "Nieprawidłowe polecenie.", disconnected: "Brak połączenia z miernikiem.",
      no_ack: "Miernik nie potwierdził polecenia."
    },
    status: {
      connecting: "Łączenie…", disconnected: "Szukam miernika…", waiting: "Czekam na pomiar",
      hold: "HOLD · ostatni pomiar", live: "Na żywo", demo: "Demo · dane symulowane", offline: "Serwer niedostępny"
    },
    modes: {
      dcv: "Napięcie DC", acv: "Napięcie AC", acdcv: "Napięcie AC+DC", dca: "Prąd DC",
      aca: "Prąd AC", acdca: "Prąd AC+DC", ohm: "Rezystancja", ohm_online: "Rezystancja w obwodzie",
      cap: "Pojemność", diode: "Test diody", continuity: "Ciągłość", freq: "Częstotliwość", temp: "Temperatura"
    }
  }
};

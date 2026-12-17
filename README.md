# RoboStock

**RoboStock** to prosta aplikacja webowa do ewidencjonowania sprzętu w sali robotycznej.  
Pozwala prowadzić listę wyposażenia, tworzyć projekty oraz rejestrować, kto i ile sprzętu pobrał.



## Funkcje

- Dodawanie sprzętu: nazwa, ilość i miejsce przechowywania.
- Lista sprzętu z wyszukiwarką.
- Tworzenie projektów z nazwą i listą uczestników.
- Edytowanie istniejących projektów i ich uczestników.
- Pobieranie sprzętu na wybrany projekt i przypisaną do niego osobę.
- Zwracanie całości lub części pobranego sprzętu.
- Kontrola dostępnej ilości — serwer nie pozwala pobrać więcej sztuk, niż jest dostępnych.
- Okna operacji i komunikatów wyświetlane bezpośrednio na stronie.
- Wspólna baza danych SQLite przechowywana na komputerze-serwerze.

## Wymagania

- Python 3.9 lub nowszy.
- Przeglądarka internetowa.


## Uruchomienie

1. Pobierz i rozpakuj projekt.
2. Otwórz terminal w folderze, w którym znajduje się `server.py`.
3. Uruchom serwer:

   ```bash
   python server.py
   ```

4. Otwórz w przeglądarce adres:

   [http://localhost:8000](http://localhost:8000) 

Serwer działa do momentu zamknięcia terminala lub zatrzymania procesu (np. `Ctrl+C`).

## Dostęp z innych komputerów w sieci lokalnej

1. Uruchom `server.py` na komputerze, który ma pełnić rolę serwera.
2. Sprawdź lokalny adres IP tego komputera:
   - Windows: `ipconfig`
   - Linux: `ip addr`
3. Na pozostałych urządzeniach podłączonych do tej samej sieci Wi-Fi/LAN otwórz:

   ```text
   http://ADRES_IP_SERWERA:8000
   ```

Przykład: `http://192.168.1.25:8000`.

Komputer-serwer musi być włączony, a serwer Python musi działać. Jeśli zapora systemowa zapyta o dostęp do sieci, zezwól na połączenia w sieci prywatnej.

## Własny adres, np. `example.local`

Możesz otwierać RoboStock także pod własną nazwą, np. `http://example.local:8000`. Sama aplikacja obsługuje takie żądania, ale nazwa `example.local` musi wskazywać na adres IP komputera-serwera (ustawienie DNS w routerze lub wpis w pliku `hosts` na każdym urządzeniu).

Przykład wpisu w pliku `hosts` (zamień adres IP na IP komputera, na którym działa RoboStock):

```text
192.168.1.25 example.local
```

- **Windows:** edytuj jako administrator plik `C:\\Windows\\System32\\drivers\\etc\\hosts`.
- **Linux/macOS:** edytuj `/etc/hosts`.

Następnie otwórz `http://example.local:8000`. Jeśli chcesz używać dokładnie `http://example.local` bez `:8000`, potrzebny jest dodatkowy reverse proxy lub konfiguracja serwera na porcie 80.


## Pliki i baza danych

Wszystkie pliki aplikacji znajdują się w jednym folderze:

```text
RoboStock/
├── server.py
├── ewidencja.db
└── README.md
```

- `server.py` — serwer HTTP, logika aplikacji i interfejs strony.
- `ewidencja.db` — baza SQLite tworzona automatycznie przy pierwszym uruchomieniu.
- `README.md` — instrukcja obsługi i uruchomienia.

**Nie usuwaj ani nie podmieniaj `ewidencja.db`, jeśli chcesz zachować zapisane dane.** Wszystkie urządzenia łączące się z tym samym serwerem korzystają z tej samej bazy.

## Kopia zapasowa

Aby wykonać kopię danych:

1. Zatrzymaj serwer (`Ctrl+C` w terminalu).
2. Skopiuj plik `ewidencja.db` w bezpieczne miejsce.
3. Uruchom ponownie serwer.

Aby przywrócić dane, zatrzymaj serwer i umieść kopię `ewidencja.db` z powrotem w folderze aplikacji.

## Bezpieczeństwo

To podstawowa wersja przeznaczona do zaufanej sieci lokalnej. Aplikacja nie ma systemu kont użytkowników, logowania ani szyfrowania połączenia. Nie wystawiaj jej bezpośrednio do publicznego internetu bez dodania odpowiednich zabezpieczeń.

## Autor

**bosswvw**

Projekt: **RoboStock** — ewidencja sali robotycznej.

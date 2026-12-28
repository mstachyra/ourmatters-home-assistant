<img src="custom_components/ourmatters/brand/icon@2x.png" alt="" width="96">

# OurMatters dla Home Assistant

Wspólne listy zadań i zakupów domowników w Home Assistant: na dashboardzie, w automatyzacjach i w poleceniach głosowych. Integracja łączy się z Twoim serwerem OurMatters i pokazuje zmiany na żywo.

**[Pobierz ourmatters.zip](https://github.com/mstachyra/ourmatters-home-assistant/releases/latest/download/ourmatters.zip)** · [Wszystkie wydania](https://github.com/mstachyra/ourmatters-home-assistant/releases) · [Zgłoś problem](https://github.com/mstachyra/ourmatters-home-assistant/issues)

## Co daje

- **Listy jako encje `todo`**, które działają z wbudowanym panelem „Listy zadań” i Assist.
- **Karta dashboardu** z zakupami według alejek, terminami, osobami i Magazynem.
- **Magazyn**: ile sztuk stałych produktów jest w domu i czego brakuje.
- **Akcje, zdarzenia i sensory** do automatyzacji.
- **Narzędzia dla Assist**: „dodaj dwa jogurty i chleb”, „ile mamy mleka?”.

Opis wszystkich funkcji z przykładami: [docs/uzycie.md](docs/uzycie.md).

## Wymagania

- Home Assistant **2026.11** lub nowszy (przetestowano na 2026.11.2).
- Działający serwer OurMatters i konto na nim. Adres serwera, np. `http://tasks.lan:8128`, musi się otwierać i z Home Assistant, i z Twojej przeglądarki.

## Instalacja

### Krok 1. Sprawdź adres powrotu

Po zalogowaniu OurMatters odsyła przeglądarkę do Home Assistant. **Jeśli używasz My Home Assistant (jest włączone domyślnie), nic nie zmieniaj** i przejdź do kroku 2.

<details>
<summary>Nie używam My Home Assistant albo HA działa bez internetu</summary>

Dopisz adres swojego HA w pliku `.env` serwera OurMatters. Kilka adresów rozdziel przecinkami:

```text
OM_HA_REDIRECT_URIS=https://my.home-assistant.io/redirect/oauth,http://homeassistant.local:8123/auth/external/callback
```

Potem uruchom ponownie API:

```powershell
docker compose up -d api
```

</details>

### Krok 2. Zainstaluj integrację

Wybierz **jeden** sposób. HACS sam przypomina o aktualizacjach, a plik ZIP nie wymaga niczego dodatkowego.

#### Sposób A: HACS

[![Otwórz repozytorium w HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mstachyra&repository=ourmatters-home-assistant&category=integration)

1. Kliknij przycisk powyżej. Możesz też dodać repozytorium ręcznie: HACS → menu ⋮ → **Niestandardowe repozytoria**, adres `https://github.com/mstachyra/ourmatters-home-assistant`, typ **Integracja**.
2. Otwórz „OurMatters” i kliknij **Pobierz**.
3. Uruchom ponownie Home Assistant.

#### Sposób B: ręcznie z pliku ZIP

1. Pobierz **[ourmatters.zip](https://github.com/mstachyra/ourmatters-home-assistant/releases/latest/download/ourmatters.zip)**.
2. Rozpakuj go w katalogu konfiguracji Home Assistant, czyli tam, gdzie jest `configuration.yaml`. Powinno powstać:

   ```text
   <config>/
   ├── configuration.yaml
   └── custom_components/
       └── ourmatters/
           ├── manifest.json
           └── …
   ```

   - **HA OS:** otwórz katalog konfiguracji przez dodatek Samba share i skopiuj do niego rozpakowany katalog `custom_components`. Jeśli już go masz, połącz oba.
   - **HA w Dockerze:** rozpakuj w katalogu zamontowanym jako `/config`.
3. Uruchom ponownie Home Assistant (Ustawienia → System).

<details>
<summary>To samo w terminalu Home Assistant</summary>

```sh
cd /config
wget -O /tmp/ourmatters.zip https://github.com/mstachyra/ourmatters-home-assistant/releases/latest/download/ourmatters.zip
rm -rf custom_components/ourmatters
unzip /tmp/ourmatters.zip
```

</details>

### Krok 3. Dodaj integrację

[![Dodaj integrację](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ourmatters)

1. Kliknij przycisk powyżej albo wybierz Ustawienia → Urządzenia oraz usługi → **Dodaj integrację** → **OurMatters**.
2. Podaj adres serwera OurMatters, ten sam, który otwierasz w przeglądarce.
3. Zaloguj się i kliknij **Zezwól**.
4. Jeśli należysz do kilku przestrzeni, wybierz jedną. Kolejne dodasz później w ten sam sposób.

### Krok 4. Dodaj kartę

> [!IMPORTANT]
> Po instalacji i po każdej aktualizacji zrób **obie** rzeczy, bo bez nich karty może nie być na liście:
>
> 1. **Uruchom ponownie Home Assistant** (Ustawienia → System).
> 2. **Odśwież stronę w przeglądarce** skrótem **Ctrl+F5** (na Macu **Cmd+Shift+R**). Otwarta karta przeglądarki pamięta starą wersję strony i sam restart HA jej nie odświeża.

Otwórz dashboard, kliknij ołówek, a potem **Dodaj kartę**. Dalej są dwie drogi.

**Jedna lista, od razu otwarta**

1. Na zakładce **Według encji** wyszukaj i kliknij listę, np. „Spożywcze”.
2. Przewiń sugestie do sekcji **Społeczność** i kliknij kartę **OurMatters**. Karta „Lista zadań” powyżej to standardowa karta HA, bez kategorii i Magazynu.

   ![Karta OurMatters w sugestiach po wybraniu listy](docs/img/karta-sugestia.png)

**Kafelki wszystkich list albo własne ustawienia**

1. Na zakładce **Według karty** wpisz `OurMatters` i kliknij kartę.

   ![Zakładka „Według karty” z wyszukaną kartą OurMatters](docs/img/karta-wybor.png)

2. Wybierz, co karta ma pokazywać. Wszystkie pola mogą zostać puste, wtedy zobaczysz kafelki wszystkich list.

   - **Przestrzeń:** pole jest tylko wtedy, gdy masz ich kilka. Puste oznacza pierwszą.
   - **Lista:** lista z tej przestrzeni, która ma się od razu otworzyć.
   - **Tytuł:** zastępuje nazwę listy w nagłówku, więc zwykle zostaw go pustym.

   ![Konfiguracja karty z wybraną przestrzenią i listą](docs/img/karta-konfiguracja.png)

3. Kliknij **Zapisz**.

| Wszystkie listy | Jedna lista | Magazyn |
| --- | --- | --- |
| ![Kafelki wszystkich list](docs/img/karta-kafelki.png) | ![Lista zakupów według kategorii](docs/img/karta-lista.png) | ![Magazyn ze stanem produktów](docs/img/karta-magazyn.png) |
| Kliknij kafelek, żeby otworzyć listę | Kupione są zwinięte na dole. „Usuń” kasuje je u wszystkich domowników | Otwiera go ikona pudełka w nagłówku listy zakupów |

Zasobu dashboardu nie trzeba dodawać, integracja robi to sama. Pozostałe opcje i przykłady YAML: [docs/uzycie.md](docs/uzycie.md#karta-customourmatters-card).

## Aktualizacja

- **HACS:** zainstaluj aktualizację, uruchom ponownie HA i odśwież stronę w przeglądarce (**Ctrl+F5**).
- **ZIP:** usuń katalog `custom_components/ourmatters`, rozpakuj nowy plik, uruchom ponownie HA i odśwież stronę w przeglądarce (**Ctrl+F5**). Konfiguracja zostaje.

## Odinstalowanie

1. Usuń karty OurMatters z dashboardów i wpisy integracji w Ustawienia → Urządzenia oraz usługi.
2. Usuń integrację w HACS albo skasuj katalog `custom_components/ourmatters`.
3. Uruchom ponownie HA. Listy zostają na serwerze OurMatters.

## Rozwiązywanie problemów

| Objaw | Przyczyna i rozwiązanie |
| --- | --- |
| „Nie można połączyć się z serwerem” przy dodawaniu | HA nie widzi adresu. Sprawdź z kontenera/hosta HA, czy otwiera się `<adres>/.well-known/oauth-authorization-server` |
| Strona OurMatters „Nieprawidłowy adres przekierowania” | Adres powrotu HA nie jest w `OM_HA_REDIRECT_URIS` ([krok 1](#krok-1-sprawdź-adres-powrotu)) |
| Po logowaniu przeglądarka nie wraca do HA | My Home Assistant nie zna adresu HA albo brak internetu. Ustaw adres na my.home-assistant.io albo użyj adresu `…/auth/external/callback` |
| Karta: „Integracja OurMatters nie jest skonfigurowana” | Brak załadowanego wpisu integracji |
| Karta nie pojawia się w wyborze kart | Szukaj na zakładce **Według karty**, a na „Według encji” w sekcji „Społeczność”, pod standardowymi kartami. Uruchom ponownie HA, a potem odśwież stronę przez **Ctrl+F5** ([krok 4](#krok-4-dodaj-kartę)). Jeśli to nie pomoże, wyczyść pamięć podręczną przeglądarki i sprawdź w konsoli wpis „ourmatters-card” |
| Zmiany nie przychodzą na żywo | WebSocket przez proxy: upewnij się, że `/ws` przechodzi przez Caddy/tunel. Logi: `logger: logs: custom_components.ourmatters: debug` |
| Po ręcznej instalacji nie ma „OurMatters” na liście integracji | Sprawdź, czy istnieje `<config>/custom_components/ourmatters/manifest.json` (bez dodatkowego katalogu po drodze) i czy HA był uruchomiony ponownie |

## Przejście z komponentu `tasks`

Do wersji 0.3.0 integracja miała domenę `tasks` i kartę `custom:tasks-card`. Home Assistant nie przenosi konfiguracji między domenami, więc:

1. Usuń wpisy starej integracji OurMatters i katalog `<config>/custom_components/tasks`.
2. Zainstaluj tę wersję, uruchom ponownie HA i dodaj integrację od nowa ([krok 3](#krok-3-dodaj-integrację)). Listy i Magazyn są na serwerze OurMatters, więc nic z nich nie zginie. Opcje integracji ustaw ponownie.
3. Popraw automatyzacje, skrypty i dashboardy:

| Było | Jest |
| --- | --- |
| akcje `tasks.…`, np. `tasks.add_item`, `tasks.adjust_stock` | `ourmatters.…`, np. `ourmatters.add_item`, `ourmatters.adjust_stock` |
| zdarzenia `tasks_item_…` i `tasks_product_…` | `ourmatters_item_…` i `ourmatters_product_…` |
| `custom:tasks-card` | `custom:ourmatters-card` (usuń też stare `entry_id`, jeśli było ustawione) |
| narzędzia Assist `tasks_…` | `ourmatters_…`; w ustawieniach agenta zaznacz ponownie API „OurMatters <przestrzeń>” |

## Dla programistów

Budowanie, testy i wydawanie wersji: [docs/rozwoj.md](docs/rozwoj.md).

## Licencja

[MIT](LICENSE). Karta zawiera bibliotekę Lit, zob. [THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES).

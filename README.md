# OurMatters dla Home Assistant

Integracja `ourmatters` z kartą dashboardu podłącza do Home Assistant jedną przestrzeń OurMatters, czyli wspólne listy zadań i zakupów domowników. Wymaga działającego serwera OurMatters. Kod: [custom_components/ourmatters](custom_components/ourmatters), karta: [ha-card](ha-card).

Co daje:

- **Encje `todo.*`**: każda lista OurMatters to lista zadań HA. Działa wbudowany panel „Listy zadań”, karta To-do list, intencje głosowe Assist dla list i akcje `todo.*`.
- **Sensory**: liczba otwartych zadań, zadań po terminie i pozycji do kupienia.
- **Zdarzenia** `ourmatters_item_added`, `ourmatters_item_completed`, `ourmatters_item_updated`, `ourmatters_item_removed` jako wyzwalacze automatyzacji.
- **Akcje** `ourmatters.add_item` i `ourmatters.complete_item` z polami, których nie ma w `todo.*` (ilość, jednostka, kategoria, priorytet, osoba, powiązana encja).
- **Kartę `custom:ourmatters-card`**: przegląd list, lista zakupów pogrupowana według kategorii (kolejność alejek) z ilościami, lista zadań z terminami, priorytetami i osobami, edycja pozycji, nowe listy.
- **Narzędzia dla Assist (LLM)**: agent konwersacji w HA (Anthropic, OpenAI, Google, Ollama i inne) może czytać listy, dodawać produkty z ilością i kategorią, dodawać zadania z terminem i osobą, odhaczać i usuwać pozycje. Opis w sekcji [Assist i agenci konwersacji](#assist-i-agenci-konwersacji).
- **Zmiany na żywo**: integracja ma stałe połączenie WebSocket z OurMatters. Zmiana z aplikacji web, telefonu czy od agenta AI pojawia się w HA w ułamku sekundy (w teście 0,05 s).

Przetestowano na Home Assistant **2026.11.2**.

## Wymagania

- Działający OurMatters (API, Caddy) osiągalny z Home Assistant, np. `http://tasks.lan:8128` w LAN albo `https://tasks.twojadomena.pl`.
- Konto OurMatters, które należy do przestrzeni, którą chcesz podpiąć. Integracja działa z uprawnieniami tego konta.
- Home Assistant 2026.11 lub nowszy.

## Krok 1. Adres powrotu po logowaniu (serwer OurMatters)

Integracja loguje się do OurMatters przez OAuth2 z PKCE jako wbudowany klient `ourmatters-home-assistant`. Po zalogowaniu OurMatters przekierowuje przeglądarkę z powrotem do HA, a ten adres musi być na liście dozwolonych.

| Jak HA obsługuje przekierowanie | Co ustawić w `.env` OurMatters |
| --- | --- |
| Integracja **My Home Assistant** jest włączona (domyślnie, przez `default_config`) | Nic, domyślnie dozwolony jest `https://my.home-assistant.io/redirect/oauth` |
| Bez My Home Assistant (np. HA bez internetu) | `OM_HA_REDIRECT_URIS=http://<adres HA>:8123/auth/external/callback` |
| Obie możliwości | Oba adresy po przecinku |

Przykład:

```text
OM_HA_REDIRECT_URIS=https://my.home-assistant.io/redirect/oauth,http://homeassistant.local:8123/auth/external/callback
```

Po zmianie `.env` uruchom ponownie API:

```powershell
docker compose up -d api
```

My Home Assistant przekierowuje przez stronę `my.home-assistant.io`, więc przeglądarka potrzebuje wtedy internetu. Przy pierwszym użyciu strona zapyta o adres Twojego HA.

## Krok 2. Instalacja komponentu

### Przez HACS

1. HACS → menu ⋮ → Niestandardowe repozytoria → adres `https://github.com/mstachyra/ourmatters-home-assistant`, typ **Integracja**.
2. Wyszukaj „OurMatters”, pobierz, uruchom ponownie HA.

### Ręcznie

1. Skopiuj katalog `custom_components/ourmatters` z tego repozytorium do katalogu konfiguracji HA, tak żeby powstał `<config>/custom_components/ourmatters/manifest.json`.
   - HA OS / Supervised: przez dodatek Samba share albo File editor / Studio Code Server.
   - HA w Dockerze: do katalogu zamontowanego jako `/config`.
2. Uruchom ponownie Home Assistant (Ustawienia → System → Uruchom ponownie).

Plik karty (`custom_components/ourmatters/frontend/ourmatters-card.js`) jest częścią komponentu. Integracja sama go serwuje i rejestruje w interfejsie, więc nie trzeba dodawać zasobu dashboardu ręcznie.

### Przejście z komponentu `tasks`

Do wersji 0.2.0 integracja miała domenę `tasks` i kartę `custom:tasks-card`. Home Assistant nie przenosi konfiguracji między domenami, więc:

1. Usuń wpisy starej integracji OurMatters i katalog `<config>/custom_components/tasks`.
2. Zainstaluj tę wersję, uruchom ponownie HA i dodaj integrację od nowa (krok 3). Listy są na serwerze OurMatters, więc nic z nich nie zginie. Opcję edycji z karty ustaw ponownie.
3. Popraw automatyzacje, skrypty i dashboardy:

| Było | Jest |
| --- | --- |
| `tasks.add_item`, `tasks.complete_item` | `ourmatters.add_item`, `ourmatters.complete_item` |
| `tasks_item_added`, `tasks_item_completed`, `tasks_item_updated`, `tasks_item_removed` | `ourmatters_item_added`, `ourmatters_item_completed`, `ourmatters_item_updated`, `ourmatters_item_removed` |
| `custom:tasks-card` | `custom:ourmatters-card` (usuń też stare `entry_id`, jeśli było ustawione) |
| narzędzia Assist `tasks_…` | `ourmatters_…`; w ustawieniach agenta zaznacz ponownie API „OurMatters <przestrzeń>” |

## Krok 3. Dodanie integracji

1. Ustawienia → Urządzenia oraz usługi → **Dodaj integrację** → wyszukaj **OurMatters**.
2. Podaj adres serwera OurMatters, ten sam, który otwierasz w przeglądarce (np. `http://tasks.lan:8128`). Integracja sprawdza, czy pod tym adresem działa OurMatters.
3. Otworzy się logowanie OurMatters. Zaloguj się, a na ekranie zgody kliknij **Zezwól** (ekran pokazuje „Home Assistant” i adres powrotu).
4. Jeśli konto należy do kilku przestrzeni, wybierz jedną. Kolejne przestrzenie dodajesz jako osobne wpisy („Dodaj usługę”).

Wpis nazywa się „<przestrzeń> (<użytkownik>)”. Urządzenie „OurMatters <przestrzeń>” grupuje encje.

Adres serwera musi być osiągalny i z HA (wywołania API, WebSocket), i z przeglądarki, w której klikasz logowanie.

## Encje

| Encja | Przykład | Opis |
| --- | --- | --- |
| Lista | `todo.ourmatters_dom_zakupy` | Stan: liczba otwartych pozycji. Ikona: ikona listy z OurMatters (`mdi:…`) albo domyślna dla typu. Atrybuty: `list_id`, `list_type`, `space_id` |
| Otwarte zadania | `sensor.ourmatters_dom_open_tasks` | Otwarte pozycje na listach typu „todo”. Atrybuty: `lists` (liczba na listę), `items` (do 20 tytułów) |
| Zadania po terminie | `sensor.ourmatters_dom_overdue_tasks` | Termin bez godziny obowiązuje do końca dnia |
| Do kupienia | `sensor.ourmatters_dom_to_buy` | Otwarte pozycje na listach zakupów |

Nowe listy w OurMatters od razu dostają encję, a usunięte i zarchiwizowane znikają.

**Co działa w encji `todo`:**

| Funkcja | Zakupy | Zadania |
| --- | --- | --- |
| Dodawanie, odhaczanie, zmiana nazwy, usuwanie | tak | tak |
| Opis (= notatka OurMatters) | tak | tak |
| Termin (data albo data z godziną) | — | tak |
| Zmiana kolejności (przeciąganie) | tak | tak |

Wbudowane widoki HA nie pokazują ilości, kategorii, sklepu, priorytetu ani osoby. Do tego służy karta `ourmatters-card` i akcja `ourmatters.add_item`.

## Akcje

### `ourmatters.add_item`

| Pole | Wymagane | Opis |
| --- | --- | --- |
| `entity_id` | tak | Encja `todo` listy OurMatters |
| `title` | tak | Nazwa |
| `quantity`, `unit`, `category` | | Tylko listy zakupów. Kategoria po nazwie, np. „Nabiał” albo fragment „nabia”. Na liście z wyłączonymi kategoriami jest pomijana |
| `due`, `priority` (0–3), `assignee` | | Tylko listy zadań. `assignee`: nazwa albo e-mail członka przestrzeni |
| `notes` | | Notatka |
| `ha_entity_id` | | Powiązana encja HA, np. sensor pralki |
| `skip_if_exists` | | Nie dodawaj, jeśli na liście jest już otwarta pozycja o tej nazwie |

Akcja może zwrócić odpowiedź (`response_variable`) z utworzoną pozycją i polem `created`.

```yaml
action: ourmatters.add_item
data:
  entity_id: todo.ourmatters_dom_zakupy
  title: Mleko
  quantity: 2
  unit: l
  category: Nabiał
  skip_if_exists: true
```

### `ourmatters.complete_item`

| Pole | Wymagane | Opis |
| --- | --- | --- |
| `entity_id` | tak | Encja `todo` listy |
| `item` | tak | Nazwa (bez wielkości liter) albo identyfikator pozycji |
| `done` | | `false` przywraca pozycję; domyślnie `true` |

Standardowe akcje `todo.add_item`, `todo.update_item`, `todo.remove_item` i `todo.get_items` też działają na listach OurMatters.

## Zdarzenia

| Zdarzenie | Kiedy |
| --- | --- |
| `ourmatters_item_added` | Nowa pozycja (z dowolnego klienta: web, telefon, HA, agent AI) |
| `ourmatters_item_completed` | Pozycja oznaczona jako zrobiona |
| `ourmatters_item_updated` | Inna zmiana pozycji; pole `changed` zawiera listę zmienionych pól |
| `ourmatters_item_removed` | Usunięcie pozycji |

Dane zdarzenia: `space_id`, `list_id`, `list_name`, `list_type`, `entity_id` (encja todo), `item_id`, `title`, `status`, `quantity`, `unit`, `due_at`, `assignee_id`, `ha_entity_id`, `actor`.

`actor` mówi, kto zmienił pozycję, np. `user:<id>:ourmatters-web` (aplikacja web) albo `user:<id>:ourmatters-home-assistant|ha:user:Marcin` (użytkownik HA). Pozwala to np. nie reagować na zmiany wykonane przez samą automatyzację.

### Przykłady automatyzacji

Koniec prania tworzy zadanie:

```yaml
alias: Pranie skończone
triggers:
  - trigger: numeric_state
    entity_id: sensor.pralka_moc
    below: 5
    for: "00:05:00"
actions:
  - action: ourmatters.add_item
    data:
      entity_id: todo.ourmatters_dom_do_zrobienia
      title: Rozwieś pranie
      ha_entity_id: sensor.pralka_moc
      skip_if_exists: true
```

Odhaczenie zadania włącza scenę:

```yaml
alias: Dzieci śpią
triggers:
  - trigger: event
    event_type: ourmatters_item_completed
    event_data:
      title: Podłóż dzieci spać
actions:
  - action: scene.turn_on
    target:
      entity_id: scene.wieczor
```

Powiadomienie o nowej pozycji na liście zakupów (otwarta kwestia 6: powiadomienia przez aplikację HA):

```yaml
alias: Nowe zakupy
triggers:
  - trigger: event
    event_type: ourmatters_item_added
    event_data:
      list_type: shopping
conditions:
  - condition: template
    value_template: "{{ 'ha:user:' not in trigger.event.data.actor }}"
actions:
  - action: notify.mobile_app_telefon
    data:
      title: Zakupy
      message: "Dodano: {{ trigger.event.data.title }}"
```

## Karta `custom:ourmatters-card`

Karta jest dostępna po instalacji komponentu: Edytuj dashboard → Dodaj kartę → **OurMatters**. Ma też edytor wizualny.

| Opcja | Opis |
| --- | --- |
| `title` | Tytuł karty (domyślnie nazwa przestrzeni albo listy) |
| `list` | Od razu otwiera jedną listę: nazwa, identyfikator albo encja `todo.*`. Bez przycisku powrotu |
| `types` | Typy list na przeglądzie: `shopping`, `todo` |
| `show_done` | Rozwija od razu pozycje kupione/zrobione |
| `entry_id` | Wpis integracji (przestrzeń), gdy skonfigurowano kilka; domyślnie pierwszy |

Przegląd wszystkich list na głównym dashboardzie:

```yaml
type: custom:ourmatters-card
```

Sama lista zakupów na tablecie w kuchni:

```yaml
type: custom:ourmatters-card
list: Zakupy
show_done: false
```

Tylko listy zadań:

```yaml
type: custom:ourmatters-card
title: Do zrobienia
types: [todo]
```

**Widoki karty:**

1. **Listy**: kafelki z ikoną, nazwą i liczbą otwartych pozycji, przycisk „Nowa lista” (z wyborem ikony, typu i tego, czy lista zakupów grupuje produkty według kategorii).
2. **Zakupy**: szybkie dodawanie (nazwa, ilość, jednostka, kategoria), pozycje pogrupowane według kategorii w kolejności alejek, kupione zwinięte na dole z przyciskiem usunięcia. Przycisk obok tytułu ukrywa albo pokazuje kategorie tej listy, dla wszystkich osób i we wszystkich aplikacjach.
3. **Zadania**: szybkie dodawanie z terminem, sortowanie według terminu i priorytetu, grupa „Po terminie”, osoba przypisana.
4. **Edycja pozycji** (kliknięcie w pozycję): pola zależne od typu listy, przeniesienie do innej listy tego typu, usunięcie.
5. **Ikona listy**: kliknięcie ikony obok tytułu otwartej listy otwiera wybór ikony (natywny `ha-icon-picker`, gdy HA go udostępni, inaczej pole `mdi:…` z podglądem). Zmiana jest widoczna od razu w aplikacji web i na encji `todo`.

Karta nie łączy się z OurMatters bezpośrednio, tylko przez komendy WebSocket HA (`ourmatters/lists`, `ourmatters/items`, `ourmatters/item/create`, `ourmatters/item/update`, `ourmatters/item/delete`, `ourmatters/list/create`, `ourmatters/list/update`, `ourmatters/subscribe`). Nie trzeba więc wystawiać API dla przeglądarki ani logować się drugi raz.

## Assist i agenci konwersacji

Każdy wpis integracji rejestruje w HA API LLM o nazwie **„OurMatters <przestrzeń>”** (np. „OurMatters Dom”). Agent konwersacji oparty na LLM, któremu je włączysz, dostaje narzędzia list i krótki opis przestrzeni: nazwy list, kategorie w kolejności alejek, członków i dzisiejszą datę. Dzięki temu polecenie „dodaj dwa jogurty i chleb” trafia na listę zakupów z ilością i kategorią, a „przypomnij Marcinowi w piątek o filtrze” tworzy zadanie z terminem i osobą.

| Narzędzie | Co robi |
| --- | --- |
| `ourmatters_get_lists` | Listy przestrzeni z typem i liczbą otwartych pozycji |
| `ourmatters_get_items` | Pozycje jednej listy (domyślnie otwarte), z ilością, kategorią, terminem, osobą i oznaczeniem „po terminie” |
| `ourmatters_add_items` | Dodaje kilka pozycji naraz. Pozycji otwartej już na liście nie dubluje, najwyżej zmienia jej ilość |
| `ourmatters_complete_items` | Odhacza pozycje albo przywraca je (`done: false`) |
| `ourmatters_remove_items` | Usuwa pozycje na stałe, tylko na wyraźną prośbę |

Nazwy list i pozycji są dopasowywane bez wielkości liter i z tolerancją polskiej odmiany („z listy zakupów”, „odhacz mleka”). Gdy czegoś nie ma, narzędzie zwraca modelowi listę dostępnych nazw, więc agent może dopytać albo poprawić się sam.

Listy z wyłączonymi kategoriami (np. „Apteka”) są w opisie oznaczone jako `no categories`. Gdy agent mimo to poda kategorię, narzędzie ją pomija i dodaje produkt.

### Włączenie

1. Dodaj integrację agenta konwersacji z LLM, np. **Anthropic**, **OpenAI Conversation**, **Google Generative AI** albo **Ollama** (lokalnie).
2. Ustawienia → Urządzenia oraz usługi → ta integracja → **Skonfiguruj** (albo podwpis agenta). W polu **Sterowanie Home Assistant** (API LLM) zaznacz **OurMatters Dom**, a jeśli agent ma też sterować urządzeniami, także **Device control** (Assist).
3. Ustawienia → **Asystenci głosowi** → wybierz asystenta (albo dodaj nowego) → **Agent konwersacji**: ten agent. Język: polski.
4. Zalecane: włącz **Preferuj lokalną obsługę poleceń**. Proste polecenia („włącz światło w kuchni”, „dodaj mleko do zakupów”) obsłużą wtedy wbudowane intencje bez LLM, a resztę przejmie agent z narzędziami OurMatters.

Test: ikona Assist w prawym górnym rogu → napisz „co mam na liście zakupów?”. W **Ustawienia → Asystenci głosowi → ⋮ → Debugowanie** widać, które narzędzie wywołał agent i z jakimi argumentami.

### Zachowanie i uprawnienia

- Zmiany wykonane narzędziami OurMatters mają w ChangeLog OurMatters aktora `…|ha:user:<nazwa>|ha:assist` (gdy polecenie wydał zalogowany użytkownik HA) albo `…|ha:assist` (np. satelita głosowy bez użytkownika). W automatyzacjach odfiltrujesz je warunkiem `'ha:assist' not in trigger.event.data.actor`. Wbudowane intencje i akcje `todo.*` nie dodają `ha:assist`.
- Narzędzia działają tokenem integracji, jak encje i akcje. Opcja „Edycja z karty tylko dla administratorów HA” ich nie dotyczy.
- Bez LLM (strategia offline z wbudowanymi intencjami) Assist dalej dodaje i odhacza pozycje przez encje `todo`, ale bez ilości, kategorii i terminów.
- Wbudowana integracja HA **Model Context Protocol Server** udostępnia te same narzędzia klientom MCP podłączonym do HA. OurMatters ma też własny serwer MCP, który do tego wystarcza.

## Uprawnienia

- Wszyscy użytkownicy HA działają przez jeden token integracji, czyli z rolą jej właściciela w przestrzeni. Obserwator (`viewer`) w OurMatters może w HA tylko czytać.
- W ChangeLog OurMatters każda zmiana z HA ma aktora z nazwą użytkownika HA (`|ha:user:<nazwa>`), a zmiany z automatyzacji `|ha:automation`.
- Opcja **„Edycja z karty tylko dla administratorów HA”** (Ustawienia → Urządzenia oraz usługi → OurMatters → koło zębate): pozostali użytkownicy HA widzą na karcie tylko podgląd. Dotyczy karty; akcje i encje `todo` podlegają zwykłym uprawnieniom HA.
- Token integracji nie może zarządzać kontem ani uprawnieniami w OurMatters (tworzyć tokenów, zapraszać osób, usuwać list i przestrzeni).
- Dostęp odwołasz, usuwając wpis integracji w HA. Wylogowanie wszystkich sesji jest po stronie OurMatters (wygaśnięcie refresh tokenu).

## Odporność

- Tokeny odświeża HA. Jeśli OurMatters odrzuci odświeżenie (np. po unieważnieniu), HA pokaże „Wymagane ponowne uwierzytelnienie”. Kliknij i zaloguj się na to samo konto.
- Po zerwaniu połączenia integracja łączy się ponownie (do 60 s przerwy) i nadrabia zdarzenia od ostatniego numeru `seq`. Gdy brakuje ich za dużo, pobiera stan od nowa. Co 10 minut i tak odświeża stan przez REST.
- Restart HA nie wyłącza list, bo OurMatters działa w osobnych kontenerach.

## Aktualizacja i odinstalowanie

- **Aktualizacja ręczna:** podmień katalog `custom_components/ourmatters` i uruchom ponownie HA. Przeglądarka pobierze nową wersję karty sama (adres karty zawiera znacznik wersji).
- **Odinstalowanie:** usuń wpisy integracji, potem katalog `custom_components/ourmatters` i uruchom ponownie HA. Karty `custom:ourmatters-card` usuń z dashboardów.

## Rozwiązywanie problemów

| Objaw | Przyczyna i rozwiązanie |
| --- | --- |
| „Nie można połączyć się z serwerem” przy dodawaniu | HA nie widzi adresu. Sprawdź z kontenera/hosta HA, czy otwiera się `<adres>/.well-known/oauth-authorization-server` |
| Strona OurMatters „Nieprawidłowy adres przekierowania” | Adres powrotu HA nie jest w `OM_HA_REDIRECT_URIS` (krok 1) |
| Po logowaniu przeglądarka nie wraca do HA | My Home Assistant nie zna adresu HA albo brak internetu. Ustaw adres na my.home-assistant.io albo użyj adresu `…/auth/external/callback` |
| Karta: „Integracja OurMatters nie jest skonfigurowana” | Brak załadowanego wpisu integracji |
| Karta nie pojawia się w wyborze kart | Wyczyść pamięć podręczną przeglądarki; sprawdź w konsoli wpis „OurMatters ourmatters-card” |
| Zmiany nie przychodzą na żywo | WebSocket przez proxy: upewnij się, że `/ws` przechodzi przez Caddy/tunel. Logi: `logger: logs: custom_components.ourmatters: debug` |

## Rozwój

Budowanie karty (wynik trafia do `custom_components/ourmatters/frontend/ourmatters-card.js`, który jest w repozytorium, bo HACS i instalacja ręczna nie budują kodu; CI sprawdza, czy jest aktualny):

```powershell
cd ha-card; npm ci; npm run build
```

Test end-to-end z prawdziwym HA w Dockerze: [tests/e2e_ha.py](tests/e2e_ha.py). Wymaga świeżego HA (onboarding) i pustej instancji OurMatters w jednej sieci Dockera. Przechodzi onboarding HA, konfigurację z logowaniem OAuth, encje, akcje `ourmatters.*` i `todo.*`, zmiany na żywo w obie strony, zdarzenia i komendy karty.

```powershell
python tests/e2e_ha.py http://localhost:8123 http://localhost:8090 http://caddy:8128
```

Argumenty: adres HA, adres OurMatters dla przeglądarki, adres OurMatters widziany z kontenera HA.

Narzędzia Assist (`llm_api.py`) testuje skrypt na bibliotekach prawdziwego HA z atrapą API OurMatters. Uruchamia go też CI:

```powershell
docker run --rm -v "${PWD}:/src" -w /src --entrypoint python ghcr.io/home-assistant/home-assistant:2026.11.2 tests/test_llm.py
```

## Decyzje techniczne

- Zamiast `application_credentials` integracja rejestruje własną implementację OAuth (PKCE, klient publiczny `ourmatters-home-assistant`), bo adres serwera autoryzacji zależy od instalacji i podaje go użytkownik.
- Narzędzia dla Assist są osobnym API LLM (`llm.async_register_api` w `llm_api.py`), a nie platformą `llm.py` z `async_get_tools`. Dzięki temu włącza się je osobno dla każdej przestrzeni. Nie nazywaj tego pliku `llm.py`: HA wczytałby go jako platformę i zapisywał błąd w logach.

## Wydanie

1. Podnieś wersję w `custom_components/ourmatters/manifest.json`, `ha-card/package.json` i `VERSION` w `ha-card/src/ourmatters-card.ts`, zbuduj kartę i zacommituj.
2. Utwórz wydanie na GitHubie z tagiem `v<wersja>`. HACS bierze wersję z wydania, sam tag nie wystarczy.

Zmiany, które wymagają nowego pola w API OurMatters, wydawaj dopiero po wydaniu serwera, który to pole obsługuje.

## Licencja

[MIT](LICENSE). Zbudowana karta zawiera bibliotekę Lit, zob. [THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES).

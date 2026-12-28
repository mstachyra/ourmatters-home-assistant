# Korzystanie z integracji

Encje, akcje, zdarzenia, karta i Assist. Instalacja i konfiguracja: [README](../README.md).

## Encje

| Encja | Przykład | Opis |
| --- | --- | --- |
| Lista | `todo.ourmatters_dom_zakupy` | Stan: liczba otwartych pozycji. Ikona: ikona listy z OurMatters (`mdi:…`) albo domyślna dla typu. Atrybuty: `list_id`, `list_type`, `space_id`, `entry_id` (wpis integracji) |
| Otwarte zadania | `sensor.ourmatters_dom_open_tasks` | Otwarte pozycje na listach typu „todo”. Atrybuty: `lists` (liczba na listę), `items` (do 20 tytułów) |
| Zadania po terminie | `sensor.ourmatters_dom_overdue_tasks` | Termin bez godziny obowiązuje do końca dnia |
| Do kupienia | `sensor.ourmatters_dom_to_buy` | Otwarte pozycje na listach zakupów |
| Brakujące produkty | `sensor.ourmatters_dom_out_of_stock_products` | Stałe produkty ze stanem 0. Atrybuty: `lists` (liczba na listę), `items` (do 20 nazw) |
| Stan produktu | `number.ourmatters_dom_mleko` | Tylko dla list wybranych w opcjach, zob. [Magazyn](#encje-ze-stanem-produktów) |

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
| `save_as_product` | | Tylko listy zakupów: zapisz też jako stały produkt w [Magazynie](#magazyn). Razem z `skip_if_exists` zapisuje pozycję, która już jest na liście |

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

### `ourmatters.adjust_stock`

Zmienia stan stałego produktu. Podaj dokładnie jedno z pól `delta` i `stock`.

| Pole | Wymagane | Opis |
| --- | --- | --- |
| `entity_id` | tak | Encja `todo` listy zakupów |
| `product` | tak | Pełna nazwa (bez wielkości liter) albo identyfikator produktu |
| `delta` | | O ile zmienić, np. `-1` po zużyciu jednej sztuki. Stan nie spada poniżej zera |
| `stock` | | Policzony stan |

### `ourmatters.get_products`

Zwraca (`response_variable`) stałe produkty listy: `list` i `products` z polami `id`, `name`, `stock`, `category`, `on_list`. Pole `out_of_stock: true` zostawia tylko brakujące.

Standardowe akcje `todo.add_item`, `todo.update_item`, `todo.remove_item` i `todo.get_items` też działają na listach OurMatters.

## Zdarzenia

| Zdarzenie | Kiedy |
| --- | --- |
| `ourmatters_item_added` | Nowa pozycja (z dowolnego klienta: web, telefon, HA, agent AI) |
| `ourmatters_item_completed` | Pozycja oznaczona jako zrobiona |
| `ourmatters_item_updated` | Inna zmiana pozycji; pole `changed` zawiera listę zmienionych pól |
| `ourmatters_item_removed` | Usunięcie pozycji |
| `ourmatters_product_stock_changed` | Zmiana stanu produktu w Magazynie, także po odhaczeniu na liście |
| `ourmatters_product_out_of_stock` | Stan produktu spadł do zera (razem z poprzednim zdarzeniem) |

Dane zdarzeń o produktach: `space_id`, `list_id`, `list_name`, `entity_id` (encja todo listy), `product_id`, `name`, `old_stock`, `new_stock`, `actor`. Nowy produkt i zmiana nazwy nie wywołują tych zdarzeń.

Dane zdarzeń o pozycjach: `space_id`, `list_id`, `list_name`, `list_type`, `entity_id` (encja todo), `item_id`, `title`, `status`, `quantity`, `unit`, `due_at`, `assignee_id`, `ha_entity_id`, `actor`.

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

## Magazyn

Lista zakupów ma stałe produkty ze stanem w sztukach. Pozycja o nazwie stałego produktu sama się z nim łączy, a jej odhaczenie dokłada sztuki do stanu (pozycja na wagę albo objętość, np. „500 g”, liczy się jako jedna). Na listę nic nie trafia samo. Potrzebny jest serwer z Magazynem; ze starszym integracja działa jak dotąd, a Magazyn jest pusty.

### Encje ze stanem produktów

Domyślnie wyłączone, bo każdy produkt to osobna encja. Sensor, akcje, zdarzenia, karta i Assist działają bez nich.

Ustawienia → Urządzenia oraz usługi → OurMatters → koło zębate → **Encje ze stanem produktów z tych list**: zaznacz listy. Każdy ich stały produkt dostanie encję `number` do odczytu i zmiany stanu. Encja zostaje po zmianie nazwy produktu, a znika razem z nim albo po odznaczeniu listy.

### Automatyzacje

Naklejka NFC na szafce odejmuje jedną sztukę:

```yaml
alias: Zużyta tabletka do zmywarki
triggers:
  - trigger: tag
    tag_id: tabletki-do-zmywarki
actions:
  - action: ourmatters.adjust_stock
    data:
      entity_id: todo.ourmatters_dom_spozywcze
      product: Tabletki do zmywarki
      delta: -1
```

Tak samo działa przycisk Zigbee albo koniec cyklu zmywarki; zmienia się tylko wyzwalacz.

Produkt, który się skończył, trafia na swoją listę zakupów:

```yaml
alias: Skończyło się, dodaj do zakupów
mode: queued
triggers:
  - trigger: event
    event_type: ourmatters_product_out_of_stock
actions:
  - action: ourmatters.add_item
    data:
      entity_id: "{{ trigger.event.data.entity_id }}"
      title: "{{ trigger.event.data.name }}"
      skip_if_exists: true
```

`mode: queued` jest potrzebne, gdy kilka produktów skończy się naraz. Aby automatyzacja dotyczyła jednego produktu, dodaj do wyzwalacza `event_data` z `name`.

Zdarzenia powstają z kanału na żywo. Zmiany z czasu, gdy HA nie działał, widać w stanie, ale nie wywołują zdarzeń.

## Karta `custom:ourmatters-card`

Karta jest dostępna po instalacji komponentu: Edytuj dashboard → Dodaj kartę → Według karty → **OurMatters**. Na zakładce „Według encji” HA proponuje ją dla każdej listy OurMatters, od razu z tą listą. Kroki ze zrzutami: [README](../README.md#krok-4-dodaj-kartę).

W edytorze wizualnym najpierw wybierasz przestrzeń (gdy jest ich kilka), potem listę z tej przestrzeni; zmiana przestrzeni czyści listę. Edytor zapisuje identyfikator listy, więc zmiana jej nazwy nie psuje karty.

| Opcja | Opis |
| --- | --- |
| `title` | Tytuł karty (domyślnie nazwa przestrzeni albo listy) |
| `list` | Od razu otwiera jedną listę: nazwa, identyfikator albo encja `todo.*`. Bez przycisku powrotu |
| `types` | Typy list na przeglądzie: `shopping`, `todo`. Bez znaczenia, gdy ustawiono `list` |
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
2. **Zakupy**: szybkie dodawanie (okrągła ikona z wyborem kategorii, nazwa, ilość, jednostka), pozycje pogrupowane według kategorii w kolejności alejek, z ikonami w nagłówkach, kupione zwinięte na dole z przyciskiem usunięcia. Przycisk obok tytułu ukrywa albo pokazuje kategorie tej listy, dla wszystkich osób i we wszystkich aplikacjach. Pozycje połączone ze stałym produktem mają ikonę pudełka.
3. **Magazyn** (ikona pudełka obok tytułu listy zakupów): szukanie i dodawanie produktów, filtr „Brakuje”, stan z przyciskami „−” i „+” oraz koszyk, który dokłada jedną sztukę na listę. Pozycji na wagę albo objętość („2 l”) koszyk nie zmienia, tylko o niej informuje. Kliknięcie nazwy otwiera edycję nazwy, kategorii i stanu.
4. **Zadania**: szybkie dodawanie z terminem, sortowanie według terminu i priorytetu, grupa „Po terminie”, osoba przypisana.
5. **Edycja pozycji** (kliknięcie w pozycję): pola zależne od typu listy, zapisanie jako stały produkt, przeniesienie do innej listy tego typu, usunięcie.
6. **Ikona listy**: kliknięcie ikony obok tytułu otwartej listy otwiera wybór ikony (natywny `ha-icon-picker`, gdy HA go udostępni, inaczej pole `mdi:…` z podglądem). Zmiana jest widoczna od razu w aplikacji web i na encji `todo`.

Karta nie łączy się z OurMatters bezpośrednio, tylko przez komendy WebSocket HA (`ourmatters/lists`, `ourmatters/items`, `ourmatters/item/create`, `ourmatters/item/update`, `ourmatters/item/delete`, `ourmatters/list/create`, `ourmatters/list/update`, `ourmatters/products`, `ourmatters/product/create`, `update`, `delete`, `stock` i `buy`, `ourmatters/subscribe`). Nie trzeba więc wystawiać API dla przeglądarki ani logować się drugi raz.

## Assist i agenci konwersacji

Każdy wpis integracji rejestruje w HA API LLM o nazwie **„OurMatters <przestrzeń>”** (np. „OurMatters Dom”). Agent konwersacji oparty na LLM, któremu je włączysz, dostaje narzędzia list i krótki opis przestrzeni: nazwy list, kategorie w kolejności alejek, członków i dzisiejszą datę. Dzięki temu polecenie „dodaj dwa jogurty i chleb” trafia na listę zakupów z ilością i kategorią, a „przypomnij Marcinowi w piątek o filtrze” tworzy zadanie z terminem i osobą.

| Narzędzie | Co robi |
| --- | --- |
| `ourmatters_get_lists` | Listy przestrzeni z typem i liczbą otwartych pozycji |
| `ourmatters_get_items` | Pozycje jednej listy (domyślnie otwarte), z ilością, kategorią, terminem, osobą i oznaczeniem „po terminie” |
| `ourmatters_add_items` | Dodaje kilka pozycji naraz. Pozycji otwartej już na liście nie dubluje, najwyżej zmienia jej ilość |
| `ourmatters_complete_items` | Odhacza pozycje albo przywraca je (`done: false`) |
| `ourmatters_remove_items` | Usuwa pozycje na stałe, tylko na wyraźną prośbę |
| `ourmatters_get_products` | Stałe produkty ze stanem: „ile mamy mleka?”, „czego brakuje?” |
| `ourmatters_adjust_stock` | Zmienia stan: „zużyłem dwa jajka” (`delta: -2`), „zostały trzy” (`stock: 3`). Zakupy się odhacza, bo odhaczenie samo zwiększa stan |

`ourmatters_add_items` ma w pozycji pole `save_as_product`. Agent ma je ustawiać tylko na prośbę („zawsze to kupujemy”, „dodaj do magazynu”), a składniki z przepisu dodawać zwyczajnie. Kategorii pozycji połączonej z produktem narzędzie nie zmienia.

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
- Opcja **„Edycja z karty tylko dla administratorów HA”** (Ustawienia → Urządzenia oraz usługi → OurMatters → koło zębate): pozostali użytkownicy HA widzą na karcie tylko podgląd. Dotyczy karty, także Magazynu; akcje i encje `todo` podlegają zwykłym uprawnieniom HA.
- Token integracji nie może zarządzać kontem ani uprawnieniami w OurMatters (tworzyć tokenów, zapraszać osób, usuwać list i przestrzeni).
- Dostęp odwołasz, usuwając wpis integracji w HA. Wylogowanie wszystkich sesji jest po stronie OurMatters (wygaśnięcie refresh tokenu).

## Odporność

- Tokeny odświeża HA. Jeśli OurMatters odrzuci odświeżenie (np. po unieważnieniu), HA pokaże „Wymagane ponowne uwierzytelnienie”. Kliknij i zaloguj się na to samo konto.
- Po zerwaniu połączenia integracja łączy się ponownie (do 60 s przerwy) i nadrabia zdarzenia od ostatniego numeru `seq`. Gdy brakuje ich za dużo, pobiera stan od nowa. Co 10 minut i tak odświeża stan przez REST.
- Restart HA nie wyłącza list, bo OurMatters działa w osobnych kontenerach.

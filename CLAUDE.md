# CLAUDE.md

Integracja Home Assistant (domena `ourmatters`) i karta dashboardu dla OurMatters. Serwer (API, OAuth, `/ws`) jest w osobnym repozytorium.

- Dokumentacja, komentarze, teksty UI, nazwy testów oraz tytuły commitów i PR są po polsku, identyfikatory po angielsku.
- Karta nie łączy się z API OurMatters, tylko z komendami WebSocket HA z `custom_components/ourmatters/websocket.py`. Te czytają z koordynatora, a zapisują tokenem OAuth wpisu.
- Po każdej zmianie w `ha-card/src` uruchom `npm run build` w `ha-card` i zacommituj `custom_components/ourmatters/frontend/ourmatters-card.js`. HACS nie buduje kodu.
- Nowe pole listy albo pozycji: `ITEM_FIELDS` w `websocket.py`, `ha-card/src/types.ts`, a najpierw API serwera.
- Nie nazywaj pliku `llm.py`: HA wczytałby go jako platformę. Narzędzia Assist są w `llm_api.py`.
- `strings.json`, `translations/en.json` i `translations/pl.json` zmieniaj razem.
- `README.md` to krótka instrukcja instalacji dla użytkownika. Funkcje opisuj w `docs/uzycie.md`, a budowanie, testy i wydanie w `docs/rozwoj.md`.

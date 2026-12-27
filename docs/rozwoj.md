# Rozwój

## Karta

Budowanie (wynik trafia do `custom_components/ourmatters/frontend/ourmatters-card.js`, który jest w repozytorium, bo HACS i instalacja ręczna nie budują kodu; CI sprawdza, czy jest aktualny):

```powershell
cd ha-card; npm ci; npm run build
```

## Testy

Test end-to-end z prawdziwym HA w Dockerze: [tests/e2e_ha.py](../tests/e2e_ha.py). Wymaga świeżego HA (onboarding) i pustej instancji OurMatters w jednej sieci Dockera. Przechodzi onboarding HA, konfigurację z logowaniem OAuth, encje, akcje `ourmatters.*` i `todo.*`, zmiany na żywo w obie strony, zdarzenia, komendy karty i Magazyn. Narzędzia Assist woła przez wbudowaną integrację HA Model Context Protocol Server. Adres `<adres HA>/auth/external/callback` musi być w `OM_HA_REDIRECT_URIS`, a HA działać bez integracji My Home Assistant.

```powershell
python tests/e2e_ha.py http://localhost:8123 http://localhost:8090 http://caddy:8128
```

Argumenty: adres HA, adres OurMatters dla przeglądarki, adres OurMatters widziany z kontenera HA.

Narzędzia Assist (`llm_api.py`) testuje skrypt na bibliotekach prawdziwego HA z atrapą API OurMatters. Uruchamia go też CI:

```powershell
docker run --rm -v "${PWD}:/src" -w /src --entrypoint python ghcr.io/home-assistant/home-assistant:2026.11.2 tests/test_llm.py
```

Tak samo uruchamia się `tests/test_magazyn.py`: zdarzenia i stan koordynatora, koszyk z karty, starszy serwer.

## Decyzje techniczne

- Zamiast `application_credentials` integracja rejestruje własną implementację OAuth (PKCE, klient publiczny `ourmatters-home-assistant`), bo adres serwera autoryzacji zależy od instalacji i podaje go użytkownik.
- Narzędzia dla Assist są osobnym API LLM (`llm.async_register_api` w `llm_api.py`), a nie platformą `llm.py` z `async_get_tools`. Dzięki temu włącza się je osobno dla każdej przestrzeni. Nie nazywaj tego pliku `llm.py`: HA wczytałby go jako platformę i zapisywał błąd w logach.

## Wydanie

1. Podnieś wersję w `custom_components/ourmatters/manifest.json`, `ha-card/package.json` (przez `npm version <wersja> --no-git-tag-version`, żeby zmienić też `package-lock.json`) i `VERSION` w `ha-card/src/ourmatters-card.ts`, zbuduj kartę i zacommituj na `main`.
2. Wypchnij tag:

```powershell
git tag v0.4.0
```

```powershell
git push origin v0.4.0
```

Workflow [release.yml](../.github/workflows/release.yml) uruchamia całe CI, sprawdza, czy tag zgadza się z wersją w kodzie, buduje `ourmatters.zip` i tworzy wydanie. HACS bierze wersję z wydania, a instalacja ręczna korzysta z pliku ZIP. Tag z myślnikiem, np. `v0.5.0-rc1`, tworzy wydanie wstępne; w kodzie musi być wtedy ta sama wersja `0.5.0-rc1`.

ZIP z gałęzi albo PR, do sprawdzenia przed wydaniem, jest w artefaktach uruchomienia CI. Lokalnie buduje go `bash scripts/build-zip.sh` (pakuje ostatni commit).

Zmiany, które wymagają nowego pola w API OurMatters, wydawaj dopiero po wydaniu serwera, który to pole obsługuje.

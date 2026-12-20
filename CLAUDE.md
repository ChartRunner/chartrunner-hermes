# chartrunner-hermes: Regeln für Agenten

Stand: 20.12.2026. Hermes-Agent-Plugin für ChartRunner: `chartrunner_price_check` (ok / warn / block / unknown gegen CoinGecko), dazu ältere Cup-, Leaderboard- und Link-Werkzeuge. Liest öffentliche Daten, gibt Links zurück.

Teil von ChartRunner (gamifiziertes Trading auf Solana, app.chartrunner.xyz). Für alles, was die App betrifft, gelten
die Regeln im privaten App-Repo; bei Widerspruch gilt die App.

## Arbeitsweise

- Branch von `main`, PR nach `main`. Nie direkt auf `main` pushen. **Julian** (`ssjjul3`) reviewt und merged.
- Prüfen: `python3 -m unittest` (siehe `README.md`); CI in `.github/workflows/ci.yml` und `hermes-validate.yml`, Live-Prüfung in `live.yml`.
- Keinen Test abschalten oder abschwächen, damit CI grün wird. Neue Abhängigkeiten nur nach Rückfrage.
- Dieses Repo ist öffentlich: keine Namen oder Inhalte privater Repos, keine internen Hosts, Projekt-IDs oder App-Pfade hineinschreiben, auch nicht in Commit-Nachrichten.

## Für dieses Repo

- **Signiert nie.** Das Plugin holt kein Angebot ein, handelt nicht und gibt nie eine Transaktion zurück.
- Ein fehlender Preis bleibt `unknown`, nie `ok`.
- Releases als Tag nach Julians Merge; Versionsnummer in `plugin.yaml` und `CHANGELOG.md` gemeinsam ziehen.

## Immer

- Ein Agent handelt nie: kein Swap, keine Order, keine Überweisung, keine Signatur mit echtem Geld.
- Schlüssel und `.env`-Werte nie ins Repo, in Logs oder in den Chat. Variablennamen lesen ist in Ordnung, Werte nicht.
- Ein Bericht über Code ist eine Beschreibung, keine Messung. Lieber ein Strich als eine Zahl ohne Quelle.

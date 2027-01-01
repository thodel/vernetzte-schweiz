# Vernetzte Schweiz 1860–1914

Adressbücher Schweizer Städte und die historischen Telefonbücher der PTT, miteinander
verknüpft und mit Wikidata, dem Historischen Lexikon der Schweiz (HLS) und der GND
verbunden.

Seite: https://thodel.github.io/vernetzte-schweiz/

Plan, Entscheide und offene Fragen: [PLAN.md](PLAN.md) · Datenvertrag:
[docs/datenvertrag.md](docs/datenvertrag.md) · Verknüpfung:
[docs/verknuepfung.md](docs/verknuepfung.md), [docs/einheiten.md](docs/einheiten.md) · Stand je Adressbuch-Band: [docs/stand_baende.md](docs/stand_baende.md) · Seite: [docs/seite.md](docs/seite.md), [docs/karten.md](docs/karten.md), [docs/suche.md](docs/suche.md), [docs/berufssuche.md](docs/berufssuche.md), [docs/volltext.md](docs/volltext.md) · Wanderungen (Versuch): [docs/wanderungen.md](docs/wanderungen.md), Wege von Frauen: [docs/frauen_wege.md](docs/frauen_wege.md) · Infrastruktur (Versuch): [docs/infrastruktur.md](docs/infrastruktur.md), Kanton Bern gegen BERNHIST: [docs/durchdringung_bern.md](docs/durchdringung_bern.md) · Elites suisses (SPARQL): [docs/elites_suisses.md](docs/elites_suisses.md) · Angaben aus anderen Projekten: [docs/angaben.md](docs/angaben.md) · Historisches Grundbuch Basel (EOS): [docs/eos.md](docs/eos.md) · Kirchenbücher (Trub, Kallnach, Luthern): [docs/kirchenbuecher.md](docs/kirchenbuecher.md)

## Quellen

- Adressbücher Aarau 1867–1913 (frühe Häuserverzeichnisse 1867–1881 und 1913 mit Gemini gelesen, 1901/1913 aus der DNB) — [adressbuecher-aarau](https://github.com/thodel/adressbuecher-aarau)
- Adressbücher Basel 1862–1914: 1862, 1865, 1868, 1870, 1874, 1877, 1880, 1883–1914 (1865–1874 Fraktur, mit Gemini gelesen; ab 1877 Antiqua, mit qwen3.8; 1900 mit 78 % voll korrekten Einträgen unter der Schwelle von 80 %, auf Entscheid übernommen; 1911 erst in einer dritten Stichprobe über der Schwelle, auf Entscheid übernommen) — [adressbuecher-basel](https://github.com/thodel/adressbuecher-basel)
- Telefonbücher 1880–1914 — PTT-Archiv P-260, aufbereitet von DH Bern und localsearch
  ([DHBern/PTT_phonebook_data_tsv](https://github.com/DHBern/PTT_phonebook_data_tsv),
  [historic.localsearch.ch](https://historic.localsearch.ch))
- Ortsregister — Historisiertes Gemeindeverzeichnis (BFS), amtliches Ortschaftenverzeichnis (swisstopo), ausländische Heimatorte aus GeoNames (CC BY 4.0)
- Elites suisses — Wissensgraph der Universität Lausanne (LESSH/LOD4HSS), SPARQL; nur Links über Wikidata ([docs/elites_suisses.md](docs/elites_suisses.md))

Jede Quelle ist in [config/sources.toml](config/sources.toml) an einen Commit gebunden.

## Betrieb

```bash
make ref      # Ortsregister (BFS-Gemeinden 1914, Ortschaften) → data/ref/
make ingest   # Quellen am gepinnten Commit lesen, Orte auflösen, zerlegen → data/norm/
make link     # Telefonbuch ↔ Adressbuch verknüpfen und messen → links/, data/norm/
make entities # Einheiten über die Jahre bündeln, Normdaten, Messung → links/, data/norm/
make wanderungen # Wer zieht wohin? Kandidaten (Versuch) → links/migration.csv
make zuzuege     # Wer kommt neu in eine Stadt, und woher? Aarau, Zürich, Bern, Baden, Lausanne; Basel übernommen → links/zuzuege.csv.gz
make infrastruktur # Telefonnetz, Infrastruktur-Berufe, Bahnhofstrasse → data/norm/infrastruktur.json
make durchdringung-bern # Telefon im Kanton Bern gegen BERNHIST (liest nur) → data/norm/durchdringung_bern*.csv
make wikidata # Kandidaten für den Normdaten-Abgleich neu holen → data/ref/
make site     # Kennzahlen, Suchindex, Einheiten-, Adress- und Ortsseiten → site/data/
make serve    # Seite lokal auf http://localhost:8000
```

Das PTT-Repo wird lokal gelesen (Pfad in `sources.toml`, `ptt.local`); der Adapter prüft,
dass der Checkout auf dem gepinnten Commit steht. GitHub Pages baut `site/` bei jedem Push.

## Lizenz

- **Code und Seite:** MIT ([LICENSE](LICENSE)).
- **Inhalte der Telefon- und Adressbücher (bis 1914):** gemeinfrei. Nach dem
  Urheberrechtsgesetz (URG Art. 2 Abs. 1) sind nur geistige Schöpfungen mit individuellem
  Charakter geschützt. Adress- und Telefonverzeichnisse nach alphabetischen oder
  geografischen Kriterien erreichen diese Schöpfungshöhe in der Regel nicht. Selbst wo ein
  Werk vorläge (Vorwort, Stadtplan), erlischt der Schutz 70 Jahre nach dem Tod des Urhebers
  (Art. 29 Abs. 2 URG).
- **Daten in `data/` und Verknüpfungen in `links/`:** entsprechend frei weiterzunutzen, als
  [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/deed.de) (Entscheid
  11.11.2026).
- **Ausnahmen:** `data/ref/bernhist/` enthält Einzelwerte aus BERNHIST (Universitätsbibliothek Bern), deren
  Nutzungsrechte nicht ausgewiesen sind; der Ordner steht nicht unter CC0 (siehe das README dort).
  Wikidata-Angaben stehen ebenfalls unter CC0. Aus dem HLS übernehmen wir
  nur Fakten (Name, Lebensdaten, Nummer, Fachgebiet), keinen Artikeltext.

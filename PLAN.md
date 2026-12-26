# Vernetzte Schweiz 1860–1914 — Plan

Stand 10.11.2026 (M2 abgeschlossen).

Ein eigenständiger Demonstrator, der die Adressbücher einzelner Schweizer Städte mit den
historischen Telefonbüchern der PTT verknüpft und die Personen und Firmen mit Wikidata,
dem HLS und der GND verbindet. Die Städte werden in eigenen Repos ausgewertet
(adressbuecher-aarau, adressbuecher-basel, weitere folgen); hier werden sie
zusammengeführt, verknüpft und gezeigt.

## Entscheide (10.11.2026)

| Frage | Entscheid |
|---|---|
| Zeitfenster | 1860–1914. Von Basel zählt damit nur der Band 1862. |
| Nächste Städte | weitere |
| Wo wird verknüpft? | Hier, zentral. Telefonbuch ↔ Adressbuch und die Bündelung über die Jahre laufen in diesem Repo. Die Normdaten-Abgleiche der Städte (mit ihren lokalen Regeln) werden übernommen. |
| Umfang Telefonbücher | Alle Einträge bis 1914 sind suchbar, auch Orte ohne Adressbuch. |
| Charge A | Wird im PTT-Repo eintragsweise neu aufbereitet (`tsv/a/<RefCode>.tsv`); hier nur übernommen, nicht neu gelesen. Charge B (1911–1914) wird hier verortet und zerlegt. |
| Sichtbarkeit von Normdaten | Alles bis «möglich»; was in der HLS-Prüfung als falsch erkannt oder als «verworfen» eingestuft ist, erscheint nicht. |
| Lizenzen | Seite und Code: MIT. Inhalte der Bücher bis 1914: gemeinfrei (URG Art. 2 Abs. 1, Art. 29 Abs. 2). Daten und Verknüpfungen: CC0 1.0 (Entscheid 11.11.2026, README). |
| Verknüpfungen als Datensatz | Ja, vorerst als CSV in diesem Repo (`links/`). |
| Sprache | Deutsch; alle Texte der Seite liegen in `site/i18n/de.json`, damit fr/it/en folgen können. |
| Sichtbarkeit Repo | öffentlich |

## Meilensteine

**M0 — Gerüst und Datenvertrag.** Repo, Pages, `config/sources.toml` mit gepinnten
Commits, Adapter für Aarau, Basel und PTT-Charge A nach `data/norm/`
([Datenvertrag](docs/datenvertrag.md)), Startseite mit Bestandszahlen.

**M1 — Telefonbücher bis 1914 vollständig.** ✔ 10.11.2026. 638 701 Einträge (Charge A
1880–1910: 308 481, Charge B 1911–1914: 330 220), eintragsweise zerlegt und verortet:

- Orte gegen die Gemeinden zum 1.1.1914 (BFS) und das Ortschaftenverzeichnis (swisstopo)
  aufgelöst: 2 697 Gemeinden bis 1914; Konfidenz hoch 473 930, mittel 144 481, unsicher 20 576,
  keine 16 482 (Stand 18.11.2026: Charge A stimmt beim Jahresabgleich mit, verlesene Überschriften
  werden an der Zentrale geprüft, Städte ohne Überschrift über die Familiennamen der Seite gefunden).
- Befund Charge B: die Ortsspalte ist eine übertragene Überschrift. Fehlt eine, erben ganze
  Seiten den falschen Ort (Zürich 1912 und 1914 als «Zwillikon (Affoltern a. A.)», Zürich
  1913 auf vier Fehlüberschriften, Genf 1913 als «Orsières», St. Gallen im Zürcher Block).
  Läufe, die mehr Zeilen tragen, als ihr Ort haben kann, werden über die anderen Jahrgänge
  geprüft (gleicher Abonnent = Name + Rufnummer oder Name + Strasse): 43 476 Einträge neu
  verortet, je Zeile oder seitenweise in Stadtblöcken. Gegenprobe über die Strassennamen
  (kommt die Strasse unter den sicher verorteten Einträgen der neuen Stadt vor?): je Zeile
  12 174 ja, 2 434 nur anderswo, 1 406 unbekannt; seitenweise 4 610 / 1 318 / 787. «Nur
  anderswo» ist eine obere Grenze für Fehler, Lesefehler im Strassennamen landen auch dort. Eine Zuweisung ganzer Läufe wurde verworfen:
  sie legte zusammengelegte Dörfer auf einen Ort.
- Unsicher bleiben vor allem Dorfläufe, deren Überschriften fehlen («La Chaux (Cossonay)»
  trägt 1 600–1 800 Zeilen je Jahr): ohne neues Lesen der Seiten nicht zu klären.
- Zerlegung: Person/Firma/Amt/Zusatzzeile, Familien- und Allianzname, Vornamen und
  Initialen (Vornamenliste aus den Daten), Titel, Beruf, Strasse + Nummer, Rufnummer;
  verrutschte Spalten werden umgestellt und markiert.

**M2 — Zentraler Verknüpfer Telefonbuch ↔ Adressbuch.** ✔ 10.11.2026.
Regeln, Stufen und Messung: [docs/verknuepfung.md](docs/verknuepfung.md); Ergebnis
`links/ptt_ab/` (je Stadt eine Datei).

- Geblockt wird nach Stadt, Band und Familienname (Firmen: Leitname, nie Allianzname).
  Belege: Vorname bzw. Abkürzung bzw. Initiale, Allianzname, Strasse, Hausnummer (Aarau:
  alte Gebäudenummer), Beruf, Telefonzeichen. Widersprechen sich Vornamen oder
  Allianznamen, wird nicht verknüpft.
- Verknüpft wird nur, wenn genau eine Person am besten passt; über 15 und 30 Jahre
  Abstand braucht es mehr Belege.
- **Aarau:** 2 172 von 3 035 Telefonbuch-Einträgen mit Adressbuch-Einträgen verbunden.
- **Basel:** 4 113 von 103 903, weil es nur den Band 1862 gibt (19–52 Jahre Abstand).
- **Präzision** (Stichprobe 2, 20 Paare je Stufe):
  - Aarau: sicher 95–100 %, wahrscheinlich 90–100 %, möglich 90–100 %;
  - Basel: wahrscheinlich 85–95 %, möglich 80–95 %.
- **Vollständigkeit:** Von den Aarauer Einträgen mit Telefonzeichen sind 87 % (1896) bzw.
  85 % (1899) der erreichbaren verknüpft.
- **Nebenbefund M1:** Die Vornamenliste enthielt Berufe aus der Vornamenspalte («Wirt»,
  «Comestibles», «Architekt»). Sie werden jetzt ausgeschlossen: 809 statt 920 Namen.
- **Vorbehalte:**
  - Die Stichprobe ist von Claude beurteilt, nicht von Projektmitarbeitenden.
  - 20 Paare je Stufe sind wenig.
  - Aarau hat im Telefonbuch 1912–1914 keine Einträge. Die Stadt steckt vermutlich in
    einem Lauf mit fehlender Überschrift, zu prüfen in M3.

**M3 — Personen und Firmen über die Jahre.** ✔ 10.11.2026. `scripts/cluster.py` bündelt
523 913 Einträge (Telefon- und Adressbuch) zu 181 215 Einheiten je Gemeinde, 98 848 davon mit
mehr als einem Eintrag; Belege Nummer, Vorname, Adresse, Beruf, gleiche Zeile und die
M2-Paare, mit Widerspruchsprüfung (Vornamen, Allianzname, Witwe, Nachfolger, gleichzeitige
Einträge). Gemessen an Stichprobe 5 (nach dem letzten Regelwechsel): Paare 40/40 richtig,
lange Einheiten 14/15 (1 unklar), Vollständigkeit gegen die nächste Ausgabe 75–92 %.
`scripts/authority.py`: Normdaten der Städte für 1 103 Einheiten übernommen; zweiter
Abgleich über Wikidata (16 322 Kandidaten) und die BFS-Gemeindenummer: 315 `wahrscheinlich`
(97–100 %, n = 30), 605 `möglich` (70–95 %, n = 20). Beruf ist Pflicht für
`wahrscheinlich`; Name und Sterbeort allein sind zu schwach (4 von 12). Firmen noch ohne
Normdaten-Abgleich. Ergebnis: `links/entities.csv.gz`, `links/authority.csv`;
[Regeln und Messung](docs/einheiten.md).

**M4 — Seite.** ✔ 10.11.2026. Suche über geteiltes JSON (Name, Vorname/Beruf, Gemeinde);
Seite je Einheit (Normdaten, Zeitleiste, Einträge mit Fundstelle, mögliche weitere
Adressbuch-Einträge, Karte der Gemeinde), je Adresse, je Gemeinde (Einträge je Jahr,
häufigste Namen) und eine Liste der Orte; Seite «Vorbehalte». Kartenpunkt = Gemeinde, nicht
Adresse; Seitenbilder nur für Basel verlinkbar. [Aufbau](docs/seite.md).

**M5 — Weitere Städte.** Zürich, Baden: Eintrag in `sources.toml`, Adapter prüfen,
Verknüpfung und Bau laufen durch.
- ✔ 13.11.2026 **Baden** 1900 und 1910 aus [adressbuecher-baden](https://github.com/thodel/adressbuecher-baden)
  (qwen3.8, ohne Nachkorrektur): 10 145 Einträge in 29 Gemeinden des Bezirks. Neu: ein Band kann mehrere
  Gemeinden umfassen; jeder Eintrag trägt `municipality`, verknüpft wird je Gemeinde. 1 226 von 2 359
  Telefonbuch-Einträgen des Bezirks verknüpft; Stichprobe `data/review/m5_baden.csv`: 24 von 30 richtig,
  6 unklar, keiner falsch. HLS-Abdeckung (M9) fast unverändert (+3 wahrscheinlich, +1 Normdaten): die
  Badener HLS-Personen waren schon über die Telefonbücher erreichbar.
- ✔ 13.11.2026 **Bern** 1883–84 und 1900 ([adressbuecher-bern](https://github.com/thodel/adressbuecher-bern), 34 743
  Einträge) und **Lausanne** 1896 und 1907, nur die Stadt ([adressbuecher-lausanne](https://github.com/thodel/adressbuecher-lausanne),
  53 703 Einträge; «m. a.» = Adresse des vorigen Eintrags). Telefonbuch verknüpft: Bern 27 450 von 55 380, Lausanne
  1 748 von 4 514. Stichprobe `data/review/m5_bern_lausanne.csv`: Lausanne 14 von 18 richtig, 3 unklar, 1 falsch; **Bern
  10 von 18 richtig, 4 unklar, 4 falsch** (Namensvettern; Initiale + Telefonzeichen reicht in der Grossstadt nicht, selbst
  ein «sicher» war falsch). HLS (M9): +15 wahrscheinlich, +6 Normdaten, +12 möglich.
- ✔ 13.11.2026 **Bern-Verknüpfung geschärft** (`scripts/link_ptt_ab.py`): abgekürzte Gasse/Platz («Kramg.», «Bärenpl.»)
  zählen als Strasse; Initiale + Telefonzeichen trägt bei mehr als 5 Personen gleichen Namens im Band nichts mehr;
  allgemeine Firmenwörter (`GENERIC_FIRM`) brauchen die gleiche Strasse; weitere Einträge derselben Person im Band
  (Beleg `zusatz`) nur bei gleicher Strasse, Hausnummer oder gleichem ausgeschriebenem Vornamen. Bern Stichprobe 2
  (40, geschichtet): sicher 10/10, wahrscheinlich 7/10 (2 unklar), möglich 7/10, zusatz 8/10; davor rund 27/40.
  Aarau fast unverändert (Paare 16 731 → 16 440, gemessene Präzision gilt weiter).
- ✔ 13.11.2026 **Waadtländer Gemeinden** aus dem Indicateur 1907 (S. 670–962, adressbuecher-lausanne f8c0678,
  Datei `04_gemeinden.csv`, Art `gemeinden`): 29 122 Einträge in 386 Gemeinden; Gemeinde 1914 je Bezirk aus dem Namen
  im Buch, Montreux nach Ortsteil, Namen aus Gedankenstrich-Listen ergänzt. Verknüpft: Lausanne mit Gemeinden 2 440
  von 13 417 Telefonbuch-Einträgen (+848). Stichprobe 3 (24): sicher 8/8, wahrscheinlich 8/8, möglich 5/8 (1 falsch).
- ✔ 13.11.2026 **Zürich** 1875, 1885, 1900 und 1914 aus [adressbuecher-zuerich](https://github.com/thodel/adressbuecher-zuerich)
- ✔ 15.11.2026 **Zürich 1867** (Fraktur, qwen3.8 auf tei) dazu: 12 711 Einträge, Einheiten 450 824 → 461 611; Wanderungen
  315 → 319 (6 neu Basel 1862 → Zürich 1867, 2 weg: ein Namensvetter 1867 am neuen Ort sperrt sie, die Regel «vorher am
  neuen Ort» kennt keine zeitliche Grenze)
- ✔ 16.11.2026 **Aarau 1867–1881** (Häuser- und Einwohnerverzeichnisse 1867, 1877, 1879, 1881, Adress-Kalender 1869;
  Fraktur, gemini-3.5-flash, adressbuecher-aarau 372b3eb; 1833 und 1859 liegen im Repo, aber vor dem Zeitfenster):
  8 805 Einträge (Bewohner je Haus, auch Knechte und Mägde), Einheiten 461 611 → 466 617. Von 5 873 Einheiten mit einem
  frühen Eintrag reichen 869 in die Bände 1884–1899; 165 Personen von 1881 haben 1884 einen gleichnamigen Eintrag ohne
  Verbindung, meist Namensvettern, aber nicht nur (Kiefer, Wilhelm, Metzger, Zollrain 87). Stichprobe der Aarauer
  Endfassung (60 Datensätze): etwa 90 % voll richtig. Wanderungen 319 → 323: 5 neu (Leder Basel → Aarau, Wild, Groß
  und Daniel Aarau → Zürich, Stacher Zürich → Aarau), Häsler Bern → Aarau weg (Sommerhalder, Hässig nur neu verschlüsselt).
  (qwen3.8, ohne Nachkorrektur; 1859 liegt im Repo, aber vor dem Zeitfenster): 196 910 Einträge, die Ausgemeinden von
  1875/1885 gehören zur Gemeinde Zürich von 1914. Telefonbuch verknüpft: 36 087 von 62 474. Neue Regel für weitere
  Einträge derselben Person (`zusatz`): gleiche Hausnummer an einer anderen Strasse zählt nicht mehr (vorher 3 von 14
  `sicher` falsch). Stichprobe `data/review/m5_zuerich.csv` (1914, 30): sicher 10/10, wahrscheinlich 10/10, möglich 7/10.
  Die Regel nimmt Bern 2 369 Zusatz-Paare weg, Aarau 147; gelesen waren die weggefallenen überwiegend falsch.
  HLS (M9): +18 wahrscheinlich, +13 Normdaten, +22 möglich.
- ✔ 20.11.2026 **Zürich 1901** (Wochenlauf, qwen3.8 auf tei über IIIF der ZB; adressbuecher-zuerich 9db327f, Stichprobe
  18/20 voll richtig): 62 835 Einwohner und 11 952 Einträge im Berufsregister. Zürich zusammen 284 408 Einträge.
  Mit dem Pin kommen auch die Korrekturen von `convert.py` seit c2eabb4 an 1885–1914 (Vorname bzw. Firmenkopf als
  Familienname). Einträge 942 422 → 1 017 210, Einheiten 471 959 → 495 788 (mit mehr als einem Eintrag
  145 455 → 182 672); Telefonbuch Zürich verknüpft 37 493 → 38 741 von 62 940; Wanderungen 430 → 482 (stark
  52 → 58, mittel 257 → 297, schwach 121 → 127). Die Telefonbuch-Stufe blieb auf dem gepinnten Stand (ingest_ptt
  nicht neu gelaufen). Die übrigen Bände 1877–1913 kommen im Wochenlauf nach.
- ✔ 20.11.2026 **Telefonbuch Band 2a 1911–1914 neu gelesen** (Bern, Mittelland, Oberland, Solothurn;
  [docs/neulesung_2a.md](docs/neulesung_2a.md)): Burgdorf 259/285/305/316 statt 218/152/5/46 Einträge; ohne Gemeinde
  242–321 statt 350–655 je Band. Einträge 1 017 210 → 1 020 732, Einheiten 495 788 → 491 791; Wanderungen 482 → 480.
  Bände 1 und 3: siehe 24.11.2026.
- ✔ 20.11.2026 **Ortschaften ohne Gemeinde von 1914** (Wengen, Mürren, Ostermundigen, Wabern, Gümligen,
  Schwarzenburg, «Wangen a. A.» …): 39 Zeilen in `data/ref/place_aliases.csv`. Telefonbücher ohne Gemeinde
  27 338 → 24 139 Einträge, in Band 2a 1911–1914 noch 37–57 je Band. Einträge 1 020 732 → 1 023 615, Einheiten
  491 791 → 492 457; Wanderungen 480 → 484.
- ✔ 20.11.2026 **Zürich 1902** (Wochenlauf, qwen3.8 auf tei; adressbuecher-zuerich 144354d, Stichprobe 18/20 voll
  richtig): 55 419 Einwohner und 12 510 Einträge im Berufsregister (14 Seiten fehlen, Lesung nicht sauber beendet).
  Einträge 1 023 615 → 1 091 538, Einheiten 492 457 → 505 853 (mit mehr als einem Eintrag 182 647 → 195 028);
  Telefonbuch Zürich verknüpft 38 736 → 39 480 von 62 940; Wanderungen 484 → 493 (stark 58, mittel 309, schwach 126).
  Hinweis: das Zeichen am Zeilenanfang, das als Telefon gewertet wird, ist in Zürich 1901/1902 das Zeichen des
  Gewerbe-Verbands; `phone_flag` ist dort unzuverlässig. Die Telefonbuch-Stufe blieb auf dem gepinnten Stand.
- ✔ 23.11.2026 **Zürich 1903, 1904, 1907, 1909, 1910** (Wochenlauf, qwen3.8 auf tei; adressbuecher-zuerich f07f0a9;
  Stichproben 17, 18, 16, 16, 18 von 20 voll richtig): zusammen 319 634 Einträge (Einwohner 48 434, 47 210, 51 718,
  54 173, 58 340; Berufsregister –, 13 454, 14 672, 15 607, 16 026). Zürich jetzt 671 971 Einträge. Aufgehalten seit
  23.11. früh, weil ab_entries.csv über 100 MB gewachsen wäre; seit bc333e9 und a2071a8 liegen ab_entries und ptt_ab
  gepackt. Einträge 1 091 538 → 1 411 128, Einheiten 505 853 → 558 776 (mit mehr als einem Eintrag 195 028 →
  237 632); Telefonbuch Zürich verknüpft 39 480 → 43 763; Wanderungen 493 → 524 (stark 59, mittel 336, schwach 129).
  1905, 1906 und 1908 sind im Zürcher Repo abgelehnt (Stichprobe unter 80 %). Die neuen Vornamen verschieben die
  Zerlegung von 977 Telefonbuch-Einträgen (Vorname, Initialen, Beruf); in der Stadt Bern 1910 ändert das die Zähler
  um 1 bis 3, die Quoten nicht.
- ✔ 24.11.2026 **Zürich 1911** (Wochenlauf, qwen3.8 auf tei; adressbuecher-zuerich c3545ec; Stichprobe 19 von 20 voll
  richtig): 77 121 Einträge (Einwohner 60 524, Berufsregister 16 597). Zürich jetzt 749 092 Einträge. Einträge
  1 411 128 → 1 488 236, Einheiten 558 776 → 568 645 (mit mehr als einem Eintrag 237 632 → 247 307); Telefonbuch
  Zürich verknüpft 43 763 → 44 193; Wanderungen 524 → 526 (stark 59, mittel 336, schwach 131).
- ✔ 24.11.2026 **Telefonbuch Bände 1 und 3 1911–1914 neu gelesen** (Westschweiz und Ostschweiz;
  [docs/neulesung_13.md](docs/neulesung_13.md)): Lausanne, La Chaux-de-Fonds, Vevey, Le Locle, Winterthur, Davos,
  Chur haben ihre Einträge wieder (Lausanne 1914 41 → 4 377, Winterthur 1914 449 → 1 145); Gemeinden je Band
  331–553 → 681–843. Dazu Normdaten Basel nach EOS-Prüfung (53ccb22) und fünf Ortsaliase (Davos-Platz …).
  Einträge 1 488 236 → 1 511 686, Einheiten 568 645 → 549 188; Wanderungen 526 → 557 (stark 61, mittel 367,
  schwach 129). Montreux danach (Entscheid 24.11.) bei Le Châtelard-Montreux: Einträge 1 515 778, Einheiten
  550 624, Wanderungen 563.
- ✔ 24.11.2026 **Zuzüge auch für Bern, Baden und Lausanne** (je zwei Bände, ohne Heimatort, wie Zürich;
  [docs/wanderungen.md](docs/wanderungen.md)): Zuzüge Bern 1900 10 439 (78 %), Baden 1910 1 510 (78 %), Lausanne 1907
  15 521 (69 %); Obergrenzen, weil Initialen allein nicht verknüpfen (Bern 27 % mit passender Initiale im Vorband,
  wie Zürich 23 %). Hinweis je Stadt auf der Seite (de/fr/en).
  Danach: Initiale oder gleiche Abkürzung verknüpft auch mit derselben Strasse, wenn die Vornamen Stelle für Stelle
  passen (1 188 Paare mehr, Stichprobe 21/30 wohl richtig, 1 wohl falsch); Zuzüge Bern 10 388, Lausanne 15 489.
- ✔ 24.11.2026 **Zürich 1913** (Wochenlauf, qwen3.8 auf tei; adressbuecher-zuerich 8396b7b; Stichprobe 16 von 20 voll
  richtig, an der Schwelle): 80 039 Einträge (Einwohner 63 302, Berufsregister 16 737). Zürich jetzt 829 131 Einträge.
  Einträge 1 515 778 → 1 595 795, Einheiten 550 624 → 561 283 (mit mehr als einem Eintrag 250 108 → 263 081); Telefonbuch
  Zürich verknüpft 47 637 → 48 007; Wanderungen 563 → 571 (stark 66, mittel 376, schwach 129). 1912 ist gelesen, aber
  im Zürcher Repo noch nicht übernommen (Berufsregister unvollständig gelesen).
- ✔ 26.11.2026 **Bern 1861 und 1862** (Fraktur, Wochenlauf Strom B: Gemini über IIIF auf tei; adressbuecher-bern
  d8fadda, eine Datei je Band seit 3d4382e; Stichprobe je 16 von 20 voll richtig, an der Schwelle): 13 202 Einträge
  (1861 Einwohner 4 073, Berufsregister 2 361; 1862 4 096 und 2 672). Bern jetzt 47 945 Einträge. Einträge
  1 595 795 → 1 608 995, Einheiten 561 283 → 570 381 (mit mehr als einem Eintrag 263 081 → 266 124); Telefonbuch Bern
  verknüpft 26 472 → 26 534; Wanderungen 571 → 568 (stark 66, mittel 376, schwach 126). Die Fraktur-Bände 1863–1879
  sind auf tei gelesen und kommen mit den nächsten Läufen, danach die Antiqua-Bände 1881–1914 (qwen3.8).
- ✔ 26.11.2026 **Bern 1863 und 1865** (Fraktur, Strom B, Gemini; adressbuecher-bern f38b2c7; Stichprobe 18 und 17 von
  20 voll richtig): 13 809 Einträge (1863 Einwohner 4 053, Berufsregister 2 685; 1865 4 240 und 2 831). Bern jetzt
  61 754 Einträge. Einträge 1 608 995 → 1 622 804, Einheiten 570 381 → 575 229 (mit mehr als einem Eintrag 266 124 →
  268 786); Telefonbuch Bern verknüpft 26 534 → 26 547; Wanderungen 568 → 569 (stark 65, mittel 378, schwach 126).
  1864 fehlt noch: Strom B las die letzte Seite des Berufsregisters nicht.
- ✔ 26.11.2026 **Bern 1866, 1868, 1870, 1871, 1873, 1875, 1877, 1879** (Fraktur, Strom B, Gemini; adressbuecher-bern
  f3711e7; Stichprobe 16–19 von 20, zusammen 141/160): 74 583 Einträge; im Berufsregister 1862 die Wirthschaften
  (68 Einträge) entfernt. Bern jetzt 136 269 Einträge. Einträge 1 622 804 → 1 697 319, Einheiten 575 229 → 598 904
  (mit mehr als einem Eintrag 268 786 → 280 866); Telefonbuch Bern verknüpft 26 547 → 27 126; Wanderungen 569 → 577
  (stark 65, mittel 386, schwach 126). Zurückgestellt (Stichprobe unter 80 %): 1864 (15/20, dazu die letzte
  Berufsseite ungelesen) und 1867 (14/20).
- ✔ 26.11.2026 **Bern 1867** (adressbuecher-bern d393c25; nach grösserer Stichprobe 66 von 80 übernommen): 8 382 Einträge
  (Einwohner 5 090, Berufsregister 3 292). Bern jetzt 144 651 Einträge. Einträge 1 697 319 → 1 705 701, Einheiten
  598 904 → 600 031; Telefonbuch Bern und Wanderungen unverändert (27 126; 577). 1864 bleibt zurückgestellt (63 von 80).
- ✔ 27.11.2026 **Zürich, neue Regeln** (adressbuecher-zuerich 1493f4a): Allianzname aus der gedruckten Zeile «— -Name»,
  Firmen mit «&» ganz, Zeilentrennstrich im Beruf; im Berufsregister 1901–1917 ist das Zeichen vor dem Namen der
  Gewerbe-Verband, nicht das Telefon. Einträge gleich (1 705 701), Einheiten 600 031 → 597 654; Paare Zürich 601 312 → 598 492,
  mit Telefonbuch verknüpft 48 007 → 47 908; Zuzüge Zürich je Band um höchstens 3 verschoben; Wanderungen 577 (stark 65 → 63, mittel 386 → 388). 1905, 1906, 1908
  (Stichprobe unter 80 %) und 1912 (Berufe-Seiten fehlen) bleiben aussen vor.
- ✔ 27.11.2026 **Bern, Fraktur-Bände berichtigt** (adressbuecher-bern 4e11d4d): tz-Ligatur als «z» gelesen
  («Mezgerg.», «Mzg.» → «Metzgerg.», «Mtzg.»; 3 120 Zeilen, Familiennamen unberührt) und Z-Rubriken als «B» gelesen
  («Bügler.» → «Zügler.», «Becker- u. Pastetenbäcker.» → «Zucker-…»; 78 Rubriken). Einträge gleich (1 718 154),
  Einheiten 602 589 → 602 576; Wanderungen unverändert (589). 1864 bleibt zurückgestellt.
- ✔ 27.11.2026 **Bern 1864** (adressbuecher-bern 69bd7da; Stichprobe 63 von 80, nach der tz-Korrektur 67 von 80):
  7 088 Einträge (Einwohner 4 233, Berufsregister 2 855). Bern jetzt 151 739 Einträge. Einträge 1 718 154 → 1 725 242,
  Einheiten 602 576 → 603 724; Telefonbuch Bern verknüpft 27 126 → 27 128; Wanderungen unverändert (589).
  Damit sind alle Fraktur-Bände 1861–1879 von Strom B übernommen.
- ✔ 04.12.2026 **Zürich 1905, 1906, 1908 und 1912** (adressbuecher-zuerich 7dc6cb3; mit Gemini gelesen, Stichproben am Seitenbild
  26/26, 22/25, 26/27 und 28/30): 279 572 Einträge, dazu 16 262 aus Lückenseiten und berichtigten Regeln der übrigen Bände.
  Einträge 2 876 554 → 3 172 388, Einheiten 881 615 → 904 583; Zürich mit Telefonbuch verknüpft 47 794 → 48 833;
  Wanderungen 1 274 → 1 349 (stark 204, mittel 861, schwach 284). Die Adressbuch-Einträge liegen neu je
  Stadt in `data/norm/ab_entries/<Stadt>.csv.gz`: gepackt waren es 91 MB, GitHub nimmt höchstens 100 MB je Datei.
- ✔ 06.12.2026 **Zürich 1877** (adressbuecher-zuerich 31e65b8; Wochenlauf 1877–1899, qwen3.8, Stichprobe am Seitenbild 19/20):
  23 218 Einträge (Einwohner 18 368, Berufsregister 4 851; im Berufsregister fehlen S. 247 und 298–301). Dazu in 1875/1885
  Stockwerk und Gemeinde aus `building_no` genommen. Einträge 3 414 058 → 3 437 276, Einheiten 942 044 → 955 204; Zürich mit
  Telefonbuch verknüpft 48 833 → 48 837; Wanderungen 1 405 → 1 406 (stark 229, mittel 893, schwach 284).
- ✔ 07.12.2026 **Zürich 1878 und 1879** (adressbuecher-zuerich 5687200; Wochenlauf 1877–1899, qwen3.8, Stichproben am Seitenbild
  17/20 und 16/20; 1880 abgelehnt mit 15/20): Einträge 3 437 276 → 3 492 773, Einheiten 955 204 → 969 522; Zürich mit Telefonbuch
  verknüpft 48 837 → 48 853; Wanderungen 1 406 → 1 408 (stark 233, mittel 892, schwach 283). Zuzüge Zürich 1878 18 %, 1879 16 %;
  1885 jetzt mit Vorband 1879 (52 %).
- ✔ 08.12.2026 **Zürich 1880–1883** und 1878/1879 berichtigt (adressbuecher-zuerich e1ed4e1; Wochenlauf 1877–1899, qwen3.8,
  Stichproben am Seitenbild 18/20, 18/20, 16/20, 16/20; 1880, 1881, 1878 und 1879 mit Abgleich gegen die Nachbarbände):
  Einträge 3 492 773 → 3 620 688, Einheiten 969 522 → 990 434; Zürich mit Telefonbuch verknüpft 48 853 → 49 001; Wanderungen
  1 408 → 1 416 (stark 239, mittel 895, schwach 282). Zuzüge Zürich 1880 17 %, 1881 18 %, 1882 17 %, 1883 18 %; 1885 jetzt mit
  Vorband 1883 (28 % statt 52 %).
- ✔ 09.12.2026 **Zürich 1884 und 1886–1891** (adressbuecher-zuerich 9b1c2ca; Wochenlauf 1877–1899, qwen3.8, Stichproben am
  Seitenbild 16/20, 17/20, 18/20, 16/20, 17/20, 19/20, 18/20; alle mit Abgleich gegen die Nachbarbände): Einträge 3 620 688 →
  3 891 889, Einheiten 990 434 → 1 056 298; Zürich mit Telefonbuch verknüpft 49 001 → 49 271; Wanderungen 1 416 → 1 452
  (stark 249, mittel 919, schwach 284). Zuzüge Zürich 1884 21 %, 1886 17 %, 1887 17 %, 1888 15 %, 1889 14 %, 1890 15 %,
  1891 14 %; 1885 jetzt mit Vorband 1884 (15 % statt 28 %).
- ✔ 10.12.2026 **Zürich 1892 und 1893** (adressbuecher-zuerich 0a395e9; Wochenlauf 1877–1899, qwen3.8, Stichproben am
  Seitenbild 17/20 und 19/20; mit Abgleich gegen die Nachbarbände): Einträge 3 891 889 → 3 982 756, Einheiten 1 056 298 →
  1 083 150; Zürich mit Telefonbuch verknüpft 49 271 → 49 316; Wanderungen 1 452 → 1 463 (stark 247, mittel 937, schwach 279).
  Zuzüge Zürich 1892 20 %, 1893 18 %; 1900 jetzt mit Vorband 1893 (60 % statt 66 %).
- ✔ 12.12.2026 **Zürich 1895–1898** (adressbuecher-zuerich 179b29b; Wochenlauf 1877–1899, qwen3.8, Stichproben am
  Seitenbild 19/20, 19/20, 17/20 und 16/20; Kreis I–V vor der Strasse, Abgleich gegen die Nachbarbände ohne Rubriknamen;
  1894 fehlt, Stichprobe 15/20; in 1898 fehlen die Berufsseiten 660 und 769–779): Einträge 3 982 756 → 4 245 067, Einheiten
  1 083 150 → 1 137 692; Zürich mit Telefonbuch verknüpft 49 316 → 49 503; Wanderungen 1 463 → 1 536 (stark 266, mittel 996,
  schwach 274). Zuzüge Zürich 1895 43 % (Vorband 1893, zwei Jahre und neue Kreise), 1896 17 %, 1897 16 %, 1898 15 %; 1900
  jetzt mit Vorband 1898 (25 % statt 60 %). Die Kette lief unter Speichermangel vom 11.12. 09:34 bis 12.12. 11:14 MEZ.
- ✔ 12.12.2026 **Aarau 7701371, Bern 8c9ee41, Lausanne 7257579** neu gepinnt: Hauseigentümer Bern 1883 und 1900 (Art `eigentuemer`),
  Strassen- und Häuserverzeichnis Lausanne 1907: Einträge 4 245 067 → 4 266 776, Einheiten 1 137 692 → 1 149 246; Wanderungen
  1 536 → 1 544 (stark 268, mittel 1 002, schwach 274). `cluster.py` braucht 4,4 GB und 13 Minuten statt Stunden (Ausgabe
  bytegleich geprüft). Nach `hls` die `wanderungen` nochmals rechnen: sie lesen `hls_candidates.csv.gz`.
- ✔ 13.12.2026 **Zürich 1899** (adressbuecher-zuerich 7f4e281; Wochenlauf 1877–1899, qwen3.8, Stichprobe am Seitenbild
  18/20; Abgleich gegen die Nachbarbände ohne Rubriknamen): Einträge 4 266 776 → 4 336 974, Einheiten 1 149 246 → 1 158 515;
  Zürich mit Telefonbuch verknüpft 49 503 → 49 521; Wanderungen 1 544 → 1 552 (stark 270, mittel 1 005, schwach 277). Zuzüge
  Zürich 1899 13 %; 1900 jetzt mit Vorband 1899 (18 % statt 25 %). Damit sind die Bände 1877–1899 ohne 1894 übernommen.
- ✔ 13.12.2026 Lausanne 1907 (Häuserverzeichnis) gemessen: sicher 95 %, wahrscheinlich 80–95 %, möglich 70–95 % (n = 20 je Stufe).
- ✔ 13.12.2026 Hauseigentümer Bern 1883/1900 gemessen: sicher 95–100 %, wahrscheinlich 75–100 %, möglich 50–85 % (n = 20 je Stufe); «Erbschaft» als Eigentümer bleibt unklar.
- ✔ 16.12.2026 **Zehn Berner Bände, Zürich 1894, Telefonbücher def4e74** (adressbuecher-bern ec25598: 1881, 1886, 1888, 1891,
  1893, Supplement 1894, 1895, Supplement 1896, 1897, 1901, qwen3.8, Stichproben 64–74 von 80; adressbuecher-zuerich f0d7006: 1894
  71 von 80; Telefonbücher 665 933 → 802 671 Einträge, vor allem Zürich 1899–1904 und 1906): Einträge 4 336 974 → 4 676 010, Einheiten
  1 158 515 → 1 221 564; mit Telefonbuch verknüpft Bern 27 885 → 33 465, Zürich 49 521 → 102 200; Wanderungen 1 552 → 1 709
  (stark 294, mittel 1 119, schwach 296). Zuzüge Zürich 1894 24 %, 1895 32 % (jetzt mit Vorband 1894); Bern 1900 jetzt mit Vorband
  1897 (25 % statt 75 %). Damit liegt Zürich 1877–1914 lückenlos vor. Umzüge 1938–1950 neu gerechnet ([migration_1950.md](docs/migration_1950.md)).
- ✔ 16.12.2026 **Bern 1899** (adressbuecher-bern 7d0313e, Stichprobe 62 von 80 = 77 %, auf Entscheid übernommen, Nachbesserung in
  adressbuecher-bern#4): Einträge 4 676 010 → 4 695 502, Einheiten 1 221 564 → 1 224 187; mit Telefonbuch verknüpft 33 465 →
  33 668; Wanderungen 1 709 → 1 711. Zuzüge Bern 1900 jetzt mit Vorband 1899 (19 % statt 25 %).
- ✔ 16.12.2026 **Baden verlinkt** (adressbuecher-baden 37e7b94): 30 Personen geprüft, 29 davon am HLS-Artikel, 36 Einheiten mit Normdaten der Stadt; 132 Paare
  1900–1910 verbunden, 180 Einheiten in beiden Bänden statt 73; Wanderungen 1 711 → 1 713. Zuzüge Baden 1910 unverändert 78 %.
- ✔ 16.12.2026 **Namensvettern getrennt:** zwei Zeilen der Einwohnerliste desselben Bandes sind zwei Personen, Verbindungen mit mehr Belegen
  gehen vor, rund 7 000 Angestellte und Teilhaber zählen nicht mehr als Firma ([einheiten.md](docs/einheiten.md)). Einheiten 1 224 101 → 1 236 925,
  Wanderungen 1 713 → 1 710; Zuzüge praktisch gleich.
- ✔ 16.12.2026 **Lausanne verlinkt** (adressbuecher-lausanne 164f01c): 313 Personen am HLS-Artikel geprüft, 359 Einheiten mit Normdaten der Stadt;
  2 519 Paare 1896–1907 verbunden, 2 793 Einheiten in beiden Bänden statt 480. Einheiten 1 236 925 → 1 234 496, Wanderungen 1 710 → 1 715.
- ✔ 17.12.2026 **Bern 1902–1912 und 1914, Bern verlinkt** (adressbuecher-bern 96e681b, Stichproben 67–72 von 80): Einträge 4 695 505 → 4 993 166, Einheiten
  1 234 496 → 1 296 696, Wanderungen 1 715 → 1 893; 536 Personen am HLS-Artikel geprüft, 2 020 Einheiten mit Normdaten der Stadt.
- ✔ 17.12.2026 **Zürich verlinkt** (adressbuecher-zuerich b3c7fd4, [Plan](docs/plan_verlinkung.md)): 699 Personen am HLS-Artikel geprüft, 889 Einheiten mit Normdaten der Stadt;
  Einheiten 1 296 696 → 1 309 190, Wanderungen 1 893 → 1 910. Damit sind alle vier Städte des Plans verlinkt.
- ✔ 17.12.2026 **Basel 1862–1914 am HLS-Artikel geprüft** (adressbuecher-basel 2ba4a92, [Plan](docs/plan_verlinkung.md)): 561 Personen belegt, 842 statt 390 Einheiten mit Normdaten der Stadt;
  Einheiten 1 309 190 → 1 308 813, Wanderungen 1 910 → 1 914.
- ✔ 17.12.2026 **Rückkehrer zählen bei bestätigten Personen** ([Regel](docs/wanderungen.md#regeln)): 7 Wege von 4 Personen (E. A. Stückelberg, F. von Tavel, W. Krebs, J. Frey),
  Wanderungen 1 914 → 1 921.
- ✔ 17.12.2026 **Alle Ortswechsel bestätigter Personen**: 44 einfache Wechsel dazu, 14 schon gefundene auf «stark»; Wanderungen 1 921 → 1 965 (stark 385, mittel 1 270, schwach 310).
  Die 33 Wechsel mit mehr als 6 Jahren Lücke sind am 19.12. geprüft (siehe unten).
- ✔ 18.12.2026 **Bezirksverzeichnis Aarau 1913** (adressbuecher-aarau a02cc74, `04_gemeinden_1913.csv`, Art `gemeinden`): 885 Einträge (Ämter und Gewerbe) in elf
  Gemeinden um Aarau, ohne Adressen. Neue Regel ([einheiten.md](docs/einheiten.md#widersprüche)): eine Liste nennt jede Person einmal, Gleichnamige einer Liste
  machen eine Kante offen (Waadt 1907 ausgenommen). Telefonbuch Aarau: 294 Paare mehr; Einheiten 1 308 798 → 1 309 507; Wanderungen 1 965 → 1 962 (neu Maier, Alfred,
  Reinach → Buchs; Frey, Mayer, Walter, Widmer jetzt mehrdeutig, weil der Bezirk einen zweiten Kandidaten bringt, z. B. Walter, Franz, zum Sternen in Rohr).
- ✔ 18.12.2026 **Sechs Städte neu gepinnt** (Aarau 3c1736a, Basel 023adc3, Baden 134ecf6, Bern 8fa1731, Lausanne b061cac, Zürich 1c45622): in den Stadt-Repos sind die Verweise auf andere Bände geprüft; hier ändern nur die Paare über Bände (Lausanne 2 705 → 2 722, Baden 141 → 140).
  Einheiten 1 308 817 → 1 308 798, Wanderungen unverändert.
- ✔ 17.12.2026 **Zürich neu gepinnt** (1623dec): Hans Müller (029493) und drei weitere Verwechslungen berichtigt, 23 Einträge weniger zugeordnet; Einheiten 1 308 813 → 1 308 817,
  Normdaten der Städte 3 058 → 3 054, Wanderungen unverändert 1 965. `WRONG_CHECK` ist leer.
- ✔ 17.12.2026 **Geprüfte Personen als Anker** ([einheiten.md](docs/einheiten.md), Widersprüche): zwei verschiedene geprüfte Personen kommen nie in eine Einheit, Einträge derselben
  geprüften Person werden zuerst verbunden. Anlass: Franz und Rudolf von Tavel in einer Einheit (adressbuecher-bern e6b86e7).
- ✔ 17.12.2026 **Zwei Personen im selben Haus** (`two_lines`): zwei Zeilen desselben Bandes mit verschiedenem Beruf, Vornamen oder Allianznamen sind zwei Personen. Einheiten mit
  zwei Einwohnerzeilen desselben Bandes: Basel 6 694 → 580, Bern 1 592 → 193, Zürich 10 897 → 1 666, Lausanne 370 → 23, Aarau 105 → 25, Baden 17 → 6. Stichprobe 16 von 24 richtig getrennt, 8 fraglich.
- ✔ 19.12.2026 **Quartier im Strassenfeld (Bern).** Bei 98 174 Berner Einträgen (15,5 %; 1894–1906 rund 30 %) steht das Quartier vor der Strasse («Breitenr., Wylerstr.»).
  `drop_quarter()` (link_ptt_ab.py, auch in cluster.py) lässt in Bern ein bekanntes Quartier vor dem Komma weg; folgt nur eine Ablage («Längg., Abl. Mtzg»), zählt das Quartier.
  Einheiten 1 309 507 → 1 295 216 (12 128 Berner Einheiten aus mehreren alten; Stichprobe 12, Seed 1912: 11 klar richtig, 1 schwach belegt), Telefonbuch Bern 44 481 → 44 616
  verknüpfte Einträge, Wanderungen 1 962 → 1 973.
- ✔ 19.12.2026 **Bern 1860** (adressbuecher-bern 17c59e4: «Hand- und Adressbuch der Bundesstadt Bern», gemini-3.8-flash, Stichprobe 75 von 80): 4 495 Einträge
  (Einwohner 3 067, Berufsregister 1 428). Einheiten 1 295 216 → 1 297 569; 1 825 Einheiten verbinden 1860 mit anderen Einträgen (Stichprobe 8, Seed 1860:
  7 klar richtig, «v. Wattenwyl, C. A.» 1860 mit «C. R.» 1861 fraglich). Wanderungen 1 973 → 1 970. Zuzüge Bern 1861 jetzt gegen 1860 gerechnet.
- ✔ 19.12.2026 **33 Ortswechsel mit langer Lücke geprüft** ([Liste](data/review/ortswechsel_lange_luecke.csv), [Regel](docs/wanderungen.md#regeln)): 19 direkt,
  11 über andere Orte, 2 unklar, 1 falsch (Kappeler, nur im Basler Behördenverzeichnis 1862). Die Grenze bleibt bei 6 Jahren;
  die 19 direkten zählen einzeln (Beleg `lücke_geprüft`), Wanderungen 1 969 → 1 988 (stark 387 → 406).
  Dabei gefunden: Behördenverzeichnisse zählen nicht mehr als Wohnort; Alfred Escher «Basel 1862 → Zürich 1867» fällt weg, Wanderungen 1 970 → 1 969.
- ✔ 20.12.2026 **Bern 1860/1861 am Bild berichtigt** (adressbuecher-bern 6bc1aad): 31 Verlesungen (Strassen wie «Gerbergrahen»; «Sulger, C.» 1861 war als «E.» gelesen).
  Einheiten 1 297 569 → 1 297 565, Wanderungen unverändert 1 988.
- ✔ 20.12.2026 **Zuzüge in Teilen** (`links/zuzuege/<stadt>-<jahrzehnt>.csv.gz`, 23 Teile, grösster Zürich 1900 mit 13 MB): die eine Datei hatte 55 MB, GitHub warnt ab 50 MB.
  Inhalt unverändert (2 123 031 Zeilen); `test_dateigroesse` prüft die Aufteilung.
- ✔ 20.12.2026 **Bern 1899 nachgebessert** (adressbuecher-bern 00918cb, Issue #4, frische Stichprobe 70 von 80): Bild 271 und 310 aus der Nachlese,
  Feuerwehr-Gruppen, Firmen-Fortsetzungen, gleich verlesene Wörter, Rubriken am Spaltenanfang und Institutionen in allen Bänden.
  Einheiten 1 297 565 → 1 297 315, Wanderungen 1 988 → 1 987 (fällt weg: «Gehrige» Bern 1899 → Basel 1901, jetzt «Gehrig»).
- ✔ 21.12.2026 **Bern: Oberrubriken im Berufsregister** (adressbuecher-bern 87e4a27): an 372 Laufanfängen am Bild gelesen,
  21 668 Einträge heissen jetzt «Brennmaterialien. a) Holz u. Wedelen.» statt nur «a) Holz u. Wedelen.»; ohne gelesenen Beruf ist das
  der Beruf in VS. Dabei Berufsklasse berichtigt: «Waschanstalt», «Wollwascherin» sind Handwerk, nicht Bildung («anstalt»).
  Einheiten 1 297 315 → 1 297 119, Wanderungen 1 987 → 1 989 (zwei Wäscherinnen, «mittel»).
- ✔ 22.12.2026 **Bern: Korrekturplan am Bild** (adressbuecher-bern 3bbeb10): langes s angeglichen, Angaben im falschen Feld,
  41 gleich verlesene Wörter, 649 seltene Formen (521 Strassen) und fünf Rubrikgrenzen am Bild berichtigt; 738 Berufseinträge
  1862–1879 erben die Rubrik über den Spaltenwechsel (alle 60 Stellen am Bild). Messung danach je 66 von 80 (1867, 1899, 1910).
  Einheiten 1 297 119 → 1 295 884, Wanderungen 1 989 unverändert.
- ✔ 26.12.2026 **Bern: Kammmacher** (adressbuecher-bern 542f93a): «Kammacher» am Bild zu «Kammmacher» (Rubrik 1860–1895,
  Beruf und Stand bis 1902). Einheiten unverändert 1 295 884, Wanderungen 1 989 → 1 988.
- Stand und Prüfungen je Adressbuch-Band: [docs/stand_baende.md](docs/stand_baende.md).
- offen: Umzüge 1915–1937 warten auf die
  Neulesung der Telefonbücher.

**M6 — Visualisierungen.** ✔ 10.11.2026: Karten «Wer bekam wann ein Telefon», «Berufe», «Namen» (`#/karten`), Berufssuche mit Karte und Quellenfilter in der Suche; [Aufbau und Messung](docs/karten.md). Umgesetzt sind die ersten drei Punkte; die weiteren Ideen bleiben offen. Nachgetragen: Regler für Jahre (ein Jahr oder Bereich) statt Zeiträumen, Quelle Telefon-/Adressbuch in «Berufe» und «Namen». Grundlage sind die Einheiten aus M3 (eine Person oder Firma
zählt einmal, nicht einmal je Jahrgang) und die Orte aus M1 (Gemeinde 1914, Koordinaten).
Jede Ansicht nennt ihre Grundgesamtheit: wer im Telefonbuch steht, nicht wer in der
Gemeinde lebte.
- **Wer bekam wann ein Telefon:** Heatmap der Schweiz nach Jahr des ersten Eintrags
  (Zeitregler 1880–1914), Filter nach Beruf bzw. Berufsklasse, Person/Firma, Kanton.
- **Wo lebten welche Berufe:** Heatmap je Beruf/Berufsklasse; dazu Anteil an allen
  Abonnenten des Ortes, damit Zürich und Basel nicht jede Karte füllen.
- **Häufigste Namen je Ort:** Top 5 der Familiennamen je Gemeinde (Karte mit Liste beim
  Klick); **Wanderung der Namen:** wo ein Name zuerst und wo er später steht, als
  Schwerpunkt je Jahr bzw. als Pfeile zwischen Gemeinden, getrennt für Einheiten, die den
  Ort wechseln (gleiche Nummer/Person in M3), und für blosse Namensverbreitung.
- **Weitere Ideen:**
  1. Ausbreitung des Netzes: Zahl der Abonnenten je Gemeinde und Jahr als Diffusionskurve,
     erster Anschluss je Ort; Vergleich mit Bevölkerung 1910 (BFS-Volkszählung).
  2. Frauen am Telefon: Witwen, «Frau», «Fräulein», weibliche Vornamen; Anteil je Ort und
     Jahr, Berufe der Frauen.
  3. Berufe im Wandel: welche Berufe kamen zuerst (Ärzte, Banken, Hotels), welche später
     (Handwerk, Privatanschlüsse).
  4. Stadtkarten Aarau und Basel: Abonnenten auf Strassen bzw. Gebäuden (Adressbuch-
     Geokodierung der Städte), Telefon vs. Nicht-Telefon im selben Quartier.
  5. Firmennetze: Firmen mit Filialen in mehreren Gemeinden (gleicher Firmenname), Hotel-
     und Tourismusorte als eigene Schicht.
  6. Nummernlandschaft: Länge der Rufnummern als Zeiger für die Grösse der Zentrale;
     Umnummerierungen (Charge B 1911: «37.69»).
  7. Lebenswege: Einheiten mit Normdaten (M3) auf einer Zeitleiste: Adressen, Nummern,
     Berufe; Sprachgrenze: französische/deutsche Vornamen und Berufe je Ort.

**M7 — Erweiterte Suche mit unscharfem Namensvergleich.** ✔ 10.11.2026: Schalter «Ähnliche
Namen» (Schlüssel + gewichtete Distanz, ähnliche Namen zum Anklicken statt automatisch),
Vornamen in anderer Sprachform, Filter Jahre/Art/Normdaten/Quelle, Sortierung. Gemessen:
76 von 83 Lesefehler-Paaren innerhalb der Schwelle; die Regel «erster Buchstabe gleich»
ist nach der Messung weggefallen. [Regeln und Messung](docs/suche.md). Ursprünglicher Plan: Die Suche aus M4 findet nur den
Namensanfang. Gesucht werden soll auch über Schreibvarianten (Meyer/Maier/Meier,
Schmid/Schmidt, Bürgi/Bürgy) und Lesefehler der Texterkennung (rn/m, u/n, ii/ü, c/e).
- **Zwei Stufen statt blosser Levenshtein-Distanz.** Zuerst der Namensschlüssel aus M2
  (`nkey`: Akzente, ss/ß, y/i, th/t, ck/k, Doppelkonsonanten, ae/ä), der die häufigen
  Varianten ohne Fehlertreffer zusammenführt; danach die Distanz auf dem Schlüssel.
- **Distanz mit Mass:** Damerau-Levenshtein (Vertauschung zählt 1) mit der Schwelle nach
  Länge: bis 4 Buchstaben 0, 5–7 Buchstaben 1, ab 8 Buchstaben 2. Typische
  OCR-Verwechslungen kosten 0,5 (rn↔m, u↔n, c↔e, ii↔ü, l↔I↔1, 0↔O). Der erste Buchstabe
  muss gleich sein, ausser bei bekannten Paaren (C/K, Ph/F, J/I, Y/I), sonst wird aus
  «Huber» «Muber».
- **Index:** eine Liste aller unterschiedlichen Namensschlüssel (rund 40 000, gepackt
  etwa 150 KB) wird ganz geladen; die Distanz rechnet der Browser. Dann werden nur die
  Teile der passenden Namen geladen.
- **Rangfolge und Anzeige:** exakt > gleicher Schlüssel > Distanz 1 > Distanz 2; jeder
  Treffer nennt, warum er passt («Variante», «1 Zeichen anders»). Unscharf ist zu- und
  abschaltbar.
- **Weitere Filter:** Jahre von–bis, Gemeinde, Kanton, Quelle (Telefon-/Adressbuch), Art,
  Berufsklasse, mit oder ohne Normdaten; Sortierung nach Name, Ort oder Jahr; Vorname
  ebenfalls unscharf (über die Sprachformen aus M2: Charles = Carl).
- **Messung:** ein Prüfsatz aus bekannten Varianten und aus den Lesefehlern der
  M3-Stichproben («Fimmelsherg»/«Fimmelsberg», «Kreienbtthl»/«Kreienbühl»). Gemessen wird,
  wie oft der gesuchte Name unter den Treffern ist und wie viele Fehltreffer die ersten
  20 enthalten, je Schwelle; die Schwellen werden erst danach festgelegt.

**M8 — Volltext und Telefonbücher.** ✔ 10.11.2026. Alle 638 701 Einträge durchsuchbar wie
auf historic.localsearch (ein Feld oder Felder, genau oder ungefähr, Jahre, Treffer nach
Jahr); jede Zelle der Übersicht Kanton × Jahr öffnet die Einträge mit Filtern; Seitenbilder
vom IIIF-Server des PTT-Archivs für die Bände bis 1910. Offen: Versatz Seite → Bild für
1911–1914. [Aufbau](docs/volltext.md).

**M9 — Vom HLS zum Eintrag.** ✔ 11.11.2026, Seite `#/hls`. Ursprünglicher Plan vom selben Tag: Die umgekehrte Prüfung
([Messung](docs/hls_abdeckung.md)) erwartet 5 981 HLS-Personen an Orten und in Jahren mit
Telefon- oder Adressbuch; gefunden sind etwa 1 200 (rund 20 %). Die Ansicht macht diese
Prüfung für jede Person sichtbar, ohne Kandidaten als Identifikation auszugeben.

- **Personenseite `#/hls/<HLS-Nummer>`:**
  - Name, Lebensdaten, Link zum HLS-Artikel. Kein Artikeltext: die Rechte daran liegen
    beim HLS.
  - Ein Raster der erwachsenen Jahre 1880–1914 mal Orte der Person. Jede Zelle zeigt, ob
    dort in jenem Jahr ein Buch vorliegt und ob ein Eintrag gefunden ist.
  - Die Treffer nach Stufe, klar getrennt: «Normdaten» als Verknüpfung, «Kandidat: Name,
    Ort, Vorname» und «Kandidat: Initiale» als Vorschläge. Jeder mit Link zur Einheit, zum
    Eintrag und zum Seitenbild.
  - Bei «nicht gefunden» der Grund: kein Buch an diesem Ort in diesen Jahren; Name fehlt
    ganz; Name steht anderswo, mit Liste.
- **Übersicht `#/hls`:**
  - die Quote insgesamt, nach Kanton, nach Geburtsjahrzehnt, nach Geschlecht und nach dem
    Fachgebiet des HLS-Artikels (wer hatte Telefon?);
  - eine sortierbare Liste mit Filtern nach Stufe, Ort und Jahren;
  - eine Suche nach Name oder HLS-Nummer.
- **Rückweg:** Auf der Seite einer Einheit erscheint ein HLS-Kandidat als «möglicher
  HLS-Eintrag», getrennt von den Normdaten.
- **Daten:**
  - `hls/<xx>.json.gz` in 64 Teilen nach FNV der HLS-Nummer;
  - `hls.json.gz` als Index (Nummer, Name, Jahre, Stufe), für Liste und Suche;
  - Bau in `build_hls.py` aus `data/norm/hls_coverage.csv.gz`.
  - Die HLS-CSV liegt nicht im Repo. `hls_coverage.py` läuft lokal, sein Ergebnis wird
    eingecheckt.
- **Vorher:** Orte mit Jahr aus dem Artikeltext und Beruf als Bedingung (siehe Messung).
  Beides wird an je 40 Personen je Stufe gemessen, bevor die Ansicht Kandidaten zeigt.
- **Ziel:** Eine HLS-Person mit Telefon ist in zwei Klicks bei ihrem Eintrag und dem
  Seitenbild. Wer fehlt, sieht warum.

**M10 — Wanderungen (Versuch).** Begonnen 14.11.2026, Seite `#/karten?v=wanderungen`,
[docs/wanderungen.md](docs/wanderungen.md). Wer verschwindet an einem Ort und erscheint kurz
danach erstmals an einem anderen (gleicher Familienname, verträglicher Vorname, Beruf,
Allianzname, neue Adresse und Nummer, eindeutig in beide Richtungen)? Fehler der
Ortszuweisung aus M1 (gleiche Nummer, Nachbarzeilen vom alten Ort, Nachbar im Alphabet, Ortswort des alten Eintrags,
Stadtnummer im Dorf, Strasse des alten Orts, Sprache, ortsfester Betrieb) sowie Firmen,
Ämter und Institutionen werden ausgeschlossen. Stand: 433 Kandidaten (49 stark, 256
mittel, 128 schwach), Karte mit Linien und Saldo, nach Berufsklasse, Entfernung und Jahr.

- **Messung 14.11.2026:**
  - Stichprobe 1 (zum Einstellen): stark 50–62 %.
  - Stichprobe 2, nach den neuen Regeln: stark 87–93 % (n = 15), mittel 45–78 %, schwach
    28–75 %.
  - Stichprobe 3, mit feiner Berufsliste (scripts/occupations_fine.py): stark 75–88 % (n = 8),
    mittel 42–80 %, schwach 15–85 %. Keine Berufsverwechslung mehr in mittel; die Fehler
    sind Ortszuweisungen mit gleichem Wortlaut.
  - Stichprobe 4, mit Regel «Ortswort des alten Eintrags» und Grenze für gleichen Wortlaut:
    mittel 30–80 %, schwach 52–86 % (n = 29). Keine Ortszuweisung mehr in mittel; die Fehler
    sind verschiedene Menschen in den Adressbüchern (Geburtsname, Geschlecht, zweiter Vorname).
  - Stichprobe 5, mit Vergleich von Geschlecht und Geburtsname: mittel 44–91 % (n = 32,
    3 falsch). Damit sind die Paare aufgebraucht.
- **M10b, Wege von Frauen (Versuch, 18.11.2026):** über den Zivilstand verbunden
  ([docs/frauen_wege.md](docs/frauen_wege.md)). Ehemann → Witwe 187, Ehefrau → Witwe 342 Paare,
  gemessen 67–93 % bzw. 80–100 % (am Stand vor der Neulesung von Band 2c); ledig → verheiratet (696) aus den Büchern nicht prüfbar.
- **Offen:**
  - mehrdeutige Paare über Heimatort und Lebensdaten (klar vorne liegende sind seit 17.11. dabei);
  - Firmen mit neuem Sitz.

**M11 — Migration nach 1914 (in Vorbereitung, 5.12.2026).** Ortswechsel 1915–1950 aus den jährlichen Telefonbüchern, mit den
Personen bis 1914 als Anker. Lücken ab zwei Jahren gelten als unsicher und kommen in eine eigene Liste. Vorgehen, Quellenlage und offene
Entscheide: [docs/migration_1950.md](docs/migration_1950.md); Seite `#/wanderungen?v=nach1914` (bisher nur Abdeckung und erste Messung).

## Offene Fragen

1. ~~Lizenz der Daten~~ und 2. ~~Verknüpfungen ohne Lizenz~~: entschieden 11.11.2026. Die
   Inhalte der Bücher bis 1914 sind gemeinfrei; `data/` und `links/` stehen unter CC0 1.0
   (README, `data/LICENSE.md`, `links/LICENSE.md`).
3. **Zürich und Baden:** Gibt es schon Repos oder Scans, und welche Bände?

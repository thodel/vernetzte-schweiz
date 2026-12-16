# Migration nach 1914 (M11, in Vorbereitung)

Stand 5.12.2026. Die Seite zeigt den Stand unter `#/wanderungen?v=nach1914`.

Bis 1914 verbindet die Vernetzte Schweiz Adress- und Telefonbücher. Danach gibt es hier keine Adressbücher mehr,
aber die Telefonbücher der PTT erscheinen weiter **jedes Jahr** und für die **ganze Schweiz**, bis 1950. M11 verfolgt
die Abonnentinnen und Abonnenten über 1914 hinaus von Jahr zu Jahr und fragt, wer den Ort wechselt. Das Vorgehen
stützt sich vorrangig auf die Telefonbücher. Die Personen bis 1914 (Einheiten aus M3) dienen nur als Anker am Anfang.

## Quellen

| Jahre | Quelle | Stand 5.12.2026 |
|---|---|---|
| 1911–1937 | Charge B in `DHBern/PTT_phonebook_data_tsv` (`tsv/b*.tsv`): OCR, zu Einträgen zerlegt | vollständig, aber lückenhaft (unten) |
| 1911–1937 | Neulesung mit qwen3.8-27b (thodel/ptt-phonebook-vlm), Forschungsspeicher `ptt-vlm-1911-1937/` | 93 Bände gelesen (`raw/`), noch keine Tabellen |
| 1938–1950 | Neulesung mit qwen3.8-27b, `ptt-vlm-1938-1950/tables/` | 47 Bände, rund 6,3 Mio. Zeilen, fertig |

Die Neulesung 1938–1950 erreichte in zwei vorregistrierten Stichproben 97,8 % und 98,1 % voll richtige Einträge
(PREREGISTRATION_2 und _4 im Repo ptt-phonebook-vlm). Rund ein Fünftel der Zeilen trägt einen Prüfvermerk (`review`).

**Abdeckung** (`scripts/ptt_abdeckung.py`, `data/norm/ptt_abdeckung_1950.json`): je Jahr und Band die Zahl der Einträge,
je Jahr und Ort ebenso. Auffällig in Charge B:

- **1931 fehlt Band 1** (u. a. Genf) ganz. Die Bilder sind da und neu gelesen; Charge B hat den Band nicht.
- **1917–1919 ist Band 3** um rund ein Drittel kleiner als 1916 und 1920. Wahrscheinlich nicht ganz übernommen.
- **1936 und 1937** haben in Charge B nur noch 1 316 und 933 Orte mit mindestens drei Einträgen (1935: 3 073). Das Feld
  `Locality` ist dort offenbar meist leer oder falsch. Für die Ortsfrage taugt Charge B diese Jahre nicht.

Daraus folgt: **1915–1937 erst mit den Tabellen der Neulesung**. Charge B dient bis dahin nur zum Erproben der Regeln.

## Vorgehen

### 1. Abonnentenreihen bilden (je Jahr zum nächsten)

Eine **Reihe** ist ein Abonnent über die Jahre. Verbunden werden die Einträge zweier Jahrgänge mit diesen Belegen, stärkste zuerst:

1. **Gleiche Telefonnummer** in derselben Netzgruppe, dazu verträglicher Name. Die Nummer bleibt meist jahrelang gleich und ist der
   stärkste Beleg. Grenze: Netzumstellungen (Automatisierung der Zentralen in den 1920er- und 1930er-Jahren) vergeben neue Nummern;
   sie werden je Netz erkannt (viele Nummern wechseln im selben Jahr) und dann über Name und Adresse überbrückt.
2. **Name, Vorname, Adresse** (Strasse und Nummer) am selben Ort.
3. **Name, Vorname, Beruf** am selben Ort, wenn der Name dort selten ist.

Lesevarianten zählen als gleich, wenn sie die Regeln von M2/M3 erlauben (`link_ptt_ab.py`, `cluster.py`). Firmen, Ämter und
Institutionen bilden eigene Reihen und gehen nicht in die Migration ein (wie in M10).

### 2. Abdeckung prüfen, bevor etwas als Lücke gilt

Fehlt eine Reihe in einem Jahr, zählt das nur als **Lücke der Person**, wenn ihr Ort in diesem Jahr vorliegt: Der Band erschien und
wurde gelesen, und der Ort hat mindestens die Hälfte seiner Einträge aus den Nachbarjahren (`SEEN_SHARE` wie in M10). Sonst ist es
eine **Lücke der Quelle** und wird überbrückt, ohne die Reihe abzuwerten.

### 3. Lücken einstufen

| Lücke (fehlende Jahre, Ort liegt vor) | Einstufung | Behandlung |
|---|---|---|
| 0 | durchgehend | sicher |
| 1 | überbrückt | gilt als durchgehend. Meist ein Lesefehler oder ein ausgelassener Eintrag |
| ≥ 2 | **unsicher** | Reihe wird an der Lücke **nicht** einfach verbunden. Die beiden Teile stehen als Paar in einer eigenen Liste, mit Länge der Lücke und Belegen. Mögliche Gründe: Aufenthalt im Ausland, bei Verwandten, Militärdienst, Telefon abgemeldet, Heirat (bei Frauen Namenswechsel), oder zwei verschiedene Personen |

Erste Messung 1938–1950 (`data/norm/ptt_luecken_1938_1950.json`, exakter Schlüssel ohne unscharfen Abgleich): von 1,82 Mio.
Übergängen von einem Jahr zum nächsten Vorkommen sind 81,2 % lückenlos, 10,8 % haben ein fehlendes Jahr, 8,0 % zwei oder mehr.
Ein Teil davon sind Lesevarianten im Schlüssel. Wie viele, misst der Abgleich in Schritt 1, bevor Zahlen auf die Seite kommen.

**Erster Lauf auf Charge B 1911–1937** (`scripts/ptt_reihen.py`, `data/norm/ptt_reihen_b_1911_1937.json`, Stand 5.12.2026;
1911–1914 aus den Neulesungen in `data/override/ptt`):

- **Die Ortsspalte von Charge B taugt nicht als Schlüssel.** Falsch gelesene Ortsüberschriften gelten seitenweise weiter:
  1921–1929 stehen Zürcher Einträge unter «Zwingensteinhub» oder «Phoniste», 1934 26 351 Einträge unter «durch die Telephonistin
  achten Zürich», 1936 40 773 unter «Zuort». Darum verbindet der Lauf über die **ganze Schweiz** und beurteilt die Abdeckung
  **je Band**. Der Ort ist nur Angabe. Ortswechsel (Schritt 4) lassen sich mit Charge B nicht messen.
- 2,78 Mio. Personeneinträge, 668 483 Reihen. Verbunden: 2 064 657 über die Nummer, 34 853 über die Adresse, 36 306 über den
  Namen (landesweit eindeutig, dazu gleicher Ort oder gleiches Berufswort).
- Von 2,14 Mio. Übergängen sind **94,5 % lückenlos**, 4,5 % haben ein fehlendes Jahr, **1,0 % (21 173) zwei oder mehr** und sind
  getrennt (`.cache/ptt_luecken_b.csv.gz`). 32 791 Übergänge überbrücken ein Jahr, in dem der Band fehlt (vor allem 1931 Band 1).
- Neu (ohne Vorgänger) sind je Jahr 12–25 %, 1928–1932 bis 36 %: Umnummerierung bei der Automatisierung der Zentralen und
  der fehlende Band 1931; Adresse und Name fangen einen Teil auf.
- **Vorbehalt:** Eine Textstichprobe der getrennten Paare zeigt meist dieselbe Person mit gleicher Nummer und gleichem Beruf.
  Die Lücke liegt dann in Charge B (fehlende Zeilen oder Seiten), nicht im Leben. Die Abdeckung je Band erkennt fehlende
  Seiten nicht. Für die Liste «Lücken ab zwei Jahren» taugt Charge B deshalb nur mit Prüfung am Seitenbild.
- Bekannte Fehler der Regeln (Textstichprobe, noch keine Prüfung am Bild): Vater und Sohn an derselben Adresse
  («Volland Dr. M.» → «Dr. F.»); Zweitzeilen («Wohng.», «Appart.») sind ausgeschlossen.

**Orte und Umzüge aus Charge B: versucht, nicht tragfähig** (Stand 5.12.2026):

- `scripts/ptt_orte_b.py` lässt den Ortsresolver der Vernetzten Schweiz (`places.resolve_all`: Läufe prüfen, Abonnenten
  über die Jahrgänge abstimmen) über alle 4,03 Mio. Zeilen 1911–1937 laufen (`data/norm/ptt_orte_b_1911_1937.json`).
  Sicher (hoch/mittel) sind 1911–1914 rund 100 %, 1915–1929 84–98 %, ab 1930 sinkend bis 64 % (1937).
- **Charge B fehlen ganze Städte über Jahre:** Zürich 1917–1929 (Band 3 schrumpft 1917 von 33 000 auf 21 000 Zeilen),
  Genf 1921–1928, Basel 1924–1930, Bern 1929–1931. Wer dorthin zieht oder von dort kommt, ist in diesen Jahren unsichtbar.
- `scripts/ptt_migration_b.py` zählt Wechsel nur, wo alter und neuer Ort in beiden Jahren vorliegen. Verbindungen über
  gleiche Nummer oder Adresse an zwei Orten (34 221) sind **Zuweisungsfehler**, keine Umzüge: Wer umzieht, bekommt eine
  neue Nummer. Umzüge kommen darum aus dem Anschluss (Ende einer Reihe am alten Ort, Anfang einer neuen am anderen Ort ein
  bis zwei Jahre später, gleicher Name, Vorname und Beruf).
- Ergebnis: 1 153 Umzüge bei 1,54 Mio. beobachtbaren Übergängen, rund 1 Promille je Jahr, sicher viel zu tief. In einer
  Textstichprobe sind **rund 18 von 30 plausibel** (Schwelle 80 %). Fehler: falscher Ort einer Seite (Zürcher Strasse
  unter «Balterswil»), dieselbe Wirtschaft an zwei Orten, verschiedene Vornamen mit gleicher Initiale, Firmen.
- Darum liegen die Zahlen nur in `.cache/` und **nicht auf der Seite**. Für Umzüge 1915–1937 braucht es Orte je Eintrag:
  die Tabellen der Neulesung (Ortsprüfung 97,8 %). Die Neulesung 1938–1950 ist schon tabelliert; dort kann Schritt 4
  zuerst gebaut werden.

**Umzüge 1938–1950 aus der Neulesung: auf der Seite** (Stand 15.12.2026; seit dem 5.12. mit den nachgelesenen Seiten aus
`tables_redo96`, 16 Bände, 25 807 Einträge mehr, die Muster bleiben gleich):

```
python scripts/ptt_orte_vlm.py   T      # T = ptt-vlm-1938-1950/tables, darüber tables_redo96 (Forschungsspeicher)
python scripts/ptt_reihen.py vlm T
python scripts/ptt_migration_b.py vlm   # → data/norm/ptt_migration_vlm_1938_1950.json; Liste nur .cache/migration_vlm.csv.gz
python scripts/ptt_abdeckung.py site
```

- **Orte:** Die Neulesung nennt die Ortsüberschrift je Eintrag (`heading`, Stadtüberschriften mit Vorwahl «ZÜRICH 051»,
  Registerbereiche «Vevey Ha-La»). `ptt_orte_vlm.py` bereinigt sie und löst sie mit dem Resolver der Vernetzten Schweiz
  auf; die Vorwahl trennt gleichnamige Orte («GOSSAU 051» ist Gossau ZH), ein Kantonszusatz oder eine Vorwahl, die dem
  Ergebnis widerspricht, macht den Ort offen («Muri BE» gab sonst Muri AG). Ein Ortsteil (`locality`) gilt nur bis 10 km
  von seiner Überschrift. Sicher (hoch/mittel) sind 83–91 % der Einträge je Jahr.
- **Reihen:** 4,45 Mio. Personeneinträge, 1 136 548 Reihen; von 3,35 Mio. Übergängen 96,0 % lückenlos, 3,0 % mit einem fehlenden Jahr,
  1,1 % (36 717 Paare) mit Lücke ab zwei Jahren getrennt.
- **Umzüge:** 6 069 Personen mit belegtem Umzug (Stufe sicher und wahrscheinlich) bei 2,56 Mio. beobachtbaren Übergängen; 1939–1945
  1,8 Promille, 1946–1950 2,9 Promille. Median 31 km, 55 % über eine Kantonsgrenze. Frauen 8,0 % der Beobachteten, 4,2 %
  der Umziehenden; Dr. und Prof. 5,3 % und 9,6 %. Häufigste Wege: Basel→Riehen, Bern→Zürich, Zürich→Bern, Bern→Muri,
  Zürich→Küsnacht; Zürich, Bern und Basel verlieren an ihre Vororte.
- **Stichprobe** (Text der beiden Zeilen, Seed 1950, vor den letzten Ortskorrekturen): 34 von 40 plausibel (85 %).
  Fehler: gleichnamige Orte (Wil SG/ZH, Reinach AG/BL), eine Organisation («Haschomer Hatzair»), ein häufiger Name mit
  anderem Beruf, zwei unklar. Die Prüfung am Seitenbild steht aus.
- **Untergrenze:** Der Anschluss verlangt Vorname und Beruf oder einen seltenen Namen, beide Gemeinden müssen in beiden
  Jahren vorliegen. Die Promille sind darum keine Umzugsrate. Wechsel unter 5 km oder innerhalb der heutigen Gemeinde
  (Bern–Bümpliz, Zürich–Oerlikon) gelten als Nachbarort und zählen nicht.
- **Keine Namen veröffentlicht:** Die Liste der Umzüge bleibt in `.cache`, bis die Lizenz der Daten nach 1914 entschieden ist.

### 4. Ortswechsel erkennen

Ein **Wechsel** liegt vor, wenn eine Reihe in Jahr *t* am Ort A und im Jahr *t+1* (oder nach einer überbrückten Lücke) am Ort B
steht und beide Einträge durch Nummer, Adresse oder Beruf verbunden sind. Zusätzlich:

- **Gemeinden:** Orte werden auf die Gemeinde zum Stichtag 1.1.1914 abgebildet (wie bisher), Eingemeindungen nach 1914 (z. B. Zürich
  1934) zählen nicht als Umzug. Wer nur innerhalb der heutigen Gemeinde den Ort wechselt, erscheint getrennt («Nachbarort»).
- **Gegenproben aus M10:** A erscheint später wieder am alten Ort; B stand schon vorher am neuen Ort; Nachbarorte unter 5 km sind oft
  nur eine andere Ortszuweisung derselben Zeile (Rubrik des Telefonbuchs).
- **Netzgruppe:** Ein Wechsel zwischen Bänden (z. B. von Band 1 nach Band 3) ist besonders interessant und wird eigens gezählt.

### 5. Anschluss an die Zeit bis 1914

Reihen, die 1911–1914 beginnen, werden über die Telefonbuch-Einträge mit den Einheiten aus M3 verbunden. So reicht ein Lebenslauf,
wo die Belege tragen, vom Adressbuch des 19. Jahrhunderts bis 1950.

### 6. Prüfen

- Je Schritt eine Stichprobe am Seitenbild (IIIF der PTT), vorher festgelegt wie bei der Neulesung: Reihenbildung (verbundene
  Jahrespaare), überbrückte Lücken (Lücke = 1), unsichere Lücken (≥ 2, getrennt), Ortswechsel.
- Schwelle wie bei den Adressbüchern: mindestens 80 % richtig, sonst wird die Regel geändert oder die Stufe nicht gezeigt.
- Gegentest: eine Reihe absichtlich mit einer Nachbarperson gleichen Namens verwechseln; die Regeln müssen das ablehnen.

### 7. Seite

Untertab **«Nach 1914»** im Bereich Migration (`#/wanderungen?v=nach1914`):

1. Abdeckung je Jahr und Band (heute zu sehen).
2. Ortswechsel 1915–1950: Liste und Karte wie «Zwischen Orten», mit Jahr, Stufe und Belegen.
3. Eigene Liste **«Lücken ab zwei Jahren»**: die getrennten Teile, nach Länge der Lücke, mit dem Hinweis, was die Lücke bedeuten kann.
4. Verläufe: Zahl der Wechsel je Jahr, getrennt nach Netzgruppen; Krisen- und Kriegsjahre fallen so auf (1918, 1930er, 1939–1945).

## Umfang und Ablage

Rund 9 Mio. Zeilen 1915–1950. Die Reihen und Wechsel gehören nicht als CSV ins Repo (GitHub-Grenze 100 MB je Datei): Rechnen auf dem
Forschungsspeicher oder in `.cache/`, im Repo nur Zusammenfassungen (`data/norm/*.json`) und die Wechsel (`links/migration_1950.csv.gz`,
geschätzt unter 20 MB).

## Offen (Entscheide)

1. ~~**Persönlichkeitsschutz.**~~ Entschieden 5.12.2026: **alle Namen zeigen**, bis 1950. Die Telefonbücher waren öffentlich
   gedruckt und sind auf historic.localsearch einsehbar; die Seite zeigt Namen in allen Jahren wie bis 1914.
2. **Lizenz der Daten nach 1914.** Bis 1914 gemeinfrei und CC0. Für die Bände ab 1915 ist zu klären, unter welchen Bedingungen die PTT
   die Daten freigibt (historic.localsearch zeigt sie öffentlich).
3. ~~**1915–1937:**~~ Entschieden 5.12.2026: **mit Charge B beginnen** (`scripts/ptt_reihen.py`). Sobald die Neulesung
   1911–1937 tabelliert ist, ersetzt sie Charge B wie die Neulesungen 1911–1914 (`data/override/ptt`).
4. **Frauen:** Der Namenswechsel bei Heirat bricht Reihen ab. Anschluss über M10b (Wege von Frauen) oder vorerst nur Männer und Firmen?

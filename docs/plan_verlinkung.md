# Plan: Bern, Zürich, Lausanne und Baden verlinken

Stand 16.12.2026, gemessen an VS 182b2c5 (Bern noch ohne 1899) und an `web/normdaten.csv` der vier Stadt-Repos.
Umgesetzt sind alle vier: Baden, Lausanne (16.12.2026), Bern und Zürich (17.12.2026, alle unten). Grundlage ist der [Prüfbericht](normdaten_audit.md) vom 14.11.2026.

## Ausgangslage

Aarau und Basel geben ihre Normdaten (Wikidata, HLS, GND) an Vernetzte Schweiz (VS) weiter. Die vier anderen Städte
zeigen Kandidaten nur auf der eigenen Seite, «ungeprüft». VS liest sie nicht.

| | Bern | Zürich | Lausanne | Baden |
|---|---:|---:|---:|---:|
| Einheiten (Personen und Firmen) in VS | 119 638 | 528 004 | 76 115 | 8 268 |
| davon in mindestens zwei Bänden | 48 054 | 262 760 | 471 | 73 |
| davon mit Telefonbuch | 3 274 | 14 026 | 2 769 | 274 |
| Einheiten mit Normdaten in VS | 77 | 262 | 49 | 1 |
| Einheiten mit Kandidaten der Stadt | 1 238 | 2 178 | 262 | 25 |
| davon «wahrscheinlich» und in VS ohne Normdaten | 465 | 998 | 169 | 23 |

Zürich: nur Bände bis 1914. Weitere 7 204 Kandidatenzeilen liegen nach 1914, ausserhalb des Zeitfensters von VS.

Drei Befunde bestimmen die Reihenfolge:

1. **Die Kandidaten sind da, aber ungeprüft.** In der Stichprobe waren von den «wahrscheinlichen» in diesen vier Städten
   18 von 23 richtig, 2 falsch, 3 unklar. «Möglich» war 26 von 37 richtig, in Zürich nur 4 von 11. Beide Werte stammen
   von den damaligen wenigen Bänden und gelten für den heutigen Bestand nicht ohne neue Messung.
2. **Häufige Namen überwuchern Zürich.** «Johann Jakob Müller» (HLS 016327) hängt an 582 Einträgen, Hans Müller an 196.
   Eine Person kann je Band nur wenige Einträge haben; diese Grenze fehlt in `82_normdaten.py`.
3. **Lausanne und Baden sind über die Zeit nicht verbunden.** `cluster.py` verbindet höchstens 5 Jahre (`MAX_GAP`),
   zwischen den Bänden liegen 11 (1896, 1907) und 10 Jahre (1900, 1910). Die Stadt-Repos kennen die Paare schon:
   Lausanne 9 308 (2 995 sicher), Baden 605 (106 sicher).

## Schritte

**V1 — Kandidaten schärfen** (`82_normdaten.py`, gleich in allen vier Repos)
- Höchstzahl je Person, Band und Verzeichnis; darüber fällt die Person in diesem Band weg.
- Allianzname als Beleg: «Morel-Marcel» passt zur Ehefrau Marcel im HLS bzw. in Wikidata (P26), ein anderer Name schliesst aus.
- «Möglich» nicht mehr allein über ein Berufsstichwort («Kaufmann» → Wirtschaft).
- Über die Einheit statt über den Eintrag abgleichen: Beruf, Adresse und Lebensdaten müssen zu allen Jahren passen. Wer
  nach dem Tod noch eingetragen ist, ist es nicht (ausser Witwe und Firma).
- *Fertig, wenn:* keine Person an mehr Einträgen je Band hängt als erlaubt; die 60 geprüften Fälle des Prüfberichts aus diesen
  vier Städten als Test laufen und kein richtiger «wahrscheinlicher» verloren geht.

**V2 — Am HLS-Artikel prüfen** (Verfahren von Basel, `32_hls_check.csv`)
- Alle «wahrscheinlichen» mit HLS-Nummer am Artikel prüfen: bestätigt, zweifelhaft, falsch, ungeprüft; mit Begründung.
- Je Person einmal prüfen, nicht je Eintrag. Obergrenze ist die Zahl der «wahrscheinlichen» Personen vor V1:
  Bern 250, Zürich 815 (mit den Bänden nach 1914), Lausanne 173, Baden 24.
- *Fertig, wenn:* je Stadt 40 Zuordnungen am Artikel und am Seitenbild nachgeprüft sind (Baden alle) und mindestens 90 % stimmen.

**V3 — In VS übernehmen**
- Geprüfte Zuordnungen in `data/csv/10_authority_links.csv` der Stadt (heute mit Absicht leer); `ingest_ab.py` liest die Datei schon.
- Widersprüche (heute 5 Einheiten) und Einheiten mit mehreren Personen (38) von Hand.
- Dann `authority.py`, HLS-Abdeckung und Elites suisses neu rechnen.
- *Fertig, wenn:* Stadtseite und VS für denselben Eintrag dieselbe Person nennen.

**V4 — Lausanne und Baden über die Zeit verbinden**
- Die «sicheren» Paare aus `web/baende.csv` als zusätzliche Kanten in `cluster.py`, trotz der Lücke von 10 bzw. 11 Jahren;
  «wahrscheinlich» erst nach einer Stichprobe.
- Die Einträge der Lausanner Gemeinden 1907 bleiben getrennt: Für sie gibt es keinen zweiten Band.
- *Fertig, wenn:* von 40 neuen Verbindungen je Stadt mindestens 90 % stimmen. Mehr Jahrgänge
  helfen stärker als jede Regel.
- Lausanne: Auf Scriptorium liegen 1895, 1898, 1899, 1901–1905, 1908–1911 und 1914 (Recherche 16.12.2026). Mit ihnen wäre
  zwischen 1895 und 1914 keine Lücke grösser als 3 Jahre, und die heutige Regel würde genügen. Vor dem Lesen zu prüfen: Aufbau je Band, Rechte.
- Baden: Vor 1914 ist kein weiterer Band gefunden; hier bleibt nur der Weg über die Paare.

**V5 — Amtsträger und Elites suisses**
- Behördenverzeichnisse der Bände als eigene Liste wie in Basel (Regierungsrat, Stadtrat, Professoren): wenige Personen, fast
  alle mit HLS-Artikel, darum die besten Anker. Vorher prüfen, welche Bände diese Seiten überhaupt gelesen haben.
- Elites-suisses-Kandidaten (Zürich 346, Lausanne 244, Bern 118, Baden 5 Einheiten) an V2 anschliessen.

## Reihenfolge

| | Stadt | Warum |
|---|---|---|
| 1 | Baden | 24 Personen, alles von Hand prüfbar; erprobt V1 bis V4 im Kleinen |
| 2 | Lausanne | 173 Personen; seltene Allianznamen geben gute Belege; braucht V4 am nötigsten |
| 3 | Bern | 250 Personen; erst wenn 1902–1912 und 1914 übernommen sind, sonst wird zweimal gerechnet |
| 4 | Zürich | am meisten Personen und am meisten Namensvettern; braucht V1 am dringendsten |

Nach jeder Stadt eine Kette in VS, nicht vier auf einmal.

## Stand Baden (16.12.2026, adressbuecher-baden 37e7b94)

- **V2, V3:** 30 Personen mit 56 Einträgen geprüft, 29 am HLS-Artikel, Bartholomäus Fricker ohne Artikel; 27 bestätigt, 3 nur plausibel
  (Robert Moser, Carl Täuber, Heinrich Güttinger). Drei Kandidaten waren falsch: August Mühlebach (Sattlermeister, nicht der Agronom),
  Emil Frey (der Vater, nicht der Pianist), Johann Adolf Herzog (ein Tapezierer; der Seminardirektor steht eine Zeile darüber).
  Acht Personen hatte das Verfahren übersehen, darunter Charles E. L. Brown. In VS tragen 36 Einheiten diese Normdaten.
- **V4:** 141 Paare 1900–1910 aus `data/csv/33_paare.csv`, 132 davon verbunden; 180 Einheiten in beiden Bänden statt 73. Alle 94 ursprünglichen Paare der
  Stufe «wahrscheinlich» sind am Text durchgesehen: eines falsch (ausgeschlossen), eines unsicher. Nicht am Seitenbild geprüft.
  Neun Paare sind nicht verbunden: bei dreien gilt ein Eintrag als Firma («Funk, Fritz, in Firma Brown Boveri & Cie.», «Hartmann … Electricitätswerk»,
  «Labhard-Diebold … Bank-Kassier»), bei dreien weicht die Lesung ab (Bussliger/Busslinger, Bartholomä/Bartholomäus, Nepp/Hepp), und bei dreien
  (Kaufmann, 2 × Keller) ist ein Eintrag schon mit Namensvettern zusammengelegt, die dem anderen widersprechen.
- **Behoben am 16.12.2026 abends** ([einheiten.md](einheiten.md), Widersprüche): `cluster.py` verband im selben Band zwei Einträge mit gleichem Vornamen, wenn beide
  keine Hausnummer haben, auch bei verschiedenem Beruf und verschiedener Strasse («Keller, Joseph» Bahnwärter, Maler und Weinhändler 1900). Betroffen
  waren alle Städte, auch Einträge mit Hausnummer. In Baden haben jetzt 17 statt 350 Einheiten mehrere Einwohnerzeilen desselben Bandes, und 138 der 141 Paare
  sind verbunden: Auch «Funk, Fritz, in Firma Brown Boveri» gilt jetzt als Person. Offen sind die drei mit abweichender Lesung.
- **V1:** erst zum Teil. `82_normdaten.py` schliesst ein Handwerk aus, das dem Feld der Person widerspricht, und geprüfte Urteile gehen vor. Die Höchstzahl
  je Person und der Abgleich über die Einheit fehlen noch; Baden braucht sie nicht, Zürich schon.

## Stand Lausanne (16.12.2026, adressbuecher-lausanne 164f01c)

- **V2, V3:** Alle Einträge, deren Name zu einer Person im HLS passt, am Artikel gelesen (382 Zeilen): 329 bestätigt, 28 plausibel, 25 falsch (Vater,
  Witwe, Namensvetter). Das ergibt 313 Personen an 554 Einträgen, in VS 359 Einheiten; vor allem der Allianzname trägt («Walras-Mailly, Léon»). Nicht am Seitenbild geprüft,
  Urteile vom Modell. Offen: Charles Fauconnet in Nyon (HLS 031842) fehlt in der Personenliste von VS.
- **V4:** 2 705 Paare 1896–1907 aus `data/csv/33_paare.csv`, 2 519 davon verbunden; 2 793 Einheiten in beiden Bänden statt 480. Stichprobe am Text:
  40 zufällige Paare alle stimmig, 40 ohne gleich geschriebenen Allianznamen mit 2 bis 3 fraglichen. Von 22 zufälligen Einheiten
  nach der Rechnung war eine fraglich. Die 186 nicht verbundenen Paare weichen nach 10 angesehenen Beispielen meist in der Lesung ab («Berdoz»/«Berdos»). Die Regel verlangt mehr als der Name: gleicher Allianzname,
  ähnlicher Allianzname mit Beruf oder Strasse, gleicher Beruf (ohne Massenberufe) oder gleiches Haus.
- **Wanderungen:** insgesamt 1 715 statt 1 710.
- **Offen:** die weiteren Bände auf Scriptorium (V4 oben); Rechte und Aufbau sind noch zu prüfen.

## Stand Bern (17.12.2026, adressbuecher-bern e6b86e7)

- **V2, V3:** 725 Personen am HLS-Artikel gelesen, bei denen Ehefrau (Allianzname) oder Beruf und voller Vorname passen. 536 Personen stehen
  in den Bänden: 7 651 Einträge bestätigt, 350 plausibel; 1 293 Einträge sind als Verwechslung ausgeschlossen. In VS tragen 738 Einheiten diese
  Normdaten (2 020, bevor geprüfte Personen als Anker dienten: eine Person steht seither meist in einer Einheit). Urteile vom Modell; Gegenprobe von 40 Zuordnungen am Artikel: 39 stimmig, 1 nur plausibel. Nicht am Seitenbild geprüft.
- **Offen:** 306 Personen, für die nur der Name spricht, und 272 mit Initiale und passendem Beruf sind nicht gelesen. Die Höchstzahl je Person (V1) fehlt weiterhin.
- **Wanderungen:** insgesamt 1 893 statt 1 715.

## Stand Zürich (17.12.2026, adressbuecher-zuerich b3c7fd4)

Nachtrag vom Abend: neu gepinnt auf 1623dec, das vier Verwechslungen berichtigt (Hans Müller, Jakob Huber, Jean Weber, Jakob Heusser). In Vernetzte Schweiz
fallen 23 Einträge weg. Die Zahlen unten gelten für b3c7fd4.

- **V2, V3:** 1 494 Personen am HLS-Artikel gelesen, dazu Einträge mit festem Beleg (Ehefrau, voller Vorname und Beruf) nach Regel. Auf der Stadtseite
  stehen 1 562 Personen an 18 051 Einträgen bis 1945 (1 429 bestätigt, 133 nur plausibel); 6 185 Einträge sind als Verwechslung ausgeschlossen.
  Nach VS kommen die Bände bis 1914: 699 Personen an 9 226 Einträgen (8 476 bestätigt, 750 plausibel), 889 Einheiten.
  Urteile vom Modell; Gegenprobe von 40 Zuordnungen am Artikel: 38 stimmig, 2 fraglich. Nicht am Seitenbild geprüft.
- **V1:** Wer in einem Verzeichnis mehr als dreimal passt, fällt weg; jede Verwechslung ist ausgeschlossen. «Johann Jakob Müller» hängt damit nicht mehr an 582 Einträgen.
- **Offen:** 23 Einträge, auf die zwei Personen passen, und 9 120 ungeprüfte Kandidaten auf der Stadtseite.
- **Wanderungen:** insgesamt 1 910 statt 1 893.

## Nachtrag Basel (17.12.2026, adressbuecher-basel 2ba4a92)

- Basel gab bisher nur die Normdaten von 1862 weiter, mit einem Urteil je Person. Jetzt hat jeder Eintrag mit HLS-Nummer ein eigenes Urteil, und 1865–1914 sind dabei:
  in VS 6 312 belegte Einträge (6 220 bestätigt, 92 plausibel) von 561 Personen. 842 statt 390 Einheiten tragen Normdaten der Stadt, 573 davon bestätigt (vorher 117).
  Urteile vom Modell, teils per Regel; Gegenprobe von 40 Zuordnungen am Artikel: alle richtig, gezielt gesucht fanden sich danach vier Verwechslungen von Vater und Sohn (berichtigt).
- **Wanderungen:** insgesamt 1 914 statt 1 910. Neu sind Hermann Stegemann, Leonhard Ragaz, Felix Burckhardt, Julius Landmann und Jean Grellet.
- **Rückkehrer:** Ernst Alfred Stückelberg (Basel, 1893–1903 Zürich, ab 1904 wieder Basel) fiel zuerst weg, weil seine Basler Einträge jetzt in einer Einheit stehen und
  die Regel Rückkehrer ausschloss («später am alten Ort»). Seit demselben Abend zählen bei bestätigten Personen beide Wege ([wanderungen.md](wanderungen.md#regeln)): insgesamt 1 921.
- **Einfache Wechsel** bestätigter Personen kamen danach dazu (44 neu, 14 von «mittel» oder «stark» bestätigt): insgesamt 1 965. Unter «stark» stehen damit mehr Personen mit HLS-Artikel,
  als es ihrem Anteil entspricht; für Aussagen über alle Umziehenden die Belege mit `person:geprüft` weglassen.
- **Dabei aufgefallen:** In einzelnen Einheiten mit geprüfter Person stehen Einträge eines Namensvetters (Emil Strub, Commis in Zürich; Ernst Laur, Zimmergeselle in Basel).
  Sie sind selbst nicht geprüft, sondern über die Bündelung dazugekommen.

**Was die anderen Städte daraus brauchen: Allianznamen zuerst.** In Zeilen mit Strich («— Nathan, Charles E. L.» nach «Brown-Kronmeier») erbte das
Modell den Allianznamen der Zeile darüber. In Baden waren 467 Einträge betroffen. In Lausanne
ist der Strich am Seitenbild geprüft: «— —» wiederholt den ganzen Doppelnamen, «—» nur den Familiennamen. Von den 863 Strichzeilen mit
geerbtem Allianznamen waren dort 798 richtig, falsch nur die mit einfachem Strich. Das gleiche Muster (Allianzname steht nicht in der eigenen Zeile) haben in VS Zürich
bei 7 977 von 199 775 Zeilen und Bern bei 33 von 24 228. Auch dort ist vor einer Korrektur am Seitenbild zu prüfen, wofür der Strich steht;
die Zahl sagt nicht, wie viele falsch sind.

## Zu entscheiden

- **Schwelle:** Was erscheint in VS? Vorschlag: «bestätigt» und geprüfte «wahrscheinliche»; «möglich» bleibt nur auf der Stadtseite.
- **Zürich nach 1914:** so umgesetzt (17.12.2026): mitgeprüft, weil es dieselben Personen sind, aber nur auf der Stadtseite gezeigt.

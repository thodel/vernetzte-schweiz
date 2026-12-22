# Personen und Firmen über die Jahre (M3)

`scripts/cluster.py` bündelt die Einträge derselben Person oder Firma über
Telefonbuch-Ausgaben und Adressbuch-Bände zu **Einheiten**. `scripts/authority.py`
verbindet die Einheiten mit Normdaten. `scripts/measure_clusters.py` misst die Bündelung.
Alles läuft mit `make entities`.

## Was gebündelt wird

- **Telefonbuch:** alle Einträge ≤ 1914 mit Gemeinde (Ort `hoch` oder `mittel`, M1), Art
  `person` oder `firma`: 1 023 615 Einträge mit den Adressbüchern zusammen (Stand 20.11.2026).
- **Adressbuch:** alle Einträge der Bände von Aarau (1867–1913, 1913 mit dem Bezirksverzeichnis: Ämter und Gewerbe in elf Gemeinden), Baden (1900, 1910), Basel (1862–1914),
  Bern (1860–1914), Lausanne (1896, 1907) und Zürich (1867–1914).

Gebündelt wird je **Gemeinde 1914** und **Namensschlüssel** (Personen: Familienname,
Firmen: Leitname, wie in M2). Personen und Firmen bleiben getrennt. Zieht jemand in eine
andere Gemeinde, entstehen zwei Einheiten.

«Derselbe», «Dieselbe», «Dasselbe» (zweite Nummer, «Wohnung») übernehmen Namen und Art
des Eintrags, auf den sie verweisen, und hängen an ihm.

## Kanten

Zwei Einträge werden verbunden, wenn einer der folgenden Belege zutrifft und nichts
widerspricht. Direkt verbunden werden nur Einträge mit höchstens 5 Jahren Abstand (Ausnahme: Paare der Stadt); längere
Zeiträume entstehen über die Ausgaben dazwischen.

| Beleg | Bedingung |
|---|---|
| Telefonbuch ↔ Adressbuch | Paar aus M2 der Stufe `sicher` oder `wahrscheinlich` |
| gleiche Nummer | mit verträglichem Vornamen, Allianzname, Strasse oder gleichem Namen; **allein** nur bis 3 Jahre Abstand (die Zeile ist oft verlesen) |
| ausgeschriebener Vorname | mit Strasse, Beruf oder Allianzname |
| Initiale | mit Hausnummer, oder mit Strasse und Beruf bzw. Allianzname |
| gleiche Zeile | Name, Zusatz und Adresse wortgleich, bis 3 Jahre Abstand (Einträge ohne Nummer) |
| gleicher Name ohne Vornamen | «Orelli, Frau Prof.», Ämter: mit Nummer oder Strasse |
| Firmen | gleicher Firmenname (Rechtsform zählt: «Söhne» ≠ «& Co.») mit Nummer, Strasse oder Beruf; gleiche Nummer und Strasse |
| Paar der Stadt | dieselbe Person in Bänden, die weiter als 5 Jahre auseinanderliegen (`data/norm/ab_pairs.csv`, Baden 1900 ↔ 1910 und Lausanne 1896 ↔ 1907): Vorname und Beruf, Allianzname oder Haus stimmen; Regel und Stichprobe im Repo der Stadt |
| derselbe Band | zweite Nummer derselben Person; dieselbe Person im Einwohner-, Berufs- und Gebäudeverzeichnis. Ohne Hausnummer, Strasse, Beruf oder Allianznamen nur, wenn die Vornamen Stelle für Stelle passen, die Strasse nicht abweicht und die Einwohnerliste keinen Namensvetter nennt |

Abgekürzte Strassen gelten als ausgeschrieben («Schanzeng.» = «Schanzengasse»).

## Widersprüche

Bündel werden nach der Stärke ihrer Kanten vereinigt, bei gleicher Stärke zuerst die mit mehr Belegen. Eine Vereinigung unterbleibt, wenn
die beiden Bündel zusammen enthielten:
- zwei am HLS-Artikel bestätigte verschiedene Personen (seit 17.12.2026). Franz und Rudolf von Tavel, Brüder im selben Haus, standen
  über «v. Tavel, R.» im Telefonbuch in einer Einheit;
- zwei unverträgliche Vornamen. So verkettet «J.» nicht Johann und Jakob;
- zwei verschiedene Allianznamen;
- eine Witwe und eine Nicht-Witwe («Lorez, S.» und «Lorez, Wwe.»);
- einen Namensgeber und seine Nachfolger («Winter, G.» und «G. Winter’s Söhne»);
- zwei Zeilen der Einwohnerliste desselben Bandes, die zwei Personen meinen; die Liste nennt jede Person einmal. Dieselbe Person sind
  sie nur bei gleichem Allianznamen mit gleicher Strasse oder gleichem Beruf (Geschäft und Wohnung), oder wenn in derselben Strasse
  Vorname und Beruf nicht auseinandergehen. Seit 17.12.2026 trennen deshalb auch im selben Haus: anders gebaute Vornamen («Jakob» und
  «Joh. Jakob»), ein Allianzname in nur einer der Zeilen («Emil, Kommis» und «-Schöttli Emil, Cementarb.»), verschiedene Berufe
  («Ulr., Lehrer» und «Ulr., Chauffeur») und «-Madörin Ernst, Agent» neben «-Madörin Frau, Hebamme»;
- zwei Einträge derselben Liste im Bezirksverzeichnis Aarau 1913 (seit 18.12.2026). Dort steht eine Person unter mehreren Ämtern und Gewerben
  («Gemeindeschreiber: Käser, Jakob» und «Zivilstandsbeamter: Käser, Jakob»), in einer Liste aber nur einmal: «— Rudolf, Bannwart», «— Rudolf,
  Krusen» und «— Rudolf, Brandis» unter den Landwirten von Küttigen sind drei Wehrli. Passt ein Eintrag auf mehrere Gleichnamige einer anderen
  Liste («Zivilstandsbeamter: Wehrli, Rudolf» auf diese drei), bleibt offen, wer gemeint ist, und es gibt keine Kante. Die Waadtländer Gemeinden
  1907 sind ausgenommen: dort steht dieselbe Person oft zweimal in einer Liste («Syndic, Bommottet Adolphe» und «— Bommottet Adolphe, syndic»);
- zwei Einträge derselben Ausgabe, die nicht dieselbe Einheit sein können: weder Nummer
  noch Haus noch ein ausgeschriebener Vorname verbindet sie (Vater und Sohn mit eigener
  Nummer).

**Geprüfte Personen zuerst (seit 17.12.2026).** Einträge derselben Gemeinde, die am HLS-Artikel als dieselbe Person bestätigt sind, werden
vor allen anderen verbunden, auch bei verschiedener Schreibweise («v. Tavel», «von Tavel») und verschiedenem Allianznamen (zweite Ehe). Unverträgliche
Vornamen und Witwen bleiben auch hier getrennt. «Plausibel» zählt nicht als Anker. Ohne diese Reihenfolge nähme der Bruder die Telefonnummer mit. Verwandte
ohne Normdaten trennt die Regel für zwei Zeilen desselben Bandes (oben); gemessen an den Einheiten, in denen
zwei Einwohnerzeilen desselben Bandes stehen:

| Stadt | Einheiten vorher | nachher |
|---|---|---|
| Aarau | 105 | 25 |
| Baden | 17 | 6 |
| Basel | 6 694 | 580 |
| Bern | 1 592 | 193 |
| Lausanne | 370 | 23 |
| Zürich | 10 897 | 1 666 |

Die übrigen sind meist doppelt gesetzte Zeilen oder Einträge ohne Beruf, bei denen offen ist, ob sie zwei Personen meinen. Von 24 zufällig gezogenen
aufgespaltenen Einheiten (je 6 aus Bern, Basel, Zürich, Lausanne; am Text der Einträge beurteilt, nicht am Seitenbild) sind 16 richtig getrennt, 8 fraglich oder falsch: meist steht
wohl dieselbe Person zweimal in der Liste, einmal mit und einmal ohne Allianznamen («Annev, Louis, cocher, Bugnion 13» und «Annev-Salin, Ls, cocher, Bugnion 13», Lausanne 1896).

## Ergebnis

- `links/entities.csv.gz`: je Eintrag die Einheit (`record_id`, `entity_id`, `source`,
  `year`, `municipality`).
- `links/entity_edges.csv.gz`: die Kanten, die zur Bündelung führten, mit Belegen.
- `data/norm/entities.csv.gz`: je Einheit Name, Gemeinde, Jahre, Nummern, Adressen, Berufe.

`entity_id` ist aus dem kleinsten Eintrags-Bezeichner der Einheit gebildet. Sie bleibt
gleich, solange dieser Eintrag zur Einheit gehört; bei geänderten Regeln kann sie wechseln.

| | Anzahl |
|---|---|
| Einträge | 4 998 669 |
| Einheiten | 1 295 884 (Personen 1 211 967, Firmen und Ämter 83 917) |
| Einheiten mit mehr als einem Eintrag | 680 319 (mit 4 383 104 Einträgen) |
| über mindestens 10 Jahre belegt | 106 095 |
| im Telefon- und im Adressbuch | 32 355 |

Stand 19.12.2026 mittags (`data/norm/cluster_stats.json`), mit Bern 1860 (adressbuecher-bern 17c59e4, gemini-3.8-flash, Stichprobe am Seitenbild 75 von 80; 4 495 Einträge). 1 825 Einheiten verbinden 1860 mit anderen Einträgen; durchgesehen sind 8 davon (Seed 1860, am Text): 7 klar dieselbe Person (etwa Buchbinder J. R. Sulger, Schauplatzgasse 196; Rittmeister J. F. Küpfer, Neuengasse 101), fraglich «v. Wattenwyl, C. A., Rent.» 1860 mit «C. R., Rt.» 1861 (Kramgasse 171). Davor, gleichentags, 1 295 216 Einheiten mit der Berner Strasse ohne vorangestelltes Quartier («Breitenr., Wylerstr.» = «Wylerstr.», `drop_quarter()`; 98 174 Berner Einträge, vor allem 1886–1912): 12 128 Berner Einheiten sind aus mehreren alten entstanden. Durchgesehen sind 12 davon (Seed 1912, am Text): 11 klar dieselbe Person an derselben Adresse, eine schwach belegt («Schoch, J., Breitenr., Turnw. 13» 1886 mit «Schoch, Jb., Nordweg 12»). Davor, am 18.12.2026 abends, 1 309 507 Einheiten mit dem Bezirksverzeichnis Aarau 1913 (adressbuecher-aarau a02cc74, `04_gemeinden_1913.csv`, Art `gemeinden`: 885 Einträge in Biberstein, Buchs, Densbüren, Erlinsbach, Gränichen, Hirschthal, Küttigen, Muhen, Oberentfelden, Rohr und Suhr; ohne Adressen) und der Regel «eine Liste nennt jede Person einmal» (oben). 128 der neuen Einheiten haben mehr als einen Eintrag, 31 davon auch Telefonbuch-Einträge; die Telefonbuch-Verknüpfung in Aarau zählt 294 Paare mehr (195 Telefonbuch-Einträge). Durchgesehen sind 25 zufällige neue Paare mit dem Telefonbuch (Seed 1812, am Text): alle stimmig, darunter Gasthöfe, Baumeister und ein Tierarzt. Von 15 zufälligen Einheiten des Endstands (Seed 1815, am Text) ist keine erkennbar falsch; offen bleibt «— -Suter, Gabriel» (Richner-Suter) neben «Richner, Gabriel» in Gränichen. Die erste Rechnung ohne die Listen-Regel hatte vier Landwirte Rudolf Wehrli und «Amsler, Hans Rud.» mit «Amsler, Joh. Hrch.» in je eine Einheit gelegt. Davor, gleichentags, 1 308 798 Einheiten mit den neu gerechneten Paaren über Bände aus Lausanne (adressbuecher-lausanne b061cac: 2 722 statt 2 705 Paare, 22 dazu, 5 weg) und Baden (adressbuecher-baden 134ecf6: 140 statt 141); beide aus den geprüften Verweisen auf andere Bände. Aarau 3c1736a, Basel 023adc3, Bern 8fa1731 und Zürich 1c45622 ändern nichts, was Vernetzte Schweiz liest. Davor, am 17.12.2026 abends, 1 308 817 Einheiten mit den berichtigten Zürcher Normdaten (adressbuecher-zuerich 1623dec: 23 Einträge von Hans Müller, Jakob Huber und Jean Weber nicht mehr zugeordnet, vier Einheiten mehr), und mit den geprüften Basler Normdaten (adressbuecher-basel 2ba4a92: 6 312 Einträge von 561 Personen am HLS-Artikel belegt). In keiner Einheit stehen zwei verschiedene geprüfte Personen (nach den neuen Basler Urteilen wären es vorher 7 gewesen). Durchgesehen sind 12 zufällige Basler Einheiten mit geprüfter Person (Seed 1217, am Text): alle stimmig. Davor, am selben Mittag, 1 309 190 Einheiten mit den geprüften Zürcher Normdaten (adressbuecher-zuerich b3c7fd4: 699 Personen an 9 226 Einträgen bis 1914) und geprüften Personen als Anker. Davor, am selben Morgen, 1 296 696 Einheiten mit Bern 1902–1912 und 1914 (adressbuecher-bern 96e681b, Stichproben am Seitenbild 67–72 von 80; die neuen Einheiten sind nicht eigens durchgesehen). Davor, am 16.12.2026 nachts, 1 234 496 Einheiten mit den Paaren Lausanne 1896–1907 (adressbuecher-lausanne 164f01c: 2 519 von 2 705 Paaren verbunden, 2 793 Einheiten stehen in beiden Bänden, vorher 480) und berichtigten Lausanner Allianznamen. Davor, am selben Abend, 1 236 925 Einheiten mit der Regel «zwei Zeilen der Einwohnerliste sind zwei Personen», der Reihenfolge nach Zahl der Belege und rund 7 000 Personen, die als Firma gezählt waren (davor 1 224 101 Einheiten). Einheiten mit mehreren Einwohnerzeilen desselben Bandes an verschiedenen Strassen: rund 600 statt 33 600. Identische Zeilen (Name, Strasse, Hausnummer, Beruf) in Bänden mit höchstens 5 Jahren Abstand, die trotzdem getrennt sind: Zürich 9 248 statt 11 229 von 888 924, Basel 6 339 statt 6 789 von 580 688, Bern 1 894 statt 2 097 von 79 155. Durchgesehen sind je 30 zufällige Änderungen aus Zürich, Basel und Bern (`Seed` 1612, am Text, nicht am Seitenbild): Trennungen im selben Band und neue Verbindungen fast alle richtig, bei den Trennungen zwischen Bänden auch einige falsche («Thommen-Strub, Carl» 1880/1885). Grösste Einheit 520 Einträge. Davor, gleichentags, mit den Paaren Baden 1900–1910 (adressbuecher-baden 37e7b94: 132 von 141 Paaren verbunden, 180 Einheiten stehen jetzt in beiden Bänden, vorher 73; für diesen Stand nicht neu durchgesehen), mit Bern 1899 (adressbuecher-bern 7d0313e, Stichprobe 62 von 80, unter der Schwelle, auf Entscheid übernommen) sowie zehn Berner Bänden 1881–1901 (adressbuecher-bern ec25598, Stichproben am Seitenbild 64–74 von 80), Zürich 1894 (adressbuecher-zuerich f0d7006, 71 von 80) und den Telefonbüchern am Stand def4e74 (136 738 Einträge mehr, vor allem Zürich 1899–1904 und 1906). Durchgesehen sind 10 zufällige Einheiten mit Einträgen aus den neuen Bänden und mindestens drei Einträgen (Seed 20261216): neun ohne erkennbaren Fehler, eine fasst ein Ehepaar zusammen (Damenschneiderin Frau Gloor und Reisender G. Gloor, Marktgasse). Die grösste Einheit hat 610 Einträge. Davor, Stand 13.12.2026, 4 336 974 Einträge und 1 158 515 Einheiten, mit Zürich 1899 (adressbuecher-zuerich 7f4e281, Wochenlauf 1877–1899; Stichprobe am Seitenbild 18 von 20; Abgleich gegen die Nachbarbände ohne Rubriknamen). Durchgesehen sind 5 zufällige Einheiten mit Einträgen aus 1899 und mindestens drei Einträgen (Seed 20261213): vier ohne erkennbaren Fehler (Arzt Karl v. Muralt-Wild, Witwe Elis. Hanhart geb. Häberli, Küfer Gottl. Dietschi, Schneidermeister Jos. Birri), eine fasst den Kaufmann Oskar Stähelin (Seidengasse 20, später Stähelin-Burkhardt, Bahnhofstrasse 65) mit dem Mechaniker Oskar Heinr. Stähelin (1913, Unionstrasse 4) zusammen; die Adressbuch-Einträge «-Burkhardt, Osk.» 1905–1914 stehen nicht in dieser Einheit. Die grösste Einheit hat jetzt 630 Einträge. Davor, Stand 12.12.2026, 23 Uhr, 4 266 776 Einträge und 1 149 246 Einheiten, mit den Hauseigentümern von Bern 1883 und 1900 (adressbuecher-bern 8c9ee41), dem Strassen- und Häuserverzeichnis Lausanne 1907 (adressbuecher-lausanne 7257579) und Aarau 7701371; die Einheiten sind für diesen Stand nicht neu durchgesehen. Davor, 4 245 067 Einträge und 1 137 692 Einheiten, mit Zürich 1895–1898 (adressbuecher-zuerich 179b29b, Wochenlauf 1877–1899; Stichproben am Seitenbild 19, 19, 17 und 16 von 20; Abgleich gegen die Nachbarbände ohne Rubriknamen). Durchgesehen sind 5 zufällige Einheiten mit Einträgen aus 1895–1898 und mindestens drei Einträgen (Seed 20261212): vier ohne erkennbaren Fehler (Schreiner Leonh. Fräulin mit Umzug von der Drahtzugstrasse an die Othmarstrasse, Knecht Peter Som, E. Zellweger an den unteren Zäunen, Sparkassen-Kassier Hans Heinr. Rowedder), eine fasst an der Feldeggstrasse 54/58 den Silberschmied J. Stähli mit «Joh. Jak., Wirth» und dem Nachfolger «Max Jak.» zusammen (62 Einträge, vermutlich Vater und Sohn). Die grösste Einheit hat jetzt 621 Einträge (davor 447). Davor, Stand 10.12.2026, 3 982 756 Einträge und 1 083 150 Einheiten, mit Zürich 1892 und 1893 (adressbuecher-zuerich 0a395e9, Wochenlauf 1877–1899; Stichproben am Seitenbild 17 und 19 von 20; beide mit Abgleich gegen die Nachbarbände, 1890/1891 dabei leicht geändert). Durchgesehen sind 5 zufällige Einheiten mit Einträgen aus 1892 oder 1893 und mindestens drei Einträgen (Seed 20261210): alle ohne erkennbaren Fehler (Maurer Jos. an der Obmannamtsgasse, Dreher Jak. am Münsterhof, Gerber Kratz am Gerberweg, Musiker Ganser, Butterhändler Cölestin Müller mit Umzug vom Rennweg an die Wohllebgasse). Davor, Stand 09.12.2026, 3 891 889 Einträge und 1 056 298 Einheiten, mit Zürich 1884 und 1886–1891 (adressbuecher-zuerich 9b1c2ca, Wochenlauf 1877–1899; Stichproben am Seitenbild 16, 17, 18, 16, 17, 19 und 18 von 20; alle mit Abgleich gegen die Nachbarbände). Durchgesehen sind 5 zufällige Einheiten mit Einträgen aus 1884 oder 1886–1891 und mindestens vier Einträgen (Seed 20261209): alle ohne erkennbaren Fehler (Landwirt Hausheer-Baumann im Vordorf, Steinhauer Gloor, Commis und später Spezereihändler Attinger, Hafner Hauri, Partikularin Magdalena Escher). Davor, Stand 08.12.2026, 3 620 688 Einträge und 990 434 Einheiten, mit Zürich 1880–1883 und den mit den Nachbarbänden berichtigten Bänden 1878/1879 (adressbuecher-zuerich e1ed4e1, Wochenlauf 1877–1899; Stichproben am Seitenbild 18, 18, 16 und 16 von 20). Durchgesehen sind 5 zufällige Einheiten mit Einträgen aus 1880–1883 und mindestens vier Einträgen (Seed 20261208): alle ohne erkennbaren Fehler (Landwirt Melch. an der Freien Strasse, Schneiderin Worz, Polizeigefreiter Boller mit zwei Umzügen, Schuhmacher Schübel, Rahn-Wild). Davor, Stand 07.12.2026, 3 492 773 Einträge und 969 522 Einheiten, mit Zürich 1878 und 1879 (adressbuecher-zuerich 5687200, Wochenlauf 1877–1899; Stichproben am Seitenbild 17 und 16 von 20; 55 497 Einträge). Durchgesehen sind 5 zufällige Einheiten mit Einträgen aus 1878 oder 1879 und mindestens vier Einträgen (Seed 20261207): alle ohne erkennbaren Fehler (Küfergeselle Matt, Spenglermeister Sulzberger mit Umzug nach Riesbach 1879, Rüegg Nachfolger, Droschkenhalter Widmer, Schuhmacher Horlacher). Davor, 06.12.2026, mit Zürich 1877 (adressbuecher-zuerich 31e65b8, Wochenlauf 1877–1899; Stichprobe am Seitenbild 19 von 20; 23 218 Einträge; im Berufsregister fehlen S. 247 und 298–301). Durchgesehen sind 5 zufällige Einheiten mit Einträgen aus 1877 und mindestens vier Einträgen (Seed 20261206): 3 ohne Fehler; in einer stehen Vater und Sohn Finsler (Zwingliplatz 4), in einer zwei Maurermeister Rudolf Schmid an verschiedenen Adressen 1875. Davor, Stand 05.12.2026, 3 414 058 Einträge und 942 044 Einheiten, mit Basel 1911–1914 (adressbuecher-basel e686702; Stichproben am Seitenbild 1911 32 von 37 in der dritten Ziehung auf Entscheid, 1912 35 von 40, 1913 31 von 36, 1914 33 von 39), den nachgelesenen Seiten 1897–1910 (106 Seiten ohne Schlusszeile und Nachträge), den aus den Nachbarbänden ergänzten Telefonzeichen und den in allen Antiqua-Bänden berichtigten Verlesungen. Davor, Stand 04.12.2026, 3 172 388 Einträge und 904 583 Einheiten, mit Zürich 1905, 1906, 1908 und 1912 (279 572 Einträge, gelesen mit gemini-3.8-flash) und den Lückenseiten und berichtigten Feldern der Zürcher Bände 1867–1914 (16 262 Einträge mehr; adressbuecher-zuerich 7dc6cb3). Durchgesehen sind 12 zufällige Einheiten mit Einträgen aus den vier Bänden und mindestens vier Jahren (Seed 20261204): 10 ohne Fehler, in zweien stehen zwei Personen derselben Strasse zusammen («Sprenger, Aug. Fritz, Buchhalter» und «Friedr. Karl, stud. chem.»; «Anna Cäcilie, geb. Frey» und «Anna, geb. Stehle»). Davor, Stand 03.12.2026, 2 876 554 Einträge und 881 615 Einheiten, mit Basel 1908–1910 (adressbuecher-basel 5f99e6c; Stichproben am Seitenbild 33 von 40, 32 von 39 und 34 von 40 voll korrekt) und der berichtigten Grenze zwischen Einwohner- und Berufsregister in 15 Basler Bänden 1880–1907 (rund 4 500 Einträge stehen neu im Berufsregister). Davor, Stand 02.12.2026, 2 716 948 Einträge und 850 605 Einheiten, mit Basel 1900 (42 868 Einträge, adressbuecher-basel e90b5b9; Stichprobe 31 von 40 voll korrekt, unter der Schwelle von 80 %, auf Entscheid übernommen; davor 2 674 080 Einträge und 846 320 Einheiten), nach der Übernahme der Basler Bände 1877–1907 ohne 1900 (adressbuecher-basel 1b3796e, 26 Bände, rund 899 000 Einträge; davor 1 774 593 Einträge und 629 665 Einheiten). Durchgesehen sind 12 zufällige Basler Einheiten mit mindestens vier Jahren (Seed 20261202): 11 ohne Fehler, in einer stehen der Posamenter «Blumer, Wilh.» und die Fabrikarbeiterin «Blumer, Wilhelmine» vom gleichen Haus zusammen, weil «Wilh.» auf beide passt. Davor, Stand 01.12.2026, nach drei Aarauer Berichtigungen vom 01.12.2026 (adressbuecher-aarau 1dd9bde: Funktionszeilen der Agenten im Berufsregister und «Name = Name»; c955ad8: Strassen der Hausnumerierung 1900; 236d006: mehrere Personen in einer Hauszeile der frühen Bände, z. B. «Aargauische Kreditanstalt. Hochstraßer, Arnold, Bankdirektor» 1877; davor 1 774 359 Einträge und 629 618 Einheiten), nach der Berichtigung des Aarauer Parsers (adressbuecher-aarau dce918b: Flags 1884 und verwandte Muster in allen Bänden; 89383e6: Geschäft hinter dem Heimatort 1913; davor 1 774 090 Einträge und 629 548 Einheiten), nach zwei Regeln der Telefonbuch-Verknüpfung aus der Zürcher Stichprobe ([verknuepfung.md](verknuepfung.md); Einträge gleich, davor 629 421 Einheiten), nach zwei Regeln der Telefonbuch-Verknüpfung aus der Basler Stichprobe ([verknuepfung.md](verknuepfung.md); Einträge gleich, davor 629 366 Einheiten), mit Basel 1865, 1868, 1870 und 1874 (48 811 Einträge, Fraktur, Gemini, tz-Ligatur berichtigt; dazu 89 neu erkannte Bewohner 1862; adressbuecher-basel 77f08f9; davor 1 725 242 Einträge und 603 724 Einheiten), mit Bern 1864 (7 088 Einträge, Fraktur, Gemini; adressbuecher-bern 69bd7da; davor 1 718 154 Einträge und 602 576 Einheiten), nach der Berichtigung der Berner Fraktur-Bände (adressbuecher-bern 4e11d4d: tz-Ligatur und Z-Rubriken; Einträge gleich, davor 602 589 Einheiten), mit Aarau 1901 und 1913 (12 526 Einträge, adressbuecher-aarau 151689f; davor 1 705 701 Einträge und 597 654 Einheiten), nach den neuen Regeln in Zürich (adressbuecher-zuerich 1493f4a: Allianzname aus «— -Name», Firmen mit «&» ganz, Trennstrich im Beruf, Gewerbe-Verband im Berufsregister; Einträge gleich, davor 600 031 Einheiten), mit Bern 1867 (8 382 Einträge, Fraktur, Gemini; adressbuecher-bern d393c25; davor 1 697 319 Einträge und 598 904 Einheiten), mit Bern 1866, 1868, 1870, 1871, 1873, 1875, 1877 und 1879 (74 583 Einträge, Fraktur, Gemini; adressbuecher-bern f3711e7; dazu im Berufsregister 1862 68 Wirthschaften weniger; davor 1 622 804 Einträge und 575 229 Einheiten), mit Bern 1863 und 1865 (13 809 Einträge, Fraktur, Gemini; adressbuecher-bern f38b2c7; davor 1 608 995 Einträge und 570 381 Einheiten), mit Bern 1861 und 1862 (13 202 Einträge, Fraktur, Gemini; adressbuecher-bern d8fadda; davor 1 595 795 Einträge und 561 283 Einheiten), mit Zürich 1913 (80 039 Einträge, adressbuecher-zuerich 8396b7b; davor 1 515 778 Einträge und 550 624 Einheiten), mit Montreux bei Le Châtelard-Montreux (davor 1 511 686 Einträge und 549 188 Einheiten), nach der Neulesung der Bände 1 und 3 1911–1914 ([neulesung_13.md](neulesung_13.md); davor 1 488 236 Einträge und 568 645 Einheiten), mit Zürich 1911 (77 121 Einträge, adressbuecher-zuerich c3545ec; davor 1 411 128 Einträge und 558 776 Einheiten), mit Zürich 1902 (67 929 Einträge, adressbuecher-zuerich 144354d; davor 1 023 615 Einträge und 492 457 Einheiten), Zürich 1901 (74 787 Einträge, adressbuecher-zuerich 9db327f) und
nach der Neulesung von Band 2a 1911–1914 ([neulesung_2a.md](neulesung_2a.md)); dazu zählen rund 2 900 Einträge neu mit,
deren Ortschaft jetzt eine Gemeinde hat (`data/ref/place_aliases.csv`). Die Neulesung allein: rund 4 000
Einheiten weniger bei 3 500 Einträgen mehr (vorher 1 017 210 Einträge und 495 788 Einheiten), weil Einträge von
Burgdorf, Langnau, Grenchen, Spiez oder Meiringen nicht mehr unter falschen Orten als eigene Einheiten stehen.
Am 19.11.2026, ohne 1901: 942 422 Einträge, 471 959 Einheiten, nach der Neulesung von Band 2b 1911–1914
([neulesung_2b.md](neulesung_2b.md)): rund 7 300 Einheiten weniger als am Vortag (2 800 durch 1913/14, 4 500 durch
1911/12, bei 1 800 Einträgen mehr), weil Einträge von Luzern,
Aarau, Olten und Liestal nicht mehr unter falschen Orten als eigene Einheiten stehen. Am 18.11.2026, nach der
neuen Ortszuordnung der Telefonbücher:
Rund 43 000 Einträge, deren Ort vorher `unsicher` war, zählen jetzt mit. Am Abend des 18.11. kamen
13 000 Einträge dazu (Ortschaften mit eindeutiger Gemeinde von 1914, Band 2c neu gelesen), und die
Personen nahmen um rund 8 500 zu, Firmen und Ämter um 6 400 ab, weil die Namenszeilen besser zerlegt werden. Beim Abschluss von M3
(10.11.2026, nur Aarau 1884–1899 und Basel 1862 als Adressbücher) waren es 523 913 Einträge,
181 215 Einheiten und 466 Einheiten in beiden Quellen. Basel trug damals wenig bei: Es gab
nur den Band 1862, 19 Jahre vor dem ersten Telefonbuch. Seit 28.11.2026 kommen 1865–1874 dazu, seit 02.12.2026 die Bände 1877–1907, seit 03.12.2026 die Bände 1908–1910 (Stand oben).

## Messung

Beurteilt sind Paare in `data/review/m3_stichprobe.csv`. Die Sichtprüfung am gedruckten
Text beider Einträge hat Claude vorgenommen, nicht die Projektmitarbeitenden.
- **Stichproben 1–4** dienten zum Einstellen der Regeln. Jede hat Fehler gezeigt, die danach
  behoben wurden: abgekürzte Strassen, Einträge ohne erkannten Vornamen, verlesene Zeilen
  mit gleicher Nummer, gleiche Zeilen ohne Nummer, Nachfolger, «MmeVve».
- **Stichprobe 5** wurde nach dem letzten Regelwechsel gezogen und ist die Messung.

| Schicht | n | richtig | unklar | falsch | Präzision |
|---|---|---|---|---|---|
| Personen, nur Telefonbuch | 20 | 20 | 0 | 0 | 100 % |
| Personen mit Adressbuch | 10 | 10 | 0 | 0 | 100 % |
| Firmen | 10 | 10 | 0 | 0 | 100 % |
| erster und letzter Eintrag, ≥ 10 Jahre | 15 | 14 | 1 | 0 | 93–100 % |

**Vollständigkeit.** 30 zufällige Telefonbuch-Einträge, je gegen die nächste Ausgabe
derselben Gemeinde (höchstens 3 Jahre später): 6 stehen dort nicht mehr. Von den 24, die
wieder vorkommen, sind 18 gebündelt, 2 verpasst und 4 unklar: **75–92 %**.

In Stichprobe 4 (vor den letzten zwei Regeln) waren es 20 von 25 (80–88 %); auch die
Stichproben 1–3 zeigten bei der Präzision keine Lücke grösser als ein Fall, ausser bei
langen Einheiten (Stichprobe 1: ein Fehler, ein Geschäft und seine Nachfolger).

«Unklar» heisst meist: Vater oder Sohn, Mutter oder Tochter, Firma oder Inhaber. Die
Spanne zählt «unklar» einmal als falsch und einmal als richtig. Bei 10–30 Fällen je Schicht
ist die Unsicherheit gross.

**Was die Bündelung verfehlt** (Stichproben 3–5):
- dieselbe Einheit, einmal als Person und einmal als Firma zerlegt (M1);
- Zeilen, die mit der Nachbarzeile verschmolzen sind;
- Familienname mit Leerzeichen um den Bindestrich («Uhlmann - Eyraud»);
- Umzug in eine andere Gemeinde.

## Normdaten

`scripts/authority.py`, Ergebnis `links/authority.csv` (eine Zeile je Einheit).

**Übernahme der Städte.** Gehört ein Adressbuch-Eintrag mit Normdaten der Stadt
(`data/norm/ab_authority.csv`) zu einer Einheit, erhält die ganze Einheit diese Normdaten:
608 Einheiten (319 `wahrscheinlich`, 289 `möglich`; Stand 18.11.2026; zur Prüfung dieser
Verknüpfungen siehe [normdaten_audit.md](normdaten_audit.md)). Nennen Einträge derselben Einheit
verschiedene Personen (3 Einheiten), wird die beste Verknüpfung übernommen, aber auf
`möglich` gesetzt.

**Zweiter Abgleich** für Personen ohne Normdaten der Stadt. Kandidaten sind 16 322 Menschen
in Wikidata (`data/ref/wikidata_persons.csv.gz`, geboren 1790–1895, gestorben 1880 oder
später, mit HLS-Artikel oder mit Wohn-, Wirkungs- oder Sterbeort in einer Schweizer
Gemeinde). Den Ort verbindet die **BFS-Gemeindenummer** (P771 des Ortes = `bfs_today` der
Einheit), nicht der Ortsname. HLS-Nummer und GND stammen aus demselben Wikidata-Eintrag.

Verlangt sind gleicher Familienname, verträglicher Vorname (kein zweiter Vorname der Einheit
widerspricht), ein Alter von 25–80 im ersten Jahr der Einheit, und Wohn-, Wirkungs- oder
Sterbeort in der Gemeinde. Dann:

| Stufe | Belege | Einheiten |
|---|---|---|
| `wahrscheinlich` | ausgeschriebener oder abgekürzter Vorname **und** passender Beruf | 358 |
| `möglich` | Initiale und passender Beruf; oder Vorname und Wohn- bzw. Wirkungsort ohne Beruf | 655 |

«Passender Beruf» heisst gleicher Wortstamm («Architekt» = «architecte») oder gleiche
Berufsgruppe (Arzt = médecin = Dr. med., Advokat = avocat = Jurist, Pfarrer = pasteur =
Theologe, Professor = Hochschullehrer …). Nur wenn genau ein Kandidat die Stufe erreicht,
wird verknüpft. Witwen und Einträge mit «Frau», «Mme» usw. bleiben ohne Abgleich, weil
Wikidata meist den Mann nennt. Firmen bleiben in diesem Schritt ohne Abgleich.

**Was nicht genügt.** In zwei Runden zum Einstellen (nicht als Messung gezählt) zeigte sich:
Name und Sterbeort ohne Beruf waren in 4 von 12 Fällen sicher richtig, 5 falsch
(«Stähelin, Karl, Chauffeur» ist nicht der Internist Rudolf Staehelin); Name und Wohn- bzw.
Wirkungsort ohne Beruf in 4 von 13, 3 falsch. Mit passendem Beruf waren alle 24 Fälle
richtig.
Diese Regeln sind danach festgelegt worden.

**Messung** (`data/review/m3_normdaten.csv`, nach dem Festlegen gezogen, beurteilt von
Claude an Telefonbuch-Eintrag und Wikidata):

| Stufe | n | richtig | unklar | falsch | Präzision |
|---|---|---|---|---|---|
| `wahrscheinlich` | 30 | 29 | 1 | 0 | 97–100 % |
| `möglich` | 20 | 14 | 5 | 1 | 70–95 % |

Zusammen tragen 962 Einheiten eine HLS-Nummer und 1 453 eine GND (Stand 18.11.2026). Dieselbe
Person kann mehreren Einheiten zugeordnet sein (266 Personen): meist Einheiten, die getrennt
blieben, selten Wohnung und Geschäft in zwei Gemeinden (13).

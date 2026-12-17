# Verknüpfung Telefonbuch ↔ Adressbuch (M2)

`scripts/link_ptt_ab.py` verbindet die Telefonbuch-Einträge einer Stadt mit den
Einträgen derselben Person oder Firma in jedem Adressbuch-Band dieser Stadt.
`scripts/measure_links.py` misst das Ergebnis. Beides läuft mit `make link`.

## Was verglichen wird

- **Telefonbuch:** Einträge der Gemeinde 1914, deren Ort `hoch` oder `mittel` aufgelöst ist
  (M1), Art `person` oder `firma`. Ämter und Zusatzzeilen bleiben aussen vor.
- **Adressbuch:** alle Einträge aller Bände der Stadt: Einwohner-, Berufs- und
  Gebäudeverzeichnis, in Basel auch die Amtsträger.

Jeder Telefonbuch-Eintrag wird mit jedem Band verglichen. Eine Verknüpfung heisst also:
*dieser Abonnent ist in diesem Band diese Person*. Bündeln über die Jahre folgt in M3.

## Blocken

Kandidaten sind die Einträge des Bandes mit demselben **Familiennamen**. Der Schlüssel
ist ohne Akzente und mit eingeebneten Schreibvarianten gebildet: ss/ß, ck/k, th/t, y/i,
Doppelkonsonanten, ä/ae. Firmen werden unter ihrem Leitnamen gesucht («von Speyr & Co.»
→ speyr, «Jenny & Weigel» → jenny).

Der Allianzname («Maggi-*Strehler*») ist der Name des Ehepartners und gehört zu einer
anderen Familie. Er dient deshalb nie zum Blocken, nur als Beleg.

## Belege und Widersprüche

| Merkmal | Punkte | Widerspruch (keine Verknüpfung) |
|---|---|---|
| Vorname ausgeschrieben gleich (auch Sprachformen: Charles = Carl, Jules = Julius) | 4 | zwei ausgeschriebene Vornamen verschieden |
| Abkürzung passt (Friedr. → Friedrich; Zusammenziehung Hch., Gg., Chs. in Folge) | 3 | Abkürzung passt zu keinem Vornamen (Ad. ≠ Andr., Alf. ≠ Adolf) |
| nur Initiale passt | 2 | Initialen verschieden |
| Allianzname gleich | 3 | beide haben einen, verschieden («andere Ehe») |
| Strasse gleich | 3 | – |
| Hausnummer gleich (im selben Nummernsystem) | +3 | andere Nummer: −1 |
| Aarau: stadtweite Gebäudenummer gleich (im selben System) | 6 | – |
| Aarau: gleiches Gebäude über die Umnummerierung 1900 (alte Nr. → neue Nr.), gleiche Strasse | 6 | – |
| Aarau: dasselbe über die Umnummerierung, andere Strasse | 2 | – |
| Aarau: gleiche Strasse, über die Umnummerierung ein anderes Haus | – | −1 |
| Beruf (gemeinsamer Wortstamm) | 1 | – |
| Telefonzeichen im Adressbuch | 1 | – |
| Firma gegen Firma | 2 | – |
| Telefonbuch als Person gelesen, aber «& Co.», «& Cie.», «Gebr.», «Söhne», «Frères» (nicht hinter «vorm.», «Vertr.», «i. Fa.»): gegen eine Firma | 1 | – |
| Witwe im Telefonbuch | – | Eintrag im Adressbuch ist keine Witwe (also ihr Mann) |

**Umnummerierung Aarau 1900.** Aarau hat 1900 die Gebäude neu durchnummeriert, wieder stadtweit (neue Nummern
bis gegen 1500). Die Telefonbücher tragen ab 1900 die neue Nummer, die Adressbücher bis 1899 die alte. Über die
Grenze zählt eine Nummer nur über die Konkordanz aus dem «Verzeichnis der neuen Hausnumerierung der Stadt Aarau»
(adressbuecher-aarau, `05_hausnumerierung_1900.csv`, 1 459 alte Nummern; `renumbering` in `config/sources.toml`);
gleiche Ziffern in beiden Systemen meinen verschiedene Häuser. Gemessen an sicheren Paaren Telefonbuch 1900–1910 ↔
Adressbuch 1899: gleiche Ziffern 2–8 je Jahrgang, gleiches Haus über die Konkordanz 177–266 (16.11.2026). Wirkung
auf die Telefonbücher ab 1900: `sicher` 2 824 → 3 449, `wahrscheinlich` 1 505 → 2 418, `möglich` 2 660 → 1 638,
verknüpfte Einträge 928 → 960; vor 1900 unverändert. Über die Konkordanz bei anderer Strasse nur 2 Punkte: ein
Lesefehler in der Konkordanz trug sonst «Frey, R. & M.» zur Baumwollspinnerei «Frey & Cie.» in der Telli.
Wie innerhalb eines Systems kostet eine andere Hausnummer an derselben Strasse einen Punkt, wenn die Konkordanz
zeigt, dass es ein anderes Haus ist (sonst lag «Frey, Fr., Weinhandlung» 1910 mit einem vornamenlosen Frey derselben
Strasse gleichauf). «Oehler, A., & Co.» ist im Telefonbuch als Person gelesen; der Firmenpunkt bringt ihn zur Firma
«Oehler A. & Cie.», Gais 1405 = Industriestrasse 932, statt gleichauf mit dem Inhaber Alfred Oehler (17.11.2026).
Liegen ein solcher Eintrag und mehrere Personen gleichauf und bilden die Firmen darunter eine einzige, gilt die
Firma: Inhaber und eigene Firma («Lippmann, Rob. & Co.» ↔ Robert Lippmann und Lippmann & Cie.) lagen sonst
gleichauf und der Eintrag blieb mehrdeutig. Stichprobe aller 57 Einträge, die der Firmenpunkt allein verlor: 41 kommen
so zurück, meist an die Firma; von den übrigen 16 waren 9 falsch (Holliger, Tapezierer ≠ Schriftsetzer), 5 unklar,
2 richtig (Märki). Hinter «vorm.», «Vertr.» oder «i. Fa.» steht eine andere Firma oder der Inhaber selbst
(«Peschel, Ludw., i. Fa. Ludw. Peschel & Co., Wohnung»); dort zählt «& Co.» nicht.
Mehrteilige Hausnummern meinen ein Haus, wenn eine Nummer ausserhalb der Klammern übereinstimmt: «Wasserwerkgasse
4 und 6», «4, 6» und «(6) 4 u. 6» wurden zu 4, 46 und 64 zusammengezogen, so galten die beiden Firmeneinträge von
Märki als zwei Personen. In Bern 1900 steht die andere Zählung in Klammern («Kramgasse (48) 16» = Nr. 16); sie trifft
keine andere Nr. 48. Eine einzelne Nummer («Nr. 39») bleibt beim bisherigen Vergleich, sonst zog die Firma Rüfenacht &
Co. die Bewohner desselben Hauses mit. Das bringt 190 Telefonbucheinträge dazu (meist Bern 1900) und ergänzt 586
Verknüpfungen um weitere Einträge derselben Person; keine fällt weg.
Eine Frau («Frau», «Frl.», «Mme», «Wwe.») passt nur an derselben Strasse auf eine Firma: «Märki-Dick, Clara, Frau»,
Amthausgasse, ist nicht die Möbelfabrik «Märki, K.» an der Wasserwerkgasse (C/K als Initiale). Ein «Name, Mme» im
Zusatz ist eine andere, in die Zeile gerutschte Person («Gusthiot, J., moulin …, Michoud-Martignier, Mme»).
«Fran» ohne Punkt ist ein Lesefehler für «Frau», kein Vorname: «Weber-Honegger, Fran J.» hing an Franz Carl Weber,
39 weitere Ehefrauen an einem Franz oder einer Franziska; «Fran.» mit Punkt bleibt Franz. Viele dieser Einträge hängen
jetzt an der Frau selbst (Wagner, Fran Louise → Anna Luise Wagner, Wytikonerstrasse 68).

Ein späterer Vorname kann der Rufname sein: Es genügt ein passendes Paar
(«E.» ↔ «Hermann Emil»).

Als Vornamen gelten nur Wörter der Vornamenliste (`data/ref/forenames.csv`) und
Abkürzungen. Ein Beruf im Vornamenfeld («Julius. Weinhandlung») wird so kein «W.».

## Eine Person, nicht ein Eintrag

Dieselbe Person steht in einem Band oft mehrfach: im Einwohner-, im Berufs- und im
Gebäudeverzeichnis, mal mit, mal ohne Allianzname. Einträge gelten als dieselbe Person,
wenn
- die Vornamen sich nicht widersprechen,
- der Allianzname gleich ist oder fehlt,
- die Hausnummer gleich ist oder fehlt,
- und mindestens Vorname oder Hausnummer auf beiden Seiten steht.

Verknüpft wird nur, wenn **genau eine Person** die höchste Punktzahl hat. Dann werden
alle ihre Einträge im Band verknüpft (Beleg `zusatz`), seit dem 13.11.2026 aber nur jene mit
gleicher Strasse, gleicher Hausnummer oder gleichem ausgeschriebenem Vornamen wie der beste
Eintrag: in Bern teilen viele «J. Gerber» Initiale und Namen. Die gleiche Hausnummer zählt nur,
wenn die Strasse nicht eine andere ist (Zürich: «Meier & Hendess, Sihlstrasse 6» ist nicht «Meier,
Ulrich, Röslistrasse 6»); als dieselbe Strasse gelten auch ein Lesefehler mit gleichem Anfang
(«Neuong» für «Neuengasse») und eine Strasse mit vorangestelltem Quartier («Längg.,
Gesellschaftsstrasse»). Passen zwei Personen gleich gut
(Vater und Sohn am selben Haus), entsteht keine Verknüpfung (`mehrdeutig`).

## Stufen

| Stufe | Belege |
|---|---|
| `sicher` | Vorname (auch nur Initiale) **und** Adresse; Firma und Adresse; ausgeschriebener Vorname und Allianzname |
| `wahrscheinlich` | ausgeschriebener Vorname; Initiale und Beruf oder Allianzname; Initiale und Telefonzeichen, wenn höchstens 5 Personen des Namens im Band stehen; Hausnummer; Firma, deren Name im Band nur einmal vorkommt |
| `möglich` | Strasse; Allianzname; Name im Band nur einmal vorhanden (mit Initiale, oder ohne bei höchstens 10 Jahren Abstand); Firma gegen ihren Inhaber am selben Haus |

**Jahresabstand.** Söhne und Nachfolger tragen Namen, Haus und Geschäft weiter. Deshalb
gelten zwei Grenzen:
- **Über 15 Jahre:** keine Stufe `sicher`. Für `wahrscheinlich` braucht es einen
  ausgeschriebenen Vornamen mit Adresse, Allianzname oder Beruf, oder eine Initiale mit
  gleicher Hausnummer. Eine Adresse ohne Vornamen genügt nicht mehr.
- **Über 30 Jahre:** nur noch gleiche Adresse mit passendem Vornamen, als `möglich`.

**Grossstadt (Bern, M5).** Abgekürzte Gassen und Plätze («Kramg.», «Bärenpl.») zählen als
Strasse. Allgemeine Firmenwörter als Leitname («Schweizerische», «Café», «Bureau»,
«Gesellschaft», Liste `GENERIC_FIRM`) verknüpfen nur bei gleicher Strasse. Gemessen in
`data/review/m5_bern_lausanne.csv`, Stichprobe 2: `sicher` 10/10, `wahrscheinlich` 7/10
(2 unklar), `möglich` 7/10, `zusatz` 8/10.

**Zürich (M5).** `data/review/m5_zuerich.csv`, Band 1914: `sicher` 10/10, `wahrscheinlich`
10/10, `möglich` 7/10. Vor der Regel zur Hausnummer an anderer Strasse waren 3 von 14
`sicher` falsch, alle mit Beleg `zusatz`; danach 14/16. Seit 04.12.2026 liegt jeder Jahrgang 1900–1914 vor
(neu 1905, 1906, 1908 und 1912, mit Gemini gelesen): 48 833 der 64 459 Telefonbuch-Einträge sind verknüpft (76 %, vorher
47 794), die Paare stiegen von 582 388 auf 848 204. Mit 1877 (06.12.2026) sind es 48 837 verknüpfte Einträge und 848 821 Paare, mit 1878 und 1879 (07.12.2026) 48 853 und 851 730, mit 1880–1883 (08.12.2026) 49 001 und 878 331, mit 1884 und 1886–1891 (09.12.2026) 49 271 und 973 388, mit 1892 und 1893 (10.12.2026) 49 316 und 1 008 510, mit 1895–1898 (12.12.2026) 49 503 und 1 105 172, mit 1899 (13.12.2026) 49 521 und 1 134 965. Seit 16.12.2026 sind 1894 und die Zürcher Telefonbücher 1899–1904 und 1906 dabei: 102 200 der 129 423 Telefonbuch-Einträge sind verknüpft (79 %), 2 756 712 Paare. Die Stichproben unten sind davor gezogen.

Basel hatte bis 27.11.2026 nur den Band 1862, die Telefonbücher beginnen 1881; die Stufe `sicher` kam
dort nicht vor (sie verlangt höchstens 15 Jahre Abstand). Seit 28.11.2026 sind die Fraktur-Bände 1865, 1868,
1870 und 1874 dabei (Gemini, Stichproben am Seitenbild 81/100 voll korrekt). Verknüpfte Basler
Telefonbuch-Einträge 4 198 → 19 111, Paare 10 597 → 67 215 (Stand 28.11.), davon `sicher` 8 679 (1874 7 038, 1870 1 253,
1868 388). Stichprobe 29.11.2026 (20 zufällige `sicher`-Paare, Seed 20261129, Nr. 301–320 unten): 17 richtig,
3 falsch. Zwei Fehler (Nr. 302, 319) sind dieselbe Lücke: «Basler Feuerversicherungsgesellsch.» wird mit der
Lebensversicherungs-Gesellschaft am selben Haus verknüpft, weil alle vier Basler Gesellschaften an der
Elisabethenstrasse 46 mit «Basler» beginnen. Der dritte (Nr. 311) verbindet die Firma Iselin & Cie. mit der
Rentière Carolina Iselin am selben Haus, obwohl die Firma im Band selbst steht.

Beide Lücken sind seit 29.11.2026 geschlossen. (1) Hat eine Firma ein allgemeines Leitwort
(`GENERIC_FIRM`, z. B. «Basler», «Bank», «Café»), muss am selben Haus ein weiteres Namenswort passen
(`firm_words`: «Feuer…» gegen «… gegen Feuerschaden»). (2) Zusatzeinträge derselben Person verbinden eine
Firma ohne Vornamen nicht mehr mit einer Person mit Vornamen nur über die gleiche Hausnummer; mit Vornamen auf
beiden Seiten («Püschel, A., Zuckerwarenfabrik») oder auf keiner («Siebenmann, Gebr.») bleiben sie beisammen.
Wirkung über alle Städte: 20 544 Paare weniger (fast alle Zusatzeinträge), 17 neu; verknüpfte
Telefonbuch-Einträge 0,1–0,5 % weniger (Basel 19 111 → 19 011, Zürich 47 906 → 47 818). Durchsicht von 30
zufälligen weggefallenen Paaren: 14 zu Recht entfernt (z. B. «Meili, Julius» ≠ «Meili & Briner», «Bank für
elektrische Unternehmungen» ≠ «Bank in Zürich»), 5 zu Unrecht (dieselbe Firma, einmal als Person gelesen:
«Weiss, Gebr.», «Reichert, Gebrüder», «Engelhardt, Louis» / «Engelhardt & Cie.»), 11 unklar (Firma oder
Inhaber). Die Stichprobe oben ist vor diesen Regeln gezogen und bleibt so gezählt.

## Messung

**Präzision.** Die Paare in `data/review/m2_stichprobe.csv` sind von Hand beurteilt
(Sichtprüfung durch Claude am gedruckten Text beider Einträge, Urteil `richtig` /
`falsch` / `unklar`, mit Begründung).
- **Stichprobe 1** (200 Paare, 40 je Stadt und Stufe) diente zum Einstellen der Regeln.
  Ihre Zahlen sind deshalb geschönt und werden nicht als Messung ausgewiesen.
- **Stichprobe 2** (100 Paare, 20 je Stadt und Stufe) wurde nach dem Festlegen der Regeln
  aus Telefonbuch-Einträgen gezogen, die in Stichprobe 1 nicht vorkamen. Ihre Fehler
  Nr. 273 (Doppelname als Firma gelesen) und Nr. 295 (Alf. ≠ Adolf) wurden danach noch
  behoben. Gezählt wird die Stufe zum Zeitpunkt der Ziehung.

| Stadt | Stufe | n | richtig | falsch | unklar | Präzision |
|---|---|---|---|---|---|---|
| Aarau | sicher | 20 | 19 | 0 | 1 | 95–100 % |
| Aarau | wahrscheinlich | 20 | 18 | 0 | 2 | 90–100 % |
| Aarau | möglich | 20 | 18 | 0 | 2 | 90–100 % |
| Basel | sicher¹ | 20 | 20 | 0 | 0 | 100 % |
| Basel | wahrscheinlich¹ | 20 | 18 | 2 | 0 | 90 % |
| Basel | möglich¹ | 20 | 18 | 2 | 0 | 90 % |
| Zürich | sicher² | 20 | 20 | 0 | 0 | 100 % |
| Zürich | wahrscheinlich² | 20 | 15 | 0 | 5 | 75–100 % |
| Zürich | möglich³ | 20 | 13 | 1 | 6 | 65–95 % |
| Bern | sicher⁴ | 20 | 20 | 0 | 0 | 100 % |
| Bern | wahrscheinlich⁴ | 20 | 15 | 1 | 4 | 75–95 % |
| Bern | möglich⁴ | 20 | 11 | 1 | 8 | 55–95 % |
| Lausanne | sicher⁵ | 20 | 17 | 1 | 2 | 85–95 % |
| Lausanne | wahrscheinlich⁵ | 20 | 15 | 3 | 2 | 75–85 % |
| Lausanne | möglich⁵ | 20 | 14 | 2 | 4 | 70–90 % |

¹ Neu gezogen am 02.12.2026 nach der Übernahme der Bände 1877–1907 (Nr. 521–580, Seed `20261202-basel-<Stufe>`),
nur aus Telefonbuch-Einträgen, die in keiner früheren Stichprobe vorkamen. Frühere Ziehungen, als Basel nur bis 1874
reichte: `sicher` 17 von 20 (29.11.2026), `wahrscheinlich` 85–95 %, `möglich` 80–95 %.
² Gezogen am 29.11.2026 nach dem Stand 71dd1a1 (Nr. 321–380), je Stufe mit eigenem Seed
(`20261129-zuerich-<Stufe>`); vorher war Zürich nicht gemessen.
³ Neu gezogen am 30.11.2026 nach dem Stand ce6c383 (Nr. 441–460, Seed `20261130-zuerich-möglich`),
nur aus Telefonbuch-Einträgen, die in keiner früheren Stichprobe vorkamen. Die erste Zürcher
`möglich`-Stichprobe (Nr. 361–380: 5 richtig, 4 falsch, 11 unklar, 25–80 %) hat danach Regeln
geändert und zählt deshalb als Stichprobe 1.
⁴ Gezogen am 30.11.2026 nach dem Stand ce6c383 (Nr. 381–440), je Stufe mit eigenem Seed
(`20261129-bern-<Stufe>`); vorher war Bern nicht gemessen.
⁵ Gezogen am 01.12.2026 nach dem Stand ca7642a (Nr. 461–520), je Stufe mit eigenem Seed
(`20261201-lausanne-<Stufe>`), nur aus Telefonbuch-Einträgen, die in keiner früheren Stichprobe
vorkamen; Lausanne mit den Waadtländer Gemeinden von 1907. Vorher war Lausanne nicht gemessen.

**Basel.** Mit einem Band fast für jedes Jahr sind 86 527 der 98 294 Telefonbuch-Einträge verknüpft (88 %, vor der Übernahme der Bände ab 1877
19 011 oder 19 %), die Paare stiegen von 63 278 auf 3 282 684 (Stand 05.12.2026 mit den Bänden 1908–1914 und den Nachlese-Seiten 1897–1910; 03.12.2026 mit den Bänden bis 1910 84 760 Einträge und 2 851 384 Paare; die Stichprobe ist davor gezogen, mit den Bänden bis 1907 ohne 1900, 82 400 Einträgen und 2 418 611 Paaren). Strittige Paare (17 von 60) sind anhand der Bände
dazwischen entschieden: Robert Grimm steht 1899 an der Heumattstrasse 9, 1903 an der Tellstrasse 23. Darum gibt es hier
keine unklaren Paare, anders als in Bern oder Zürich, wo so nicht nachgesehen wurde; die Spannen sind nur bedingt
vergleichbar. Die vier Fehler:
- Karl Eglinsdörfer, Hafner, ↔ der Maschinenhändler Carl Eglinsdörfer von 1885 (Nr. 546): gleicher Vorname, seltener Name;
- Louise Burckhardt 1908 ↔ die Witwe Elisabeth Luise Burckhardt 1890 am gleichen Haus (Nr. 558);
- Jean Seiberth, Tuchhandlung, ↔ der Kommis Johann Seibert 1887 (Nr. 574);
- Jacques Maier & Cie. ↔ der Knüpfermeister Jacob Maier-Lüdin 1877 (Nr. 575).
Alle vier liegen 14–26 Jahre auseinander.

**Zürich.** `sicher` und `wahrscheinlich` tragen: kein falsches Paar unter 40. Die fünf
unklaren Paare in `wahrscheinlich` sind häufige Namen an einer anderen Adresse
(«Kaufmann, Jakob», «Frey, Robert») oder ein Vorname, der nur als Initiale passt. Die Stufe
`möglich` erreicht die Schwelle von 80 % nicht, auch nicht im günstigsten Fall. Die vier
Fehler:
- «Filiale Manegg» ↔ «Filiale der Gasfabrik» (Nr. 369): als Firma verknüpft nur über
  das Wort «Filiale»;
- «Meyer & Germann» ↔ «Meier, Luise, Buchhalterin» (Nr. 370) und «Meyer-Hürlimann, Dr. med.»
  ↔ «Meier, Karl, Abfuhrarbeiter» (Nr. 373): beide nur als Zusatz (`zusatz`) zu einem
  anderen Treffer derselben Person hinzugekommen;
- «Pestalozzi-Schulthess, H., Dr. jur.» 1914 ↔ «Pestalozzi, Herm., Med. Dr.» 1867
  (Nr. 371): gleiches Haus, 47 Jahre und ein anderer Beruf.
Die drei Fehler aus `zusatz` und «Filiale» sind seit 29.11.2026 (nach der Ziehung) behoben:
- **Filiale.** «Filiale» und «Succursale» zählen zu den allgemeinen Firmen-Leitwörtern
  (`GENERIC_FIRM`) und tragen nur noch mit gleicher Strasse.
- **Zusatz an anderer Strasse.** Bei einem häufigen Namen (mehr als 5 Personen im Band) kommt ein
  weiterer Eintrag mit gleichem Vornamen an einer anderen Strasse nur noch hinzu, wenn der Beruf
  übereinstimmt oder der weitere Eintrag keinen Beruf nennt. Vorher reichte der gleiche
  ausgeschriebene Vorname («Karl» = «Carl»). Bei seltenen Namen bleibt es dabei («Theophil»).
- **Nicht übernommen:** «über 30 Jahre keine Initiale» (für den Pestalozzi-Fehler). Die Regel
  hätte in den beurteilten Stichproben 13 richtige Basler Paare entfernt und nur 2 falsche
  (Familienfirmen wie «Meyer, R. Fr., Fuhrhalterei» oder «Lüscher, C. & Co.» bleiben über
  30 Jahre am selben Haus). Der Fehler Nr. 371 bleibt bekannt.

Wirkung: 4 128 Paare weniger (4 102 Zusatzeinträge, 26 «Filialen»), keine neuen. Verknüpfte
Telefonbuch-Einträge unverändert ausser Zürich (47 818 → 47 792, die Filialen). Eine
Durchsicht von 30 zufällig gezogenen weggefallenen Zusatzpaaren (Seed
`20261129-zusatz-weg-3`): 22 zu Recht entfernt, 5 zu Unrecht, 3 unklar. Die fünf sind
dieselbe Person mit einer anders geschriebenen zweiten Adresse («Lgg., Mittelstr. 10» ↔
«Mittelstrasse 10», «Krankenasyl Forchstr. 85» ↔ «Forchstrasse 85»). Eine erste Fassung ohne
die Berufsbedingung hätte von 30 Paaren 10 zu Unrecht entfernt. Die Zürcher Stichprobe ist
vor diesen Regeln gezogen und bleibt so gezählt.

Die elf unklaren Paare liegen meist 20–30 Jahre auseinander (Bände 1867–1885 gegen
Telefonbücher 1909–1914).

Die neue Zürcher `möglich`-Stichprobe nach diesen Regeln (³) liegt bei 65–95 %: ein Fehler
(«Kleiber, Frau H.» ↔ «Kleiber, Dr., Chemiker», Nr. 453, Ehefrau und Mann) und sechs unklare Paare,
meist derselbe Name und Vorname über 20–30 Jahre ohne gleiche Adresse. Ob die Stufe die
Schwelle von 80 % erreicht, hängt an diesen unklaren Paaren; sie ist weiter nur als Hinweis
zu lesen.

**Bern.** `sicher` ist fehlerfrei, auch über die Umnummerierung der Hausnummern
(«Wyss, K. J., Gurtengasse 232» 1875 = «Gurtengasse 28» 1884). Die beiden Fehler:
- «Demme, Gebrüder, Liqueurfabrik» ↔ «Demme, Frau Prof.» am selben Haus (Nr. 417): als Zusatz
  dazugekommen, eine Firma und eine Witwe;
- «Giroud, E., Wirt» 1893 ↔ «Giroud-Meyer, Musiklehrer» 1864 (Nr. 428).
Die unklaren Paare in `möglich` sind wie in Zürich meist Vater oder Sohn («Studer, Bernh.,
Lieutenant» 1905 ↔ «Studer-Steinhäuslin, Bernh., Sohn, Apotheker» 1875) oder derselbe Name
über 20 und mehr Jahre ohne gleiche Adresse. Wie in Zürich erreicht `möglich` die 80 % nur
im günstigen Fall.

**Häuserverzeichnisse (seit 12.12.2026).** Neu sind die Hauseigentümer von Bern 1883 und 1900 und das Strassen- und
Häuserverzeichnis von Lausanne 1907. Bern: verknüpfte Einträge 27 065 → 27 885, Paare 101 744 → 108 631; Lausanne
12 589 → 12 771 und 27 474 → 32 404.

**Zehn Berner Bände 1881–1901 (seit 16.12.2026).** Verknüpfte Einträge 27 885 → 33 465 von 54 818, Paare 108 631 → 394 629. Die Stichproben für Bern sind davor gezogen; die neuen Bände sind noch nicht eigens gemessen. Mit 1899 (selber Tag) 33 668 verknüpfte Einträge und 438 337 Paare.
Mit 1902–1912 und 1914 (17.12.2026) 44 481 verknüpfte Einträge und 1 122 185 Paare, davon `sicher` 518 245; auch diese Bände sind noch nicht eigens gemessen.

Bern, Hauseigentümer 1883 und 1900 (Stichprobe 3, Nr. 641–700, gezogen am 13.12.2026 nach dem Stand 55c0a10, je Stufe
Seed `20261213-bern-eigentuemer-<Stufe>`, nur Telefonbuch-Einträge aus keiner früheren Stichprobe; am Text beurteilt):

| Stufe | n | richtig | falsch | unklar | Präzision |
|---|---|---|---|---|---|
| sicher | 20 | 19 | 0 | 1 | 95–100 % |
| wahrscheinlich | 20 | 15 | 0 | 5 | 75–100 % |
| möglich | 20 | 10 | 3 | 7 | 50–85 % |

`sicher` und `wahrscheinlich` stützen sich fast immer auf dasselbe Haus oder dieselbe Firma. In `möglich` sind zweimal
die Frau statt des Mannes verbunden («Stämpfli-Studer, E., Frau» ↔ der Buchdrucker, Nr. 683; «Marcuard-de Montet, Mme» ↔
Oberstleutnant Friedr. Marcuard, Nr. 690) und einmal zwei Krebs mit verschiedenen Vornamen (Nr. 700). Viele unklare Paare
gehen auf die «Erbschaft» zurück: Das Verzeichnis nennt als Eigentümer oft die Erben eines Verstorbenen («Hasler, G.,
Erbschaft»), das Telefonbuch einen Sohn oder die Witwe; ob das dieselbe Einheit ist, ist eine Frage der Definition.

Lausanne 1907 ist gemessen (Stichprobe 3, Nr. 581–640, gezogen am 13.12.2026 nach dem Stand 137434f, je Stufe Seed
`20261213-lausanne-rues-<Stufe>`, nur Telefonbuch-Einträge aus keiner früheren Stichprobe; beurteilt am Text wie
Stichprobe 2, ohne Seitenbild):

| Stufe | n | richtig | falsch | unklar | Präzision |
|---|---|---|---|---|---|
| sicher | 20 | 19 | 1 | 0 | 95 % |
| wahrscheinlich | 20 | 16 | 1 | 3 | 80–95 % |
| möglich | 20 | 14 | 1 | 5 | 70–95 % |

Das Verzeichnis ist damit so gut verknüpft wie der übrige Lausanner Bestand; in `sicher` trägt fast immer dasselbe Haus.
Die drei Fehler: «Bonnard et Picot, architectes» ↔ «Bonnard frères, négociants» (Nr. 591, nur über das Leitwort der
Firma), der Fuhrmann G. Charton ↔ «Charton sœurs, blanchisseuses» im selben Haus (Nr. 616) und die Damenschneiderin
«Scheidegger-Zaugg, Mme» ↔ Frédéric Scheidegger (Nr. 640, wieder die Frau statt des Mannes). Die unklaren Paare sind
häufige Namen an anderer Adresse oder mit anderem Beruf. Bei der ersten Durchsicht vom 12.12. fiel zusätzlich «Imprimerie
A. Petter» ↔ «Imprimerie ouvrière» auf; Firmen, die nur ein allgemeines Leitwort teilen, bleiben eine Fehlerquelle.

**Lausanne.** Keine Stufe ist fehlerfrei. Die sechs Fehler:
- dreimal die Ehefrau statt des Mannes (Nr. 470, 483, 515): zweimal die Folgezeile
  «— — dame, blanchisseuse, m. a.» unter dem Mann (Familienname und Adresse, kein Vorname),
  einmal «Monachon-Vaney, dame»; als Zusatz (`zusatz`) oder über den Alliance-Namen dazugekommen;
- zweimal ein häufiger Name mit gleichem Vornamen, aber anderem Beruf und anderer Adresse
  («Pache, Louis, chaudronnier» ↔ «Pache-Tauss Louis, menuis.», Nr. 489; «Rochat, Jules, gérant
  d'immeubles» 1914 ↔ «Rochat-Brun, Jules, cafetier» 1896, Nr. 519);
- «Pharmacie de Chailly» ↔ «Pharmacie Populaire» (Nr. 494): als Firma verknüpft nur über das
  Leitwort «Pharmacie».
Die unklaren Paare sind wie in Bern und Zürich meist Vater oder Sohn («Monti, Aug., fils» ↔
«Monti A.»), eine Firma mit neuem Teilhaber («Perrin et Beuret» ↔ «Perrin & Cie») oder ein
häufiger Name ohne Beruf an anderer Adresse. In `sicher` und `wahrscheinlich` tragen gleiche
Telefonnummern (Telefonbuch «20.48» = Adressbuch «T 2048») und gleiche Häuser; die Fehler
liegen dort, wo nur Name und Vorname übereinstimmen. Fehlerquellen, an den Regeln nicht
geändert: Folgezeilen «— — dame» ohne Vornamen sollten nicht an einen Mann mit Vornamen
gehen; «Pharmacie» gehört zu den allgemeinen Firmen-Leitwörtern (`GENERIC_FIRM`).

Nach der Ziehung kam eine Regel hinzu: Über 30 Jahre ist eine Verknüpfung höchstens
`möglich`. Damit fiel ein Teil der Basler Paare der Stufe `wahrscheinlich` nach `möglich`
(Entscheide 1 774 → 1 194).

Die Spanne zählt `unklar` einmal als falsch und einmal als richtig. Bei 20 Paaren je
Stufe ist die Unsicherheit gross: Ein Fehler mehr oder weniger verschiebt die Zahl um
5 Punkte. «Unklar» heisst meist: Vater oder Sohn, Firma oder Inhaber, Witwe oder Mann.

**Vollständigkeit (Aarau).** Die Bände 1896 und 1899 setzen ein Telefonzeichen vor die
Adresse der Abonnenten. Gemessen wird, wie viele dieser Einträge mit einem Telefonbuch
von höchstens zwei Jahren Abstand verknüpft sind:

| Band | mit Telefonzeichen | Familienname im Telefonbuch ± 2 Jahre | verknüpft |
|---|---|---|---|
| 1896 | 142 | 107 | 93 (87 % der erreichbaren) |
| 1899 | 209 | 183 | 156 (85 % der erreichbaren) |

Was fehlt, sind vor allem:
- Einträge ohne lesbaren Familiennamen («Wirt, [tel] Schachen 727»);
- Firmen, die im Telefonbuch unter einem anderen Namen stehen;
- Vater und Sohn am selben Haus.

**Vergleich mit den Städten.**
- **Basel:** `20_phonebook_links.csv` verknüpft vor allem über die Adresse (gleiches Haus)
  und über Familienname mit Strasse, ohne Vornamen und über bis zu 52 Jahre. Solche Paare
  verbindet der Verknüpfer hier bewusst nicht («Burckhardt, Dr. August» 1914 ↔
  «Burckhardt, Albert, Kaufm.» 1862). Die Übereinstimmung ist deshalb gering und kein Mass
  für die Güte.
- **Aarau:** `09_links_ptt.csv` gilt zu 95 % den Telefonbüchern ab 1921 und zu einer
  älteren Lesung der Charge A. Ein Vergleich ist nicht möglich.

## Ergebnis

`links/ptt_ab/<Stadt>.csv.gz` (bis 16.12.2026 eine Datei `links/ptt_ab.csv.gz`): ein Paar je Zeile. Felder siehe [Datenvertrag](datenvertrag.md).
Kennzahlen je Stadt in `data/norm/link_stats.json`, Messung in
`data/norm/link_quality.json`.

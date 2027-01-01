# Kirchenbücher von Trub

Die Tauf-, Ehe- und Totenrodel der Pfarrei Trub im Emmental (Staatsarchiv des Kantons Bern,
K Trub 1–32, 1588–1875) sind in Proben, der Taufrodel der Auswärtigen 1853–1865 (K Trub 19) und die Eherodel 1853–1875 (K Trub 26 und 27) ganz, maschinell gelesen und nach Personen aufbereitet
([Seite](https://thodel.github.io/trub-kirchenbuecher-data/), [Repo](https://github.com/thodel/trub-kirchenbuecher-data)). Wer Trub verliess, steht teils in den Adressbüchern von Basel,
Aarau oder Bern. Die Seite einer solchen Einheit zeigt die Person aus den Kirchenbüchern.

Skript: [scripts/trub_link.py](../scripts/trub_link.py) → `links/trub_personen.csv`,
`data/norm/trub_stats.json`. Gesucht wird im Repo der Kirchenbücher (`scripts/link_vs.py`).

## Verknüpfung

Die Adressbücher führen Verheiratete mit beiden Familiennamen («Salfinger-Weiß, Arnold,
Uhrenmacher, v. Trueb, Bern»), die Ausgaben von 1865 und 1870 in Basel auch mit dem Heimatort.
Verglichen wird das Paar mit den Eherodeln und den Eltern der Taufen, in angeglichener Schreibung.

| Stufe | Bedingung | Zeilen |
|---|---|---:|
| sicher | beide Familiennamen, Vorname, Heimatort Trub (auch «Trueb», «Trubschachen», «Lauperswylviertel»), und Ehe- oder Taufrodel nennen die Stadt als Wohn-, Trau- oder Taufort | 12 |
| wahrscheinlich | dasselbe, ohne die Stadt im Rodel | 5 |
| möglich | beide Familiennamen und Vorname, Heimatort im Adressbuch nicht genannt; das Namenspaar ist auf beiden Seiten einmalig, höchstens 45 Jahre nach der Heirat. Oder (Telefonbuch Trub) Familienname, Vorname und Hof | 59 |

Zusammen 76 Zeilen, 76 Einheiten, 49 Personen. Das Feld `heirat` ist leer, wenn die eigene Trauung nicht bekannt ist.
Beanspruchen mehrere gleichnamige Paare eine Einheit, gilt das besser belegte; bei Gleichstand bleibt es bei «möglich».

## Grenzen

- Die Stufe «sicher» heisst: Alle Angaben passen. Von Hand geprüft ist keine Zuordnung.
- Gelesen sind die Namensregister der Eherodel 1835–1875 vollständig, die Einträge selbst, ausser
  K Trub 19, 26 und 27, nur in Proben. Paare, die nur das Register kennt, haben ein nach der Seitenzahl geschätztes Jahr.
- «Möglich» kann einen Namensvetter treffen. Bei Paaren aus dem Register ist nicht bekannt,
  welcher Teil aus Trub stammt.
- Die Verbindung ändert die Einheiten nicht. Führt eine Person zu mehreren Einheiten, etwa
  Elisabeth Siegenthaler geb. Waßmer in Aarau 1877–1884, ist das ein Hinweis, dass sie
  zusammengehören könnten.

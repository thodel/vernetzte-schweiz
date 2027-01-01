# Kirchenbücher

Tauf-, Ehe- und Sterbebücher, maschinell gelesen und nach Personen aufbereitet. Wer die Pfarrei verliess, steht teils in den
Adressbüchern von Basel, Aarau, Bern oder Lausanne. Die Seite einer solchen Einheit zeigt die Person aus den Kirchenbüchern.

| Pfarrei | Quelle | gelesen | Zeilen | Einheiten | Personen |
|---|---|---|---:|---:|---:|
| [Trub](https://thodel.github.io/trub-kirchenbuecher-data/) | Staatsarchiv Bern, K Trub 1–32 | Taufen der Auswärtigen 1842–1875 (18–20) und Ehen 1853–1875 (26, 27), sonst Proben | 77 | 77 | 50 |
| [Kallnach](https://thodel.github.io/kallnach-kirchenbuecher-data/) | Staatsarchiv Bern, K Kallnach 1–11 | ganz, 1653–1875 | 6 | 6 | 6 |
| [Luthern](https://thodel.github.io/luzern-kirchenbuecher-data/) | Staatsarchiv Luzern, FA 29/124–127 | 1781–1875; ältere Bände noch nicht | 6 | 5 | 5 |

Skript: [scripts/kirchenbuecher_link.py](../scripts/kirchenbuecher_link.py) → `links/kirchenbuecher_personen.csv`,
`data/norm/kirchenbuecher_stats.json`. Gesucht wird in den Repos der Kirchenbücher (`scripts/link_vs.py`).

## Verknüpfung

Die Adressbücher führen Verheiratete mit beiden Familiennamen («Salfinger-Weiß, Arnold,
Uhrenmacher, v. Trueb, Bern»), die Ausgaben von 1865 und 1870 in Basel auch mit dem Heimatort.
Verglichen wird das Paar mit den Eherodeln und den Eltern der Taufen, in angeglichener Schreibung.

| Stufe | Bedingung | Zeilen |
|---|---|---:|
| sicher | beide Familiennamen, Vorname, Heimatort in der Pfarrei (bei Trub auch «Trueb», «Trubschachen», «Lauperswylviertel»), und Ehe- oder Taufrodel nennen die Stadt als Wohn-, Trau- oder Taufort | 14 |
| wahrscheinlich | dasselbe, ohne die Stadt im Rodel | 7 |
| möglich | beide Familiennamen und Vorname, Heimatort im Adressbuch nicht genannt; das Namenspaar ist auf beiden Seiten einmalig, höchstens 45 Jahre nach der Heirat. Oder (Telefonbuch der Gemeinde) Familienname und Vorname, in Trub dazu der Hof | 68 |

Zusammen 89 Zeilen. Das Feld `heirat` ist leer, wenn die eigene Trauung nicht bekannt ist.
Beanspruchen mehrere gleichnamige Paare eine Einheit, gilt das besser belegte; bei Gleichstand bleibt es bei «möglich».
Dasselbe Paar, das in den Rodeln doppelt erfasst ist (Vornamen beider passen, Väter widersprechen sich nicht), zählt als eines.

## Grenzen

- Die Stufe «sicher» heisst: Alle Angaben passen. Von Hand geprüft ist keine Zuordnung.
- Luthern: Balthasar Birrer und Maria Hiltbrunner stehen mit zwei Taufen in den Büchern, die sich nicht sicher demselben
  Paar zuordnen lassen. Beide zeigen auf dieselbe Einheit.
- Trub: Gelesen sind die Namensregister der Eherodel 1835–1875 vollständig, die Einträge selbst, ausser
  K Trub 18, 19, 20, 26 und 27, nur in Proben. Paare, die nur das Register kennt, haben ein nach der Seitenzahl geschätztes Jahr.
- «Möglich» kann einen Namensvetter treffen. Bei Paaren aus dem Register ist nicht bekannt,
  welcher Teil aus Trub stammt.
- Die Verbindung ändert die Einheiten nicht. Führt eine Person zu mehreren Einheiten, etwa
  Elisabeth Siegenthaler geb. Waßmer in Aarau 1877–1884, ist das ein Hinweis, dass sie
  zusammengehören könnten.

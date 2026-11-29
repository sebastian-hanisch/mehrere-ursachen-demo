# Mehrere Ursachen: Kippt es, wie nah, wie viel? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-mehrere-ursachen-demo.streamlit.app/)**

Drittes Stück der Reihe zur Ursachenzuschreibung in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die
beiden Stücke davor fragen nach **einer** Ursache; hier stehen **zwei bis sechs** Ursachen nebeneinander (bei der Abstimmung bis zu fünfzehn Ja-Stimmen).
Dafür setzt dieses Stück etwas, das das zweite Stück gerade nicht aus Daten bekommt: **Mechanismus und Fall sind vollständig bekannt**. Verantwortungsgrad,
Shapley-Wert und der Satz über den eindeutig höchsten Grad werden hier definiert; das vierte Stück zum Projektverzug wendet sie an.

Alle Modelle sind ausgedacht. Die Demo macht keine Rechts-, Haftungs- oder Moralaussage.

## Kernfrage

Was legt die Antwort fest: Daten, Mechanismus, Rechenregel oder Auswahl? Hier liegt der Mechanismus fest; offen sind **Rechenregel** (welches Maß),
**Variablenwahl** (was im Mechanismus steht) und **Bezugsmenge** (dieser Fall oder alle Fälle). Auf der Seite wird daraus je markierter Ursache: Kippt der
Ausgang, wenn sie fehlt? Wie viele andere müssten fehlen, bis er an ihr hängt? Welcher Anteil entfällt auf sie, und in welchem Spiel? Gilt das für diesen Fall
oder für alle Fälle?

## Modell

**Flaches monotones Modell:** binäre Ursachen als Wurzeln, Ausgang Y = f(x), f monoton, keine Zwischenvariablen, alle genannten Ursachen sind eingetreten,
Gegenwert „abwesend“. Die **Kipptabelle** zählt je Ursache und je k die Mengen aus k anderen Ursachen, nach deren Wegnahme die Ursache den Ausschlag gibt.
Daraus lesen sich **But-for** (Spalte k = 0 besetzt), **Verantwortungsgrad** (1/(1 + kleinstes besetztes k)), **roher Banzhaf-Wert** (Zeilensumme durch
2^(n−1)) und **Shapley-Wert** (je Spalte c/C(n−1, k), dann das Mittel). Das Spiel dazu: v(S) = Ausgang, wenn die Ursachen in S da sind und die übrigen
abwesend.

**Verantwortungsgrad: Fassung und Gradformel gehören zusammen.** Auf HP 2001 und 2005: 1/(1 + k) mit k = kleinste Zahl der in W geänderten Variablen; auf HP
2015: 1/(|X| + |W|) (Gradformel nach Alechina/Halpern/Logan, Definition 2.2). Im flachen monotonen Modell mit lauter eingetretenen Ursachen geben alle drei
dasselbe: 1 / Größe der kleinsten **minimalen** Blockiermenge, die die Ursache enthält (0, wenn keine sie enthält). Beweise der elementaren Sätze
(Leseregel, eindeutig höchster Grad, Zeilendominanz, Mengen mit Schwelle) stehen im Expander **📐 Mathematische Formulierung** der App.

**Vorrang** braucht Zwischenvariablen: Steinwurf mit „Suzy trifft“ und „Billy trifft“ (Billy trifft nur, wenn er wirft und Suzy nicht trifft) und eine Variante
mit drei Würfen, in der A und C gemeinsam vor B treffen. **Alle Fälle:** unabhängige Ursachen mit Häufigkeiten q, „einzeln entfernt“ und „gemittelt“ über alle
Entfernungsreihenfolgen.

## Methodik

Alles wird ohne Zufall in exakten Brüchen gerechnet. Die Maße kommen aus der Kipptabelle (bei der Abstimmung in geschlossener Form), die drei
Ursachendefinitionen für die zwei Vorrang-Modelle aus einer vollständigen Suche über alle Belegungen (HP 2001 und 2005 nur für einzelne Ursachen).
Experiment 3 braucht je Geschichte 218 (zwei Würfe, beide werfen) bzw. 762 (Team-Geschichte) Modellauswertungen für Ursachensuche, But-for und Spiel in beiden
Modellen. Die Zählung über alle nicht konstanten monotonen Funktionen mit 2 bis 6 Ursachen ist eingefroren (`mur_counts.json`, Skript
`tools/mur_make_counts.py` mit `--check`, ganzzahlig und bitparallel, je nach Last rund 10 bis 40 s) und läuft nicht in der App.

Rechenzeit (Richtwert, ein Rechner, Median aus 15 Läufen, ohne Aufbau der Diagramme): die gemessenen Berechnungen der Seite unter 10 ms, der
PDF-Bericht rund 15 bis 30 ms.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen sind exakte Rechnungen, keine Stichproben. „Test“ nennt die Datei, die die Zahl nachrechnet.

### Vier Maße an kleinen Beispielen (`tests/test_claims.py`, `tests/test_swing.py`)

| Modell | But-for | Verantwortungsgrad | Shapley | Banzhaf (roh) |
|---|---|---|---|---|
| A und B | ja, ja | 1, 1 | 1/2, 1/2 | 1/2, 1/2 |
| A und (B oder C) | ja, nein, nein | 1, 1/2, 1/2 | 2/3, 1/6, 1/6 | 3/4, 1/4, 1/4 |
| Mehrheit 2 aus 3 | nein ×3 | 1/2 ×3 | 1/3 ×3 | 1/2 ×3 |
| A oder (B und C und D) | nein ×4 | 1/2 ×4 | 3/4, 1/12 ×3 | 7/8, 1/8 ×3 |

* „50, 45 und 5 Einheiten, Schaden ab 51“ ist Wertetabelle für Wertetabelle A und (B oder C) (`tests/test_swing.py`).
* **Abstimmung** (Spieler nur die Ja-Stimmen, angenommen ab 6 von 11): bei 11:0 hat jede Stimme Grad 1/6 (Summe 11/6), Shapley 1/11, rohen Banzhaf-Wert
  63/256; bei 6:5 jede Ja-Stimme Grad 1 (Summe 6), Shapley 1/6, Banzhaf 1/32; mit allen 11 Stimmen als Spielern wären es 63/256 und 1/11. Die Summe der
  Grade ist kein Anteil. Und nach HP 2015 ist bei 11:0 eine Stimme Teil einer Ursache (462 minimale Ursachen aus je 6 Stimmen).
* **Sechs Ursachen**, Y = [A und (B oder C)] oder [D und E und F]: Der Grad setzt D vor B (Grad 1/2 gegen 1/3), Shapley und Banzhaf B vor D (2/15 gegen
  1/10, 7/32 gegen 5/32).

### Wann kehren sich die Rangfolgen um? (`tests/test_counts.py`, `tests/test_claims.py`)

Alle nicht konstanten monotonen Funktionen mit n Ursachen (beschriftet, auch mit wirkungslosen Variablen, jede einmal). **Umkehr:** ein Maß setzt i vor j,
das andere j vor i. **Unterschied:** auch Gleichstand gegen Ordnung. **Ein höchster Grad:** genau eine Ursache steht beim höchsten Grad allein.

| n | Funktionen | Umkehr Grad/Shapley | Umkehr Grad/Banzhaf | Umkehr Shapley/Banzhaf | Unterschied Grad/Shapley | ein höchster Grad |
|---|---|---|---|---|---|---|
| 2 | 4 | 0 | 0 | 0 | 0 | 2 |
| 3 | 18 | 0 | 0 | 0 | 3 | 6 |
| 4 | 166 | 0 | 0 | 0 | 96 | 36 |
| 5 | 7 579 | 0 | 0 | 0 | 7 060 | 570 |
| 6 | 7 828 352 | 746 820 | 609 810 | 0 | 7 810 585 | 41 364 |

* Bis fünf Ursachen ordnet kein Maßpaar zwei Ursachen entgegengesetzt. Verschieden ordnen Grad und Shapley trotzdem: in 16,7 %, 57,8 % und 93,2 % der
  Funktionen mit 3, 4 und 5 Ursachen bewertet ein Maß zwei Ursachen gleich, die das andere trennt. Die Prozente zählen jede Funktion einmal; sie sind
  **keine Häufigkeit in Anwendungen**.
* Shapley und Banzhaf kehren sich bis 6 Ursachen in keiner Funktion um; bei 6 Ursachen gibt es zwischen Shapley und Banzhaf nur Unterschiede in
  Gleichständen (2 540 340 Funktionen). Für 7 und mehr Ursachen ist hier nichts gerechnet.
* But-for kehrt sich bis 6 Ursachen mit keinem anderen Maß um.
* Wo genau eine Ursache den höchsten Grad hat, ist er 1, und sie liegt bei Shapley und Banzhaf allein vorn (alle Zellen der letzten Spalte).
* Bei 6 Ursachen ist das kleinste Beispiel nach Zahl der minimalen hinreichenden Mengen: 3 Mengen mit zusammen 7 Einträgen. Die Funktion der Seite ist so
  eines.
* **Bei Mengen mit Schwelle** gibt es nie eine Umkehr (Tauschargument; Gegenprobe an 400 Zufallsmodellen mit 2 bis 6 Ursachen in
  `tests/test_properties.py`). Auf der Seite kreuzen sich Kippzeilen nur bei „Sechs Ursachen“, und dort ist jedes kreuzende Paar ein Umkehrpaar
  (`tests/test_swing.py`).

### Die drei Fassungen (`tests/test_oracle_mehrere_ursachen.py`)

* Flach, monoton, alle eingetreten: vollständige Suche nach HP 2001, 2005 und 2015 gleich der Leseregel an allen 727 Paaren aus nicht konstanter monotoner
  Funktion mit bis zu 4 Ursachen und Ursache. Ohne das Wort „minimal“ wäre die Leseregel in 98 dieser 727 Paare (67 Funktionen) falsch: bei den Mengen 8 und
  2 mit Schaden ab 5 bekäme B Grad 1/2 statt 0.
* **Ursachen fehlen** (2 bis 4 Ursachen, alle Fälle mit Ausgang, in denen mindestens eine Ursache fehlt): HP 2005 und 2015 folgen weiter der Leseregel (aus
  den anwesenden Ursachen); fehlende Ursachen haben dort wie nach HP 2001 Grad 0 (1 885 Tripel aus Funktion, Fall und fehlender Ursache). In 306 von 2 933
  Tripeln aus Funktion, Fall und anwesender Ursache gibt HP 2001 mehr, weil seine Kontingenz fehlende Ursachen einschalten darf: bei (A und B) oder C ohne A
  hat B nach HP 2001 Grad 1/3, nach HP 2005 und 2015 Grad 0.
* **Ohne Monotonie** (flach, HP 2005 gegen Shapley, Gegenwert = jeweils der andere Wert): mit 2 und 3 Ursachen keine Umkehr, mit 4 in 39 216 von 65 534
  nicht konstanten Funktionen in mindestens einem Fall mit f = 1 (`tests/test_claims.py`).

### Vorrang (`tests/test_claims.py`, Orakel mit eigener Quantoren-Suche)

Grad von Suzy, Billy, wenn beide werfen; Shapley über die Würfe:

| Modell | HP 2001 und 2005 | HP 2015 | Shapley über die Würfe |
|---|---|---|---|
| nur Würfe | 1/2, 1/2 | 1/2, 1/2 | 1/2, 1/2 |
| mit Treffer-Variablen | 1, 0 | 1/2, 0 | 1/2, 1/2 |

* Nach HP 2015 ändert die feinere Modellierung nur Billys Zahl. Die 1/2 mit Treffer-Variablen zählt die festgehaltene Variable „Billy trifft“ mit.
* Den Unterschied macht „Billy trifft“: Nur „Suzy trifft“ im Modell lässt beide bei 1/2, nur „Billy trifft“ gibt schon Suzy 1 und Billy 0 (HP 2005).
* Das Spiel über die Würfe ist in beiden Modellen dieselbe Funktion; Shapley und Banzhaf über die Würfe sehen den Vorrang nicht. Das gilt für dieses Spiel.
* Drei Würfe (A und C treffen gemeinsam zuerst), Grad für A, B, C nach HP 2001 und 2005: 1, 0, 1; nach HP 2015: 1/2, 0, 1/2; Shapley über die Würfe: 1/6,
  2/3, 1/6, also eine Umkehr schon mit drei Ursachen; ohne Zwischenvariablen (Y = B oder (A und C)) hat jeder Grad 1/2.

### Gesperrte Welt (`tests/test_oracle_mehrere_ursachen.py`)

Verboten ist die Welt „Suzy wirft nicht, Billy wirft, Billy trifft nicht“. Angewendet wird die Sperre auf die Welt, die aus der Änderung entsteht.

* HP 2001 und 2005: Suzy 1/2, Billy 0. Für HP 2001 ist Suzys 1/2 bei Chockler/Halpern, Beispiel 3.4, beschrieben.
* **HP 2015 (eigene Übertragung, in keiner gelesenen Quelle für 2015 definiert):** Die Sperre trifft genau die Welt, in der „Billy trifft“ auf dem Ist-Wert
  „nein“ festgehalten ist und Suzy nicht wirft, also den Zeugen, mit dem {Suzy wirft} allein Ursache war. HP 2015: Suzy 1/2, Billy 1/2, weil {Suzy wirft,
  Billy wirft} zur minimalen Ursache wird; {Suzy trifft} mit festgehaltenem „Billy trifft“ bleibt (dort wirft Suzy). Damit ginge nach HP 2015 gerade die
  Unterscheidung verloren, die die Treffer-Variablen bringen sollten. Die App rechnet diesen Fall deshalb nicht.
* **Die Lesart der Sperre zählt.** In der Suche der Demo darf W jede Teilmenge sein; Variablen außerhalb von W folgen ihren Gleichungen. Verlangt man dann
  nur, dass die gesetzte Teilbelegung zu irgendeiner zulässigen Welt ergänzbar ist, bliebe W = {Billy trifft} erlaubt: HP 2001 und 2005 gäben Suzy weiter 1,
  HP 2015 Suzy 1/2 und Billy 0. So definieren Halpern/Pearl (arXiv cs/0011012) zulässige Teilbelegungen. Muss dagegen „Billy wirft“ mit in W stehen, ergibt
  auch diese Lesart nach HP 2001 und 2005 Suzys 1/2. Die Demo wendet die Sperre auf die entstehende Welt an.

### Dieser Fall oder alle Fälle? (`tests/test_claims.py`, Orakel direkt aus P(Y nach Entfernen) und aus den Fallmitteln)

A oder (B und C), unabhängig mit q = 10 %, 60 %, 60 %, P(Y) = 53/125:

| Art des Falls mit Y | Anteil | But-for | Fall-Shapley A, B, C |
|---|---|---|---|
| A da, B und C nicht beide | 15,1 % | A | 1, 0, 0 |
| alle drei | 8,5 % | niemand | 2/3, 1/6, 1/6 |
| B und C, ohne A | 76,4 % | B und C | 0, 1/2, 1/2 |

* Über alle Fälle: einzeln entfernt 15,1 %, 76,4 %, 76,4 % (Summe 167,9 %), gemittelt 20,8 %, 39,6 %, 39,6 %. Beim Nacheinander-Entfernen liegt der Anteil
  von B je nach Reihenfolge von 0 bis 84,9 %, und 76,4 % der Fälle mit Y kommen ohne A zustande. Der Fall mit allen drei Ursachen (so wie Experiment 1 und die
  Voreinstellung von Experiment 3 rechnen: dort ist alles Genannte eingetreten) macht nur 8,5 % der Fälle mit Y aus.
* Bei q = 25 %, 60 %, 60 % widersprechen sich die zwei Maße über alle Fälle: einzeln entfernt A 30,8 % gegen B 51,9 %, gemittelt A 42,3 % gegen B 28,8 %.
* **Drei Schwellen** (unabhängige Ursachen; an allen 6 859 Rasterpunkten der Regler gegen die Aufzählung): gemittelt A vor B genau dann, wenn
  2·q_A > q_B·q_C; einzeln entfernt A vor B genau dann, wenn q_A > q_B·q_C; Summe der Einzelanteile über 100 % genau dann, wenn q_A < 1/2.
* Die beiden Gleichheiten (einzeln = Anteil but-for, gemittelt = Mittel der Fall-Shapley-Werte) gelten bei monotonem Ausgang auch bei abhängigen Ursachen; ohne
  Monotonie nicht (A ohne B). Die Brücke zu PN braucht r0 = Risiko derselben Fälle ohne die Ursache; mit P(Y | Ursache fehlt) ist sie bei abhängigen Ursachen
  im Allgemeinen falsch (`tests/test_oracle_mehrere_ursachen.py`).

## Ehrliche Grenzen

* Flach, monoton, binär, alle genannten Ursachen eingetreten, Gegenwert „abwesend“ ist die Modellklasse der Hauptansicht. Außerhalb sind die Sätze nicht
  gezeigt und teils falsch: Mit Vorrang-Variablen kann sich die Rangfolge von Grad und Shapley schon bei drei Ursachen umkehren, ohne Monotonie (HP 2005) bei
  vier; und beim Steinwurf mit Treffer-Variablen steht nach HP 2015 Suzy mit Grad 1/2 allein vorn.
* Halbe Mengen und andere Gegenwerte sind nicht gerechnet. Dass 45 und 5 gleich gelten, liegt an der Schwelle 51 (neben den 50 reicht jede von beiden allein)
  zusammen mit „ganz da oder ganz weg“; bei Schwelle 56 gelten sie nicht gleich.
* HP 2001 und 2005 nur für einzelne Ursachen. Normalität, Defaults und Vorwurf (blame) sind nicht gebaut.
* Die Prozentzahlen der Zählung hängen an der Zählweise „jede Funktion einmal“; für 7 und mehr Ursachen ist nichts gerechnet.
* Die Quellen sind nur in Auszügen gelesen (siehe unten); Halperns Buch *Actual Causality* wurde nicht gelesen. Zur Zeilendominanz und zu den Gleichheiten
  über alle Fälle ist keine Literatur gesucht; sie sind elementar und werden nicht als neu ausgegeben. Steinwurf und Abstimmung stehen in den Quellen unten.
  Anteile über 100 % und gemittelte Anteile werden ebenfalls nicht als neu ausgegeben; die Quellenliste nennt dazu keine Literatur.

## Befunde und Korrekturen

* Die Seite rechnet ohne Zufall; alle Zahlen sind exakt.
* **Neu:** HP 2015 mit gesperrter Welt (oben). Billy bekäme 1/2; ob diese Übertragung die richtige ist, bleibt offen.
* **Neu:** Wie die Sperre gelesen wird, entscheidet über Suzys Zahl nach HP 2001 und 2005 (oben).
* **Lage der Kernfragen:** direkt nach Experiment 1 und dem PDF-Download statt nach den Experimenten, wie im DEMO-PLAYBOOK (Kernfragen nach der Hauptansicht,
  vor den weiteren Abschnitten). Frage 4 nennt deshalb die Einstellung von Experiment 4 mit.
* **Kein Zufalls-Knopf und kein Zufalls-Seed:** Die Seite rechnet ohne Zufall.
* **Abstimmung:** mindestens zwei Ja-Stimmen, damit immer zwei Ursachen für Experiment 2 da sind; abgelehnte Beschlüsse bleiben ab 5 Stimmen einstellbar.
* Die Regler von Experiment 2 bis 4 stehen bei ihren Experimenten, die Seitenleiste hält Experiment 1. Presets, die nur Experiment 3 oder 4 einstellen, sagen
  das über der Hauptansicht.
* Voreinstellung Experiment 3 ist „nur Würfe“ nach HP 2015, Experiment 4 q = 50 % für alle, damit die Presets „Steinwurf“ und „Bevölkerung“ etwas ändern.
* Die [Machtindex-Demo](https://sebastianhanisch-machtindex-demo.streamlit.app/) normiert ihren Banzhaf-Wert auf Summe 1; hier steht der rohe Wert (durch
  2^(n−1) geteilt). Gemeinsam ist die Zählung, wie oft jemand den Ausschlag gibt, nicht die Banzhaf-Formel.

## Tests

**291 Tests**, Laufzeit der Suite mit `-n 4` rund 1,5 bis 4 Minuten (ein Rechner, je nach Last). `python -m pytest tests -q`.

* Kern: Handwerte (`test_swing.py`), Randfälle (`test_edge_cases.py`), Eigenschaften an Zufallsmodellen mit SplitMix64 (`test_properties.py`).
* Orakel (`test_oracle_mehrere_ursachen.py`, eigener Rechenweg in `oracle_helpers.py`): Shapley über alle Reihenfolgen, Grad über minimale Blockiermengen,
  Banzhaf durch Zählen, Birnbaum-Polynom, die Ursachendefinitionen als Quantoren über alle Teilbelegungen, Bevölkerung direkt aus P(Y nach Entfernen),
  Abstimmung gegen die Aufzählung bis 9 Stimmen, Literaturwerte.
* Zählung (`test_counts.py`): vollständig neu gerechnet; bis 5 Ursachen zusätzlich mit Brüchen, bei 6 an 1 500 Zufallsfunktionen je Funktion verglichen.
* Verdikte (`test_verdicts.py`): Die Verdiktsätze werden gelesen und gegen gesondert berechnete Größen geprüft. Haupt- und Zusatzzeilen laufen über die festen
  Modelle, die Abstimmungen sowie ein Raster und Zufallsstellungen der Mengen, die Vorrangverdikte über die Stellungen von Experiment 3. Bevölkerungs- und
  Summenverdikt und die Kernfrage 4 laufen über die 6 859 q-Punkte von A oder (B und C) und über das q-Raster der beiden Modelle mit zwei Ursachen. An
  Teilrastern laufen das Paarverdikt (jede fünfte Mengenstellung, bei Abstimmungen drei Paare) und die Kernfragen 1 bis 3 (jede siebte Mengenstellung). Das
  Zählverdikt wird gegen die eingefrorene Zählung und für 6 Ursachen zusätzlich gegen im Test ausgeschriebene Zahlen gehalten; bei Abstimmungen mit mehr als 9
  Ja-Stimmen ist der Vergleichswert eine eigene geschlossene Formel.
* README-Zahlen (`test_claims.py`), Oberfläche (`test_app.py`, `test_layout.py`, `test_hidden_widget_state.py`), Presets, PDF, Texte, Kopien, Footer,
  Laufzeit-Importe.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu (Kopie) |
| `mur_causality.py` | Strukturmodell, HP 2001, 2005, 2015 als vollständige Suche mit Zeugen; Steinwurf und Team-Geschichte |
| `mur_constants.py` | Regler-Grenzen, Standardwerte, Farben, Presets |
| `mur_counts.json` | eingefrorene Zählung (Quelle und Stand in der Datei) |
| `mur_evaluation.py` | Verdikte als reine Funktionen, Auswertung der Experimente |
| `mur_layout.py` | fester Kopf |
| `mur_models.py` | Modelle der Hauptansicht, Abstimmung in geschlossener Form |
| `mur_pdf_export.py` | PDF-Bericht zu Experiment 1 (fpdf2) |
| `mur_population.py` | alle Fälle: einzeln entfernt, gemittelt, Fallarten |
| `mur_presets.py` | Permalink, Presets, ausblendbare Regler |
| `mur_rng.py` | SplitMix64 (Kopie), nur für die Tests |
| `mur_swing.py` | Kipptabelle und vier Maße |
| `mur_texts.py` | feste Texte |
| `mur_visualization.py` | Plotly-Abbildungen und Wirkungsgraphen (DOT) |
| `tools/mur_make_counts.py` | erzeugt und prüft `mur_counts.json` |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit bzw. zusätzlich pytest |
| `tests/` | siehe oben |

## Bewusst nicht enthalten

* Kein Reiter für die strukturelle Birnbaum-Importanz (p = 1/2) und die strukturelle Barlow/Proschan-Importanz: Sie geben unter anderem Namen die Zahlen von
  rohem Banzhaf-Wert und Shapley-Wert; dazu steht ein Satz im Formel-Expander. Andere Importanzmaße sind nicht gebaut.
* Kein freier Editor für Strukturmodelle oder Gatter, keine Anteile aus Zufallsmodellen, keine Umkehr ohne Monotonie als Experiment (ein Satz bei den
  Grenzen).
* Kein Vorwurf (blame), keine Normalität, keine zulässigen Welten als Regler (ein fester Satz in Experiment 3).
* Keine Transitivität, keine Rechtsbeispiele, keine gewichteten Grad-Varianten, keine eigene Grafik der Anteile je Reihenfolge, keine Stichprobenschätzung des
  Shapley-Werts.
* Keine Links auf die anderen Stücke der Reihe: Der Footer verlinkt die Seite der Reihe.

## Quellen

Über ein Abrufwerkzeug in Auszügen gelesen, nicht im Volltext:

* Chockler, Halpern: *Responsibility and Blame: A Structural-Model Approach* (arXiv cs/0312038): Verantwortungsgrad 1/(k+1), Beispiel 3.3 (11:0 gibt 1/6,
  6:5 gibt 1), Beispiel 3.4 (Steinwurf, eingeschränkte Belegungen).
* Halpern, Pearl (arXiv cs/0011012): Bedingung AC2 in der Fassung 2005, zulässige Belegungen, der Einwand, dass die Treffer-Variablen die Antwort ins Modell
  legen können.
* Halpern (arXiv 1505.00162): Fassung 2015; nach dem Abruf ohne Gradformel.
* Alechina, Halpern, Logan (arXiv 2005.10297), Definition 2.2: Gradformel zur Fassung 2015, mit Verweis auf Halperns Buch.
* Halpern (arXiv 1412.2985), Abschnitt 5.1: Steinwurf mit eingeschränkten Welten (nur die ersten Teile des Abrufs).
* arXiv 2101.08205: strukturelle Birnbaum- und Barlow/Proschan-Importanz und ihr Bezug zu den Indizes von Banzhaf und Shapley/Shubik.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
python tools/mur_make_counts.py --check
```

Gebaut mit Streamlit, Plotly, pandas und fpdf2; die Zählung (`tools/mur_make_counts.py`) rechnet mit NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Ursachenzuschreibung: Ausfall bis Extremjahr](https://sebastianhanisch.net/konzepte-ursachenzuschreibung.html).

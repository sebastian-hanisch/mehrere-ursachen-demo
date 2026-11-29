"""Feste Texte der Seite. Die drei Formelsätze am Anfang von GRADE_WORDING gelten wörtlich auch im Stück zum Projektverzug (Wortlaut der Linie)."""

LEITFRAGE = "Was legt die Antwort fest: Daten, Mechanismus, Rechenregel oder Auswahl?"

INTRO = f"""
Hier steht ein **ausgedachter Mechanismus, den wir vollständig kennen**: Bis zu sechs Ursachen (bei der Abstimmung bis zu fünfzehn Ja-Stimmen) sind
eingetreten, und mit ihnen der Ausgang, außer Sie stellen eine zu hohe Schwelle oder eine Ablehnung ein. Wie nah ist jede Ursache am Kippen, und wie teilt man
auf? **{LEITFRAGE}** Hier liegt der Mechanismus fest; offen sind **Rechenregel**, **Variablenwahl** und **Bezugsmenge**.

Vier Maße lesen dieselbe **Kipptabelle**: **But-for**, **Verantwortungsgrad**, **Banzhaf** und **Shapley**. Weiter unten: die Experimente **1 bis 4**,
die **Kernfragen**, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""

HOW_IT_WORKS = """
1. **Modell:** Jede Ursache ist da oder fehlt. Der Ausgang folgt festen Regeln, und mehr Ursachen verhindern ihn nie (**monoton**). Alle Daten sind ausgedacht.
2. **Kipptabelle:** Für jede Ursache zählen wir, in wie vielen Lagen sie **den Ausschlag gibt**. Eine Lage heißt hier: *k* andere Ursachen sind weggenommen.
   Den Ausschlag gibt die Ursache, wenn der Ausgang mit ihr eintritt und ohne sie nicht.
3. **Vier Lesarten:** **But-for** fragt nur Spalte k = 0. Der **Verantwortungsgrad** fragt nach dem kleinsten besetzten k. **Banzhaf** zählt alle Lagen,
   **Shapley** mittelt erst je Spalte und dann über die Spalten.
"""

DRAW_NOTE = "Die Seite rechnet ohne Zufall, in exakten Brüchen."

READING_RULE = ("**Leseregel zum Grad** (flach, monoton, alle eingetreten; elementar, nicht neu): 1 / Größe der kleinsten **minimalen** Blockiermenge, die die "
                "Ursache enthält (0, wenn keine sie enthält). Eine **Blockiermenge** verhindert den Ausgang, wenn alle ihre Ursachen fehlen; **minimal** "
                "heißt: Lässt man eine davon doch eintreten, tritt der Ausgang wieder ein.")

THRESHOLD_NEVER = "**Bei Mengen mit Schwelle kann es keine Umkehr geben** (flach, monoton, alle eingetreten): Die größere Menge gibt in jeder Spalte mindestens so oft den Ausschlag."

TOP_GRADE = ("**Setzt der Grad eine einzelne Ursache allein an die Spitze, dann ist er 1:** Ohne sie tritt der Ausgang nicht ein. Gilt für flach, monoton, alle "
             "eingetreten; dann liegt sie auch bei Shapley und Banzhaf allein vorn.")

LOCKED_WORLD = ("**Zulässige Welten sind eine Wahl.** Schließt man die Welt aus, in der Billy wirft, nicht trifft und Suzy nicht wirft, bekommt Suzy auch nach den "
                "älteren Fassungen 1/2 und Billy 0 (Fassung 2001: Chockler/Halpern, Beispiel 3.4; auf erweiterten Modellen: Halpern 1412.2985, Abschnitt 5.1), "
                "wenn, wie hier, die aus der Änderung entstehende Welt zulässig sein muss. Halpern/Pearl (cs/0011012) nennen eine Teilbelegung zulässig, wenn "
                "sie sich zu einer zulässigen Belegung ergänzen lässt; in dieser Lesart kann Suzy bei 1 bleiben. Wie man diese Sperre auf HP 2015 anwendet, "
                "steht in keiner hier gelesenen Quelle; die Seite rechnet das nicht.")

MODEL_OBJECTION = ("Das Modell mit Treffer-Variablen legt den Vorrang selbst fest: Dass Billy nur trifft, wenn Suzy nicht trifft, steht in seiner Gleichung. "
                   "Halpern/Pearl nennen selbst den Einwand, die Antwort werde damit teilweise ins Modell gelegt.")

TRAP = """
**Die Falle: Die Summe stimmt, also stimmt die Aufteilung.** Werfen beide, geben die Shapley-Anteile über die Würfe zusammen 100 %, und Billy bekommt die
Hälfte, obwohl sein Stein in diesem Fall nach den Gleichungen nicht trifft (im Team-Beispiel bekommt B zwei Drittel). Die Summe ist in den Shapley-Wert
eingebaut und sagt nichts darüber, ob das gewählte Spiel die gestellte Frage abbildet. Shapley beantwortet hier die Frage des Spiels über die Würfe richtig.
"""

GAME_NOTE = ("**Spiel über die Würfe:** v(S) = Ausgang, wenn von den tatsächlichen Würfen nur die in S geschehen; die Zwischenvariablen folgen ihren Gleichungen. "
             "Beide Modelle ergeben dieselbe Eingabe-Ausgabe-Funktion, deshalb sehen Shapley und Banzhaf über die Würfe den Vorrang nicht. Mit anderen Spielern "
             "(etwa den Treffern) entstünde ein anderes Spiel.")

INDEPENDENCE = "Annahme in Experiment 4: Die Ursachen treten **unabhängig** voneinander mit der Häufigkeit q auf."

POPULATION_TEXT = """
Y heißt: der Ausgang ist eingetreten. Statt eines Falls zählen jetzt **alle Fälle**, in denen Y eintritt.

**Einzeln entfernt** ist der Anteil von P(Y), der wegfällt, wenn genau diese Ursache fehlt. **Gemittelt** ist dieser Zuwachs im Mittel über alle Reihenfolgen,
in denen man die Ursachen nacheinander entfernt. Bei monotonem Ausgang ist *einzeln entfernt* der Anteil der Fälle mit Y, in denen die Ursache but-for ist,
und *gemittelt* das Mittel der Fall-Shapley-Werte über alle Fälle mit Y (beides elementar).
"""

BRIDGE = ("**Brücke zum ersten Stück der Reihe** (PN: Wahrscheinlichkeit der Notwendigkeit): einzeln entfernt = P(Ursache da | Y) · PN, wenn f monoton "
          "ist. Weil die Ursachen hier unabhängig sind, ist PN = 1 − P(Y | Ursache fehlt) / P(Y | Ursache da).")

LIMITS = """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Mechanismus und Fall sind vollständig bekannt** | Ist der Mechanismus unbekannt, kann die Antwort daran hängen, welchen man annimmt. | das zweite Stück der Reihe |
| **Flach: keine Zwischenvariablen** | Mit Vorrang-Variablen können sich Grad und Shapley schon bei drei Ursachen umkehren (Experiment 3). | Experiment 3 |
| **Monoton: eine Ursache mehr verhindert nie** | Ohne Monotonie kann sich die Rangfolge von Grad (HP 2005) und Shapley schon bei vier Ursachen ohne Zwischenvariablen umkehren (Gegenwert dort: jeweils der andere Wert). | nicht gebaut |
| **Alle genannten Ursachen sind eingetreten** | Fehlen Ursachen, kann HP 2001 höhere Grade geben: bei (A und B) oder C ohne A hat B nach 2001 Grad 1/3, nach 2005 und 2015 Grad 0. | nicht gebaut |
| **Gegenwert „abwesend“, ganz da oder ganz weg** | Halbe Mengen oder andere Gegenwerte gibt es hier nicht. | nicht gebaut |
| **Ein Ausgang Ja oder Nein** | Verzug in Tagen braucht eine Schwelle oder eine Aufteilungsregel. | das vierte Stück der Reihe |

**Nicht auf dieser Seite:** keine Rechts-, Haftungs- oder Moralaussage. Der Verantwortungsgrad ist weder Haftungsquote noch Wahrscheinlichkeit. Vorwurf
(blame, Erwartung über das Wissen vor der Tat), Normalität und Defaults sind nicht gebaut.
"""

# Die drei Formelsätze sind wörtlich gemeinsam mit dem Stück zum Projektverzug; der Hinweis auf den Satz zum höchsten Grad steht nur hier.
GRADE_WORDING = ("Grad nach Chockler/Halpern auf HP 2001 bzw. 2005: **1/(1 + k)**, k = kleinste Zahl der in **W geänderten** Variablen. HP 2015: "
                 "**1/(|X| + |W|)**, kleinste Summe über alle Ursachen X, die die Variable enthalten; X = Ursachenmenge, W = auf den Ist-Werten "
                 "festgehaltene Variablen. Im flachen monotonen Modell mit lauter eingetretenen Ursachen: **1/(Größe der kleinsten minimalen Blockiermenge, "
                 "die die Ursache enthält; 0, wenn keine sie enthält)**. Satz über den eindeutig höchsten Grad: Er gilt für **einzelne Ursachen** in "
                 "diesem Modell (Beweis unten).")

IMPORTANCE = ("In der Zuverlässigkeitstheorie ist der rohe Banzhaf-Wert die strukturelle Birnbaum-Importanz bei p = 1/2 und der Shapley-Wert die strukturelle "
              "Barlow/Proschan-Importanz (arXiv 2101.08205; Birnbaum als Schätzer: "
              "[Monte-Carlo-Gradient](https://sebastianhanisch-monte-carlo-gradient-demo.streamlit.app/)).")

NEIGHBOURS = ("Wie der Shapley-Wert als Kostenanteil entsteht, zeigt die [Shapley-Demo](https://sebastianhanisch-shapley-demo.streamlit.app/). Wie oft ein "
              "Mitglied den Ausschlag gibt, zählt auch die [Machtindex-Demo](https://sebastianhanisch-machtindex-demo.streamlit.app/); dort ist der "
              "Banzhaf-Wert auf Summe 1 normiert, hier ist er roh (durch 2^(n−1) geteilt). Dort geht es um Macht **vor** der Abstimmung (jedes Mitglied ist "
              "Spieler), hier um ein **eingetretenes** Ergebnis, in dem nur die Ja-Stimmen Spieler sind: Bei 6:5 ist der rohe Banzhaf-Wert dann 1/32, mit "
              "allen 11 Stimmen als Spielern 63/256.")

FORMULAS_HEAD = r"""
**Lesehilfe.** Gegeben ist ein Ausgang $f(S) \in \{0, 1\}$ für jede Menge $S$ anwesender Ursachen, mit $f$ monoton und $f(\emptyset) = 0$. Gesucht sind je
Ursache vier Zahlen. Alle genannten Ursachen sind eingetreten (Menge $N$, $f(N) = 1$); eine Ursache wegnehmen heißt, sie auf abwesend zu setzen.

| Symbol | Bedeutung |
|---|---|
| $N$, $n$ | Menge der Ursachen und ihre Zahl |
| $f(S)$ | Ausgang, wenn genau die Ursachen in $S$ da sind |
| $R$ | Menge anderer Ursachen, die man wegnimmt |
| $c_i(k)$ | Kipptabelle: Zahl der Mengen $R$ mit $k$ Elementen, nach deren Wegnahme $i$ den Ausschlag gibt |
| $B$ | Blockiermenge: $f(N \setminus B) = 0$ |

**Kipptabelle und vier Maße.**
"""

FORMULAS = (
    r"""c_i(k) = \#\{R \subseteq N \setminus \{i\} : |R| = k,\; f(N \setminus R) = 1,\; f(N \setminus (R \cup \{i\})) = 0\}""",
    r"""\text{But-for}(i) = [\,c_i(0) > 0\,], \qquad \text{Grad}(i) = \frac{1}{1 + \min\{k : c_i(k) > 0\}} \quad (\text{leere Zeile: } 0)""",
    r"""\beta_i = \frac{1}{2^{n-1}} \sum_{k=0}^{n-1} c_i(k), \qquad \varphi_i = \frac{1}{n} \sum_{k=0}^{n-1} \frac{c_i(k)}{\binom{n-1}{k}}""",
)

SPIEL = (r"""**Spiel zu Shapley und Banzhaf:** $v(S) = f(S)$, die Ursachen außerhalb von $S$ sind abwesend. $\varphi$ summiert sich zu $v(N)$, der rohe Banzhaf-Wert
$\beta$ im Allgemeinen nicht. Eine minimale Blockiermenge ist eine Blockiermenge, die keine kleinere Blockiermenge enthält (bei monotonem $f$ dasselbe wie die
Leseregel oben).""")

VERSIONS_TEXT = """
**Drei Ursachendefinitionen (Halpern/Pearl), je Ursache X = x und Ausgang.** Alle verlangen: X und der Ausgang sind eingetreten (AC1), es gibt eine
Kontingenz, unter der die Änderung von X den Ausgang kippt (AC2), und X ist minimal (AC3). Der Unterschied liegt in AC2:

* **2001:** Variablen W dürfen auf andere Werte gesetzt werden (einzelne auch auf ihre Ist-Werte). Mit X auf dem Ist-Wert und W wie gesetzt muss der Ausgang
  bleiben, auch wenn beliebige Pfadvariablen außerhalb W auf ihre Ist-Werte zurückgesetzt werden.
* **2005:** dasselbe zusätzlich für jede Teilmenge von W.
* **2015:** W wird nur auf den **tatsächlichen** Werten festgehalten.

Diese drei Zeilen sind eine **Skizze** der Definitionen; die vollständige Suche über alle Belegungen steht in `mur_causality.py`. Die Gradformel zu HP 2015
stammt aus Alechina/Halpern/Logan, Definition 2.2 (dort mit Verweis auf Halperns Buch *Actual Causality*, das hier nicht gelesen wurde).

Die Ursache X darf aus mehreren Variablen bestehen. Die Suche der Demo bildet solche Mengen nur für 2015; für 2001 und 2005 rechnet sie einzelne Variablen.
"""

PROOFS = r"""
**Leseregel zum Grad (flach, monoton, alle eingetreten; elementar, mit Beweis).** Genau dann gibt $i$ nach Wegnahme von $R$ den Ausschlag,
wenn $R \cup \{i\}$ eine Blockiermenge ist, $R$ aber keine. Ist $B \ni i$ eine minimale Blockiermenge, so ist mit $R = B \setminus \{i\}$ der Ausgang da ($B$ minimal) und ohne $i$ weg. Umgekehrt: Gibt $i$ nach
Wegnahme von $R$ den Ausschlag, so enthält $R \cup \{i\}$ eine minimale Blockiermenge $B$. Läge $i$ nicht in $B$, wäre $B \subseteq R$ und wegen der
Monotonie $f(N \setminus R) = 0$, Widerspruch. Also ist das kleinste $k$ plus 1 die Größe der kleinsten minimalen Blockiermenge mit $i$. Im flachen Modell
sind die Änderungen in W die Wegnahmen, und wegen der Monotonie bleibt der Ausgang beim Zurücksetzen erhalten (2001, 2005). In HP 2015 ändert das Festhalten
auf Ist-Werten nichts; die Ursachen sind die minimalen Blockiermengen. $\square$

**Satz über den eindeutig höchsten Grad (einzelne Ursachen, flach, monoton, alle eingetreten; elementar, mit Beweis).** Sei $i$ die einzige Ursache mit dem höchsten Grad und $B$ eine
kleinste minimale Blockiermenge mit $i$. Jedes $j \in B$ liegt in derselben Menge und hat mindestens denselben Grad. Also ist $B = \{i\}$: Grad 1, $i$ ist
but-for. Dann ist $f(S) = 0$ für jede Menge ohne $i$, und jede Menge $R$, nach deren Wegnahme $j$ den Ausschlag gibt, ist auch eine für $i$: $c_i(k) \ge
c_j(k)$ in jeder Spalte. In Spalte 0 ist nur $i$ besetzt, also liegt $i$ auch bei $\varphi$ und $\beta$ allein vorn. $\square$

**Zeilendominanz.** Ist $c_i(k) \ge c_j(k)$ für alle $k$, setzt keines der vier Maße $j$ vor $i$ (But-for und Grad sehen, ob und wo eine Zeile besetzt ist;
$\varphi$ und $\beta$ sind Summen mit positiven Gewichten). Eine Umkehr braucht **kreuzende** Zeilen.

**Mengen mit Schwelle.** Ist $w_i \ge w_j$, dominiert $i$: Gibt $j$ nach Wegnahme von $R$ den Ausschlag und ist $i \notin R$, so gibt auch $i$ nach $R$ den
Ausschlag. Ist $i \in R$, so tauscht man $i$ in $R$ gegen $j$; die Zuordnung ist eineindeutig und behält die Größe.
"""

POPULATION_FORMULAS = r"""
**Alle Fälle** (flach, monoton, $f(\emptyset) = 0$; Entfernen = abwesend setzen, die übrigen Ursachen bleiben). Mit $x$ = Menge der im Fall anwesenden Ursachen
und $w(T) = \big(P(Y) - P(Y \text{ ohne } T)\big) / P(Y)$:
"""

POPULATION_FORMULA = r"""\text{einzeln}_i = w(\{i\}) = P(i \text{ ist but-for} \mid Y), \qquad \text{gemittelt}_i = E\big[\varphi_i(\text{Fall } x) \mid Y\big]"""

POPULATION_PROOF = r"""Wegen der Monotonie kann Entfernen den Ausgang nicht herbeiführen; daraus folgt die erste Gleichung. Die zweite folgt, weil $w(T)$ der
Mittelwert über die Fälle mit Y von $1 - f(x \setminus T)$ ist, das duale Spiel zum Fall-Spiel $f(S \cap x)$ denselben Shapley-Wert hat und der Shapley-Wert
linear ist. Die erste Gleichung ergibt auch: Die Summe der Einzelanteile ist die mittlere Zahl der But-for-Ursachen je Fall mit Y.

**Schwellen bei A oder (B und C) mit unabhängigen Ursachen:** gemittelt A vor B genau dann, wenn $2 q_A > q_B q_C$; einzeln entfernt A vor B genau dann, wenn
$q_A > q_B q_C$; Summe der Einzelanteile über 100 % genau dann, wenn $q_A < 1/2$. B und C haben in beiden Maßen immer denselben Wert, auch bei
$q_B \neq q_C$.
"""

SOURCES = """
**Quellen** (über ein Abrufwerkzeug in Auszügen gelesen, nicht im Volltext): Chockler, Halpern: *Responsibility and Blame* (arXiv cs/0312038; Verantwortungsgrad,
Beispiel 3.3 Abstimmung, Beispiel 3.4 Steinwurf). Halpern, Pearl: arXiv cs/0011012 (Fassung 2005, zulässige Belegungen, Einwand zum Vorrang-Modell).
Halpern: arXiv 1505.00162 (Fassung 2015). Alechina, Halpern, Logan: arXiv 2005.10297 (Definition 2.2). Halpern: arXiv 1412.2985 (zulässige Belegungen).
arXiv 2101.08205 (Importanzmaße). Steinwurf und Abstimmung stehen in den genannten Quellen. Anteile über 100 % und gemittelte Anteile werden ebenfalls nicht
als neu ausgegeben; die Liste nennt dazu keine Literatur. Die Sätze oben sind elementar und werden nicht als neu ausgegeben.
"""

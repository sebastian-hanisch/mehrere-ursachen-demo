"""Regler-Grenzen, Standardwerte, Farben und Presets. Die Seite rechnet ohne Zufall: kein Zufalls-Seed, kein Zufalls-Knopf."""

# Experiment 1: Mengen mit Schwelle
N_AMOUNTS_MIN, N_AMOUNTS_MAX, DEFAULT_N_AMOUNTS = 2, 6, 3
AMOUNT_MIN, AMOUNT_MAX = 1, 50
DEFAULT_AMOUNTS = (50, 45, 5, 1, 1, 1)
THRESHOLD_MIN, THRESHOLD_MAX, DEFAULT_THRESHOLD = 1, 300, 51
# Experiment 1: Abstimmung (ungerade Stimmenzahl; mindestens zwei Ja-Stimmen, damit immer zwei Ursachen da sind)
VOTE_TOTALS = (3, 5, 7, 9, 11, 13, 15)
DEFAULT_VOTE_TOTAL = 11
YES_MIN, DEFAULT_YES = 2, 11
CAUSE_INDEX_MAX = 14

DEFAULT_MODEL = "und_oder"
# Experiment 2
COUNT_N_MIN, COUNT_N_MAX, DEFAULT_COUNT_N = 2, 6, 6
# Experiment 3
DEFAULT_STORY, DEFAULT_FORM, DEFAULT_VERSION = "zwei", "grob", "2015"
# Experiment 4 (Häufigkeiten in Prozent)
Q_MIN, Q_MAX, Q_STEP = 5, 95, 5
DEFAULT_POP_MODEL = "a_oder_bc"
DEFAULT_Q = (50, 50, 50)

COLORS = {"butfor": "#9c755f", "grad": "#2F6B65", "shapley": "#4c78a8", "banzhaf": "#e08a2c"}

# Presets nennen nur, was vom Standard abweicht; beim Anklicken wird alles andere auf den Standard gesetzt (mur_presets.apply_preset).
PRESETS = {
    "A und (B oder C)": {},
    "50, 45 und 5 Einheiten": {"model": "mengen"},
    "Abstimmung 11:0": {"model": "abstimmung"},
    "Sechs Ursachen: Reihenfolge dreht sich": {"model": "sechs", "mark": 3, "e2_i": 1, "e2_j": 3},
    "Steinwurf": {"e3_form": "fein", "e3_version": "2005"},
    "Zwei treffen zuerst": {"e3_story": "team", "e3_form": "fein", "e3_version": "2005"},
    "Bevölkerung: B und C vorn": {"q_a": 10, "q_b": 60, "q_c": 60},
    "Bevölkerung: die Maße widersprechen sich": {"q_a": 25, "q_b": 60, "q_c": 60},
}
PRESET_HELP = {
    "A und (B oder C)": "Der Ausgang braucht A und eine von B oder C. A ist but-for, B und C nicht. Experiment 1.",
    "50, 45 und 5 Einheiten": "Drei Mengen 50, 45 und 5, Schaden ab 51: dieselbe Wertetabelle wie A und (B oder C). Experiment 1.",
    "Abstimmung 11:0": "Elf Ja-Stimmen, angenommen ab sechs. Jede Stimme hat Verantwortungsgrad 1/6. Experiment 1.",
    "Sechs Ursachen: Reihenfolge dreht sich": "Der Verantwortungsgrad setzt D vor B, Shapley und Banzhaf setzen B vor D. Experimente 1 und 2.",
    "Steinwurf": "Suzy und Billy werfen, im Modell stehen auch die Treffer. Stellt Experiment 3 ein.",
    "Zwei treffen zuerst": "A und C treffen gemeinsam vor B: Grad und Shapley ordnen verschieden. Stellt Experiment 3 ein.",
    "Bevölkerung: B und C vorn": "A selten (10 %), B und C häufig (60 %). Stellt Experiment 4 ein.",
    "Bevölkerung: die Maße widersprechen sich": "q_A = 25 %: einzeln entfernt und gemittelt nennen verschiedene Spitzen. Stellt Experiment 4 ein.",
}
# Presets, die nur ein Experiment weiter unten einstellen (Hinweis über der Hauptansicht)
PRESET_TARGET = {
    "Steinwurf": 3, "Zwei treffen zuerst": 3, "Bevölkerung: B und C vorn": 4, "Bevölkerung: die Maße widersprechen sich": 4,
}

"""Konstanten: Lager, Nachfrage, Regler, Presets, Farben. Alle Annahmen der Demo stehen hier."""

# --- Lager (fest) ------------------------------------------------------------------------------------------------------------------------
N_ARTICLES = 2000
N_RACKS = 100
BASE_SLOTS = 20                      # Fächer je Regal bei einem Platz je Artikel; bei k Plätzen sind es 20·k kleinere Fächer
FAMILY = 5                           # so viele Artikel bilden eine Familie, die zusammen bestellt wird
LINE_CUM = (0.60, 0.85, 0.95, 1.00)  # Bestellung mit 1, 2, 3, 4 Positionen (kumuliert); im Mittel 1,6
HISTORY = 50000                      # frühere Bestellungen, aus denen die Lage „nach früheren Bestellungen“ lernt

# --- Regler ------------------------------------------------------------------------------------------------------------------------------
B_VALUES = (1, 5, 10, 20, 40)        # gleichzeitig wartende Bestellungen
DEFAULT_B = 10
K_VALUES = (1, 2, 4)                 # Lagerplätze je Artikel
DEFAULT_K = 4
LAYOUTS = ("zufall", "bestseller", "verlauf")
LAYOUT_NAMES = {"zufall": "zufällig", "bestseller": "Bestseller zusammen", "verlauf": "nach früheren Bestellungen"}
DEFAULT_LAYOUT = "zufall"
S_VALUES = (0.0, 0.4, 0.8, 1.2)      # Zipf-Exponent der Beliebtheit
S_NAMES = {0.0: "gleich", 0.4: "leicht ungleich", 0.8: "deutlich ungleich", 1.2: "stark ungleich"}
DEFAULT_S = 0.8
Q_VALUES = (0.0, 0.5, 0.9)           # Wahrscheinlichkeit, dass eine weitere Position aus derselben Familie kommt
Q_NAMES = {0.0: "nie", 0.5: "manchmal", 0.9: "fast immer"}
DEFAULT_Q = 0.5
SEED_MAX, DEFAULT_SEED = 999999, 7

# --- Auswertung --------------------------------------------------------------------------------------------------------------------------
TIME_LIMIT = 5.0                     # Zeitgrenze je exakter Regalwahl in Sekunden
SEARCH_ARTICLES = 32                 # bis zu so vielen offenen Artikeln erst die eigene Suche, darüber gleich das ganzzahlige Programm
SEARCH_NODES = 2000                  # mehr Verzweigungen bekommt die eigene Suche nicht
MIN_REL = 0.03                       # kleinere Unterschiede (Anteil der Basis) gelten nicht als belastbar
CLEAR_SAVING = 0.25                  # ab dieser Ersparnis heißt es „deutlich weniger“
# Durchgänge je Zahl wartender Bestellungen. Nur davon abhängig, damit die Vergleichsbasis bei jeder Platzzahl dieselbe bleibt.
BATCHES = {1: 400, 5: 50, 10: 50, 20: 30, 40: 10}
LOAD_BATCHES = 1000                  # Durchgänge für „Die Kehrseite“ (ohne Löser, ein Platz je Artikel)
TOP_RACKS = 10                       # „die 10 gefragtesten Regale“
FULL_SHARE = 0.8                     # ab diesem Anteil aller Regale je Durchgang stößt eine Lage an ihre Grenze

# --- Zufallsströme (Zweck) ---------------------------------------------------------------------------------------------------------------
TAG_FAMILIES, TAG_LAYOUT, TAG_ORDERS, TAG_HISTORY, TAG_STOCK = 11, 33, 22, 44, 77

# --- Farben ------------------------------------------------------------------------------------------------------------------------------
COLOR_BASE = "#9aa5b1"
COLOR_CHOSEN = "#2F6B65"
COLOR_ALT = "#4c78a8"
COLOR_WARN = "#b5651d"
COLOR_IDLE = "rgba(150,150,150,0.18)"

# --- Presets: jeder Regler steht darin -------------------------------------------------------------------------------------------------
PRESETS = {
    "Standardfall": {"b": DEFAULT_B, "k": DEFAULT_K, "lage": "zufall", "s": DEFAULT_S, "q": DEFAULT_Q, "seed": DEFAULT_SEED},
    "Ruhiger Vormittag": {"b": 1, "k": 2, "lage": "zufall", "s": DEFAULT_S, "q": DEFAULT_Q, "seed": DEFAULT_SEED},
    "Hochbetrieb": {"b": 40, "k": 4, "lage": "zufall", "s": DEFAULT_S, "q": DEFAULT_Q, "seed": DEFAULT_SEED},
    "Bestseller zusammen": {"b": 20, "k": 1, "lage": "bestseller", "s": DEFAULT_S, "q": DEFAULT_Q, "seed": DEFAULT_SEED},
    "Alles gleich gefragt": {"b": 20, "k": 1, "lage": "bestseller", "s": 0.0, "q": 0.0, "seed": DEFAULT_SEED},
}
PRESET_HELP = {
    "Standardfall": "10 wartende Bestellungen, jeder Artikel an 4 Orten, zufällig eingeräumt.",
    "Ruhiger Vormittag": "Nur eine Bestellung wartet: ein Regal kann selten zwei Wünsche erfüllen.",
    "Hochbetrieb": "40 Bestellungen warten gleichzeitig am Platz.",
    "Bestseller zusammen": "Die meistgefragten Artikel liegen im selben Regal.",
    "Alles gleich gefragt": "Kein Artikel ist beliebter als ein anderer und keine Artikel werden gezielt zusammen bestellt: Bestseller zusammenzulegen bringt nichts.",
}

"""Competency list and rule constants (P04 T7). Constants only, no logic."""

DATA_DRIVEN = 'data_driven_decisions'
ADAPTABILITY = 'adaptability'
FINANCIAL = 'financial_management'
RISK_AWARENESS = 'risk_awareness'

COMPETENCIES = (DATA_DRIVEN, ADAPTABILITY, FINANCIAL, RISK_AWARENESS)

# Beta prior for every competency: Beta(1, 1), mean 0.5 (no opinion).
PRIOR_ALPHA = 1.0
PRIOR_BETA = 1.0

# Events that count as shocks. Event ids come from the scenario spec.
# shortcut: a fixed list for the one reference scenario; read a 'shock' flag from
# the spec once more scenarios exist.
SHOCK_EVENTS = frozenset({'competitor_launch', 'cash_crunch'})

OBSERVE_TICKS = 1      # a decision at tick >= this came after the learner saw results
SHIFT_WINDOW = 5       # ticks after a shock in which a change counts as a shift
EARLY_WINDOW = 1       # ticks after a shock in which a change counts as early
CASH_VAR = 'cash'
LOW_CASH = 2000        # same level the reference scenario uses for its cash_crunch event
MIN_TICKS_FOR_BURN = 5  # fewer observed ticks give no burn verdict
MAX_EVIDENCE_PER_RULE = 40  # bounds rows per rule (a log can hold 2000 decisions)

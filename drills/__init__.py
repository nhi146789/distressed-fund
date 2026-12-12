"""Modelling drills, done in real Excel and graded by the game.

Ordered as the steps reach them, because they are the tabs of one model (`drills.model`):
extraction first (3(a), the figures out of the 10-Qs), then the add-back bridge (3(a)), the
covenant test (3(c)), the forecast (4), the valuation and the waterfall (5). The number
after XL is the tab's place in that order.
"""
from drills.covenant import DRILL as COV
from drills.debt import DRILL as DEBT
from drills.ltm import DRILL as LTM
from drills.three_statement import DRILL as FIN
from drills.valuation import DRILL as VAL
from drills.waterfall import DRILL as WF

ALL = {d.key: d for d in (LTM, FIN, COV, DEBT, VAL, WF)}

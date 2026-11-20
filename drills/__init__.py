"""Modelling drills, done in real Excel and graded by the game.

Ordered the way they are worth doing. The first is extraction — getting the figures out
of the documents, which is where a real name starts — and the rest build on the numbers
once they are out.
"""
from drills.covenant import DRILL as COV
from drills.debt import DRILL as DEBT
from drills.ltm import DRILL as LTM
from drills.three_statement import DRILL as FIN
from drills.valuation import DRILL as VAL
from drills.waterfall import DRILL as WF

ALL = {d.key: d for d in (LTM, FIN, DEBT, COV, WF, VAL)}

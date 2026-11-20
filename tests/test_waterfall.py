"""The recovery waterfall must respect priority and never create or destroy value."""
import pytest

from credit.recovery import Claim, waterfall

CLAIMS = [
    Claim("Revolver (1L)", 1, 50, True),
    Claim("Term Loan B (1L)", 2, 300, True),
    Claim("Senior Unsecured Notes", 4, 250, False),
    Claim("Subordinated Notes", 5, 100, False, subordinated=True),
]


def _paid(df):
    return {r.claim: r.paid for r in df.itertuples()}


def test_value_is_conserved():
    for ev in (0, 50, 200, 400, 700, 1200):
        df = waterfall(ev, 30, CLAIMS, admin_costs=10)
        assert df["paid"].sum() == pytest.approx(max(0, ev + 30 - 10), abs=1e-6)


def test_senior_claims_are_paid_before_junior_ones():
    df = waterfall(300, 0, CLAIMS, secured_collateral_share=1.0)
    p = _paid(df)
    assert p["Revolver (1L)"] == pytest.approx(50)
    assert p["Term Loan B (1L)"] == pytest.approx(250)       # all that is left after the revolver
    assert p["Senior Unsecured Notes"] == pytest.approx(0)
    assert p["Subordinated Notes"] == pytest.approx(0)
    assert p["Equity"] == pytest.approx(0)


def test_nobody_junior_gets_paid_until_seniors_are_whole():
    for ev in range(0, 900, 25):
        df = waterfall(ev, 0, CLAIMS, secured_collateral_share=1.0).set_index("claim")
        rec = df["recovery_pct"]
        if rec["Subordinated Notes"] > 1e-9:
            assert rec["Senior Unsecured Notes"] == pytest.approx(100)
        if rec["Senior Unsecured Notes"] > 1e-9:
            assert rec["Term Loan B (1L)"] == pytest.approx(100)
        if df.loc["Equity", "paid"] > 1e-9:
            assert rec["Subordinated Notes"] == pytest.approx(100)


def test_no_claim_is_paid_more_than_it_is_owed():
    for ev in (100, 500, 5000):
        df = waterfall(ev, 0, CLAIMS)
        body = df[df["claim"] != "Equity"]
        assert (body["paid"] <= body["amount"] + 1e-9).all()


def test_equity_only_gets_the_residual():
    df = waterfall(2000, 0, CLAIMS).set_index("claim")
    assert df.loc["Equity", "paid"] == pytest.approx(2000 - 700)
    assert ((df["recovery_pct"].drop("Equity") - 100).abs() < 1e-6).all()


def test_zero_value_pays_nobody():
    df = waterfall(0, 0, CLAIMS)
    assert df["paid"].sum() == 0


def test_secured_shortfall_becomes_a_deficiency_claim():
    """With only 92% of value as collateral, the term loan is short and shares in the unsecured pool."""
    df = waterfall(300, 0, CLAIMS, secured_collateral_share=0.5).set_index("claim")
    # collateral = 150: revolver 50, term loan 100 of 300. Pool = 150 shared by TL deficiency (200) and unsecured (250)
    assert df.loc["Revolver (1L)", "paid"] == pytest.approx(50)
    assert df.loc["Term Loan B (1L)", "paid"] == pytest.approx(100 + 150 * 200 / 450)
    assert df.loc["Senior Unsecured Notes", "paid"] == pytest.approx(150 * 250 / 450)


def test_fulcrum_is_the_most_senior_impaired_claim():
    df = waterfall(450, 0, CLAIMS, secured_collateral_share=1.0)
    f = df[df["fulcrum"]]
    assert len(f) == 1
    assert f.iloc[0]["claim"] == "Senior Unsecured Notes"


def test_admin_costs_come_off_the_top():
    a = waterfall(400, 0, CLAIMS, admin_costs=0)["paid"].sum()
    b = waterfall(400, 0, CLAIMS, admin_costs=40)["paid"].sum()
    assert a - b == pytest.approx(40)

"""Bond analytics. These are checkable against known values, so they are."""
import pytest

from credit.bondmath import (Analytics, accrued_interest, analyse, breakeven_recovery,
                             modified_duration, return_to_recovery, treasury_yield,
                             yield_is_meaningful, yield_to_workout, _price_from_yield)
from situations.library import CASES, get_case


def test_a_par_bond_yields_its_coupon():
    for cpn in (0.05, 0.0725, 0.11):
        assert analyse(100.0, cpn, 60).ytm == pytest.approx(cpn, abs=1e-6)


def test_a_discount_bond_yields_more_than_its_coupon():
    a = analyse(85.0, 0.08, 48)
    assert a.ytm > 0.08


def test_a_premium_bond_yields_less_than_its_coupon():
    a = analyse(108.0, 0.08, 48)
    assert a.ytm < 0.08


def test_price_and_yield_round_trip():
    for y in (0.04, 0.09, 0.25, 0.60):
        p = _price_from_yield(y, 0.0805, 2.5)
        assert yield_to_workout(p, 0.0805, 2.5) == pytest.approx(y, abs=1e-5)


def test_accrued_matches_a_hand_calculation():
    """90 days of 8.625% on $1mm, 30/360. Bloomberg's own YAS screen shows 21,562.50."""
    assert accrued_interest(0.08625, 90) == pytest.approx(21_562.50)


def test_invoice_is_principal_plus_accrued():
    a = analyse(105.767146, 0.08625, 9, days_accrued=90)
    assert a.principal == pytest.approx(1_057_671.46, abs=1.0)
    assert a.invoice == pytest.approx(a.principal + a.accrued)


def test_defaulted_paper_trades_flat():
    a = analyse(8.0, 0.065, 0, defaulted=True)
    assert a.trades_flat
    assert a.accrued == 0.0
    assert a.invoice == a.principal
    assert "restructuring" in a.workout


def test_duration_is_positive_and_shorter_than_maturity():
    a = analyse(99.0, 0.07, 60)
    assert 0 < a.mod_duration < 5.0


def test_duration_falls_as_yield_rises():
    short = modified_duration(0.40, 0.08, 5)
    long = modified_duration(0.05, 0.08, 5)
    assert short < long


def test_dv01_scales_with_duration_and_size():
    a = analyse(99.0, 0.07, 60)
    assert a.dv01 == pytest.approx(a.mod_duration * a.principal * 0.0001)


def test_spread_is_the_yield_over_the_interpolated_curve():
    a = analyse(92.0, 0.08, 60)
    assert a.spread_bp == pytest.approx((a.ytm - treasury_yield(5.0)) * 10_000, abs=1.0)


def test_treasury_curve_interpolates_and_clamps():
    assert treasury_yield(0.1) == treasury_yield(0.5)
    assert treasury_yield(100) == treasury_yield(30)
    assert treasury_yield(2) < treasury_yield(4) < treasury_yield(5)


def test_yield_stops_being_meaningful_on_distressed_paper():
    """A loan at 61 with 13 months computes to a huge yield that nobody believes."""
    cheap = analyse(61.0, 0.0805, 13)
    assert cheap.ytm > 0.5
    assert not yield_is_meaningful(cheap)
    sound = analyse(96.0, 0.0675, 39)
    assert yield_is_meaningful(sound)


def test_return_to_recovery_arithmetic():
    r = return_to_recovery(60.0, 90.0, 12)
    assert r.multiple == pytest.approx(1.5)
    assert r.total_return == pytest.approx(0.5)
    assert r.annualised == pytest.approx(0.5, abs=1e-6)


def test_return_to_recovery_annualises_a_short_hold_upward():
    r = return_to_recovery(60.0, 90.0, 6)
    assert r.annualised > r.total_return


def test_a_loss_to_recovery_is_negative():
    r = return_to_recovery(72.0, 39.0, 18)
    assert r.total_return < 0 and r.annualised < 0


def test_breakeven_recovery_is_the_price():
    assert breakeven_recovery(63.5) == 63.5


def test_every_tranche_in_the_library_analyses_cleanly():
    from credit.bondmath import tranche_analytics
    for s in CASES:
        for t in s.tranches:
            a = tranche_analytics(t)
            assert isinstance(a, Analytics)
            assert a.principal > 0
            assert a.accrued >= 0
            if a.trades_flat:
                assert a.accrued == 0


def test_defaulted_tranches_in_the_library_are_detected_as_flat():
    from credit.bondmath import tranche_analytics
    meri = get_case("MERI")
    assert tranche_analytics(meri.tranche("MERI_1L")).trades_flat
    assert tranche_analytics(meri.tranche("MERI_UN")).trades_flat
    nrth = get_case("NRTH")
    assert not tranche_analytics(nrth.tranche("NRTH_SN")).trades_flat


def test_the_library_offers_both_a_winner_and_a_loser_to_recovery():
    """Northwind should pay you to hold it; Halcyon should not."""
    nrth = get_case("NRTH")
    t = nrth.tranche("NRTH_UN")
    good = return_to_recovery(t.ask, nrth.hidden.final_prices[t.id], nrth.hidden.weeks_to_resolution // 4)
    halc = get_case("HALC")
    h = halc.tranche("HALC_TL")
    bad = return_to_recovery(h.ask, halc.hidden.final_prices[h.id], halc.hidden.weeks_to_resolution // 4)
    assert good.total_return > 0.2
    assert bad.total_return < -0.3

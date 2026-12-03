"""Automated verification tests for GridShield-Open sizing, IEEE C57.91 thermal model, and islanding."""

import math

from gridshield_sim import GridShieldConfig, compute_brief_sizing, run_24h_heatwave_and_islanding


def test_brief_sizing_exactness() -> None:
    cfg = GridShieldConfig()
    s = compute_brief_sizing(cfg)
    fh = s["full_hogar"]
    me = s["modo_esencial"]

    assert fh["pcs_kw"] == 240.0
    assert math.isclose(fh["nominal_kwh"], 1185.2, abs_tol=0.2)
    assert math.isclose(fh["capex_usd"], 376296.0, abs_tol=50.0)

    assert me["pcs_kw"] == 60.0
    assert math.isclose(me["nominal_kwh"], 296.3, abs_tol=0.2)
    assert math.isclose(me["capex_usd"], 94074.0, abs_tol=50.0)
    assert s["capex_reduction_pct"] == 75.0


def test_thermal_relief_islanding_and_main_tie_main() -> None:
    cfg = GridShieldConfig()
    m, _ = run_24h_heatwave_and_islanding(cfg)
    hw = m["heatwave_24h"]
    isl = m["islanding"]
    mtm = m["main_tie_main_failure"]

    assert hw["baseline_peak_hotspot_c"] > 115.0, "Baseline heatwave must exceed 115 C hot-spot"
    assert hw["gridshield_peak_pct_useful"] <= 86.0, "GridShield-Open must hold transformer <= 86% useful capacity"
    assert hw["hotspot_reduction_c"] >= 15.0, "GridShield-Open must cut peak hot-spot by >= 15 C"
    assert hw["aging_reduction_pct"] >= 70.0, "GridShield-Open must reduce 24h insulation aging by >= 70%"

    assert isl["full_reserve_autonomy_h"] == 4.0
    assert isl["post_peak_shave_autonomy_h"] >= 2.0

    assert mtm["neighbor_overload_pct"] > 180.0, "Main-tie-main heatwave transfer must overload neighbor >180%"


if __name__ == "__main__":
    test_brief_sizing_exactness()
    test_thermal_relief_islanding_and_main_tie_main()
    print("ALL GRIDSHIELD TESTS PASSED")

import math
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import core


def test_material_search_and_format():
    water = core.search_materials("water")
    assert len(water) == 1 and water[0].density == 998
    assert core.search_materials("", "Metal")
    text = core.format_material_for_comsol(water[0])
    assert "rho = 998[kg/m^3]" in text and "mu = 0.001002[Pa*s]" in text


def test_unit_conversions():
    assert core.convert_unit(50, "Heat flux", "W/cm^2", "W/m^2") == 500_000
    assert core.convert_unit(1, "Length", "inch", "mm") == pytest.approx(25.4)
    assert core.convert_unit(60, "Flow rate", "mL/min", "L/min") == pytest.approx(0.06)
    assert core.convert_unit(2.45, "Frequency", "GHz", "MHz") == pytest.approx(2450)
    with pytest.raises(ValueError):
        core.convert_unit(1, "Length", "furlong", "m")


def test_dimensionless_water_microchannel():
    re = core.reynolds(998, 0.5, 0.001, 0.001002)
    assert re == pytest.approx(498, rel=0.01)
    pr = core.prandtl(0.001002, 4182, 0.598)
    assert pr == pytest.approx(7.0, rel=0.02)
    nu, note = core.nusselt_estimate(re, pr)
    assert nu == 3.66 and "Laminar" in note
    notes = core.interpret_dimensionless(re=re, pr=pr, bi=0.05)
    assert any("laminar" in n for n in notes)
    assert any("lumped" in n for n in notes)
    with pytest.raises(ValueError):
        core.reynolds(998, 0, 0.001, 0.001)


def test_mesh_estimate():
    est = core.mesh_estimate(domain_size=10, feature_size=0.5, elements_per_feature=5)
    assert est.max_element_size == pytest.approx(0.1)
    assert est.elements_2d == pytest.approx(100 ** 2)
    wave = core.mesh_estimate(10, 5, 5, wavelength=0.6, elements_per_wavelength=6)
    assert wave.max_element_size == pytest.approx(0.1)  # wavelength controls


def test_sweep_planner():
    assert core.sweep_values(0.1, 0.5, 0.1) == [0.1, 0.2, 0.3, 0.4, 0.5]
    assert core.parse_value_list("1, 2;3 4") == [1, 2, 3, 4]
    text = core.sweep_table_text("U_in", [0.1, 0.2], "m/s")
    assert "0.1 0.2" in text and "U_in" in text
    assert core.sweep_csv("U_in", [0.1]).splitlines()[0] == "case,U_in"
    with pytest.raises(ValueError):
        core.sweep_values(0, 1, -0.1)


def test_csv_loading_with_comsol_comments():
    data = core.load_csv_text("% COMSOL export\n% model\nU_in,T_max\n0.1,340\n0.2,bad\n0.3,320\n")
    assert data.columns == ["U_in", "T_max"]
    xs, ys = data.xy_pairs("U_in", "T_max")
    assert xs == [0.1, 0.3] and ys == [340, 320]
    with pytest.raises(ValueError):
        core.load_csv_text("% only comments\n")


def test_plot_to_png(tmp_path):
    out = tmp_path / "plot.png"
    core.plot_xy_to_png([0.1, 0.2, 0.3], [340, 330, 320], "U_in", "T_max", "Test", str(out))
    assert out.exists() and out.stat().st_size > 1000


def test_java_snippets():
    code = core.java_snippet("Parameter sweep loop", param="U_in", values="0.1, 0.2")
    assert 'model.param().set("U_in", sweepValues[i])' in code
    assert '"0.1", "0.2"' in code
    assert "SimpleDateFormat" in core.java_snippet("Save model with timestamp")
    with pytest.raises(ValueError):
        core.java_snippet("nope")


def test_smoke():
    s = core.smoke_test()
    assert s["heat_flux_W_m2"] == 500_000
    assert s["sweep"] == [0.1, 0.2, 0.3, 0.4, 0.5]
    assert math.isclose(s["prandtl"], 7.0, rel_tol=0.02)

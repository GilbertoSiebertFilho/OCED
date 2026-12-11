# -*- coding: utf-8 -*-
"""CR-2 of the 0.4.8 audit: the as-applied 3-sigma (engine/clean/applied3s.py) groups by product when the file's
product column names more than one product, on synthetic data only (made-up products and rates). Seed and
fertilizer logged in one rate column are two populations; cleaned together, mean +/- 3 SD of the mix keeps the
errors of both.

    python -m pytest -q tests/test_audit_048_applied_groups.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
import pyogrio
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.clean import applied3s as a3  # noqa: E402


def _layer(folder, products, machines=None, n=600, seed=3, empty_product=0):
    """A point layer: n readings per product at a made-up mean rate (SD 4), 20 readings of each set to the same
    planted error (+10 SD above the first product, -10 SD below the second)."""
    import geopandas as gpd
    from shapely.geometry import Point
    rng = np.random.default_rng(seed)
    frames = []
    for k, (name, mean) in enumerate(products):
        r = rng.normal(mean, 4.0, n)
        r[:20] = 140.0                                         # the planted error, inside the mix's spread
        d = pd.DataFrame({"Product": name, "Rt_Apd_Ms_": r, "Speed_mph_": rng.normal(5.0, 0.2, n),
                          "x": rng.uniform(0, 300, n), "y": rng.uniform(0, 300, n) + 400 * k})
        if machines:
            d["Machine"] = [machines[i % len(machines)] for i in range(n)]
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    if empty_product:
        df.loc[df.index[-empty_product:], "Product"] = ""
    lon = -114.0 + df.pop("x") / 69_000.0
    lat = 51.8 + df.pop("y") / 111_320.0
    g = gpd.GeoDataFrame(df, geometry=[Point(a, b) for a, b in zip(lon, lat)], crs=4326)
    os.makedirs(folder, exist_ok=True)
    shp = os.path.join(folder, "applied.shp")
    g.to_file(shp, engine="pyogrio")
    return shp


def _planted_kept(R):
    fl = pyogrio.read_dataframe(R["files"]["flagged_shp"], read_geometry=False)
    bad = np.isclose(fl["Rt_Apd_Ms_"].to_numpy(float), 140.0)
    return int((fl.loc[bad, "Keep"] == 1).sum()), int(bad.sum())


def test_two_products_in_one_rate_column_are_cleaned_apart(tmp_path):
    shp = _layer(str(tmp_path / "d"), [("Synthetic seed", 100.0), ("Synthetic 46-0-0", 180.0)])
    R = a3.run(shp, str(tmp_path / "o"), {}, tag="two", log=lambda m: None)
    assert R["grouping"]["mode"] == "product" and R["grouping"]["groups"] == ["Synthetic seed", "Synthetic 46-0-0"]
    assert R["grouping"]["rule"] == "per product (Product)"
    kept, planted = _planted_kept(R)
    assert planted == 40 and kept == 0                         # every planted error removed in its own product
    lims = {r["group"]: (r["lo"], r["hi"]) for r in R["steps"] if r["step"] == "S3a"}
    assert lims["Synthetic seed"][1] < 140.0 < lims["Synthetic 46-0-0"][0]
    assert any("2 products in Product" in n and "own population" in n for n in R["notes"])
    # one group asked for: the mix as before, the planted errors kept (what the audit showed)
    R1 = a3.run(shp, str(tmp_path / "o1"), {"group_by": "none"}, tag="one", log=lambda m: None)
    assert R1["grouping"]["mode"] == "none" and _planted_kept(R1)[0] == 40
    assert not any("own population" in n for n in R1["notes"])


def test_products_and_machines_together_and_a_reading_without_product(tmp_path):
    shp = _layer(str(tmp_path / "d"), [("Synthetic seed", 100.0), ("Synthetic 46-0-0", 180.0)],
                 machines=["DRILL-1", "DRILL-2"], empty_product=10)
    R = a3.run(shp, str(tmp_path / "o"), {}, tag="pm", log=lambda m: None)
    assert R["grouping"]["mode"] == "product_machine"
    assert R["grouping"]["rule"] == "per product (Product) and machine (Machine)"
    assert set(R["grouping"]["groups"]) == {"Synthetic seed / DRILL-1", "Synthetic seed / DRILL-2",
                                            "Synthetic 46-0-0 / DRILL-1", "Synthetic 46-0-0 / DRILL-2",
                                            f"{a3.NO_PRODUCT} / DRILL-1", f"{a3.NO_PRODUCT} / DRILL-2"}
    assert _planted_kept(R)[0] == 0
    Rp = a3.run(shp, str(tmp_path / "op"), {"group_by": "product"}, tag="p", log=lambda m: None)
    assert Rp["grouping"]["mode"] == "product" and a3.NO_PRODUCT in Rp["grouping"]["groups"]
    Rm = a3.run(shp, str(tmp_path / "om"), {"group_by": "machine"}, tag="m", log=lambda m: None)
    assert Rm["grouping"]["mode"] == "machine" and Rm["grouping"]["groups"] == ["DRILL-1", "DRILL-2"]


def test_one_product_keeps_the_grouping_it_had(tmp_path):
    """A file of one product (with or without machines) is grouped as before: per machine, else the field."""
    one = _layer(str(tmp_path / "a"), [("Synthetic seed", 100.0)])
    R = a3.run(one, str(tmp_path / "oa"), {}, tag="a", log=lambda m: None)
    assert R["grouping"]["mode"] == "none" and R["grouping"]["rule"] == "one group for the field"
    two_m = _layer(str(tmp_path / "b"), [("Synthetic seed", 100.0)], machines=["DRILL-1", "DRILL-2"])
    R2 = a3.run(two_m, str(tmp_path / "ob"), {}, tag="b", log=lambda m: None)
    assert R2["grouping"]["mode"] == "machine" and R2["grouping"]["rule"] == "per machine (Machine)"
    assert not R["notes"] and not R2["notes"]
    with pytest.raises(ValueError, match="group_by must be one of auto, product, dataset, machine, none"):
        a3.merge_settings({"group_by": "crop"})

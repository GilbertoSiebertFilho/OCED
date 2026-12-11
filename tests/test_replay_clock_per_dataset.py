# -*- coding: utf-8 -*-
"""The replay's clock decided per dataset and machine (engine/replay.reading_times, 0.4.6), on synthetic data only
(every name, time and position is made up).

Before 0.4.6 the Time column was the clock only when 99 % of the file's readings had a time of day, the dataset names'
start times only when EVERY dataset name had one, and else the whole file played in the file order: one dataset
without a start time in its name (a point export whose Time holds the date only) sent every dataset to the file order,
and a merged file where one machine had real times and another only dates lost the clock of both. Now each dataset
keeps what it has: its own times, else its name's start time plus the durations, else it is played after the end of
the timed datasets that start on its date (taken whole, even when they run past midnight), in file order, never while
a timed dataset plays (one that starts on a later date included); the player's note and the line under the replay
say which datasets have a reconstructed order. Cases: all on the clock, a clock and a date-only machine, start times
in some dataset names only, no time at all.

    python -m pytest -q tests/test_replay_clock_per_dataset.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import replay as rp  # noqa: E402
from engine.clean import yield_clean  # noqa: E402
from tests.synthetic import WIDTH_FT, _lonlat  # noqa: E402

DAY = pd.Timestamp("2026-09-14")


def _harvest(spec: list, time_col: bool = True) -> pd.DataFrame:
    """A made-up harvest: one block of east-west passes per entry of spec {"name": dataset name, "machine", "start":
    the block's real start (Timestamp), "time": "clock" (Time with the time of day) or "date" (the date only),
    "passes", "y0" (m)}, the blocks in the order of spec (the file order). One reading a second, 25 s turns; column
    "t" holds each reading's real time (for the checks only, not a column the replay reads)."""
    rows = []
    for b in spec:
        t = b["start"]
        for p in range(b.get("passes", 2)):
            for i in range(40):
                x = 2.0 * i if p % 2 == 0 else 78.0 - 2.0 * i
                rows.append({"Dataset": b["name"], "Machine": b["machine"], "x": x,
                             "y": b.get("y0", 0.0) + 9.0 * p, "t": t, "kind": b["time"]})
                t = t + pd.Timedelta(seconds=1)
            t = t + pd.Timedelta(seconds=25)
    df = pd.DataFrame(rows)
    if time_col:
        df["Time"] = [w.strftime("%Y-%m-%d %H:%M:%S") if k == "clock" else w.strftime("%Y-%m-%d")
                      for w, k in zip(df["t"], df["kind"])]
    df["Duration_s"] = 1.0
    df["Speed_mph_"] = 4.47
    df["Distance_f"] = 2.0 / 0.3048
    df["Swth_Wdth_"] = WIDTH_FT
    df["Moisture__"] = 13.0
    df["Yld_Vol_Dr"] = 60.0 + 5.0 * np.sin(df["x"].to_numpy() / 10.0)
    df["Obj__Id"] = np.arange(1, len(df) + 1)
    return df


def _times(df: pd.DataFrame):
    cols = [c for c in df.columns if c not in ("x", "y", "t", "kind")]
    g = df[cols]
    secs, basis, how = rp._reading_times(g, yield_clean.detect_columns(list(g.columns)))
    assert np.allclose(rp.reading_times(g, yield_clean.detect_columns(list(g.columns)))[0], secs, equal_nan=True)
    return secs, basis, how


def _epoch(ts) -> np.ndarray:
    """Seconds of a naive clock written as UTC (the replay's 'as written' clock)."""
    return (pd.to_datetime(pd.Series(ts)).astype("datetime64[ns]").astype("int64").to_numpy() / 1e9)


def _write(df: pd.DataFrame, path: str) -> str:
    import geopandas as gpd
    lon, lat = _lonlat(df["x"].to_numpy(), df["y"].to_numpy())
    cols = [c for c in df.columns if c not in ("x", "y", "t", "kind")]
    gpd.GeoDataFrame(df[cols].copy(), geometry=gpd.points_from_xy(lon, lat), crs="EPSG:4326").to_file(
        path, engine="pyogrio")
    return path


# ------------------------------------------------------------------------------------------------ all on the clock
def test_all_datasets_on_their_clock():
    """Every dataset with its time of day: one clock for all (kind 'clock', as before 0.4.6), each reading its own
    time, two machines working at the same time shown together, no reconstructed order."""
    spec = [{"name": "Task 1", "machine": "M-A", "start": DAY + pd.Timedelta(hours=13), "time": "clock"},
            {"name": "Task 2", "machine": "M-B", "start": DAY + pd.Timedelta(hours=13), "time": "clock", "y0": 40.0}]
    df = _harvest(spec)
    secs, basis, how = _times(df)
    assert basis["kind"] == "clock" and "datasets" not in basis
    assert np.allclose(secs, _epoch(df["t"]))
    assert (how == rp.HOW_CLOCK).all()
    assert rp.order_text(basis) == ""


# ------------------------------------------------------------------------------------------------ mixed
def test_one_machine_on_the_clock_one_with_dates_only():
    """A merged file: machine M-A with real times, M-B with the date only (no stamp in its dataset name). M-A keeps its
    own times; M-B is placed after M-A's last reading of that date (RECON_GAP_S later), its readings one after another
    by their durations in file order, and the basis says M-B's order is reconstructed."""
    spec = [{"name": "Load", "machine": "M-B", "start": DAY + pd.Timedelta(hours=9), "time": "date", "y0": 40.0},
            {"name": "Load", "machine": "M-A", "start": DAY + pd.Timedelta(hours=13), "time": "clock"}]
    df = _harvest(spec)
    secs, basis, how = _times(df)
    assert basis["kind"] == "mixed"
    a = (df["Machine"] == "M-A").to_numpy()
    b = ~a
    assert np.allclose(secs[a], _epoch(df["t"][a]))                    # the clock where the file has it
    assert (how[a] == rp.HOW_CLOCK).all() and (how[b] == rp.HOW_PLACED).all()
    end_a = secs[a].max() + 1.0
    assert secs[b][0] == pytest.approx(end_a + rp.RECON_GAP_S)        # after the timed datasets of its date
    assert np.allclose(np.diff(secs[b]), 1.0)                         # file order, each reading its duration
    ds = {d["name"]: d for d in basis["datasets"]}
    assert ds["Load (machine M-A)"]["how"] == "clock" and ds["Load (machine M-B)"]["how"] == "placed"
    assert ds["Load (machine M-B)"]["date"] == "2026-09-14" and ds["Load (machine M-B)"]["n"] == int(b.sum())
    assert "'Load (machine M-B)'" in basis["note"] and "reconstructed" in basis["note"]
    assert "as the monitor logged them" in basis["note"]
    assert "reconstructed" in basis["zone"]
    line = rp.order_text(basis)
    assert "1 of 2 datasets" in line and "'Load (machine M-B)'" in line and "'Load (machine M-A)'" in line
    # the file has a time of day (machine M-A's): the line says the reconstructed datasets have none, not the file
    assert "no time of day in these datasets" in line and "in the file" not in line


def test_placed_after_a_timed_dataset_that_runs_past_midnight():
    """A stamped dataset starts late in the evening and plays past midnight; a dataset with the date only and no stamp
    of that date is placed after the END of that dataset (taken whole), not at the midnight that cut it. Another of
    the next date, when no timed dataset starts on that date, is not placed inside it either."""
    late = DAY + pd.Timedelta(hours=23, minutes=58)
    spec = [{"name": "Harvest 26/09/14-23:58:00", "machine": "", "start": late, "time": "date", "passes": 6},
            {"name": "Harvest (Synthetic Monitor)", "machine": "", "start": DAY + pd.Timedelta(hours=9),
             "time": "date", "y0": 80.0},
            {"name": "Harvest (Other Monitor)", "machine": "", "start": DAY + pd.Timedelta(days=1, hours=9),
             "time": "date", "y0": 120.0}]
    df = _harvest(spec).drop(columns=["Machine"])
    secs, basis, how = _times(df)
    assert basis["kind"] == "mixed"
    names = df["Dataset"].to_numpy()
    st_ = names == "Harvest 26/09/14-23:58:00"
    end = secs[st_].max() + 1.0
    assert end > _epoch([DAY + pd.Timedelta(days=1)])[0]               # the stamped dataset runs past midnight
    one = names == "Harvest (Synthetic Monitor)"
    two = names == "Harvest (Other Monitor)"
    assert secs[one][0] == pytest.approx(end + rp.RECON_GAP_S)         # after its end, not at midnight
    assert secs[two][0] == pytest.approx(secs[one].max() + 1.0 + rp.RECON_GAP_S)
    ds = {d["name"]: d for d in basis["datasets"]}
    assert ds["Harvest (Other Monitor)"]["date"] == "2026-09-15"
    # no reading of a placed dataset plays while the stamped one is playing
    assert not ((secs[one | two] >= secs[st_].min()) & (secs[one | two] < end)).any()


def test_placed_chain_never_plays_over_a_timed_dataset_of_the_next_date():
    """Two date-only datasets without a stamp, both of date D, chained after a stamped dataset of D; their chain is long
    enough to run into a stamped dataset that starts on D+1 (a later date, so the 'start on or before its date' rule
    never looks at it). One combine: its readings are sorted by time, so an overlap would make it alternate between
    the two datasets. The second placed dataset starts RECON_GAP_S after the D+1 dataset ends, and no placed reading
    plays while any timed dataset does."""
    spec = [{"name": "Harvest 26/09/14-22:00:00", "machine": "", "start": DAY + pd.Timedelta(hours=22),
             "time": "date"},
            {"name": "Harvest 26/09/15-00:30:00", "machine": "", "start": DAY + pd.Timedelta(days=1, minutes=30),
             "time": "date", "y0": 40.0},
            {"name": "Harvest (Synthetic Monitor)", "machine": "", "start": DAY + pd.Timedelta(hours=9),
             "time": "date", "y0": 80.0, "passes": 200},
            {"name": "Harvest (Other Monitor)", "machine": "", "start": DAY + pd.Timedelta(hours=10),
             "time": "date", "y0": 120.0, "passes": 30}]
    df = _harvest(spec).drop(columns=["Machine"])
    secs, basis, how = _times(df)
    assert basis["kind"] == "mixed"
    names = df["Dataset"].to_numpy()
    st1 = names == "Harvest 26/09/14-22:00:00"
    st2 = names == "Harvest 26/09/15-00:30:00"
    one = names == "Harvest (Synthetic Monitor)"
    two = names == "Harvest (Other Monitor)"
    ds = {d["name"]: d for d in basis["datasets"]}
    assert ds["Harvest (Synthetic Monitor)"]["date"] == ds["Harvest (Other Monitor)"]["date"] == "2026-09-14"
    end1 = secs[st1].max() + 1.0
    assert secs[one][0] == pytest.approx(end1 + rp.RECON_GAP_S)        # after the stamped dataset of its date
    s2, end2 = secs[st2].min(), secs[st2].max() + 1.0
    assert s2 == pytest.approx(_epoch([DAY + pd.Timedelta(days=1, minutes=30)])[0])   # the next date's stamp
    # chained right after the first, the second placed dataset would play over the next date's stamped dataset
    naive = secs[one].max() + 1.0 + rp.RECON_GAP_S
    span = secs[two].max() + 1.0 - secs[two].min()
    assert naive < end2 and naive + span > s2
    assert secs[two][0] == pytest.approx(end2 + rp.RECON_GAP_S)        # after it ends, not inside it
    assert np.allclose(np.diff(secs[two]), 1.0)                        # file order, each reading its duration
    for p_ in (one, two):                                              # no placed reading during a timed dataset
        for t_ in (st1, st2):
            lo, hi = secs[t_].min(), secs[t_].max() + 1.0
            assert not ((secs[p_] + 1.0 > lo) & (secs[p_] < hi)).any()
    # one combine played in time order: each dataset is one run, never alternating with another
    order = names[np.argsort(secs, kind="stable")]
    runs = [order[0]] + [b for a, b in zip(order[:-1], order[1:]) if a != b]
    assert runs == ["Harvest 26/09/14-22:00:00", "Harvest (Synthetic Monitor)", "Harvest 26/09/15-00:30:00",
                    "Harvest (Other Monitor)"]


def test_stamps_on_some_datasets_only():
    """A point export whose Time holds the date only: three dataset names carry their start time (the file order is not
    their time order), one has none. Before 0.4.6 the whole file played in the file order; now the stamped datasets
    start at their names' times and the one without is played after them (its date), in file order."""
    d = "26/09/14-"
    spec = [{"name": f"Harvest {d}15:00:00", "machine": "", "start": DAY + pd.Timedelta(hours=15), "time": "date"},
            {"name": "Harvest (Synthetic Monitor)", "machine": "", "start": DAY + pd.Timedelta(hours=11),
             "time": "date", "y0": 40.0},
            {"name": f"Harvest {d}10:00:00", "machine": "", "start": DAY + pd.Timedelta(hours=10), "time": "date",
             "y0": 80.0},
            {"name": f"Harvest {d}12:30:00", "machine": "", "start": DAY + pd.Timedelta(hours=12, minutes=30),
             "time": "date", "y0": 120.0}]
    df = _harvest(spec)
    df = df.drop(columns=["Machine"])
    secs, basis, how = _times(df)
    assert basis["kind"] == "mixed"
    names = df["Dataset"].to_numpy()
    for b in spec:
        idx = np.flatnonzero(names == b["name"])
        if "/" in b["name"]:
            s0 = _epoch([b["start"]])[0]
            assert secs[idx][0] == pytest.approx(s0)                   # the name's start time
            assert np.allclose(np.diff(secs[idx]), 1.0)                # then the durations, file order
            assert (how[idx] == rp.HOW_NAME).all()
    u = np.flatnonzero(names == "Harvest (Synthetic Monitor)")
    stamped = np.flatnonzero(names != "Harvest (Synthetic Monitor)")
    assert (how[u] == rp.HOW_PLACED).all()
    assert secs[u][0] == pytest.approx(secs[stamped].max() + 1.0 + rp.RECON_GAP_S)
    # the play order: 10:00, 12:30, 15:00, then the dataset without a start time (not the file order)
    first = {nm: secs[names == nm].min() for nm in pd.unique(names)}
    assert sorted(first, key=first.get) == [f"Harvest {d}10:00:00", f"Harvest {d}12:30:00", f"Harvest {d}15:00:00",
                                            "Harvest (Synthetic Monitor)"]
    assert "'Harvest (Synthetic Monitor)'" in basis["note"] and "start time in the dataset name" in basis["note"]
    assert "3 datasets" in basis["note"] and "1 dataset," in basis["note"]
    assert "4 of 4 datasets" in rp.order_text(basis)


def test_unstamped_without_a_date_goes_last_in_file_order():
    """No Time column at all: the stamped datasets start at their names' times; two datasets without a stamp have no
    date either and play at the end, one after the other in file order."""
    spec = [{"name": "Field run B", "machine": "", "start": DAY, "time": "date"},
            {"name": "Run 26/09/14-08:00:00", "machine": "", "start": DAY + pd.Timedelta(hours=8), "time": "date"},
            {"name": "Field run A", "machine": "", "start": DAY, "time": "date", "y0": 40.0}]
    df = _harvest(spec, time_col=False).drop(columns=["Machine"])
    secs, basis, how = _times(df)
    names = df["Dataset"].to_numpy()
    st_ = names == "Run 26/09/14-08:00:00"
    b_, a_ = names == "Field run B", names == "Field run A"
    assert basis["kind"] == "mixed"
    assert secs[b_][0] == pytest.approx(secs[st_].max() + 1.0 + rp.RECON_GAP_S)
    assert secs[a_][0] == pytest.approx(secs[b_].max() + 1.0 + rp.RECON_GAP_S)   # file order: B before A
    assert all(d["date"] is None for d in basis["datasets"] if d["how"] == "placed")


def test_a_date_with_no_timed_reading_plays_at_its_own_date():
    """A date-only dataset of a day with no timed reading is placed on its own date (its clock times are not the
    logged ones, and the note says so), not after the timed datasets of another day."""
    spec = [{"name": "Day one", "machine": "M-A", "start": DAY + pd.Timedelta(hours=14), "time": "clock"},
            {"name": "Day two", "machine": "M-B", "start": DAY + pd.Timedelta(days=1, hours=10), "time": "date"}]
    df = _harvest(spec)
    secs, basis, how = _times(df)
    two = (df["Dataset"] == "Day two").to_numpy()
    assert basis["kind"] == "mixed"
    assert secs[two][0] == pytest.approx(_epoch([DAY + pd.Timedelta(days=1)])[0])
    assert "clock times are not logged" in basis["note"]


# ------------------------------------------------------------------------------------------------ none
def test_no_time_and_no_stamps_play_in_file_order():
    """No time of day and no start time in any dataset name: the file order for all, as before 0.4.6 (kind 'order'),
    with a date-only Time column or none."""
    spec = [{"name": "Task 2", "machine": "M-B", "start": DAY + pd.Timedelta(hours=15), "time": "date"},
            {"name": "Task 1", "machine": "M-A", "start": DAY + pd.Timedelta(hours=9), "time": "date", "y0": 40.0}]
    for time_col in (True, False):
        df = _harvest(spec, time_col=time_col)
        secs, basis, how = _times(df)
        assert basis["kind"] == "order" and "datasets" not in basis
        assert np.allclose(secs, np.arange(len(df), dtype=float))
        assert (how == rp.HOW_ORDER).all()
        assert "whole file" in rp.order_text(basis)


def test_every_name_stamped_keeps_the_dataset_clock():
    """Every dataset name with a start time and no time of day: kind 'dataset', as before 0.4.6."""
    spec = [{"name": "A 26/09/14-15:00:00", "machine": "M-A", "start": DAY + pd.Timedelta(hours=15), "time": "date"},
            {"name": "B 26/09/14-09:00:00", "machine": "M-B", "start": DAY + pd.Timedelta(hours=9), "time": "date",
             "y0": 40.0}]
    df = _harvest(spec)
    secs, basis, how = _times(df)
    assert basis["kind"] == "dataset" and (how == rp.HOW_NAME).all()
    b = (df["Machine"] == "M-B").to_numpy()
    assert secs[b][0] == pytest.approx(_epoch([DAY + pd.Timedelta(hours=9)])[0])
    assert "every dataset" in rp.order_text(basis)


# ------------------------------------------------------------------------------------------------ the player
def test_payload_and_html_say_which_datasets_are_reconstructed(tmp_path):
    """The replay of a merged file: the clock combine plays on its times and may get estimated turns, the date-only
    combine plays after it with none; the payload's note and the HTML file name the reconstructed dataset."""
    spec = [{"name": "Load", "machine": "M-A", "start": DAY + pd.Timedelta(hours=13), "time": "clock"},
            {"name": "Load", "machine": "M-B", "start": DAY + pd.Timedelta(hours=9), "time": "date", "y0": 40.0}]
    df = _harvest(spec)
    shp = _write(df, str(tmp_path / "merged.shp"))
    P = rp.replay_payload(shp)
    assert P["basis"]["kind"] == "mixed"
    assert [C["id"] for C in P["combines"]] == ["M-A", "M-B"]          # M-A first: the clock, then the placed one
    ca, cb = P["combines"]
    assert cb["t0"] >= ca["t1"] + rp.RECON_GAP_S - 0.11
    assert "est" not in cb                                            # no estimated turn on a reconstructed order
    assert "est" in ca and ca["est"]["n"] >= 1                        # the clock combine's turns are estimated
    assert "no estimated turn" in P["est_turns"]["note"] and "combines on their own clock do" in P["est_turns"]["note"]
    html = rp.replay_html(P)
    assert "Load (machine M-B)" in html and "order of some is reconstructed" in html


def test_est_turn_note_when_no_combine_has_a_clock(tmp_path):
    """One combine, its datasets stamped in their names or not at all (no time of day anywhere): no combine has a
    clock, so the note says no turn is estimated and does not speak of 'the others'."""
    d = "26/09/14-"
    spec = [{"name": f"Harvest {d}10:00:00", "machine": "", "start": DAY + pd.Timedelta(hours=10), "time": "date"},
            {"name": "Harvest (Synthetic Monitor)", "machine": "", "start": DAY + pd.Timedelta(hours=12),
             "time": "date", "y0": 40.0}]
    df = _harvest(spec).drop(columns=["Machine"])
    P = rp.replay_payload(_write(df, str(tmp_path / "one.shp")))
    assert P["basis"]["kind"] == "mixed" and len(P["combines"]) == 1
    note = P["est_turns"]["note"]
    assert "no combine has its own clock" in note and "no turn is estimated" in note
    assert "others" not in note and "own clock do" not in note
    assert all("est" not in C for C in P["combines"])


# ------------------------------------------------------------------------------------------------ 0.4.8: the Time column wins
def test_a_dataset_name_start_time_on_another_date_does_not_override_the_time_column():
    """Every dataset with the date only in Time and a start time in its name, but one name's start time is weeks away
    from the date its readings carry (a display clock set wrong): the Time column wins. That dataset is played as one
    with no time, on its Time date after the timed datasets of that date (never weeks early); the others keep their
    names' start times; the note and the line under the replay say which name was not used, and why."""
    spec = [{"name": "Run 26/09/14-09:00:00", "machine": "", "start": DAY + pd.Timedelta(hours=9), "time": "date"},
            {"name": "Run 26/08/01-13:00:00", "machine": "", "start": DAY + pd.Timedelta(hours=13), "time": "date",
             "y0": 40.0}]
    df = _harvest(spec).drop(columns=["Machine"])
    secs, basis, how = _times(df)
    names = df["Dataset"].to_numpy()
    good, off = names == "Run 26/09/14-09:00:00", names == "Run 26/08/01-13:00:00"
    assert basis["kind"] == "mixed"
    assert (how[good] == rp.HOW_NAME).all() and (how[off] == rp.HOW_PLACED).all()
    assert secs[good][0] == pytest.approx(_epoch([DAY + pd.Timedelta(hours=9)])[0])
    day0 = _epoch([DAY])[0]
    assert secs[off].min() >= day0 and secs[off].min() < day0 + 86400.0           # on its Time date, not weeks early
    assert secs[off][0] == pytest.approx(secs[good].max() + 1.0 + rp.RECON_GAP_S)   # after the timed one of its date
    assert basis["name_date_off"] == [{"name": "Run 26/08/01-13:00:00", "name_date": "2026-08-01",
                                       "time_date": "2026-09-14"}]
    for text in (basis["note"], rp.order_text(basis)):
        assert "'Run 26/08/01-13:00:00' (name 2026-08-01, Time column 2026-09-14)" in text
        assert "The Time column wins" in text
    ds = {d["name"]: d for d in basis["datasets"]}
    assert ds["Run 26/08/01-13:00:00"]["how"] == "placed" and ds["Run 26/09/14-09:00:00"]["how"] == "name"


def test_a_dataset_name_start_time_a_day_off_is_still_used():
    """A start time late in the evening whose readings' Time date is the next day (within STAMP_DAY_TOL): the name's
    start time is kept, as before (kind 'dataset', no note about dates)."""
    late = DAY + pd.Timedelta(hours=23, minutes=50)
    spec = [{"name": "Run 26/09/13-23:50:00", "machine": "", "start": late, "time": "date"},
            {"name": "Run 26/09/14-13:00:00", "machine": "", "start": DAY + pd.Timedelta(hours=13), "time": "date",
             "y0": 40.0}]
    df = _harvest(spec).drop(columns=["Machine"])
    secs, basis, how = _times(df)
    assert basis["kind"] == "dataset" and "name_date_off" not in basis
    names = df["Dataset"].to_numpy()
    first = names == "Run 26/09/13-23:50:00"
    assert secs[first][0] == pytest.approx(_epoch([DAY - pd.Timedelta(minutes=10)])[0])
    assert "Time column wins" not in basis["note"]

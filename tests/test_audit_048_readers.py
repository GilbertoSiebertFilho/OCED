# -*- coding: utf-8 -*-
"""The reader fixes of the 0.4.8 audit round, on synthetic data only: what a reader could not read is said, never a
raw error and never silent. John Deere GreenStar 3 cards (a .fdd cut short, a block without its end marker, a .fdl
that is not readable XML, a start time without a time zone), John Deere Gen4 logs (files naming no machine serial,
the files of a unit naming different values, one crop rule for every reader), Case IH / New Holland cards (a .tso or
.tsh that cannot be read, display clocks on different offsets, an invalid display time, canola's dry basis), ISOXML
task data (the clock stepping back), Operations Center exports (several combines without a machine column, metric
units), point exports with the same name and size but other data, and KML points (numbers in scientific notation,
positions that are not a longitude / latitude). None of these changes what a complete, readable input gives.

    python -m pytest -q tests/test_audit_048_readers.py
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import struct
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import sms_import  # noqa: E402
from engine.formats import cnh_cn1 as CN  # noqa: E402
from engine.formats import common as C  # noqa: E402
from engine.formats import detect  # noqa: E402
from engine.formats import isoxml as ISO  # noqa: E402
from engine.formats import jd_gs3_rcd as G  # noqa: E402
from engine.formats import jd_jdl as J  # noqa: E402
from engine.formats import kml_points as K  # noqa: E402
from engine.formats import ops_sections as OPS  # noqa: E402
from tests import synthetic_cn1 as SC  # noqa: E402
from tests import synthetic_isoxml as SI  # noqa: E402
from tests import synthetic_jdl as SJ  # noqa: E402
from tests import test_jd_gs3_rcd as TG  # noqa: E402

q = lambda *a, **k: None  # noqa: E731


# ================================================================================ John Deere GreenStar 3 (.fdd + .fdl)
GUID1 = "6a570000-0000-1000-aaaa-000000000001"
REC_BYTES = 37                      # one record of TG.make_card: u16 2, u8 0, 3 x 2 bitmap bytes, 28 dense bytes


def _gs3(tmp_path, name="card", **kw) -> str:
    d = str(tmp_path / name)
    TG.make_card(d, **kw)
    return d


def _doc(root) -> str:
    return os.path.dirname(glob.glob(os.path.join(root, "**", "*.fdd"), recursive=True)[0])


def _cut(path, size):
    with open(path, "r+b") as fh:
        fh.truncate(size)


def test_gs3_complete_card_reads_as_before(tmp_path):
    """A complete block ends on its marker: no warning of a cut, every record read."""
    root = _gs3(tmp_path)
    df, rep = G.decode(root, None, None, log=q)
    assert rep["n_records_read"] == 110
    assert not any("end marker" in w or "could not be read" in w or "UTC timeStamp" in w for w in rep["warnings"])


@pytest.mark.parametrize("keep", [-1, -3, 2 / 3, 1 / 2, 0.37])
def test_gs3_fdd_cut_inside_a_record_keeps_the_records_before_it_and_says_so(tmp_path, keep):
    """JD-1: a .fdd cut short (inside a record, or in the end marker) is read up to its last complete record, with a
    warning; never a struct.error."""
    root = _gs3(tmp_path)
    fdd = os.path.join(_doc(root), GUID1 + ".fdd")
    size = os.path.getsize(fdd)
    _cut(fdd, size + keep if keep < 0 else int(size * keep))
    df, rep = G.decode(root, None, None, log=q)
    assert 0 < rep["n_records_read"] <= 110
    assert len(df) > 0
    w = [x for x in rep["warnings"] if "end without their end marker" in x]
    assert len(w) == 1 and f"the {rep['n_records_read']:,} complete records" in w[0]


def test_gs3_fdd_cut_at_a_record_boundary_says_how_many_records_are_read(tmp_path):
    """JD-3: a block cut exactly between two records has no end marker: the records before the cut are read and the
    warning gives their number."""
    root = _gs3(tmp_path)
    fdd = os.path.join(_doc(root), GUID1 + ".fdd")
    head = os.path.getsize(fdd) - 110 * REC_BYTES - 2
    _cut(fdd, head + 50 * REC_BYTES)
    df, rep = G.decode(root, None, None, log=q)
    assert rep["n_records_read"] == 50
    assert any("end without their end marker" in x and "the 50 complete records" in x for x in rep["warnings"])


def test_gs3_fdd_cut_inside_the_block_header_is_a_clear_error(tmp_path):
    """JD-1: a block whose own header is cut cannot be read: a ValueError naming the file and the block, not a raw
    struct.error."""
    root = _gs3(tmp_path)
    fdd = os.path.join(_doc(root), GUID1 + ".fdd")
    _cut(fdd, 20)
    with pytest.raises(ValueError, match=GUID1 + r"\.fdd log block 0 .*cannot be read"):
        G.decode(root, None, None, log=q)


def _two_blocks(root) -> str:
    """The session of TG.make_card with its block twice in the .fdd and the .fdl, the second one hour later."""
    doc = _doc(root)
    fdd, fdl = os.path.join(doc, GUID1 + ".fdd"), os.path.join(doc, GUID1 + ".fdl")
    b = open(fdd, "rb").read()
    open(fdd, "wb").write(b + b)
    txt = open(fdl, encoding="latin1").read()
    a, z = txt.index("<RCDLogBlock>"), txt.index("</RCDLogBlock>") + len("</RCDLogBlock>")
    blk2 = (txt[a:z].replace("2026-07-15T18:00:00.400Z", "2026-07-15T19:00:00.400Z")
            .replace('filePosition="0"', f'filePosition="{len(b)}"'))
    open(fdl, "w", encoding="latin1").write(txt[:z] + blk2 + txt[z:])
    return fdd


def test_gs3_block_beyond_the_end_of_a_cut_fdd_is_left_out_and_said(tmp_path):
    """JD-1: the second block of a session whose .fdd ends inside the first one is left out with a warning; the
    first keeps its complete records."""
    root = _gs3(tmp_path)
    fdd = _two_blocks(root)
    full, rep_full = G.decode(root, None, None, log=q)
    assert rep_full["n_records_read"] == 220 and not any("end marker" in w for w in rep_full["warnings"])
    _cut(fdd, os.path.getsize(fdd) // 4)
    df, rep = G.decode(root, None, None, log=q)
    assert 0 < rep["n_records_read"] < 110
    assert any("are not in the .fdd" in w and "left out" in w for w in rep["warnings"])
    assert any("end without their end marker" in w for w in rep["warnings"])


def _second_session(root) -> str:
    doc = _doc(root)
    g2 = "6a580000-0000-1000-aaaa-000000000002"
    for ext in (".fdd", ".fdl"):
        shutil.copy(os.path.join(doc, GUID1 + ext), os.path.join(doc, g2 + ext))
    p2 = os.path.join(doc, g2 + ".fdl")
    txt = open(p2, encoding="latin1").read().replace(GUID1, g2).replace("2026-07-15T18:00:00.400Z",
                                                                       "2026-07-15T19:00:00.400Z")
    open(p2, "w", encoding="latin1").write(txt)
    return p2


def test_gs3_unreadable_fdl_is_named_in_the_warnings(tmp_path):
    """JD-2: a session file (.fdl) that is not readable XML is left out with a warning naming it (it was skipped
    silently)."""
    root = _gs3(tmp_path)
    p2 = _second_session(root)
    both, rep2 = G.decode(root, None, None, log=q)
    assert rep2["n_records_read"] == 220
    txt = open(p2, encoding="latin1").read()
    open(p2, "w", encoding="latin1").write(txt[: len(txt) * 2 // 3])
    df, rep = G.decode(root, None, None, log=q)
    assert rep["n_records_read"] == 110
    w = [x for x in rep["warnings"] if "could not be read" in x]
    assert len(w) == 1 and os.path.basename(p2) in w[0] and "ParseError" in w[0]


def test_gs3_timestamp_without_a_time_zone_is_taken_as_utc(tmp_path):
    """JD-8: a timeStamp written without its 'Z' is read as UTC (the display's own clock basis) with a warning,
    instead of an error; the readings are those of the card with the 'Z'."""
    base, _ = G.decode(_gs3(tmp_path, "z"), None, None, log=q)
    root = _gs3(tmp_path, "naive")
    p = os.path.join(_doc(root), GUID1 + ".fdl")
    txt = open(p, encoding="latin1").read()
    open(p, "w", encoding="latin1").write(txt.replace('timeStamp="2026-07-15T18:00:00.400Z"',
                                                      'timeStamp="2026-07-15T18:00:00.400"'))
    df, rep = G.decode(root, None, None, log=q)
    pd.testing.assert_frame_equal(df, base)
    assert any("not a UTC timeStamp" in w and "taken as UTC" in w for w in rep["warnings"])


def test_gs3_block_without_a_timestamp_takes_the_time_of_the_file_name(tmp_path):
    """JD-8: without a timeStamp the start of the session in its GUID file name is used (the fallback), said in a
    warning."""
    root = _gs3(tmp_path)
    p = os.path.join(_doc(root), GUID1 + ".fdl")
    txt = open(p, encoding="latin1").read()
    open(p, "w", encoding="latin1").write(txt.replace('timeStamp="2026-07-15T18:00:00.400Z" ', ""))
    df, rep = G.decode(root, None, None, log=q)
    assert len(df) > 0
    t0 = pd.Timestamp(df.Time.min()).tz_localize("UTC")
    assert abs((t0 - G.guid_time(p)).total_seconds()) < 200
    assert any("session file name" in w for w in rep["warnings"])


# ================================================================================ a crop replaced (JD-5, warning only)
def test_gs3_crop_replaced_names_the_values_used(tmp_path):
    """JD-5: the crop rules of the readers are kept (a GreenStar 3 card's 'Wheat (Durum)' is wheat, as before, so the
    crop wheat keeps the card's own weight and moisture); a crop that replaces the card's says which crop the card's
    was and which values are used instead."""
    root = _gs3(tmp_path)
    p = os.path.join(_doc(root), GUID1 + ".fdl")
    txt = open(p, encoding="latin1").read()
    open(p, "w", encoding="latin1").write(txt.replace('<Crop name="Wheat"', '<Crop name="Wheat (Durum)"'))
    assert G._crop_key("Wheat (Durum)") == "wheat" and J._crop_key("Wheat (Durum)") == "durum"
    _, rep = G.decode(root, None, C.DecodeOptions(crop="wheat", shrink="one_sided"), log=q)
    assert not any("replaced by" in w for w in rep["warnings"])
    assert list(rep["calibration"]["std_moisture_pct"].values()) == [13.0]
    _, rep = G.decode(root, None, C.DecodeOptions(crop="durum", shrink="one_sided"), log=q)
    w = [x for x in rep["warnings"] if "replaced by 'durum'" in x]
    assert len(w) == 1 and "(crop wheat)" in w[0] and "60.00 lb/bu and 14.5 % are" in w[0]
    assert "the crop table's values for durum" in w[0]


# ================================================================================ John Deere Gen4 (.jdl)
def test_jdl_files_without_a_machine_serial_get_their_own_reason(tmp_path, monkeypatch):
    """JD-7: log files that name no machine serial are not 'without a readable definition frame': the warning and,
    with no other file, the error say that they name no serial."""
    c = SJ.make_card(str(tmp_path / "a"))                     # a card with its serial
    monkeypatch.setattr(SJ, "VIN", "")
    SJ.make_card(str(tmp_path / "b"))                         # and one without
    metas, warns = J._scan(str(tmp_path))
    assert len(metas) == 2 and all(m.vin for m in metas)
    assert any("2 .jdl file(s) name no machine serial" in w for w in warns)
    assert not any("readable definition frame" in w for w in warns)
    _, rep = J.decode(str(tmp_path), None, log=q)
    assert any("name no machine serial" in w for w in rep["warnings"])
    with pytest.raises(J.JdlError, match="name no machine serial"):
        J.decode(str(tmp_path / "b"), None, log=q)
    assert c["root"]


def test_jdl_files_of_one_unit_naming_different_values_are_warned(tmp_path):
    """JD-6: the second log file of a unit names another standard moisture: the decode warns that one product, one
    weight and one moisture are used for the whole unit (the first file's), and the readings are unchanged."""
    a = SJ.make_card(str(tmp_path / "a"))
    base, rep0 = J.decode(a["root"], None, log=q)
    assert not any("different products" in w for w in rep0["warnings"])
    b = SJ.make_card(str(tmp_path / "b"))
    f2 = sorted(b["files"])[1]
    data = open(f2, "rb").read()
    assert data.count(struct.pack("<d", 13.5)) == 1
    open(f2, "wb").write(data.replace(struct.pack("<d", 13.5), struct.pack("<d", 14.0)))
    df, rep = J.decode(b["root"], None, log=q)
    w = [x for x in rep["warnings"] if "different products / test weights / standard moistures" in x]
    assert len(w) == 1 and "13.5 %" in w[0] and "14 %" in w[0] and "first file's Product" in w[0]
    pd.testing.assert_frame_equal(df.drop(columns=["Dataset"]), base.drop(columns=["Dataset"]))


def test_jdl_durum_log_read_as_wheat_names_what_sms_gives_it(tmp_path, monkeypatch):
    """JD-5: a 'Wheat (Durum)' log decoded with the crop wheat: the crop is replaced (the Gen4 reader's durum is its
    own crop), and the warning gives the values used and the ones SMS reads such logs with (it said only that the
    log's values were not used)."""
    orig = SJ._s
    monkeypatch.setattr(SJ, "_s", lambda f, t: orig(f, "Wheat (Durum)" if t == "Wheat (Test)" else t))
    c = SJ.make_card(str(tmp_path))
    assert J._scan(c["root"])[0][0].crop == "Wheat (Durum)"
    _, rep = J.decode(c["root"], None, C.DecodeOptions(crop="wheat", shrink="one_sided"), log=q)
    w = [x for x in rep["warnings"] if "replaced by 'wheat'" in x]
    assert len(w) == 1
    assert "(crop durum)" in w[0] and "60.00 lb/bu and 14.5 % are" in w[0]
    assert "SMS reads 'Wheat (Durum)' logs as wheat at 60.00 lb/bu and 13.50 %" in w[0]


# ================================================================================ Case IH / New Holland (.cn1)
def _cn1(tmp_path, name="card", **kw) -> dict:
    return SC.make_card(str(tmp_path / name), **kw)


def _task_file(c, task, ext) -> str:
    return os.path.join(c["card"], "shared", "SYNFARM1.fmd", "SYNFLD01.fld", task + ext)


def _units(root):
    return {u.id.rsplit("/", 1)[-1]: u.id for u in CN.list_units(root)}


def test_cn1_complete_card_has_none_of_the_new_warnings(tmp_path):
    c = _cn1(tmp_path)
    df, rep = CN.decode(c["root"], list(_units(c["root"]).values()), log=q)
    text = " ".join(rep["warnings"])
    for s in (".tso", ".tsh", "different offsets", "not a valid date", "canola"):
        assert s not in text
    assert CN.damaged_tasks(c["root"]) == []


def test_cn1_task_with_a_damaged_tso_is_named(tmp_path):
    """RO-01: a task whose .tso is cut short drops out of the units; the probe and the decode of the other task name
    it (it disappeared silently)."""
    c = _cn1(tmp_path)
    p = _task_file(c, "SYNTSK01", ".tso")
    open(p, "r+b").truncate(150)
    units = _units(c["root"])
    assert list(units) == ["SYNTSK02"]
    lines = CN.damaged_tasks(c["root"])
    assert len(lines) == 1 and lines[0].startswith("SYNTSK01") and "cut short" in lines[0]
    assert any("SYNTSK01" in w and ".tso" in w for w in CN.probe(c["root"]).warnings)
    _, rep = CN.decode(c["root"], [units["SYNTSK02"]], log=q)
    assert any("left out, as their task file (.tso) cannot be read" in w and "SYNTSK01" in w
               for w in rep["warnings"])


def test_cn1_damaged_tso_on_one_copy_of_the_card_only_is_not_reported(tmp_path):
    c = _cn1(tmp_path)
    shutil.copytree(c["card"], os.path.join(str(tmp_path), "copy", os.path.basename(c["card"])))
    open(_task_file(c, "SYNTSK01", ".tso"), "r+b").truncate(150)
    assert CN.damaged_tasks(str(tmp_path)) == []


@pytest.mark.parametrize("damage", ["missing", "empty", "short"])
def test_cn1_task_without_a_readable_tsh_is_left_out_with_a_warning(tmp_path, damage):
    """RO-02: a .tsh missing or cut short leaves its task out with a warning; the other tasks are decoded (a raw
    FileNotFoundError, IndexError or struct.error stopped every task). Alone, the task gives a ValueError that says
    why."""
    c = _cn1(tmp_path)
    p = _task_file(c, "SYNTSK01", ".tsh")
    if damage == "missing":
        os.remove(p)
    else:
        b = open(p, "rb").read()
        open(p, "wb").write(b"" if damage == "empty" else b[:CN.HDR + 20])
    units = _units(c["root"])
    full, _ = CN.decode(_cn1(tmp_path, "ref")["root"], list(_units(str(tmp_path / "ref")).values()), log=q)
    df, rep = CN.decode(c["root"], list(units.values()), log=q)
    assert df.Dataset.str.startswith("SYNTSK02").all()
    assert len(df) == int((full.Dataset.str.startswith("SYNTSK02")).sum())
    assert any(w.startswith("SYNTSK01") and ".tsh" in w and "left out" in w for w in rep["warnings"])
    with pytest.raises(ValueError, match=r"\.tsh missing or damaged: SYNTSK01"):
        CN.decode(c["root"], [units["SYNTSK01"]], log=q)


def _shift_gnss(path, hours):
    """Move the GNSS time of day (.tlo payload [19:23], ms) of every record of a .tlo by hours."""
    b = bytearray(open(path, "rb").read())
    i = 0
    while i + CN.HDR <= len(b):
        n = struct.unpack_from("<I", b, i + 4)[0]
        o = i + CN.HDR + 19
        v = struct.unpack_from("<i", b, o)[0]
        if 0 < v < 86_400_000:
            struct.pack_into("<i", b, o, int((v + hours * 3_600_000) % 86_400_000))
        i += CN.HDR + n
    open(path, "wb").write(bytes(b))


def test_cn1_tasks_on_different_display_clocks_are_warned(tmp_path):
    """RO-03: two tasks whose displays run on different offsets from GNSS UTC share one Time column: a warning gives
    the offsets; with a time zone asked for (tz_offset_h) every reading is on one clock and there is no warning."""
    c = _cn1(tmp_path)
    _shift_gnss(_task_file(c, "SYNTSK02", ".tlo"), -1)
    ids = list(_units(c["root"]).values())
    _, rep = CN.decode(c["root"], ids, log=q)
    w = [x for x in rep["warnings"] if "different offsets from GNSS UTC" in x]
    assert len(w) == 1 and SC.VEHICLE in w[0]
    _, rep = CN.decode(c["root"], ids, C.DecodeOptions(shrink="one_sided", tz_offset_h=-6), log=q)
    assert not any("different offsets from GNSS UTC" in x for x in rep["warnings"])


def test_cn1_readings_with_an_invalid_display_time_are_counted(tmp_path):
    """RO-04: records whose display time is not a date (month 0) keep their reading with an empty Time, and the
    decode says how many."""
    c = _cn1(tmp_path)
    p = _task_file(c, "SYNTSK01", ".tlo")
    b = bytearray(open(p, "rb").read())
    st = CN.HDR + struct.unpack_from("<I", b, 4)[0]
    for k in range(10, 15):
        b[k * st + 28] = 0                                    # the month byte of the record's header time
    open(p, "wb").write(bytes(b))
    df, rep = CN.decode(c["root"], [_units(c["root"])["SYNTSK01"]], log=q)
    assert int(df.Time.isna().sum()) == 5
    assert any("SYNTSK01: 5 reading(s) carry a display time that is not a valid date" in w for w in rep["warnings"])


def test_cn1_canola_task_says_its_dry_basis(tmp_path):
    """RO-11 (warning only): a canola task of a card is read at the card's 8.5 % dry moisture; the decode says that
    ISOXML canola is read at 10.0 %, so the two sources are not on one dry basis. The values are not changed."""
    c = _cn1(tmp_path, second_crop=93)
    ycs = glob.glob(os.path.join(c["card"], "COMBINES", "*", "*.ycs"))[0]
    b = bytearray(open(ycs, "rb").read())
    p2 = 2 * CN.HDR + 244                                     # the second crop's payload
    struct.pack_into("<H", b, p2 + 2, 500)
    b[p2 + 4], b[p2 + 6] = 85, 85
    open(ycs, "wb").write(bytes(b))
    units = _units(c["root"])
    _, rep = CN.decode(c["root"], [units["SYNTSK02"]], log=q)
    assert rep["units"][0]["std_moisture_pct"] == 8.5
    assert any("canola at dry moisture 8.5 %" in w and "10.0 %" in w for w in rep["warnings"])
    _, rep = CN.decode(c["root"], [units["SYNTSK01"]], log=q)
    assert not any("canola" in w for w in rep["warnings"])


# ================================================================================ ISOXML (RO-05, RO-06)
def _iso(folder, R, **kw):
    SI.write_set(os.path.join(folder, "TASKDATA"), R, **kw)
    for name in ("_CACHE", "_SETS"):
        if hasattr(ISO, name):
            getattr(ISO, name).clear()
    return ISO.decode(folder, None, log=q)


def test_isoxml_clock_step_back_is_said_per_log_with_its_share():
    """RO-05: the records after a step back of the log's clock are still left out (SMS's rule is not known), and the
    warning now names the log, how many of its records and by how much the clock went back."""
    import tempfile
    R = SI.harvest(n_pass=4, n=40)
    Rb = {k: v.copy() for k, v in R.items()}
    h = len(Rb["t"]) // 2
    Rb["t"][h:] -= 3_600_000
    with tempfile.TemporaryDirectory() as d:
        base, rep0 = _iso(os.path.join(d, "a"), R)
        df, rep = _iso(os.path.join(d, "b"), Rb)
    assert not any("steps back" in w for w in rep0["warnings"])
    n_back = rep["pre_step"]["time_step"]
    assert n_back > 0 and len(df) < len(base)
    w = [x for x in rep["warnings"] if "steps back" in x]
    assert len(w) == 1 and "TLG00001" in w[0] and f"{n_back:,} of its {len(Rb['t']):,} records" in w[0]
    assert "set back by up to 3,599.0 s" in w[0]                # one hour back, one second after the last record


def test_isoxml_split_log_with_the_clock_set_back_names_it_in_the_error():
    """RO-06: when the step back leaves no reading, the error names the log and the step."""
    import tempfile
    R = SI.harvest(n_pass=4, n=40)
    Rb = {k: v.copy() for k, v in R.items()}
    Rb["t"][len(Rb["t"]) // 2:] -= 3_600_000
    with tempfile.TemporaryDirectory() as d:
        try:
            df, rep = _iso(os.path.join(d, "s"), Rb, split=True)
        except ISO.IsoxmlError as e:
            assert "where the clock steps back" in str(e) and "set back by up to 3,599.0 s" in str(e)
        else:
            assert any("steps back" in w and "set back by up to" in w for w in rep["warnings"])


def test_clock_steps_back_counts_as_sms_points_leaves_out():
    t = np.array([0, 1000, 2000, 1500, 1800, 2100, 3000], np.int64)
    assert ISO.clock_steps_back(t) == (2, 0.5)
    assert ISO.clock_steps_back(np.arange(5) * 1000) == (0, 0.0)


# ================================================================================ Operations Center exports
def _per_second(path, machines=2, with_machine=True, elements=1, n=300):
    import geopandas as gpd
    import pyogrio
    rows = []
    for m in range(machines):
        for i in range(n):
            for e in range(elements):
                rows.append(dict(DISTANCE=6.5, SWATHWIDTH=35.0 / elements, VRYIELDVOL=60.0 + m, SECTIONID=100 * m + e,
                                 WetMass=3600.0, Moisture=13.0, Heading=90.0,
                                 IsoTime=(pd.Timestamp("2026-09-22T17:00:00Z") + pd.Timedelta(seconds=i))
                                 .strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                                 **({"Machine": m + 1} if with_machine else {}),
                                 lon=-113.5 + i * 2.9e-5, lat=51.8 + m * 0.01 + (e - elements / 2) * 3.0e-5))
    d = pd.DataFrame(rows)
    g = gpd.GeoDataFrame(d.drop(columns=["lon", "lat"]), geometry=gpd.points_from_xy(d.lon, d.lat), crs=4326)
    pyogrio.write_dataframe(g, path)
    return path


def test_ops_two_combines_without_a_machine_column_are_warned(tmp_path):
    """RO-07: a per-second export of two combines with no machine column reads as a section export (the same
    seconds twice) and its combines are merged: the collapse now says so. One combine's section export without a
    machine column gives no such warning; the collapsed file is the same as before."""
    p = _per_second(str(tmp_path / "two.shp"), with_machine=False)
    assert OPS.is_section_export(p)
    logs = []
    r = OPS.collapse(p, str(tmp_path / "two_ps.shp"), log=logs.append)
    assert len(r["warnings"]) == 1 and "more than one combine" in r["warnings"][0]
    assert any(x.startswith("WARNING: ") for x in logs)
    one = _per_second(str(tmp_path / "one.shp"), machines=1, with_machine=False, elements=8)
    assert OPS.is_section_export(one)
    r1 = OPS.collapse(one, str(tmp_path / "one_ps.shp"), log=q)
    assert r1["warnings"] == [] and r1["n_out"] == 300
    withm = _per_second(str(tmp_path / "withm.shp"), machines=2, with_machine=True, elements=8)
    r2 = OPS.collapse(withm, str(tmp_path / "withm_ps.shp"), log=q)
    assert r2["warnings"] == [] and r2["n_out"] == 600


def test_metric_ops_export_is_warned_at_the_import(tmp_path):
    """RO-09: an Operations Center export whose metadata gives its distance and width in metres is warned in the
    import's warnings (it was a note of step 1 only); an imperial one is not."""
    p = _per_second(str(tmp_path / "metric.shp"), machines=1)
    meta = {"CropName": "Wheat (Hard Red Spring)", "CropId": 25,
            "DataAttributes": [{"Name": "DISTANCE", "Unit": "m"}, {"Name": "SWATHWIDTH", "Unit": "m"},
                               {"Name": "VRYIELDVOL", "Unit": "bu1ac-1"}]}
    json.dump(meta, open(str(tmp_path / "metric-Deere-Metadata.json"), "w"))
    w = sms_import.deere_unit_warnings(p)
    assert len(w) == 1 and "DISTANCE in m" in w[0] and "SWATHWIDTH in m" in w[0] and "imperial" in w[0]
    rec = sms_import.apply(p, str(tmp_path / "out" / "metric_imp.shp"), {"product": "wheat"})
    assert any("DISTANCE in m" in x for x in rec["warnings"])
    q2 = _per_second(str(tmp_path / "imp.shp"), machines=1)
    meta["DataAttributes"] = [{"Name": "DISTANCE", "Unit": "ft"}, {"Name": "SWATHWIDTH", "Unit": "ft"}]
    json.dump(meta, open(str(tmp_path / "imp-Deere-Metadata.json"), "w"))
    assert sms_import.deere_unit_warnings(q2) == []


# ================================================================================ point exports with the same key (RO-08)
def _yield_shp(path, y, n=50):
    import geopandas as gpd
    import pyogrio
    os.makedirs(os.path.dirname(path), exist_ok=True)
    d = pd.DataFrame(dict(Yld_Vol_Dr=np.full(n, y), Swth_Wdth_=35.0, Distance_f=6.5, Moisture__=13.0,
                          Speed_mph_=4.4, Track_deg_=90.0))
    pyogrio.write_dataframe(gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(-113.5 + np.arange(n) * 3e-5,
                                                                             np.full(n, 51.8)), crs=4326), path)


def test_two_exports_with_the_same_name_and_size_but_other_data_are_both_listed(tmp_path):
    """RO-08 / IMP-7: two exports of the same name, point count and .dbf size but other values are two candidates;
    a byte copy of an export (or one whose .dbf differs only in the date of its last update) is listed once."""
    _yield_shp(str(tmp_path / "twins" / "a" / "harvest.shp"), 60.0)
    _yield_shp(str(tmp_path / "twins" / "b" / "harvest.shp"), 95.0)
    c = detect.detect(str(tmp_path / "twins"))
    assert len([x for x in c if x["kind"] == "export"]) == 2
    assert any("but other data: both are listed" in n for n in c.notes)
    _yield_shp(str(tmp_path / "copies" / "a" / "harvest.shp"), 60.0)
    shutil.copytree(str(tmp_path / "copies" / "a"), str(tmp_path / "copies" / "b"))
    dbf = str(tmp_path / "copies" / "b" / "harvest.dbf")
    b = bytearray(open(dbf, "rb").read())
    b[1:4] = bytes([99, 12, 31])                              # another date of last update
    open(dbf, "wb").write(bytes(b))
    c = detect.detect(str(tmp_path / "copies"))
    assert len([x for x in c if x["kind"] == "export"]) == 1
    assert any("same export as" in n and "listed once" in n for n in c.notes)


# ================================================================================ KML points (RO-10)
def _kml(path, rows):
    pm = []
    for lon, lat, attrs in rows:
        data = "".join(f'<Data name="{k}"><value>{v}</value></Data>' for k, v in attrs.items())
        pm.append(f"<Placemark><ExtendedData>{data}</ExtendedData><Point><coordinates>{lon},{lat},0</coordinates>"
                  "</Point></Placemark>")
    open(path, "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?><kml '
                                            'xmlns="http://www.opengis.net/kml/2.2"><Document>' + "".join(pm)
                                            + "</Document></kml>")
    return path


def test_kml_numbers_in_scientific_notation_stay_numbers_and_bad_positions_are_skipped(tmp_path):
    """RO-10: a value written as 1.5e-05 no longer turns its column into text; a point at 0, 0 or outside the
    longitude / latitude ranges is skipped and counted; a column with a few words among numbers stays text and is
    named in a note."""
    import pyogrio
    rows = [(-113.5 + i * 1e-4, 51.8, {"Yld Vol(Dry)(bu/ac)": f"{60 + i:.6f}", "Crop Flw(M)(lb/s)": f"{1 + i:.6f}",
                                        "Moisture(%)": f"{13 + i / 10:.6f}"}) for i in range(20)]
    rows[3][2]["Crop Flw(M)(lb/s)"] = "1.5e-05"
    rows[5][2]["Moisture(%)"] = "n/a"
    rows += [(0.0, 0.0, dict(rows[0][2])), (200.0, 95.0, dict(rows[0][2]))]
    shp, n, notes = K.to_shapefile(_kml(str(tmp_path / "p.kml"), rows), str(tmp_path / "out"), log=q)
    assert n == 20
    g = pyogrio.read_dataframe(shp)
    assert g["Crop_Flw_M"].dtype.kind == "f" and abs(g["Crop_Flw_M"].iloc[3] - 1.5e-05) < 1e-12
    assert g["Yld_Vol_Dr"].dtype.kind == "f"
    assert g["Moisture__"].dtype.kind != "f"
    assert any("2 point(s) with a position that is not a longitude / latitude" in x for x in notes)
    assert any("'Moisture(%)'" in x and "written as text" in x and "'n/a'" in x for x in notes)
    assert float(g.geometry.x.abs().max()) <= 180


def test_kml_plain_numbers_are_written_as_before():
    assert K._field(["1.500000", "", "2.25"]) == ("N", 8, 6, [b"1.500000", b"", b"2.250000"])
    assert K._decimals("1.5e-05") == 6 and K._decimals("2E+3") == 0 and K._decimals("12.345") == 3

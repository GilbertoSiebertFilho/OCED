# -*- coding: utf-8 -*-
"""Synthetic raw cards with a turn at the headland, for the harvest replay's machines' motion of the formats logged
once a second (0.4.6): every name and number is made up.

    from tests import synthetic_motion_cards as SM
    C = SM.make_cn1_turn_card(folder)     # a Case IH / New Holland card (.cn1), the turn logged with the logging bit off
    G = SM.make_gs3_turn_card(folder)     # a John Deere GreenStar 3 card, the header up and then a pause of the log

One combine, one task / log block, one record a second: a pass east at 2 m/s (PASS_S records, harvesting), a
U-turn of TURN_S seconds to the next pass 9 m north, a pass west (PASS_S records, harvesting).
- .cn1: every second of the turn is logged with the logging bit (.tlo[0] bit 0) off, its position on a half circle and
  its heading the display's (turning from east to west); the passes with the bit on. The card skeleton (crop tables,
  grower, farm, field) is tests/synthetic_cn1.make_card's; its two tasks are replaced by this one.
- GreenStar 3: the header goes up at the end of the first pass (dtHeaderStatus Off, both sections Off); the display
  logs GS3_UP_S more records on the half circle, then pauses its log until the header goes down at the start of the
  second pass (as found on real GreenStar 3 cards: about 10 to 12 s, then a pause)."""
from __future__ import annotations

import math
import os
import shutil
import struct

import numpy as np
import pandas as pd

from tests import synthetic_cn1 as S1

PASS_S = 60                  # records of each pass
TURN_S = 20                  # seconds of the U-turn
SPEED = 2.0                  # m/s on the passes
GAP_N = 9.0                  # m between the two passes
GS3_UP_S = 6                 # GreenStar 3: records logged with the header up before the log pauses
LAT0, LON0 = 51.80, -114.10
M_LAT = 111_320.0


def track() -> pd.DataFrame:
    """The combine's path: t (s from the start), x east, y north (m from the start), heading (deg), on (harvesting)."""
    rows = []
    L = SPEED * (PASS_S - 1)
    for k in range(PASS_S):
        rows.append((k, SPEED * k, 0.0, 90.0, True))
    r = GAP_N / 2.0
    for j in range(1, TURN_S):                          # a half circle beyond the end of the first pass
        a = math.pi * j / TURN_S
        rows.append((PASS_S - 1 + j, L + r * math.sin(a), r - r * math.cos(a), (90.0 - math.degrees(a)) % 360.0,
                     False))
    for k in range(PASS_S):
        rows.append((PASS_S - 1 + TURN_S + k, L - SPEED * k, GAP_N, 270.0, True))
    return pd.DataFrame(rows, columns=["t", "x", "y", "heading", "on"])


def _lat_lon(x, y):
    return LAT0 + np.asarray(y) / M_LAT, LON0 + np.asarray(x) / (M_LAT * math.cos(math.radians(LAT0)))


# ------------------------------------------------------------------------------------------------- .cn1
def _cn1_task(fld: str, task: str, field_id: bytes, start: pd.Timestamp, T: pd.DataFrame) -> int:
    """One task's .tso / .tsh / .tst / .tlo / .tlh / .tlt for the track T (tests/synthetic_cn1._task's layout)."""
    base = os.path.join(fld, task)
    tid = task.encode()
    lat, lon = _lat_lon(T.x, T.y)
    half = 4.572
    tlo, tlh, tlt = [], [], []
    n_log = 0
    area = dist_cm = 0.0
    secs, cnts = [0] * 10, [0] * 10
    kg = msum = 0.0
    for k in range(len(T)):
        ts = start + pd.Timedelta(seconds=int(T.t.iloc[k]))
        h = math.radians(T.heading.iloc[k])
        # the two header ends: square to the heading, half the header each side of the position
        ex, ey = math.cos(h) * half, -math.sin(h) * half              # to the right of the heading
        la1, lo1 = _lat_lon(T.x.iloc[k] - ex, T.y.iloc[k] - ey)
        la2, lo2 = _lat_lon(T.x.iloc[k] + ex, T.y.iloc[k] + ey)
        logging = 1 if T.on.iloc[k] else 0
        dist = 2000
        hA, hB = 2500, 140
        o = bytearray(41)
        o[0] = logging
        o[1] = 10
        o[2:4] = struct.pack("<H", dist)
        o[4:6] = struct.pack("<H", 9144)
        o[6:14] = S1._i32((lat[k] - S1.OLAT) * 1e8) + S1._i32((lon[k] - S1.OLON) * 1e8)
        o[14:18] = S1._i32(1040.0 * 1000)
        o[18] = 4
        o[19:23] = S1._i32((ts.hour * 3600 + ts.minute * 60 + ts.second + 6 * 3600) * 1000 % 86_400_000)
        o[23:25] = struct.pack("<H", int(round(T.heading.iloc[k] * 10)) % 3600)
        o[25:33] = S1._i32((float(la1) - S1.OLAT) * 1e8) + S1._i32((float(lo1) - S1.OLON) * 1e8)
        o[33:41] = S1._i32((float(la2) - S1.OLAT) * 1e8) + S1._i32((float(lo2) - S1.OLON) * 1e8)
        hb = bytearray(17)
        hb[1:3] = struct.pack("<H", hA)
        hb[5] = hB
        rid = struct.pack("<I", 2000 + k) + b"\0\0\0\0"
        tlo.append(S1.record(".tlo", rid, tid, S1._t6(ts), bytes(o)))
        tlh.append(S1.record(".tlh", rid, tid, S1._t6(ts), bytes(hb)))
        tlt.append(S1.record(".tlt", rid, tid, S1._t6(ts), bytes(range(14))))
        if logging:
            n_log += 1
            area += dist * 9144 / 1e6 * 100
            dist_cm += dist / 10
            seg = min(hA // 1000, 9)
            secs[seg] += 1
            cnts[seg] += hA
            f = S1._flow(hA, hB / 10.0)
            kg += f / 2.20462262185
            msum += f / 2.20462262185 * hB / 10.0
    for ext, recs in ((".tlo", tlo), (".tlh", tlh), (".tlt", tlt)):
        with open(base + ext, "wb") as fh:
            fh.write(b"".join(recs))
    end = start + pd.Timedelta(seconds=int(T.t.iloc[-1]) + 1)
    so = bytearray(199)
    so[0:19] = start.strftime("%y/%m/%d-%H:%M:%S").encode().ljust(19, b"\0")
    so[19:25] = bytes(S1._t6(start))
    so[33:43] = b"Grain Harv"
    so[52] = S1.CROP
    so[53:65] = S1.VEHICLE.encode()
    so[120:132] = b"SYNSEAS02026"
    struct.pack_into("<hh", so, 159, S1.OLAT, S1.OLON)
    struct.pack_into("<IIII", so, 163, n_log, len(T) - n_log, n_log - 1, 123)
    struct.pack_into("<II", so, 183, int(dist_cm), 4567)
    struct.pack_into("<I", so, 195, int(area))
    sh = bytearray(209)
    sh[4] = 6
    struct.pack_into("<11H", sh, 5, *S1.CURVE)
    struct.pack_into("<H", sh, 27, S1.COMP)
    struct.pack_into("<10H", sh, 29, *secs)
    struct.pack_into("<10I", sh, 49, *cnts)
    sh[95] = 100
    struct.pack_into("<II", sh, 96, int(kg), int(msum))
    for ext, pl in ((".tso", so), (".tsh", sh), (".tst", bytes(89))):
        with open(base + ext, "wb") as fh:
            fh.write(S1.record(ext, tid, field_id, S1._t6(end), bytes(pl)))
    return n_log


def make_cn1_turn_card(folder: str) -> dict:
    """The .cn1 card (see the module text): {"root", "card", "task", "n", "n_on", "n_off", "track", "start"}."""
    C = S1.make_card(folder, name="SYNTURN1")
    fld = os.path.join(C["card"], "shared", "SYNFARM1.fmd", "SYNFLD01.fld")
    for f in os.listdir(fld):                          # the skeleton's two tasks are replaced by the one with a turn
        if f.upper().startswith("SYNTSK"):
            os.remove(os.path.join(fld, f))
    T = track()
    start = pd.Timestamp("2026-09-14 13:00:00")
    n_on = _cn1_task(fld, "SYNTURN1", b"SYNFLD01", start, T)
    return {"root": folder, "card": C["card"], "task": "SYNTURN1", "n": len(T), "n_on": n_on, "n_off": len(T) - n_on,
            "track": T, "start": start}


# ------------------------------------------------------------------------------------------------- GreenStar 3
def _column(name, typ, enum=None, res=1.0, init=0.0):
    b = struct.pack("<HHH", typ, 0, len(name)) + name.encode("latin1") + b"\x00"
    if typ == 1:
        names = b"".join(struct.pack("<H", len(e)) + e.encode("latin1") for e in enum)
        return b + struct.pack("<HH", len(enum), len(names)) + names
    return b + struct.pack("<H", 24) + struct.pack("<ddd", res, 0.0, init)


def make_gs3_turn_card(folder: str) -> dict:
    """The GreenStar 3 card (see the module text), in the layout engine/formats/jd_gs3_rcd reads (the synthetic card
    of tests/test_jd_gs3_rcd.py with a turn): {"root", "n_logged", "n_on", "n_up", "pause_s", "track", "start_utc",
    "serial"}."""
    doc = os.path.join(folder, "RCD", "EIC", "Documentation", "AB")
    os.makedirs(doc, exist_ok=True)
    name = "6a570100-0000-1000-aaaa-000000000002"
    on_off = lambda kind: [f"dti{kind}StatusOn", f"dti{kind}StatusOff"]  # noqa: E731
    T = track()
    logged = T[T.on | ((T.t > PASS_S - 1) & (T.t <= PASS_S - 1 + GS3_UP_S))].reset_index(drop=True)
    lat, lon = _lat_lon(logged.x, logged.y)
    cols = [("Moist", 3, None, 0.01, 14.0), ("Mass", 3, None, 0.01, 0.0), ("Header", 1, on_off("Header"), 0, 0),
            ("Sec1", 1, on_off("Recording"), 0, 0), ("Sec2", 1, on_off("Recording"), 0, 0),
            ("Lat", 4, None, 1e-9, LAT0), ("Lon", 4, None, 1e-9, LON0), ("Head", 3, None, 0.01, 0.0),
            ("DD", 3, None, 1.0, 0.0), ("Elev", 3, None, 0.001, 0.0), ("Time", 4, None, 1.0, 0.0)]
    blk = struct.pack("<HH", 1, 8) + b"synthetc" + struct.pack("<HHH", 1, 2, len(cols))
    blk += b"".join(_column(c[0], c[1], c[2], c[3], c[4]) for c in cols)
    nb = (len(cols) + 7) // 8
    qlat = np.round((lat - LAT0) * 1e9).astype(np.int64)
    qlon = np.round((lon - LON0) * 1e9).astype(np.int64)
    qh = np.round(logged.heading.to_numpy() * 100).astype(np.int64)
    qt = (logged.t.to_numpy() * 1000).astype(np.int64)
    prev = (0, 0, 0, 0)
    for i in range(len(logged)):
        up = 0 if logged.on.iloc[i] else 1                 # enumerations hold absolute indices (0 On, 1 Off)
        cur = (int(qlat[i]), int(qlon[i]), int(qh[i]), int(qt[i]))
        d = [c - p for c, p in zip(cur, prev)] if i else list(cur)
        dense = struct.pack("<hhhhhiihhhi", 1 if i else 0, 500 if i == 0 else 0, up, up, up,
                            d[0], d[1], d[2], 200 if i == 0 else 0, 0, d[3])
        blk += struct.pack("<HB", 2, 0) + bytes(3 * nb) + dense
        prev = cur
    blk += struct.pack("<H", 4)
    with open(os.path.join(doc, name + ".fdd"), "wb") as fh:
        fh.write(blk)
    section = ('<Section id="{i}"><vrLateralOffset value="{lat}" sourceUOM="mm"/><RecordingStateElement>'
               '<DefinedTypeColumn columnID="Sec{k}"/></RecordingStateElement>'
               '<vrSectionWidth value="3000" sourceUOM="mm"/></Section>')
    start = "2026-07-15T18:00:00.400Z"
    fdl = f"""<?xml version="1.0"?>
<RCDLogFile><RCDLogBlock><ConfigBlock>
<Setup>
 <Participant><Client name="Synthetic client"/></Participant><Farm name="Synthetic farm"/>
 <Field name="Synthetic field" erid="{{00000000-0000-0000-0000-00000000f1e2}}"/>
 <Products><Crop name="Wheat" id="1"><CropWeight value="27.22" sourceUOM="kg1bu-1"/>
  <StandardPayableMoisture value="13.0" sourceUOM="prcnt"/>
  <CropVariety erid="{{00000000-0000-0000-0000-0000000000ab}}" name="Synthetic variety"/></Crop></Products>
 <Equipment><Machine name="Synthetic combine" serialNumber="SYNTH0002"/><Implement serialNumber=""/></Equipment>
 <MachineModel name="S000"/><ImplementModel name="600D"/>
</Setup>
<EquipmentConfiguration>
 <Meter id="1"><MeasuredElement calibration="500"><VariableNumberColumn columnID="Moist" sourceUOM="prcnt"
   variableRepresentation="vrHarvestMoisture"/><vrLatency value="3"/></MeasuredElement></Meter>
 <Meter id="2"><MeasuredElement calibration="500"><VariableNumberColumn columnID="Mass" sourceUOM="kg"
   variableRepresentation="vrYieldWetMass"/><vrLatency value="3"/></MeasuredElement></Meter>
 <Meter id="3"><MeasuredElement><DefinedTypeColumn columnID="Header" definedTypeRepresentation="dtHeaderStatus"/>
  </MeasuredElement></Meter>
 {section.format(i=10, lat=-1500, k=1)}{section.format(i=11, lat=1500, k=2)}
 <NavigationReference><vrInlineOffset value="0" sourceUOM="in"/><vrLateralOffset value="0" sourceUOM="in"/>
  <vrLatitude columnID="Lat"/><vrLongitude columnID="Lon"/><vrHeading columnID="Head"/>
  <vrDeltaDistance columnID="DD" sourceUOM="cm"/><vrElevation columnID="Elev"/>
  <dtNavigationType value="dtiComputedImplement"/></NavigationReference>
</EquipmentConfiguration>
<LogTaskRegion timeStamp="{start}" timeColumnID="Time" logInterval="1000" cropYear="2026">
 <Operation><dtOperationClass value="dtiHarvest"/><ProductRef eridRef="{{00000000-0000-0000-0000-0000000000ab}}"/>
  <MeterRef idRef="1"/><MeterRef idRef="2"/><MeterRef idRef="3"/>
  <LoadIdentityRef idRef="{{00000000-0000-0000-0000-00000000010b}}"/></Operation>
</LogTaskRegion></ConfigBlock>
<LogDataBlock><EvenByteDelta filePathName="Documentation/AB/{name}.fdd" filePosition="0"/></LogDataBlock>
</RCDLogBlock></RCDLogFile>
"""
    with open(os.path.join(doc, name + ".fdl"), "w", encoding="latin1") as fh:
        fh.write(fdl)
    n_on = int(logged.on.sum())
    return {"root": folder, "n_logged": len(logged), "n_on": n_on, "n_up": len(logged) - n_on,
            "pause_s": float(TURN_S - GS3_UP_S),     # from the last record with the header up to the next one
            "track": T, "start_utc": pd.Timestamp(start), "serial": "SYNTH0002"}


def remove(folder: str) -> None:
    shutil.rmtree(folder, ignore_errors=True)

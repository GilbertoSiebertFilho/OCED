# -*- coding: utf-8 -*-
"""Synthetic ADAPT exports (adm/Catalog.adm with adm/documents/*.adm, protocol buffers as protobuf-net writes the
ADAPT classes) for the tests of engine/formats/adapt_adm.py: a made-up combine on a made-up field. Every name, id and
number here is invented; the files are written from scratch by the small encoder below.

    from tests.synthetic_adapt import harvest, write_export, zip_folder
    R = harvest(n_pass=2, n=40)                 # the records of a made-up harvest (list of dicts)
    write_export(folder, [R])                   # folder/adm/Catalog.adm + documents/LoggedData-, OperationData-, Meter-
    write_export(folder, [R1, R2], id_base=-5000, units={"wet": "kg"}, inline=False, op_type=2, ...)

The combine logs once per second at SPEED_MS with a header of SWATH_M; every record carries its area, distance,
speed, heading, moisture, wet mass (WET_LB_M2 lb per square metre) and swath width, each named by its ADAPT
representation code and unit, plus the recording status. Positions are laid out on a flat earth (M_PER_DEG metres per
degree of latitude), so a step is its metres closely enough for the tests.
"""
from __future__ import annotations

import json
import math
import os
import struct
import zipfile

import pandas as pd

LAT0, LON0 = 50.5, -112.5                       # a made-up position
M_PER_DEG = 111_120.0
SPEED_MS = 2.0
SWATH_M = 9.144                                 # 30 ft
WET_LB_M2 = 1.4                                 # about 5,670 lb/ac
MOISTURE = 15.2
FIELD, FARM, GROWER = "Synthetic Field", "Synthetic Farm", "Synthetic Grower"
MACHINE, SERIAL, OPERATOR = "Combine SYN-001", "SYN-001", "Synthetic Operator"
LB_PER_KG = 2.20462262185


# ------------------------------------------------------------------------------------------------- the encoder
def _varint(n: int) -> bytes:
    n &= (1 << 64) - 1                           # a negative int64 as protobuf writes it (ten bytes)
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def _key(f: int, w: int) -> bytes:
    return _varint((f << 3) | w)


def fv(f: int, n: int) -> bytes:
    return _key(f, 0) + _varint(int(n))


def fd(f: int, x: float) -> bytes:
    return _key(f, 1) + struct.pack("<d", float(x))


def fm(f: int, *parts: bytes) -> bytes:
    body = b"".join(parts)
    return _key(f, 2) + _varint(len(body)) + body


def fs(f: int, text: str) -> bytes:
    return fm(f, str(text).encode("utf-8"))


def ident(i: int) -> bytes:
    return fm(1, fv(1, i))


def time_msg(f: int, sec: int) -> bytes:
    """A time as protobuf-net writes it: in the largest whole unit (hours, minutes, seconds), zig-zag."""
    sec = int(sec)
    v, scale = (sec // 3600, 1) if sec % 3600 == 0 else ((sec // 60, 2) if sec % 60 == 0 else (sec, 3))
    return fm(f, fv(1, (v << 1) ^ (v >> 63)), fv(2, scale))


def _repr(code: str, rid: int) -> bytes:
    return fv(2, 1) + fm(10, fm(102, fv(1, 0), fv(4, 7)), ident(rid), fv(2, 0), fs(3, code))


def _uom(unit: str, uid: int) -> bytes:
    return fv(2, 2) + fm(10, ident(uid), fs(2, unit), fv(3, 7), fv(4, 0), fd(5, 0.0), fd(6, 0.0))


def numeric(code: str, value: float, unit: str, rid: int = -9) -> bytes:
    """A numeric representation value {102: {1: representation, 2: {1: value, 2: unit}}, 3: 0}."""
    return fm(102, fm(1, _repr(code, rid)), fm(2, fd(1, value), fm(2, _uom(unit, rid - 1)))) + fv(3, 0)


def enumerated(code: str, member: str, num: int) -> bytes:
    return fm(101, fm(1, fv(2, 1), fm(10, ident(-8), fv(2, 0), fs(3, code))), fm(2, fv(1, num), fs(2, member))) \
        + fv(1, num) + fv(3, 0)


# ------------------------------------------------------------------------------------------------- the harvest
def harvest(n_pass: int = 2, n: int = 40, start: str = "2026-09-10 13:59:30", turn: int = 4, gap_s: int = 0) -> list:
    """The records of a made-up harvest: n_pass east-west passes of n one-second records with `turn` records of the
    header up (recording off) between them; gap_s adds a pause before the second pass. Each record: t (s since 1970,
    whole seconds), lon, lat, z (m), dist (m), swath (m), area (m2), speed (m/s), heading, moist, wet_lb, on."""
    t = int((pd.Timestamp(start) - pd.Timestamp("1970-01-01")).total_seconds())
    out = []
    lat_step = SWATH_M / M_PER_DEG
    for p in range(n_pass):
        east = p % 2 == 0
        if p and gap_s:
            t += gap_s
        for i in range(n + (turn if p < n_pass - 1 else 0)):
            on = i < n
            x = SPEED_MS * min(i, n - 1)
            x = x if east else SPEED_MS * (n - 1) - x
            lat = LAT0 + p * lat_step
            lon = LON0 + x / (M_PER_DEG * math.cos(math.radians(LAT0)))
            dist = SPEED_MS if on else 0.0
            out.append({"t": t, "lon": lon, "lat": lat, "z": 900.0 + 0.01 * i, "dist": dist, "swath": SWATH_M,
                        "area": dist * SWATH_M, "speed": SPEED_MS if on else 0.0, "heading": 90.0 if east else 270.0,
                        "moist": MOISTURE, "wet_lb": WET_LB_M2 * dist * SWATH_M if on else 0.0, "on": on})
            t += 1
    return out


# what each value is: (key, code, unit, value of a record in that unit)
def _values(r: dict, units: dict) -> list:
    wet_u = units.get("wet", "lb")
    spd_u = units.get("speed", "mi1hr-1")
    sw_u = units.get("swath", "m")
    wet = r["wet_lb"] / LB_PER_KG if wet_u == "kg" else r["wet_lb"]
    spd = r["speed"] * 3.6 if spd_u == "km1hr-1" else r["speed"] / 0.44704
    sw = r["swath"] / 0.3048 if sw_u == "ft" else r["swath"]
    return [("area", "vrDeltaArea", "[m2]", r["area"]), ("dist", "vrDistanceTraveled", "m", r["dist"]),
            ("speed", "vrVehicleSpeed", spd_u, spd), ("heading", "vrHeading", "arcdeg", r["heading"]),
            ("moist", "vrHarvestMoisture", "prcnt", r["moist"]), ("wet", "vrYieldWetMass", wet_u, wet),
            ("swath", "vrSwathWidth", sw_u, sw)]


def record(r: dict, units: dict | None = None, inline: bool = True, wd_ids: dict | None = None) -> bytes:
    """One spatial record (field 1 of an OperationData file). inline False: the values carry no representation and
    no unit (only their working data id: the Meter file names them)."""
    units = units or {}
    wd_ids = wd_ids or {}
    geo = fm(1, fm(106, fd(1, r["lon"]), fd(2, r["lat"]), fd(3, r["z"])), fv(1, 0), fv(2, 5))
    parts = [geo, time_msg(2, r["t"])]
    for key, code, unit, v in _values(r, units):
        wd = wd_ids.get(code, -100)
        val = numeric(code, v, unit) if inline else fm(102, fm(2, fd(1, v))) + fv(3, 0)
        parts.append(fm(3, fv(1, wd), fm(2, val), fv(3, 0)))
        if key == "heading":
            st = ("dtiRecordingStatusOn", "On", 5003) if r["on"] else ("dtiRecordingStatusOff", "Off", 5004)
            parts.append(fm(3, fv(1, wd_ids.get("dtRecordingStatus", -101)),
                            fm(2, enumerated("dtRecordingStatus", st[1], st[2])), fv(3, 0)))
    return fm(1, *parts)


def write_export(folder: str, sessions: list, id_base: int = -1000, units: dict | None = None, inline: bool = True,
                 op_type: int = 8, field: str = FIELD, crop: str = "Wheat", tw_lb_bu: float = 60.0,
                 moisture_std: float = 13.5, operator: str | None = OPERATOR, display: str = "SynDisplay",
                 errors: list | None = None, empty_op: bool = False, truncate: int = 0) -> dict:
    """An ADAPT export of the sessions (each a list of records from harvest()) in folder: metadata.json,
    errors.log (when errors are given), adm/AdmVersion.info, adm/Catalog.adm, adm/documents/LoggedData-<id>.adm,
    OperationData-<id>.adm, Meter-<id>.adm, Section-<id>.adm. ids count down from id_base (negative, as in the
    exports). empty_op adds a session whose operation file is empty; truncate cuts that many bytes off the last
    operation file. Returns {"folder", "logged_ids", "op_ids"}."""
    adm = os.path.join(folder, "adm")
    docs = os.path.join(adm, "documents")
    os.makedirs(docs, exist_ok=True)
    nid = [id_base]

    def new():
        nid[0] -= 1
        return nid[0]
    grower, farm, fld, crop_id, prod = new(), new(), new(), new(), new()
    mach_el, head_el, mach_cfg, head_cfg, con1, con2, eq = (new() for _ in range(7))
    person = new()
    cat = [fm(3, ident(con1), fv(2, mach_cfg), fv(3, 0)), fm(3, ident(con2), fv(2, head_cfg), fv(3, 0)),
           fm(5, ident(crop_id), fs(2, crop),
              fm(4, numeric("vrCropWeightVolume", tw_lb_bu, "lb1bu-1")),
              fm(5, numeric("vrStandardPayableMoisture", moisture_std, "prcnt"))),
           fm(8, fm(1, fv(1, mach_el), fm(2, fs(1, "00000000-0000-0000-0000-000000000001"))), fs(2, MACHINE),
              fs(3, SERIAL)),
           fm(8, fm(1, fv(1, head_el)), fs(2, "Header")),
           fm(10, fm(102, fm(1, numeric("vrInlineOffset", 0.0, "m"))), ident(mach_cfg), fv(2, mach_el),
              fs(3, MACHINE)),
           fm(10, fm(101, fm(1, numeric("vrEquipmentWidth", SWATH_M, "m"))), ident(head_cfg), fv(2, head_el),
              fs(3, "Header")),
           fm(11, ident(eq), fs(2, MACHINE + "+Header"), fv(3, con1), fv(4, con2)),
           fm(13, ident(farm), fs(2, FARM), fv(3, grower)),
           fm(14, ident(fld), fs(2, field), fv(3, farm), fm(4, numeric("vrReportedFieldArea", 12.5, "ac"))),
           fm(16, ident(grower), fs(2, GROWER))]
    roles = []
    if operator:
        cat.append(fm(22, ident(person), fs(5, operator)))
    meta, logged, ops = [], [], []
    all_sessions = list(sessions) + ([[]] if empty_op else [])
    for k, recs in enumerate(all_sessions):
        ld, op, role = new(), new(), new()
        if operator:
            cat.append(fm(23, ident(role), fv(2, person)))
            roles.append(role)
        codes = ["vrDeltaArea", "vrDistanceTraveled", "vrVehicleSpeed", "vrHeading", "dtRecordingStatus",
                 "vrHarvestMoisture", "vrYieldWetMass", "vrSwathWidth"]
        wd_ids = {c: new() for c in codes}
        start = recs[0]["t"] if recs else 1_790_000_000
        body = (fm(1, fv(1, ld), fm(2, fs(1, f"00000000-0000-0000-0000-{k:012d}"))),
                fm(2, ident(new()), fv(3, 5), time_msg(4, start)),
                fv(3, role) if operator else b"",
                fm(8, ident(op), fv(3, op_type), fv(5, prod), fv(8, 0), fv(9, len(recs)), fv(10, eq)),
                fv(15, 0), fv(16, grower), fv(17, farm), fv(18, fld))
        with open(os.path.join(docs, f"LoggedData{ld}.adm"), "wb") as fh:
            fh.write(b"".join(body))
        data = b"".join(record(r, units, inline, wd_ids) for r in recs)
        if truncate and k == len(sessions) - 1:
            data = data[:-truncate]
        with open(os.path.join(docs, f"OperationData{op}.adm"), "wb") as fh:
            fh.write(data)
        units_ = units or {}
        unit_of = {"vrDeltaArea": "[m2]", "vrDistanceTraveled": "m", "vrVehicleSpeed": units_.get("speed", "mi1hr-1"),
                   "vrHeading": "arcdeg", "vrHarvestMoisture": "prcnt", "vrYieldWetMass": units_.get("wet", "lb"),
                   "vrSwathWidth": units_.get("swath", "m")}
        meter = b"".join(
            fm(1, fm(102, fm(1, _uom(unit_of[c], -7))) if c in unit_of else b"", ident(wd_ids[c]), fv(2, -6),
               fm(3, fv(2, 2), fm(10, ident(-5), fv(2, 0), fs(3, c)))) for c in codes)
        with open(os.path.join(docs, f"Meter{op}.adm"), "wb") as fh:
            fh.write(meter)
        with open(os.path.join(docs, f"Section{op}.adm"), "wb") as fh:
            fh.write(fm(1, fv(1, 0), fm(2, ident(new()), fv(3, op))))
        meta.append({"DisplayType": display, "DisplayVersion": None, "LoggedDataId": ld})
        logged.append(ld)
        ops.append(op)
    cat.append(fm(25, fm(104, fv(1, crop_id), fv(3, 0)), ident(prod), fv(16, 9), fs(18, crop)))
    with open(os.path.join(adm, "Catalog.adm"), "wb") as fh:
        fh.write(b"".join(cat))
    with open(os.path.join(adm, "AdmVersion.info"), "w", encoding="utf-8") as fh:
        json.dump({"AdmVersion": None, "PluginVersion": "1.0.0.0", "SerializationVersion": 2}, fh)
    with open(os.path.join(adm, "ProprietaryValues.adm"), "wb"):
        pass
    with open(os.path.join(folder, "metadata.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh)
    if errors:
        with open(os.path.join(folder, "errors.log"), "w", encoding="utf-8") as fh:
            json.dump([{"fileName": e, "dataType": "Harvest", "message": "Synthetic: nothing converted"}
                       for e in errors], fh)
    return {"folder": folder, "logged_ids": logged, "op_ids": ops}


def zip_folder(folder: str, zpath: str) -> str:
    """The folder's files in a zip (paths relative to the folder)."""
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
        for dp, _, fn in os.walk(folder):
            for f in fn:
                p = os.path.join(dp, f)
                zf.write(p, os.path.relpath(p, folder))
    return zpath


def zip_zips(zips: list, zpath: str) -> str:
    """A zip of zips (as a cloud download of several exports)."""
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_STORED) as zf:
        for z in zips:
            zf.write(z, os.path.basename(z))
    return zpath

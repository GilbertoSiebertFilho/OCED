# -*- coding: utf-8 -*-
"""ADAPT data model exports (``adm/Catalog.adm`` with ``adm/documents/OperationData-<id>.adm`` ...), as a cloud data
manager hands out a converted monitor card (John Deere Data Manager and other ADAPT plugin exports) -> standard
readings.

METHOD (the layout below was read by hand from the exports of one combine display converted by a cloud service, and
checked record by record against an independent decode of the same files; the files and the comparison scripts are
not part of this repository; tests: tests/test_adapt_adm.py on synthetic exports written by the test helper
tests/synthetic_adapt.py)

What an export holds. A folder (zipped or not, a zip of zipped exports is fine) with:
    metadata.json        [{DisplayType, DisplayVersion, LoggedDataId}] - the display each session was logged on
    errors.log           what the converting service could not convert (JSON; named in the warnings)
    adm/AdmVersion.info  {"SerializationVersion": 2, ...}
    adm/Catalog.adm      the catalog: grower, farm, field, crop, product, machines, equipment, people
    adm/documents/LoggedData-<id>.adm      one session (the ADAPT LoggedData) and its operation (OperationData)
    adm/documents/OperationData-<id>.adm   the spatial records of that operation
    adm/documents/Meter-<id>.adm           the operation's working data (what each record value is, its unit)
    adm/documents/Section-<id>.adm         the operation's device element uses
Every .adm file is protocol buffers as protobuf-net writes the ADAPT classes (ADAPT's ADMPlugin, serialization
version 2): no .proto ships with it, so the files are read along KNOWN paths of the wire format only (never guessing
whether a byte string is a sub-message). The paths (field numbers) seen, which this module reads:
    an identifier                 {1: reference id (int64, negative in these exports), 2: unique ids}
    Catalog  3 connector          {1: id, 2: device element configuration id}
             5 crop               {1: id, 2: name, 4: reference weight (vrCropWeightVolume, e.g. lb1bu-1),
                                   5: standard payable moisture (vrStandardPayableMoisture, prcnt)}
             8 device element     {1: id, 2: description, 3: serial number}
             10 device element configuration   {101 implement / 102 machine configuration, 1: id,
                                   2: device element id, 3: description}
             11 equipment configuration        {1: id, 2: description, 3: connector 1 id, 4: connector 2 id}
             13 farm {1: id, 2: name}   14 field {1: id, 2: name, 3: farm id}   16 grower {1: id, 2: name}
             22 person {1: id, 2-4: first / middle / last name, 5: combined name}   23 person role {1: id, 2: person id}
             25 product {1: id, 18: description, 104: {1: crop id}}
    LoggedData {1: id, 2: time scope {4: start time}, 3: person role ids, 8: operation data, 16: grower id,
                17: farm id, 18: field id}
    OperationData {1: id, 3: operation type (8 = Harvesting), 5: product ids, 9: spatial record count,
                10: equipment configuration ids}
    OperationData-<id>.adm  repeated 1: spatial record
             {1: geometry {106: point {1: longitude, 2: latitude, 3: elevation (m), doubles}},
              2: time {1: zig-zag value, 2: scale (0 days, 1 hours, 2 minutes, 3 seconds, 4 ms, 5 ticks of 100 ns),
                       3: kind (0 unspecified, 1 UTC, 2 local)} since 1970-01-01,
              3: value {1: working data id,
                        2: {102 numeric: {1: representation {10: {3: code}}, 2: {1: value (double),
                                                                                  2: unit {10: {2: code}}}},
                            101 enumerated: {1: representation {10: {3: code}}, 2: member {1: code, 2: value}}}}}
    Meter-<id>.adm  repeated 1: working data {1: id, 3: representation {10: {3: code}}, 102: {1: unit {10: {2: code}}}}
A record names what each of its values is (the representation code, e.g. vrYieldWetMass) and its unit (e.g. lb):
those are used, never a position in the record; a value without them takes the code and unit of its working data in
the operation's Meter file. Times: protobuf-net writes a time in the largest whole unit, so a record on a whole
minute is in minutes and one on a whole hour in hours (a decode that reads the seconds only loses those records, or
dates them in 1970, and gives their values to the record before them).

Readings. One unit (one dataset) per session (LoggedData) with a harvest operation (operation type 8, or records
that carry a wet mass). The same session found in two exports (the same number of records, the same first and last
time and position: an export and a later one that holds it too, handed out together; the ids inside the files
differ from export to export) is read once, from the export that holds more sessions. Per record:
    Time         the record's time as the file stores it (the display's clock; the file gives no time zone:
                 report time_basis "unknown" unless the time says UTC or local), 'YYYY-MM-DD HH:MM:SS.s'
    Duration_s   the step from the previous record; the first record and the first after a pause longer than
                 PAUSE_S (or a step back of the clock) take the session's logging interval (the median step)
    Distance_f   vrDistanceTraveled (the record's own distance; without it, the step between the positions)
    Swth_Wdth_   vrSwathWidth (the active width the display logged; without it, vrDeltaArea / distance)
    wet mass     vrYieldWetMass: a mass per record (lb, kg ...), or a mass per area x the record's area, or a mass
                 per time x Duration, by its unit
    Yld_*        common.yield_columns from the wet mass and Distance x Swath (the area the cleaning and SMS's point
                 import use; vrDeltaArea, the display's own area of the record, is kept in the report for comparison:
                 it differs where the width changed during the record, and the two add up to nearly the same area)
    Moisture__   vrHarvestMoisture (prcnt)        Speed_mph_   vrVehicleSpeed (else distance / Duration)
    Track_deg_   vrHeading (else the bearing of the step)       Elevation_   the point's elevation (m -> ft)
    Machine      the machine of the operation's equipment configuration (its description, else its serial)
    Field, Product   the session's field and the operation's product as the catalog names them
    Operator     the person of the session's person role (OPTIONAL column, when the catalog names one)
Records that are not readings are counted in report["pre_step"] by reason and kept aside (as the other raw readers
keep the records of the header up): recording_off (dtRecordingStatus Off), no_time, no_position, no_area (no
distance or no width: no area to give a yield; the wet mass they carry is in the report).

Crop, weight to volume and dry moisture. The crop of the operation's product (catalog: product -> crop): its name
gives the crop key (common.crop_key_of), its reference weight and standard payable moisture the decoder's own yields
(DecodeOptions > the catalog's > the crop table). SMS's import of such data was not compared: the decoded file is
imported as SMS's generic import of a point file (engine/sms_import.py: format family "point", the product table's
weight and moisture, every reading kept), the catalog's values are kept in report["monitor_product"]["file"].

Damaged or partial exports never stop the others: a catalog or a document that cannot be read, an operation file
that is empty or ends inside a record, are named in the warnings and the readable part is read; explain() says why
an ADAPT export gives no harvest data.
"""
from __future__ import annotations

import dataclasses
import json
import os
import re
import struct
import time as _time

import numpy as np
import pandas as pd

from . import common as C

FORMAT_ID = "adapt_adm"
LABEL = "ADAPT export (Catalog.adm with OperationData-*.adm, e.g. John Deere Data Manager)"
DEFAULT_SHRINK = "one_sided"          # as the other raw readers (SMS's import: expand dry moisture off)
PROBE_NOTES = True                    # detect() lists what the probe could not read
HARVEST_TYPES = (8,)                  # ADAPT OperationTypeEnum: 8 = Harvesting
PAUSE_S = 10.0                        # a step longer than this is a pause: the record takes the logging interval
EPOCH = pd.Timestamp("1970-01-01")
TIME_SCALES = {0: 86_400.0, 1: 3_600.0, 2: 60.0, 3: 1.0, 4: 1e-3, 5: 1e-7}    # protobuf-net TimeSpanScale -> s
TIME_KINDS = {1: "UTC", 2: "local"}
# the representations read (ADAPT representation codes)
WET_MASS = "vrYieldWetMass"
DISTANCE, SWATH, AREA = "vrDistanceTraveled", "vrSwathWidth", "vrDeltaArea"
SPEED, HEADING, MOISTURE = "vrVehicleSpeed", "vrHeading", "vrHarvestMoisture"
RECORDING = "dtRecordingStatus"
RECORDING_OFF = ("dtiRecordingStatusOff", "Off")
CROP_WEIGHT, CROP_MOISTURE = "vrCropWeightVolume", "vrStandardPayableMoisture"
REASONS = ["recording_off", "no_time", "no_position", "no_area"]
REASON_TEXT = {"recording_off": "with the recording off (dtRecordingStatus Off)", "no_time": "without a time",
               "no_position": "without a position", "no_area": "without a distance or a width (no area)"}
VALIDATION_NOTE = ("read by hand from the ADAPT exports of one combine display converted by a cloud service and "
                   "checked record by record against an independent decode of the same files (every record, its "
                   "time, position, area and wet mass); not compared with SMS, which was not given these exports: "
                   "the readings are imported as SMS's generic import of a point file")
_SKIP_DIRS = {"__MACOSX", ".git", "$RECYCLE.BIN", "System Volume Information"}
_LD_FILE = re.compile(r"^loggeddata-(-?\d+)\.adm$", re.I)

# ------------------------------------------------------------------------------------------------- units
# base unit -> (SI factor, (length, mass, time) exponents); a code is a run of <base><exponent> ('lb1ac-1' = lb / ac,
# 'mi1hr-1' = mi / h, '[m2]' = m2). Volumes are length cubed (bu, l, hl).
_BASES = {"m": (1.0, (1, 0, 0)), "ft": (0.3048, (1, 0, 0)), "in": (0.0254, (1, 0, 0)), "cm": (0.01, (1, 0, 0)),
          "mm": (0.001, (1, 0, 0)), "km": (1000.0, (1, 0, 0)), "mi": (1609.344, (1, 0, 0)),
          "yd": (0.9144, (1, 0, 0)), "ac": (4046.8564224, (2, 0, 0)), "ha": (10_000.0, (2, 0, 0)),
          "bu": (0.03523907016688, (3, 0, 0)), "l": (0.001, (3, 0, 0)), "hl": (0.1, (3, 0, 0)),
          "gal": (0.003785411784, (3, 0, 0)),
          "kg": (1.0, (0, 1, 0)), "g": (0.001, (0, 1, 0)), "lb": (0.45359237, (0, 1, 0)), "t": (1000.0, (0, 1, 0)),
          "mg": (1e-6, (0, 1, 0)), "Mg": (1000.0, (0, 1, 0)), "ton": (907.18474, (0, 1, 0)),
          "sec": (1.0, (0, 0, 1)), "s": (1.0, (0, 0, 1)), "min": (60.0, (0, 0, 1)), "hr": (3600.0, (0, 0, 1)),
          "h": (3600.0, (0, 0, 1))}
_PLAIN = {"prcnt": ("pct", 1.0), "%": ("pct", 1.0), "arcdeg": ("deg", 1.0), "deg": ("deg", 1.0),
          "ppm": ("pct", 1e-4)}
# target units: name -> (SI factor, exponents)
TARGETS = {"m": (1.0, (1, 0, 0)), "m2": (1.0, (2, 0, 0)), "mph": (0.44704, (1, 0, -1)), "lb": (0.45359237, (0, 1, 0)),
           "lb/m2": (0.45359237, (-2, 1, 0)), "lb/s": (0.45359237, (0, 1, -1)),
           "lb/bu": (0.45359237 / 0.03523907016688, (-3, 1, 0))}


class AdaptError(ValueError):
    """An ADAPT export, or the part of it asked for, cannot be read (a plain message for the user)."""


def unit_si(code: str):
    """(SI factor, (length, mass, time) exponents) of an ADAPT unit code, ('pct' | 'deg', factor) for a plain one,
    None when the code is not known."""
    s = str(code or "").strip()
    if s in _PLAIN:
        return _PLAIN[s]
    s = s.replace("[", "").replace("]", "")
    parts = re.findall(r"([A-Za-z]+)(-?\d+)?", s)
    if not parts or "".join(b + (e or "") for b, e in parts) != s:
        return None
    f, dims = 1.0, [0, 0, 0]
    for b, e in parts:
        base = _BASES.get(b) or _BASES.get(b.lower())
        if base is None:
            return None
        k = int(e) if e else 1
        f *= base[0] ** k
        dims = [d + k * x for d, x in zip(dims, base[1])]
    return f, tuple(dims)


def convert(values, code: str, target: str) -> np.ndarray:
    """values in unit `code` -> the target unit (TARGETS, or 'pct' / 'deg'); AdaptError when they do not match."""
    v = np.asarray(values, float)
    u = unit_si(code)
    if u is None:
        raise AdaptError(f"the unit {code!r} is not one OCED knows")
    if target in ("pct", "deg"):
        if u[0] != target:
            raise AdaptError(f"the unit {code!r} is not a {'percentage' if target == 'pct' else 'angle'}")
        return v * u[1]
    tf, td = TARGETS[target]
    if isinstance(u[0], str) or tuple(u[1]) != td:
        raise AdaptError(f"the unit {code!r} cannot be read as {target}")
    return v * (u[0] / tf)


# ------------------------------------------------------------------------------------------------- wire format
_D = struct.Struct("<d")


def _varint(b, i: int):
    r = s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 0x7F) << s
        if c < 0x80:
            return r, i
        s += 7
        if s > 70:
            raise AdaptError("a varint longer than 10 bytes")


def _fields(b, i: int = 0, end: int | None = None):
    """(field, wire type, value or start, end) of every field of the message b[i:end]: wire 0 -> (value, 0), wire 1
    and 5 -> (start, end) of the fixed bytes, wire 2 -> (start, end) of the bytes. AdaptError when it does not end
    where it should (not a message, or a message cut short)."""
    end = len(b) if end is None else end
    try:
        while i < end:
            key, i = _varint(b, i)
            f, w = key >> 3, key & 7
            if w == 0:
                v, i = _varint(b, i)
                yield f, 0, v, 0
            elif w == 1:
                yield f, 1, i, i + 8
                i += 8
            elif w == 2:
                n, i = _varint(b, i)
                yield f, 2, i, i + n
                i += n
            elif w == 5:
                yield f, 5, i, i + 4
                i += 4
            else:
                raise AdaptError(f"wire type {w} at byte {i}")
    except IndexError:
        raise AdaptError("a message cut short") from None
    if i != end:
        raise AdaptError("a message cut short")


def _int64(v: int) -> int:
    return v - (1 << 64) if v >= 1 << 63 else v


def _sub(b, s, e, *path):
    """(start, end) of the message at path (field numbers, the first of each) inside b[s:e], or None."""
    for p in path:
        hit = None
        for f, w, a, z in _fields(b, s, e):
            if f == p and w == 2:
                hit = (a, z)
                break
        if hit is None:
            return None
        s, e = hit
    return s, e


def _text(b, s, e, *path) -> str | None:
    r = _sub(b, s, e, *path)
    return None if r is None else bytes(b[r[0]:r[1]]).decode("utf-8", "replace")


def _ref(b, s, e) -> int | None:
    """The reference id of an identifier message {1: id}."""
    for f, w, a, _ in _fields(b, s, e):
        if f == 1 and w == 0:
            return _int64(a)
    return None


def _id_of(b, s, e) -> int | None:
    """The reference id of an entity whose field 1 is its identifier."""
    r = _sub(b, s, e, 1)
    return None if r is None else _ref(b, *r)


def _numeric(b, s, e) -> tuple:
    """(code, value, unit) of a numeric representation value {1: representation, 2: {1: value, 2: unit}}."""
    code = val = unit = None
    for f, w, a, z in _fields(b, s, e):
        if f == 1 and w == 2:
            code = _text(b, a, z, 10, 3)
        elif f == 2 and w == 2:
            for g, gw, c, d in _fields(b, a, z):
                if g == 1 and gw == 1:
                    val = _D.unpack_from(b, c)[0]
                elif g == 2 and gw == 2:
                    unit = _text(b, c, d, 10, 2)
    return code, val, unit


def _numeric_cached(b, s, e, cache: dict) -> tuple:
    """_numeric with the representation and unit messages (the same bytes on every record) read once: cache holds
    {bytes: code or unit}."""
    code = val = unit = None
    for f, w, a, z in _fields(b, s, e):
        if f == 1 and w == 2:
            key = ("r", bytes(b[a:z]))
            if key not in cache:
                cache[key] = _text(b, a, z, 10, 3)
            code = cache[key]
        elif f == 2 and w == 2:
            for g, gw, c, d in _fields(b, a, z):
                if g == 1 and gw == 1:
                    val = _D.unpack_from(b, c)[0]
                elif g == 2 and gw == 2:
                    key = ("u", bytes(b[c:d]))
                    if key not in cache:
                        cache[key] = _text(b, c, d, 10, 2)
                    unit = cache[key]
    return code, val, unit


def _value_of(b, s, e) -> tuple:
    """(code, value, unit) of a representation value of the catalog (a numeric one under field 102)."""
    r = _sub(b, s, e, 102)
    return _numeric(b, *r) if r else (None, None, None)


# ------------------------------------------------------------------------------------------------- catalog
@dataclasses.dataclass
class Catalog:
    growers: dict = dataclasses.field(default_factory=dict)      # id -> name
    farms: dict = dataclasses.field(default_factory=dict)
    fields: dict = dataclasses.field(default_factory=dict)       # id -> (name, farm id)
    crops: dict = dataclasses.field(default_factory=dict)        # id -> {name, tw: (value, unit), moisture: (..)}
    products: dict = dataclasses.field(default_factory=dict)     # id -> (name, crop id)
    elements: dict = dataclasses.field(default_factory=dict)     # id -> (description, serial)
    configs: dict = dataclasses.field(default_factory=dict)      # id -> (device element id, machine: bool, desc)
    connectors: dict = dataclasses.field(default_factory=dict)   # id -> device element configuration id
    equipment: dict = dataclasses.field(default_factory=dict)    # id -> (description, [connector ids])
    persons: dict = dataclasses.field(default_factory=dict)      # id -> name
    roles: dict = dataclasses.field(default_factory=dict)        # id -> person id


def read_catalog(path: str) -> Catalog:
    """The catalog (Catalog.adm) of an export; AdaptError when it cannot be read."""
    try:
        with open(path, "rb") as fh:
            b = fh.read()
    except OSError as e:
        raise AdaptError(f"{os.path.basename(path)} cannot be read ({e})") from None
    K = Catalog()
    for f, w, s, e in _fields(b):
        if w != 2:
            continue
        i = _id_of(b, s, e)
        if f == 3:
            K.connectors[i] = next((_int64(a) for g, gw, a, _ in _fields(b, s, e) if g == 2 and gw == 0), None)
        elif f == 5:
            tw = _sub(b, s, e, 4)
            ms = _sub(b, s, e, 5)
            vt, vm = (_value_of(b, *tw) if tw else (None,) * 3), (_value_of(b, *ms) if ms else (None,) * 3)
            K.crops[i] = {"name": _text(b, s, e, 2), "tw": (vt[1], vt[2]) if vt[0] == CROP_WEIGHT else None,
                          "moisture": (vm[1], vm[2]) if vm[0] == CROP_MOISTURE else None}
        elif f == 8:
            K.elements[i] = (_text(b, s, e, 2), _text(b, s, e, 3))
        elif f == 10:
            el = next((_int64(a) for g, gw, a, _ in _fields(b, s, e) if g == 2 and gw == 0), None)
            K.configs[i] = (el, _sub(b, s, e, 102) is not None, _text(b, s, e, 3))
        elif f == 11:
            con = [_int64(a) for g, gw, a, _ in _fields(b, s, e) if g in (3, 4) and gw == 0]
            K.equipment[i] = (_text(b, s, e, 2), con)
        elif f == 13:
            K.farms[i] = _text(b, s, e, 2)
        elif f == 14:
            farm = next((_int64(a) for g, gw, a, _ in _fields(b, s, e) if g == 3 and gw == 0), None)
            K.fields[i] = (_text(b, s, e, 2), farm)
        elif f == 16:
            K.growers[i] = _text(b, s, e, 2)
        elif f == 22:
            parts = [_text(b, s, e, k) for k in (2, 3, 4)]
            K.persons[i] = (_text(b, s, e, 5) or " ".join(p for p in parts if p)).strip()
        elif f == 23:
            K.roles[i] = next((_int64(a) for g, gw, a, _ in _fields(b, s, e) if g == 2 and gw == 0), None)
        elif f == 25:
            cr = _sub(b, s, e, 104)
            crop = None
            if cr:
                crop = next((_int64(a) for g, gw, a, _ in _fields(b, *cr) if g == 1 and gw == 0), None)
            K.products[i] = (_text(b, s, e, 18), crop)
    return K


# ------------------------------------------------------------------------------------------------- sessions
@dataclasses.dataclass
class Session:
    """One LoggedData of an export with its operation (what list_units needs, read without the records)."""
    export: str                    # the export folder (holding adm/)
    rel: str                       # that folder relative to the root scanned ('.' = the root)
    logged_id: int
    op_id: int | None
    op_type: int | None
    op_path: str                   # OperationData-<id>.adm
    n_count: int | None            # the spatial record count the LoggedData states
    field: str = ""
    farm: str = ""
    grower: str = ""
    product: str = ""
    crop_name: str = ""
    crop: str | None = None        # key of common.CROPS
    crop_tw: tuple | None = None   # (value, unit) of the crop's reference weight
    crop_moisture: tuple | None = None
    machine: str = ""
    serial: str = ""
    operator: str = ""
    display: str = ""
    start: float | None = None     # seconds since 1970 (the display's clock)
    end: float | None = None
    n_records: int = 0
    size: int = 0
    key: tuple = ()                # (records, start, end, first and last position): the same session in two exports

    @property
    def id(self) -> str:
        return f"{self.rel}|{self.logged_id}"


def find_exports(root: str) -> list:
    """Every ADAPT export folder under root: a folder holding adm/Catalog.adm (any case) or Catalog.adm itself with a
    documents folder beside it holding OperationData-*.adm files. Returns [(export folder, adm folder)]."""
    out = []
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d not in _SKIP_DIRS and not d.startswith("."))
        if not any(f.lower() == "catalog.adm" for f in fn):
            continue
        docs = next((os.path.join(dp, d) for d in dn if d.lower() == "documents"), None)
        if docs is None:
            continue
        parent = os.path.dirname(dp) if os.path.basename(dp).lower() == "adm" else dp
        out.append((parent, dp))
    return out


def _seconds(b, s, e) -> tuple:
    """(seconds since 1970, kind) of a time message {1: zig-zag value, 2: scale, 3: kind}."""
    v, sc, kind = None, 0, 0
    for f, w, a, _ in _fields(b, s, e):
        if w != 0:
            continue
        if f == 1:
            v = (a >> 1) ^ -(a & 1)
        elif f == 2:
            sc = a
        elif f == 3:
            kind = a
    if v is None or sc not in TIME_SCALES:
        return None, kind
    return v * TIME_SCALES[sc], kind


def _record_spans(b) -> list:
    """(start, end) of every spatial record of an OperationData file (top-level field 1); a file that ends inside a
    record keeps the records before it (AdaptError says how many when there are none)."""
    spans, i, n = [], 0, len(b)
    while i < n:
        try:
            key, j = _varint(b, i)
            if key != 0x0A:                              # field 1, wire 2
                raise AdaptError(f"unexpected field {key >> 3} at byte {i}")
            m, j = _varint(b, j)
        except (IndexError, AdaptError):
            break
        if j + m > n:
            break
        spans.append((j, j + m))
        i = j + m
    return spans, i


def _record_time(b, s, e):
    r = _sub(b, s, e, 2)
    return _seconds(b, *r)[0] if r else None


def _read_logged(path: str, K: Catalog) -> dict:
    """What a LoggedData-<id>.adm says: ids, start, the operation (id, type, product, count, equipment), operator."""
    with open(path, "rb") as fh:
        b = fh.read()
    out = {"logged_id": None, "op_id": None, "op_type": None, "products": [], "count": None, "equipment": [],
           "roles": [], "field": None, "farm": None, "grower": None, "start": None}
    for f, w, s, e in _fields(b):
        if f == 1 and w == 2:
            out["logged_id"] = next((_int64(a) for g, gw, a, _ in _fields(b, s, e) if g == 1 and gw == 0), None)
        elif f == 2 and w == 2:
            r = _sub(b, s, e, 4)
            if r:
                out["start"] = _seconds(b, *r)[0]
        elif f == 3 and w == 0:
            out["roles"].append(_int64(s))
        elif f == 8 and w == 2 and out["op_id"] is None:
            out["op_id"] = _id_of(b, s, e)
            for g, gw, a, _ in _fields(b, s, e):
                if gw != 0:
                    continue
                if g == 3:
                    out["op_type"] = a
                elif g == 5:
                    out["products"].append(_int64(a))
                elif g == 9:
                    out["count"] = a
                elif g == 10:
                    out["equipment"].append(_int64(a))
        elif w == 0 and f in (16, 17, 18):
            out[{16: "grower", 17: "farm", 18: "field"}[f]] = _int64(s)
    return out


def _machine(K: Catalog, equipment: list) -> tuple:
    """(description, serial) of the machine of an operation's equipment configuration: the device element of its
    machine configuration (else of its first connector, else the configuration's own description before a '+')."""
    for eq in equipment:
        desc, cons = K.equipment.get(eq, (None, []))
        els = []
        for c in cons:
            cfg = K.configs.get(K.connectors.get(c))
            if cfg:
                els.append((not cfg[1], cfg[0], cfg[2]))
        for _, el, cdesc in sorted(els, key=lambda x: x[0]):
            d, sn = K.elements.get(el, (None, None))
            if d or sn or cdesc:
                return (d or cdesc or sn or "").strip(), (sn or "").strip()
        if desc:
            return desc.split("+")[0].strip(), ""
    return "", ""


def _displays(export: str) -> dict:
    """{LoggedData id: display type} of the export's metadata.json ({} without it)."""
    p = next((os.path.join(export, f) for f in os.listdir(export) if f.lower() == "metadata.json"), None)
    if not p:
        return {}
    try:
        with open(p, encoding="utf-8-sig") as fh:
            meta = json.load(fh)
        return {int(m.get("LoggedDataId")): str(m.get("DisplayType") or "") for m in meta
                if isinstance(m, dict) and m.get("LoggedDataId") is not None}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def _errors_log(export: str) -> list:
    """The sentences of the export's errors.log (what the converting service could not convert), [] without one."""
    p = next((os.path.join(export, f) for f in os.listdir(export) if f.lower() == "errors.log"), None)
    if not p:
        return []
    try:
        with open(p, encoding="utf-8-sig") as fh:
            raw = fh.read()
        items = json.loads(raw) if raw.strip() else []
    except (OSError, ValueError):
        return [f"{os.path.basename(export)}: its errors.log is not readable"]
    out = []
    for it in items if isinstance(items, list) else [items]:
        if isinstance(it, dict):
            what = " ".join(str(it.get(k) or "") for k in ("dataType", "crop") if it.get(k)).strip()
            out.append(f"{os.path.basename(export)}: errors.log: {it.get('fileName') or 'a file'}"
                       + (f" ({what})" if what else "") + f": {it.get('message') or 'not converted'}")
    return out


def _first_point(b, span) -> tuple | None:
    """(longitude, latitude) of a spatial record, None without one."""
    pt = _sub(b, span[0], span[1], 1, 106)
    if not pt:
        return None
    xy = {g: _D.unpack_from(b, x)[0] for g, gw, x, _ in _fields(b, *pt) if gw == 1 and g in (1, 2)}
    return xy.get(1), xy.get(2)


_CACHE: dict = {}


def _signature(found: list) -> tuple:
    """(path, size, modified) of every file scan() reads of the exports (the export folder's own files, the catalog
    and the documents): the same signature means the same scan."""
    sig = []
    for export, adm in found:
        for d in (export, adm, *(os.path.join(adm, x) for x in sorted(os.listdir(adm)) if x.lower() == "documents")):
            try:
                for f in sorted(os.listdir(d)):
                    p = os.path.join(d, f)
                    if os.path.isfile(p):
                        st = os.stat(p)
                        sig.append((p, st.st_size, st.st_mtime_ns))
            except OSError:
                sig.append((d, "?", 0, 0))
    return tuple(sig)


def scan(root: str) -> dict:
    """Every session of every ADAPT export under root: {"sessions": [Session with a harvest operation and records],
    "exports", "other": {operation type: n}, "empty": n, "twins": n, "warnings": [..], "unreadable": {..}}.

    probe, explain, list_units and decode all start from this scan, and detect() asks explain again when an export
    gives no harvest: the result is kept per root with the size and time of every file it read (as isoxml.scan does),
    so a root is walked again but its operation files are read once until one of them changes. Callers never modify
    the result (they copy the warnings they extend)."""
    root = os.path.abspath(root)
    found = find_exports(root) if os.path.isdir(root) else []
    sig = _signature(found)
    hit = _CACHE.get(os.path.normcase(root))
    if hit and hit[0] == sig:
        return hit[1]
    out = _scan(root, found)
    if len(_CACHE) > 8:
        _CACHE.clear()
    _CACHE[os.path.normcase(root)] = (sig, out)
    return out


def _scan(root: str, found: list) -> dict:
    """scan() without the cache: the catalog, the sessions and the operation files of the exports found."""
    out = {"sessions": [], "exports": [], "other": {}, "empty": 0, "twins": 0, "warnings": [], "unreadable": {}}
    sessions = []
    for export, adm in found:
        rel = os.path.relpath(export, root).replace("\\", "/")
        name = rel if rel != "." else os.path.basename(export)
        cat = next(os.path.join(adm, f) for f in os.listdir(adm) if f.lower() == "catalog.adm")
        try:
            K = read_catalog(cat)
        except AdaptError as e:
            out["unreadable"][export] = f"its Catalog.adm cannot be read ({e})"
            continue
        out["exports"].append(export)
        out["warnings"].extend(_errors_log(export))
        disp = _displays(export)
        docs = next(os.path.join(adm, d) for d in os.listdir(adm)
                    if d.lower() == "documents" and os.path.isdir(os.path.join(adm, d)))
        files = {f.lower(): os.path.join(docs, f) for f in os.listdir(docs)}
        for low, path in sorted(files.items()):
            if not _LD_FILE.match(low):
                continue
            try:
                L = _read_logged(path, K)
            except (OSError, AdaptError) as e:
                out["warnings"].append(f"{name}: {os.path.basename(path)} cannot be read ({e}): that session is "
                                       "left out")
                continue
            if L["op_id"] is None:
                continue
            op = files.get(f"operationdata-{abs(L['op_id'])}.adm") or files.get(f"operationdata-{L['op_id']}.adm")
            if op is None:
                out["warnings"].append(f"{name}: the records of session {L['logged_id']} (OperationData-"
                                       f"{abs(L['op_id'])}.adm) are missing: that session is left out")
                continue
            size = os.path.getsize(op)
            if size == 0:
                out["empty"] += 1
                continue
            fld = K.fields.get(L["field"], (None, None))
            prod = next((K.products[p] for p in L["products"] if p in K.products), (None, None))
            crop = K.crops.get(prod[1]) or {}
            mach, sn = _machine(K, L["equipment"])
            person = next((K.persons.get(K.roles.get(r)) for r in L["roles"] if K.persons.get(K.roles.get(r))), "")
            S = Session(export=export, rel=rel, logged_id=L["logged_id"], op_id=L["op_id"], op_type=L["op_type"],
                        op_path=op, n_count=L["count"], field=(fld[0] or "").strip(),
                        farm=(K.farms.get(L["farm"]) or "").strip(), grower=(K.growers.get(L["grower"]) or "").strip(),
                        product=(prod[0] or "").strip(), crop_name=(crop.get("name") or "").strip(),
                        crop_tw=crop.get("tw"), crop_moisture=crop.get("moisture"), machine=mach, serial=sn,
                        operator=person or "", display=disp.get(L["logged_id"], ""), size=size)
            S.crop = C.crop_key_of(S.crop_name) or C.crop_key_of(S.product)
            try:
                with open(op, "rb") as fh:
                    b = fh.read()
                spans, stop = _record_spans(b)
                if not spans:
                    raise AdaptError("no complete record")
                S.n_records = len(spans)
                S.start = _record_time(b, *spans[0])
                S.end = _record_time(b, *spans[-1])
                if stop < len(b):
                    out["warnings"].append(f"{name}: {os.path.basename(op)} ends inside a record after "
                                           f"{len(spans):,} record(s): those are read")
                harvest = L["op_type"] in HARVEST_TYPES
                if L["op_type"] in (None, 0):                   # no type, or unknown: the records tell (a wet mass)
                    harvest = WET_MASS.encode() in b[spans[0][0]:spans[0][1]]
            except (OSError, AdaptError) as e:
                out["warnings"].append(f"{name}: {os.path.basename(op)} cannot be read ({e}): that session is left "
                                       "out")
                continue
            if S.start is None:
                S.start = L["start"]
            if not harvest:
                out["other"][L["op_type"]] = out["other"].get(L["op_type"], 0) + 1
                continue
            S.key = (S.n_records, S.start, S.end, _first_point(b, spans[0]), _first_point(b, spans[-1]))
            sessions.append(S)
    # the same session in two exports (the same OperationData bytes): read once, from the export with more sessions
    per = {}
    for S in sessions:
        per[S.export] = per.get(S.export, 0) + 1
    seen = set()
    for S in sorted(sessions, key=lambda s: (-per[s.export], s.export, s.start or 0, s.logged_id)):
        if S.key in seen:
            out["twins"] += 1
            continue
        seen.add(S.key)
        out["sessions"].append(S)
    out["sessions"].sort(key=lambda s: (s.start or 0, s.export, s.logged_id))
    if out["twins"]:
        out["warnings"].append(f"{out['twins']:,} session(s) are in more than one export (the same records): each "
                               "is read once")
    return out


OP_TYPE_NAMES = {0: "unknown", 1: "fertilizing", 2: "sowing and planting", 3: "crop protection", 4: "tillage",
                 5: "baling", 6: "mowing", 7: "wrapping", 8: "harvesting", 9: "forage harvesting", 10: "transport",
                 11: "swathing"}


def explain(root: str) -> str:
    """Why the ADAPT export(s) under root give no harvest data ('' when they do, or when there is none)."""
    S = scan(root)
    if S["sessions"] or not (S["exports"] or S["unreadable"]):
        return ""
    if S["unreadable"] and not S["exports"]:
        return next(iter(S["unreadable"].values()))
    if S["other"]:
        kinds = ", ".join(f"{n:,} {OP_TYPE_NAMES.get(k, f'type {k}')}" for k, n in sorted(S["other"].items(),
                                                                                          key=lambda x: str(x[0])))
        return (f"none of its operations is a harvest ({kinds}): for a planter or a sprayer, open the as-applied "
                "POINT export (a shapefile)")
    if S["empty"]:
        return f"its {S['empty']:,} operation file(s) hold no record"
    miss = [w for w in S["warnings"] if "cannot be read" in w or "missing" in w]
    if miss:
        return "its sessions cannot be read (" + "; ".join(miss[:3]) + (" ..." if len(miss) > 3 else "") + ")"
    return "it holds no session (LoggedData) with records"


def probe(root: str) -> C.Probe | None:
    """Recognise ADAPT harvest exports anywhere under root (the catalog, the sessions and the first and last record
    of each operation file only)."""
    S = scan(root)
    ss = S["sessions"]
    if not ss:
        return None
    machines = sorted({s.machine or "(no machine)" for s in ss})
    fields = sorted({s.field for s in ss if s.field})
    crops = sorted({s.product or s.crop_name for s in ss if s.product or s.crop_name})
    disp = sorted({s.display for s in ss if s.display})
    exports = sorted({s.export for s in ss})
    every = sorted(set(S["exports"]) | set(exports))       # a twin export too: the root holds all the exports
    more = len(every) - len(exports)
    summary = (f"{len(ss):,} harvest session(s) in {len(exports):,} export(s)"
               + (f" ({more:,} other export(s) hold only the same sessions)" if more else "")
               + f", {len(machines)} machine(s) "
               f"({', '.join(machines)}); field: {', '.join(fields) or '(none)'}; crop: {', '.join(crops) or '(none)'}"
               + (f"; display: {', '.join(disp)}" if disp else ""))
    warns = list(S["warnings"])
    if S["other"]:
        warns.append(f"{sum(S['other'].values()):,} operation(s) that are not a harvest are not read")
    if S["empty"]:
        warns.append(f"{S['empty']:,} operation file(s) hold no record")
    for d, why in S["unreadable"].items():
        warns.append(f"{os.path.basename(d)}: {why}: that export is not read")
    try:
        top = os.path.commonpath(every) if len(every) > 1 else every[0]
    except ValueError:
        top = os.path.abspath(root)
    if not os.path.normcase(top).startswith(os.path.normcase(os.path.abspath(root))):
        top = os.path.abspath(root)
    return C.Probe(format_id=FORMAT_ID, label=LABEL, root=top, summary=summary, n_files=len(ss),
                   machines=machines, warnings=warns)


def _stamp(sec) -> pd.Timestamp:
    return EPOCH + pd.Timedelta(seconds=float(sec or 0))


def list_units(root: str) -> list:
    """One unit per session (LoggedData with a harvest operation). The units of the latest season are pre-selected."""
    ss = scan(root)["sessions"]
    years = [int(_stamp(s.start).year) for s in ss if s.start is not None]
    latest = max(years, default=None)
    units = []
    for s in ss:
        t0, t1 = _stamp(s.start), _stamp(s.end if s.end is not None else s.start)
        yr = int(t0.year) if s.start is not None else None
        label = (f"{s.field or '(no field)'} · {yr or '?'} · {s.product or s.crop_name or '?'} · "
                 f"{s.machine or '(no machine)'} · {t0:%d %b %Y %H:%M} - {t1:%d %b %Y %H:%M} · "
                 f"{s.n_records:,} record(s)" + (f" · operator {s.operator}" if s.operator else ""))
        units.append(C.Unit(id=s.id, label=label, field=s.field, crop=s.product or s.crop_name, year=yr,
                            start=t0.isoformat(), end=t1.isoformat(), machine=s.machine, n_records=int(s.n_records),
                            default=yr == latest))
    return units


# ------------------------------------------------------------------------------------------------- records
def _meter(path: str) -> dict:
    """{working data id: (code, unit)} of an operation's Meter-<id>.adm ({} without it or when it cannot be read)."""
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, "rb") as fh:
            b = fh.read()
        out = {}
        for f, w, s, e in _fields(b):
            if f != 1 or w != 2:
                continue
            i = _id_of(b, s, e)
            code = _text(b, s, e, 3, 10, 3)
            u = _sub(b, s, e, 102, 1)
            unit = _text(b, *u, 10, 2) if u else None
            if i is not None:
                out[i] = (code, unit)
        return out
    except (OSError, AdaptError):
        return {}


def read_records(path: str, meter: dict | None = None) -> tuple:
    """(DataFrame, units, warnings) of the spatial records of one OperationData file: lon, lat, elev_m, t (seconds
    since 1970, the display's clock), kind, then one column per representation code (numbers; the recording status
    as its member's code); units = {code: unit code}."""
    with open(path, "rb") as fh:
        b = fh.read()
    meter = meter or {}
    spans, stop = _record_spans(b)
    warns = []
    if stop < len(b):
        warns.append(f"{os.path.basename(path)} ends inside a record after {len(spans):,} record(s)")
    cache, units = {}, {}
    cols = {"lon": [], "lat": [], "elev_m": [], "t": [], "kind": []}
    n_bad = 0
    for k, (s, e) in enumerate(spans):
        lon = lat = z = t = None
        kind = 0
        vals = {}
        try:
            for f, w, a, c in _fields(b, s, e):
                if w != 2:
                    continue
                if f == 1:
                    pt = _sub(b, a, c, 106)
                    if pt:
                        for g, gw, x, _ in _fields(b, *pt):
                            if gw == 1:
                                v = _D.unpack_from(b, x)[0]
                                if g == 1:
                                    lon = v
                                elif g == 2:
                                    lat = v
                                elif g == 3:
                                    z = v
                elif f == 2:
                    t, kind = _seconds(b, a, c)
                elif f == 3:
                    wd = None
                    for g, gw, x, y in _fields(b, a, c):
                        if g == 1 and gw == 0:
                            wd = _int64(x)
                        elif g == 2 and gw == 2:
                            for h, hw, p, q in _fields(b, x, y):
                                if hw != 2:
                                    continue
                                if h == 102:
                                    code, val, unit = _numeric_cached(b, p, q, cache)
                                    if code is None or unit is None:
                                        mc, mu = meter.get(wd, (None, None))
                                        code, unit = code or mc, unit or mu
                                    if code is None:
                                        continue
                                    vals[code] = val
                                    if unit and code not in units:
                                        units[code] = unit
                                elif h == 101:
                                    code = mem = None
                                    for m, mw, u, v in _fields(b, p, q):
                                        if m == 1 and mw == 2:
                                            code = _text(b, u, v, 10, 3)
                                        elif m == 2 and mw == 2:
                                            mem = _text(b, u, v, 2)
                                    code = code or meter.get(wd, (None, None))[0]
                                    if code:
                                        vals[code] = mem
        except AdaptError:
            n_bad += 1
            continue
        cols["lon"].append(lon)
        cols["lat"].append(lat)
        cols["elev_m"].append(z)
        cols["t"].append(t)
        cols["kind"].append(kind)
        for code, v in vals.items():
            col = cols.get(code)
            if col is None:
                col = cols[code] = [None] * (len(cols["t"]) - 1)
            col.append(v)
        n = len(cols["t"])
        for code, col in cols.items():
            if len(col) < n:
                col.append(None)
    if n_bad:
        warns.append(f"{os.path.basename(path)}: {n_bad:,} record(s) cannot be read and are left out")
    df = pd.DataFrame(cols)
    for c in df.columns:
        if c != RECORDING and not c.startswith("dt"):
            df[c] = pd.to_numeric(df[c], errors="coerce").astype(float)
    return df, units, warns


def default_options() -> C.DecodeOptions:
    return C.DecodeOptions(shrink=DEFAULT_SHRINK)


def _channel(df, units, code, target, warns, what):
    """The values of a representation in the target unit, or None when the records do not carry it."""
    if code not in df.columns:
        return None
    u = units.get(code)
    if u is None:
        msg = f"{what} ({code}) carries no unit: read as {target}"
        if msg not in warns:
            warns.append(msg)
        return pd.to_numeric(df[code], errors="coerce").to_numpy(float)
    return convert(pd.to_numeric(df[code], errors="coerce").to_numpy(float), u, target)


def _wet_lb(df, units, area_m2, dur_s, warns) -> tuple:
    """(wet mass lb per record, how it was read) from vrYieldWetMass by the dimension of its unit. A wet mass with no
    unit (neither in the record nor in the Meter file) is read as lb per record and the warnings say so, as _channel
    says it for the other values."""
    if WET_MASS not in df.columns:
        have = sorted(c for c in df.columns if c.startswith("vr"))
        raise AdaptError("the records carry no wet mass (vrYieldWetMass); they carry " + (", ".join(have) or
                                                                                         "no value"))
    u = units.get(WET_MASS)
    if u is None:
        u = "lb"
        msg = f"the wet mass ({WET_MASS}) carries no unit: read as lb per record"
        if msg not in warns:
            warns.append(msg)
    v = pd.to_numeric(df[WET_MASS], errors="coerce").to_numpy(float)
    si = unit_si(u)
    if si is None or isinstance(si[0], str):
        raise AdaptError(f"the unit {u!r} of the wet mass is not one OCED knows")
    dims = tuple(si[1])
    if dims == (0, 1, 0):
        return convert(v, u, "lb"), f"{WET_MASS} ({u}) per record"
    if dims == (-2, 1, 0):
        return convert(v, u, "lb/m2") * area_m2, f"{WET_MASS} ({u}) x the record's area"
    if dims == (0, 1, -1):
        return convert(v, u, "lb/s") * dur_s, f"{WET_MASS} ({u}) x the record's duration"
    raise AdaptError(f"the wet mass is in {u!r}, which is neither a mass, a mass per area nor a mass per time")


def _sessions_by_id(root: str) -> tuple:
    S = scan(root)
    return {s.id: s for s in S["sessions"]}, S


def _time_text(sec: np.ndarray) -> np.ndarray:
    """'YYYY-MM-DD HH:MM:SS.s' of times in seconds since 1970 (to the tenth of a second)."""
    ts = pd.Series(pd.to_datetime(np.round(np.asarray(sec, float) * 10.0) / 10.0, unit="s"))
    return (ts.dt.strftime("%Y-%m-%d %H:%M:%S.") + (ts.dt.microsecond // 100_000).astype(str)).to_numpy()


def decode(root: str, unit_ids=None, opts: C.DecodeOptions | None = None, log=print):
    """Decode the selected sessions (None = all) -> (DataFrame in the standard schema + lon / lat + Operator,
    report). opts None = default_options() (one-sided shrink)."""
    t_start = _time.time()
    opts = opts or default_options()
    by_id, S = _sessions_by_id(root)
    if not by_id:
        why = explain(root)
        raise AdaptError("no harvest session in the ADAPT export(s) under " + str(root) + (f": {why}" if why else ""))
    missing = [u for u in (unit_ids or []) if u not in by_id]
    if missing:
        raise AdaptError(f"unknown unit id(s): {missing}")
    sel = [s.id for s in S["sessions"]] if not unit_ids else list(unit_ids)
    report = {k: None for k in C.DECODE_REPORT_KEYS}
    report.update(format=FORMAT_ID, label=LABEL, units=list(sel), warnings=list(S["warnings"]), notes=[])
    warns = report["warnings"]
    if opts.tz_offset_h is not None:
        warns.append("the export gives no time zone to move the times from: Time is the display's clock as the "
                     "export stores it (the time-zone offset asked for is not applied)")
    pre_total = {k: 0 for k in REASONS}
    frames, details, n_read, kinds = [], [], 0, set()
    cal_units, aside_wet = [], 0.0
    for uid in sel:
        s = by_id[uid]
        log(f"decoding {s.machine or '(no machine)'} | {s.field or '(no field)'} | {s.product or '?'}: session "
            f"{s.logged_id}, {s.n_records:,} record(s)")
        meter = _meter(os.path.join(os.path.dirname(s.op_path), f"Meter-{abs(s.op_id)}.adm"))
        try:
            R, units, w = read_records(s.op_path, meter)
        except (OSError, AdaptError) as e:
            warns.append(f"session {s.logged_id}: {e}: left out")
            continue
        warns.extend(x for x in w if x not in warns)
        n_read += len(R)
        if not len(R):
            continue
        kinds.update(int(k) for k in R["kind"].unique())
        t = R["t"].to_numpy(float)
        pre = {k: 0 for k in REASONS}
        keep = np.ones(len(R), bool)
        if RECORDING in R.columns:
            off = R[RECORDING].astype(str).isin(RECORDING_OFF).to_numpy()
            pre["recording_off"] = int(off.sum())
            keep &= ~off
        timed = np.isfinite(t)
        pre["no_time"] = int((keep & ~timed).sum())
        keep &= timed
        pos = (R["lon"].notna() & R["lat"].notna() & R["lon"].between(-180, 180) & R["lat"].between(-90, 90)
               & ~((R["lon"] == 0) & (R["lat"] == 0))).to_numpy()
        pre["no_position"] = int((keep & ~pos).sum())
        keep &= pos
        # duration: the step from the previous record (the logging interval after a pause or a step back)
        dt = np.diff(t) if len(t) > 1 else np.zeros(0)
        ok = dt[(dt > 0) & (dt <= PAUSE_S)]
        interval = float(np.median(ok)) if len(ok) else 1.0
        dur = np.r_[interval, dt]
        dur = np.where((dur > 0) & (dur <= PAUSE_S), dur, interval)
        # distance, width, area
        dist = _channel(R, units, DISTANCE, "m", warns, "the distance")
        logged_area = _channel(R, units, AREA, "m2", warns, "the area")
        if dist is None:
            dist = C.step_m(R["lon"].to_numpy(float), R["lat"].to_numpy(float))
            warns.append(f"session {s.logged_id}: no vrDistanceTraveled: the distance is the step between the "
                         "positions")
        swath = _channel(R, units, SWATH, "m", warns, "the swath width")
        if swath is None:
            if logged_area is None:
                raise AdaptError(f"session {s.logged_id}: the records carry neither a swath width nor an area")
            with np.errstate(divide="ignore", invalid="ignore"):
                swath = np.where(dist > 0, logged_area / dist, 0.0)
            warns.append(f"session {s.logged_id}: no vrSwathWidth: the width is vrDeltaArea / the distance")
        dist = np.nan_to_num(dist, nan=0.0)
        swath = np.nan_to_num(swath, nan=0.0)
        area_m2 = dist * swath
        wet_all, how = _wet_lb(R, units, area_m2, dur, warns)
        wet_all = np.nan_to_num(wet_all, nan=0.0)
        has_area = (dist > 0) & (swath > 0)
        pre["no_area"] = int((keep & ~has_area).sum())
        aside_wet += float(wet_all[keep & ~has_area].sum())
        moist = _channel(R, units, MOISTURE, "pct", warns, "the moisture")
        speed = _channel(R, units, SPEED, "mph", warns, "the speed")
        head = _channel(R, units, HEADING, "deg", warns, "the heading")
        # crop, weight to volume, dry moisture: option > the catalog's > the crop table
        tw_file = sm_file = None
        if s.crop_tw and s.crop_tw[0]:
            try:
                tw_file = float(convert([s.crop_tw[0]], s.crop_tw[1] or "lb1bu-1", "lb/bu")[0])
            except AdaptError as e:
                warns.append(f"the crop's reference weight: {e}: not used")
        if s.crop_moisture and s.crop_moisture[0] is not None:
            sm_file = float(s.crop_moisture[0])
        override = bool(opts.crop) and s.crop is not None and opts.crop.strip().lower() != s.crop
        if override:
            warns.append(f"session {s.logged_id}: the export's crop {s.crop!r} replaced by {opts.crop!r}; its "
                         "reference weight and standard moisture are not used")
            crop, tw, sm = opts.resolve(None, None, None)
        else:
            try:
                crop, tw, sm = opts.resolve(s.crop, tw_file, sm_file)
            except ValueError:
                raise AdaptError(f"session {s.logged_id}: the crop {s.product or s.crop_name or '(none)'!r} is not "
                                 "one OCED knows and the export gives no reference weight and standard moisture: "
                                 "choose the crop in the decoding options") from None
        cal_units.append({"session": s.logged_id, "crop_label": s.product or s.crop_name, "crop_used": crop,
                          "test_weight_lb_bu": tw, "std_moisture_pct": sm, "file_test_weight_lb_bu": tw_file,
                          "file_moisture_pct": sm_file})
        k = keep & has_area
        if moist is None:
            warns.append(f"session {s.logged_id}: no vrHarvestMoisture: the moisture is the standard moisture")
            moist = np.full(len(R), sm)
        moist = np.where(np.isfinite(moist), moist, sm)
        if speed is None:
            with np.errstate(divide="ignore", invalid="ignore"):
                speed = dist / dur * C.MPH_PER_MS
        if head is None:
            head = C.heading_deg(R["lon"].to_numpy(float), R["lat"].to_numpy(float))
        lon, lat = R["lon"].to_numpy(float)[k], R["lat"].to_numpy(float)[k]
        dist_ft, sw_ft = dist[k] * C.FT_PER_M, swath[k] * C.FT_PER_M
        y = C.yield_columns(wet_all[k], dist_ft * sw_ft / C.SQFT_PER_AC, moist[k], tw, sm, opts.shrink)
        start = _stamp(t[k][0] if k.any() else t[0])
        prod = C.product_name(opts.crop) if override else (s.product or s.crop_name)
        out = pd.DataFrame({
            "Field": s.field, "Dataset": C.dataset_name(f"{s.field} {(s.serial or s.machine)[-6:]}".strip(), start),
            "Product": prod, "Obj__Id": np.arange(1, int(k.sum()) + 1), "Time": _time_text(t[k]),
            "Duration_s": dur[k], "Elevation_": R["elev_m"].to_numpy(float)[k] * C.FT_PER_M,
            "Speed_mph_": np.nan_to_num(speed[k], nan=0.0), "Distance_f": dist_ft,
            "Track_deg_": np.nan_to_num(head[k], nan=0.0), "Swth_Wdth_": sw_ft, "Moisture__": moist[k], **y,
            "Machine": s.machine or s.serial, "Src_Fmt": FORMAT_ID, "lon": lon, "lat": lat,
            "Operator": s.operator})
        frames.append(out)
        for kk, v in pre.items():
            pre_total[kk] += v
        details.append({
            "session": s.logged_id, "operation": s.op_id, "export": s.rel, "file": os.path.basename(s.op_path),
            "field": s.field, "farm": s.farm, "grower": s.grower, "machine": s.machine, "serial": s.serial,
            "operator": s.operator, "display": s.display, "product": s.product, "crop": crop,
            "n_records": int(len(R)), "n_records_stated": s.n_count, "n_readings": int(k.sum()), "pre_step": pre,
            "start": str(_stamp(np.nanmin(t))) if timed.any() else None,
            "end": str(_stamp(np.nanmax(t))) if timed.any() else None, "interval_s": round(interval, 3),
            "wet_lb_records": round(float(wet_all.sum()), 3),
            "wet_lb_readings": round(float(wet_all[k].sum()), 3),
            "logged_area_m2": round(float(np.nansum(logged_area)), 3) if logged_area is not None else None,
            "area_m2_readings": round(float(area_m2[k].sum()), 3), "wet_mass": how,
            "units": {c: units[c] for c in sorted(units)}})
    if not frames:
        raise AdaptError("the selected sessions hold no harvest reading: "
                         + ("; ".join(f"{v:,} record(s) {REASON_TEXT[kk]}" for kk, v in pre_total.items() if v)
                            or f"nothing could be read of the {len(sel):,} session(s)"))
    df = pd.concat(frames, ignore_index=True)
    if not len(df):
        raise AdaptError("the selected sessions hold no harvest reading: "
                         + "; ".join(f"{v:,} record(s) {REASON_TEXT[kk]}" for kk, v in pre_total.items() if v))
    if not df["Operator"].astype(str).str.strip().any():
        df = df.drop(columns=["Operator"])
    stated = [d for d in details if d["n_records_stated"] is not None and d["n_records_stated"] != d["n_records"]]
    if stated:
        report["notes"].append(
            f"{len(stated):,} session(s) hold a few records fewer or more than their LoggedData states ("
            + ", ".join(f"{d['n_records']:,} of {d['n_records_stated']:,}" for d in stated[:4])
            + (" ..." if len(stated) > 4 else "") + "): the records in the files are read")
    if pre_total["recording_off"]:
        warns.append(f"{pre_total['recording_off']:,} record(s) were logged with the recording off: kept aside, "
                     "not readings")
    if pre_total["no_time"]:
        warns.append(f"{pre_total['no_time']:,} record(s) have no time: they give no reading")
    if pre_total["no_position"]:
        warns.append(f"{pre_total['no_position']:,} record(s) have no position: they give no reading")
    if pre_total["no_area"]:
        warns.append(f"{pre_total['no_area']:,} record(s) have no distance or no width (no area for a yield): they "
                     f"give no reading ({aside_wet:,.2f} lb of wet mass)")
    rows, tot = C.summarize(df)
    named = {TIME_KINDS.get(k) for k in kinds}
    basis = next(iter(named)) if len(named) == 1 and None not in named else "unknown"
    crops = sorted({u["crop_used"] for u in cal_units if u["crop_used"]})
    tws = sorted({u["test_weight_lb_bu"] for u in cal_units})
    sms = sorted({u["std_moisture_pct"] for u in cal_units})
    report.update(n_records_read=int(n_read), n_readings=int(len(df)), pre_step=pre_total, machines=rows, totals=tot,
                  time_basis=basis)
    logged = [d["logged_area_m2"] for d in details if d["logged_area_m2"] is not None]
    report["calibration"] = {
        "channel": "vrYieldWetMass: the display's wet grain mass of each record, as the export gives it",
        "mass_channel": "; ".join(sorted({d["wet_mass"] for d in details})),
        "area": "vrDistanceTraveled x vrSwathWidth of each record (the display's own vrDeltaArea in the details)",
        "crop": crops[0] if len(crops) == 1 else crops, "test_weight_lb_bu": tws[0] if len(tws) == 1 else tws,
        "std_moisture_pct": sms[0] if len(sms) == 1 else sms, "shrink": opts.shrink, "units": cal_units,
        "logged_area_ac": round(sum(logged) / 4046.8564224, 4) if logged else None,
        "wet_lb_aside": round(aside_wet, 3), "validation": VALIDATION_NOTE,
        "time_note": "Time = the display's clock as the export stores it" + (
            "" if basis != "unknown" else " (the export gives no time zone)")}
    report["details"] = details
    s0 = by_id[sel[0]]
    key = crops[0] if len(crops) == 1 else None
    f0 = cal_units[0] if cal_units else {}
    report["monitor_product"] = {
        "crop": key, "test_weight_lb_bu": f0.get("file_test_weight_lb_bu"),
        "dry_moisture_pct": f0.get("file_moisture_pct"), "min_yield": None, "max_yield": None, "basis": None,
        "file": {"crop": s0.crop_name or None, "product": s0.product or None,
                 "test_weight_lb_bu": f0.get("file_test_weight_lb_bu"),
                 "dry_moisture_pct": f0.get("file_moisture_pct")},
        "source": "ADAPT catalog: the crop of the operation's product (its reference weight and standard payable "
                  "moisture); SMS's import of an ADAPT export was not compared: the readings are imported as SMS's "
                  "generic import of a point file (the product table's weight and moisture)"}
    names = sorted({u["crop_label"] for u in cal_units if u.get("crop_label")})
    report["crop_name"] = names[0] if len(names) == 1 else None
    report["operators"] = sorted({d["operator"] for d in details if d["operator"]})
    report["decode_seconds"] = round(_time.time() - t_start, 1)
    probs = C.check_standard(df)
    if probs:
        raise AdaptError("decoded table fails the standard schema: " + "; ".join(probs))
    log(f"decoded {len(df):,} readings from {n_read:,} records in {report['decode_seconds']} s")
    return df, report

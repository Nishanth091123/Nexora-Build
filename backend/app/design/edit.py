"""Edited plans: clean what the 2D editor sends, re-derive walls/openings, compare two versions."""
from __future__ import annotations

from .geometry import add_openings
from .layout import NAMES

ROOM_TYPES = {"bedroom", "toilet", "common_toilet", "kitchen", "hall", "lounge", "dining", "pooja", "stair",
              "parking", "passage", "dress", "terrace", "utility", "store", "sitout", "balcony"}
EXTRA_NAMES = {"utility": "Utility", "store": "Store", "sitout": "Sit-out", "balcony": "Balcony"}


def _snap(v) -> float:
    return round(float(v) * 4) / 4


class PlanError(ValueError):
    pass


PLANT_KINDS = ("coconut", "neem", "mango", "areca", "shrubs", "potted", "lawn")
PLANT_MAX = {"coconut": 12, "neem": 6, "mango": 6, "areca": 16, "shrubs": 40, "potted": 12}
PLANT_PLACES = ("front", "sides", "rear", "edge")


def clean_plan(plan: dict) -> dict:
    """Validate and normalise a plan coming from the browser. Raises PlanError with a clear message."""
    if not isinstance(plan, dict) or "levels" not in plan or "building" not in plan:
        raise PlanError("Plan data is incomplete – generate the plan again.")
    b = plan["building"]
    bw, bd = float(b["w"]), float(b["d"])
    levels = plan["levels"]
    if not levels:
        raise PlanError("The plan has no floors.")
    for lv in levels:
        rooms = []
        seen = set()
        for i, r in enumerate(lv.get("rooms") or []):
            t = str(r.get("type") or "")
            if t not in ROOM_TYPES:
                raise PlanError(f"Unknown room type '{t}'.")
            w, d = _snap(r.get("w", 0)), _snap(r.get("d", 0))
            if w < 2 or d < 2:
                raise PlanError(f"{lv.get('name')}: {r.get('name') or t} is smaller than 2 ft.")
            rid = str(r.get("id") or f"{t}_{i + 1}")
            while rid in seen:
                rid += "x"
            seen.add(rid)
            room = {"id": rid, "type": t, "name": str(r.get("name") or NAMES.get(t) or EXTRA_NAMES.get(t, t))[:40],
                    "x": _snap(r.get("x", 0)), "y": _snap(r.get("y", 0)), "w": w, "d": d}
            if r.get("parent"):
                room["parent"] = str(r["parent"])
            rooms.append(room)
        ids = {r["id"] for r in rooms}
        for r in rooms:
            if r.get("parent") and r["parent"] not in ids:
                r.pop("parent")  # parent bedroom was deleted
        lv["rooms"] = rooms
        lv["name"] = str(lv.get("name") or "Floor")[:40]
    plan["building"] = {"x": float(b.get("x", 0)), "y": float(b.get("y", 0)), "w": bw, "d": bd}
    # 1.10: sizes per door/window type from the schedule (feet), checked
    specs = {}
    for k, v in (plan.get("opening_specs") or {}).items():
        if not isinstance(v, dict):
            continue
        e = {}
        for f, lo, hi in (("w_ft", 1.5, 16), ("h_ft", 1, 10)):
            if v.get(f) not in (None, ""):
                x = float(v[f])
                if not lo <= x <= hi:
                    raise PlanError(f"{k.replace('_', ' ')}: {f[0]} must be {lo}–{hi} ft.")
                e[f] = round(x * 12) / 12
        if v.get("material"):
            e["material"] = str(v["material"])[:80]
        if e:
            specs[str(k)[:20]] = e
    plan["opening_specs"] = specs
    # 1.11: 3D colour choices (hex colours only)
    import re as _re
    fin = plan.get("finishes") or {}
    clean = {k: v for k, v in fin.items() if k in ("ext", "int", "floor", "door", "frame", "roof", "plinth")
             and isinstance(v, str) and _re.fullmatch(r"#[0-9a-fA-F]{6}", v)} if isinstance(fin, dict) else {}
    if isinstance(fin, dict) and fin.get("style") in ("basic", "modern", "contemporary", "traditional", "luxury"):
        clean["style"] = fin["style"]  # 1.13: 3D elevation style
    # 1.15 material library picks: {slot: "b:<built-in id>" | "c:<your item id>"} and per room {"floor:room id": {wall, floor}}
    ref = _re.compile(r"(b|c|m):[A-Za-z0-9_:-]{1,40}")  # 1.18 m: = Material Library shade / tile
    slots = ("ext_wall", "cladding", "plinth", "roof", "door", "frame", "compound", "int_wall", "ceiling", "floor",
             "wet_floor", "wet_wall", "counter")
    if isinstance(fin, dict) and isinstance(fin.get("mat"), dict):
        clean["mat"] = {k: v for k, v in fin["mat"].items() if k in slots and isinstance(v, str) and ref.fullmatch(v)}
    if isinstance(fin, dict) and isinstance(fin.get("rooms"), dict):
        rooms = {}
        for rid, sel in list(fin["rooms"].items())[:120]:
            if isinstance(rid, str) and _re.fullmatch(r"[0-9]{1,2}:[A-Za-z0-9_-]{1,40}", rid) and isinstance(sel, dict):
                one = {k: v for k, v in sel.items() if k in ("wall", "floor") and isinstance(v, str) and ref.fullmatch(v)}
                if one:
                    rooms[rid] = one
        clean["rooms"] = rooms
    # 1.16 trees / plants around the house: {kind: {on, count, place}} + lawn {on}
    if isinstance(fin, dict) and isinstance(fin.get("plants"), dict):
        plants = {}
        for kind, v in fin["plants"].items():
            if kind not in PLANT_KINDS or not isinstance(v, dict):
                continue
            one = {"on": bool(v.get("on"))}
            if kind != "lawn":
                try:
                    one["count"] = max(0, min(PLANT_MAX[kind], int(v.get("count") or 0)))
                except (TypeError, ValueError):
                    one["count"] = 0
                one["place"] = v.get("place") if v.get("place") in PLANT_PLACES else "edge"
            plants[kind] = one
        clean["plants"] = plants
    plan["finishes"] = clean
    # 1.27 chosen elevation style (known values only)
    from .catalog import clean_elev
    _ev = clean_elev(plan.get("elev"))
    if _ev:
        plan["elev"] = _ev
    else:
        plan.pop("elev", None)
    # 1.27.7 site items on the site plan (septic / UGD, sump, rain-water pit, gate)
    _st = plan.get("site")
    if isinstance(_st, dict):
        plan["site"] = {k: bool(_st.get(k, True)) for k in ("sump", "rwh", "gate")} | {"ugd": bool(_st.get("ugd")), "compound_wall": bool(_st.get("compound_wall")), "driveway": bool(_st.get("driveway")),
                                                                                         "landscaping": bool(_st.get("landscaping")), "borewell": bool(_st.get("borewell"))}
        if _st.get("sump_l"):
            try:
                plan["site"]["sump_l"] = max(500, min(20000, int(_st["sump_l"])))
            except (TypeError, ValueError):
                pass
    # 1.27.4 external staircase (known values only)
    _es = plan.get("ext_stair")
    if isinstance(_es, dict) and _es.get("on"):
        try:
            plan["ext_stair"] = {"on": True, "side": _es.get("side") if _es.get("side") in ("left", "right") else "right",
                                 "w": max(2.5, min(4.0, float(_es.get("w") or 3.0))), "floors": max(1, min(4, int(_es.get("floors") or 1))),
                                 "risers": max(8, min(40, int(_es.get("risers") or 20))), "len": max(8.0, min(60.0, float(_es.get("len") or 19)))}
        except (TypeError, ValueError):
            plan.pop("ext_stair", None)
    else:
        plan.pop("ext_stair", None)
    # 1.27.9 optional add-on drawings (key plan, column & footing layout) – known values only
    from .addons import clean_column, clean_keyplan
    for _k, _fn in (("keyplan", clean_keyplan), ("column_addon", clean_column)):
        _v = _fn(plan.get(_k))
        if _v:
            plan[_k] = _v
        else:
            plan.pop(_k, None)
    # 1.17 roofing sheets (full roof / on terrace / head room / part of a floor)
    from .roof import clean as clean_roof
    if "roof_sheets" in plan:
        plan["roof_sheets"] = clean_roof(plan.get("roof_sheets"), plan)
    # 1.18 staircase choices (everything else is worked out from the plan)
    if isinstance(plan.get("stair"), dict):
        st, out = plan["stair"], {}
        if st.get("type") in ("auto", "straight", "dog_legged", "l_shape", "u_shape", "spiral"):
            out["type"] = st["type"]
        for k, lo, hi in (("width_ft", 2.5, 8), ("riser_mm", 120, 220), ("tread_mm", 200, 400), ("waist_mm", 100, 300), ("dia_mm", 1200, 3000)):
            if st.get(k) not in (None, ""):
                v = float(st[k])
                if not lo <= v <= hi:
                    raise PlanError(f"Staircase {k.split('_')[0]} must be {lo}–{hi} {k.split('_')[1]}.")
                out[k] = v
        if st.get("finish") in ("granite", "tiles", "kota", "cement"):
            out["finish"] = st["finish"]
        if st.get("railing") in ("ss", "ms", "glass", "wood"):
            out["railing"] = st["railing"]
        out["internal"] = bool(st.get("internal", True))
        plan["stair"] = out
    elif "stair" in plan:
        plan.pop("stair")
    return plan


def recompute(plan: dict) -> dict:
    plan = clean_plan(plan)
    return add_openings(plan)


def _room_key(r: dict) -> str:
    return r["id"]


def compare(a: dict, b: dict) -> dict:
    """Differences from design a (older) to design b (newer): rooms added/removed/resized per floor + totals."""
    levels = []
    na, nb = a["plan"]["levels"], b["plan"]["levels"]
    for i in range(max(len(na), len(nb))):
        la = na[i] if i < len(na) else {"name": nb[i]["name"], "rooms": []}
        lb = nb[i] if i < len(nb) else {"name": na[i]["name"], "rooms": []}
        ra = {_room_key(r): r for r in la["rooms"]}
        rb = {_room_key(r): r for r in lb["rooms"]}
        added = [{"name": r["name"], "size": f"{r['w']:g}' × {r['d']:g}'"} for k, r in rb.items() if k not in ra]
        removed = [{"name": r["name"], "size": f"{r['w']:g}' × {r['d']:g}'"} for k, r in ra.items() if k not in rb]
        changed = []
        for k, r in rb.items():
            if k in ra:
                o = ra[k]
                if (o["w"], o["d"]) != (r["w"], r["d"]):
                    changed.append({"name": r["name"], "from": f"{o['w']:g}' × {o['d']:g}'",
                                    "to": f"{r['w']:g}' × {r['d']:g}'",
                                    "area_change": round(r["w"] * r["d"] - o["w"] * o["d"], 1)})
                elif (o["x"], o["y"]) != (r["x"], r["y"]):
                    changed.append({"name": r["name"], "from": "moved", "to": f"at {r['x']:g}', {r['y']:g}'",
                                    "area_change": 0})
                elif o["name"] != r["name"]:
                    changed.append({"name": r["name"], "from": f"renamed from {o['name']}", "to": "", "area_change": 0})
        levels.append({"name": lb["name"], "added": added, "removed": removed, "changed": changed})
    sa, sb = a["plan"].get("summary", {}), b["plan"].get("summary", {})
    keys = ["builtup_sqft", "carpet_sqft", "bedrooms", "toilets", "kitchens"]
    totals = {k: {"a": sa.get(k, 0), "b": sb.get(k, 0), "change": round((sb.get(k, 0) or 0) - (sa.get(k, 0) or 0), 1)}
              for k in keys}

    def walls(p):
        s = {"ext": 0.0, "int": 0.0}
        for lv in p["levels"]:
            s["ext"] += lv["summary"]["ext_wall_ft"]
            s["int"] += lv["summary"]["int230_wall_ft"] + lv["summary"]["int115_wall_ft"]
        return s
    wa, wb = walls(a["plan"]), walls(b["plan"])
    totals["ext_wall_ft"] = {"a": round(wa["ext"], 1), "b": round(wb["ext"], 1), "change": round(wb["ext"] - wa["ext"], 1)}
    totals["int_wall_ft"] = {"a": round(wa["int"], 1), "b": round(wb["int"], 1), "change": round(wb["int"] - wa["int"], 1)}
    totals["estimate"] = {"a": a.get("estimate_total", 0), "b": b.get("estimate_total", 0),
                          "change": round((b.get("estimate_total") or 0) - (a.get("estimate_total") or 0))}
    return {"a": {"id": a["id"], "version": a["version"], "title": a["title"]},
            "b": {"id": b["id"], "version": b["version"], "title": b["title"]},
            "levels": levels, "totals": totals}

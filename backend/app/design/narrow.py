"""1.28.3 – narrow single-floor plots (about 15-22 ft wide) with the staircase at the entrance and the common toilet
UNDER the staircase, laid out like an architect would on a plot with houses on both sides:

  * the house is built 3 ft short of one side boundary: that open 3 ft strip runs from the front GATE to the rear yard
    (light and cross-ventilation for the bedrooms, a way to the back for the kitchen shed / septic tank, Vastu: east open);
  * the wall on the other boundary is blind (no windows);
  * rear 8 ft is left open: kitchen shed to be built later, back door, septic tank / soak pit / sump / RWH;
  * front : hall + staircase (toilet under the stair); behind: a 3 ft passage on the blind side and two bedrooms that face
    the open strip; the passage ends at the back door.
"""
from __future__ import annotations

import copy

OPEN_W = 3.0     # open side strip
PASS_W = 3.0     # inside passage
STAIR_W = 6.0
REAR = 8.0       # open rear yard


def applicable(req: dict) -> bool:
    lvs = req.get("levels") or []
    if not req.get("wc_under_stair") or len(lvs) != 1:
        return False
    lv = lvs[0]
    W, D = float(req.get("plot_w_ft") or 0), float(req.get("plot_d_ft") or 0)
    return bool(lv.get("hall") and not lv.get("stilt") and not lv.get("units") and not lv.get("parking_car")
                and int(lv.get("bedrooms") or 0) in (1, 2) and int(lv.get("attached_toilets") or 0) == 0
                and 15 <= W <= 22 and D >= 34 and not req.get("polygon"))


def _skeleton(req: dict, bw: float, bd: float, bx: float) -> dict:
    from . import layout
    sk = copy.deepcopy(req)
    sk["staircase"] = False
    sk["staircase_asked"] = False
    sk["building_w_ft"], sk["building_d_ft"] = bw, bd
    sk["building_pos"] = {"x": "left", "y": "front"}
    sk["levels"][0].update(bedrooms=0, attached_toilets=0, common_toilets=0, kitchen=False, dining=False, pooja=False, hall=True)
    plan = layout._generate(sk, True)
    plan["building"] = {"x": bx, "y": 0.0, "w": bw, "d": bd}
    return plan


def _rooms(bw: float, bd: float, beds: int, stair_east: bool, swap: bool, F: float, h1: float | None = None) -> list[dict]:
    rooms: list[dict] = []

    def add(t, name, x, y, w, d):
        rooms.append({"id": f"{t}_{sum(1 for r in rooms if r['type'] == t) + 1}", "type": t, "name": name,
                      "x": round(x, 2), "y": round(y, 2), "w": round(w, 2), "d": round(d, 2)})

    hall_w = bw - STAIR_W
    st_d = 7.0
    add("hall", "Living / Hall", 0, 0, hall_w, F)
    add("stair", "Staircase", hall_w, 0, STAIR_W, st_d)
    add("common_toilet", "Common Toilet (under stair)", hall_w, st_d, STAIR_W, F - st_d)
    rest = bd - F
    names = ["Master Bedroom", "Bedroom"]
    bx0, bwid = PASS_W, bw - PASS_W
    if beds == 1:
        add("bedroom", names[0], bx0, F, bwid, rest)
    else:
        h1 = h1 if h1 is not None else round(rest / 2 + (0.5 if not swap else -0.5), 2)
        first_big = h1 >= rest - h1
        add("bedroom", names[0 if first_big else 1], bx0, F, bwid, h1)
        add("bedroom", names[1 if first_big else 0], bx0, F + h1, bwid, rest - h1)
    add("passage", "Passage", 0, F, PASS_W, rest)
    if not stair_east:      # stair on the west: mirror inside the building (blind wall stays on the west)
        # keep the blind wall side = side of the passage; mirror only the front block
        for r in rooms:
            if r["type"] in ("hall", "stair", "common_toilet"):
                r["x"] = round(bw - r["x"] - r["w"], 2)
        # passage must still touch the hall: swap bedroom/passage side as well
        for r in rooms:
            if r["type"] in ("bedroom", "passage"):
                r["x"] = round(bw - r["x"] - r["w"], 2)
    return rooms


PORCH_D = 4.5


def _rooms_porch(bw: float, bd: float, beds: int, h1: float | None, master_rear: bool = False) -> list[dict]:
    """1.28.6 (Nishanth): porch at the front, the staircase beside it and the common toilet UNDER the staircase – both outside
    the main door; the hall is inside the house behind the porch, then a 3 ft passage + the bedrooms."""
    rooms: list[dict] = []

    def add(t, name, x, y, w, d):
        rooms.append({"id": f"{t}_{sum(1 for r in rooms if r['type'] == t) + 1}", "type": t, "name": name,
                      "x": round(x, 2), "y": round(y, 2), "w": round(w, 2), "d": round(d, 2)})

    hall_w = bw - STAIR_W
    st_d, wc_d = 8.0, 7.5
    Fz = st_d + wc_d
    add("sitout", "Porch", 0, 0, hall_w, PORCH_D)
    add("hall", "Living / Hall", 0, PORCH_D, hall_w, Fz - PORCH_D)
    add("stair", "Staircase", hall_w, 0, STAIR_W, st_d)
    add("common_toilet", "Common Toilet (under stair)", hall_w, st_d, STAIR_W, wc_d)
    rest = bd - Fz
    bx0, bwid = PASS_W, bw - PASS_W
    if beds == 1:
        add("bedroom", "Master Bedroom", bx0, Fz, bwid, rest)
    else:
        h1 = h1 if h1 is not None else round(rest * 0.57 * 2) / 2
        add("bedroom", "Bedroom" if master_rear else "Master Bedroom", bx0, Fz, bwid, h1)
        add("bedroom", "Master Bedroom" if master_rear else "Bedroom", bx0, Fz + h1, bwid, rest - h1)
    add("passage", "Passage", 0, Fz, PASS_W, rest)
    return rooms


def _rooms_full(bw: float, bd: float, beds: int, master_west: bool, rear_d: float = 15.0) -> list[dict]:
    """1.28.7 (Nishanth): 17 x 41 is the BUILDING and there are no setbacks – the house fills the whole width, so the only outside
    walls are the front (porch) and the rear (both bedrooms side by side, a 3 ft passage between them to the back door)."""
    rooms: list[dict] = []

    def add(t, name, x, y, w, d):
        rooms.append({"id": f"{t}_{sum(1 for r in rooms if r['type'] == t) + 1}", "type": t, "name": name,
                      "x": round(x, 2), "y": round(y, 2), "w": round(w, 2), "d": round(d, 2)})

    hall_w = bw - STAIR_W
    st_d, wc_d = 8.0, 7.0
    Fz = st_d + wc_d
    add("sitout", "Porch", 0, 0, hall_w, PORCH_D)
    add("hall", "Living / Hall", 0, PORCH_D, hall_w, Fz - PORCH_D)
    add("stair", "Staircase", hall_w, 0, STAIR_W, st_d)
    add("common_toilet", "Common Toilet (under stair)", hall_w, st_d, STAIR_W, wc_d)
    mid = bd - Fz - rear_d
    add("dining", "Dining / Family Space", 0, Fz, bw, mid)
    y0 = Fz + mid
    pw = 2.5                      # passage between the bedrooms (a bedroom needs at least 7 ft)
    big = max(7.5, round((bw - pw) * 0.52 * 2) / 2)
    small = round(bw - big - pw, 2)
    if beds == 1:
        uw = 5.5   # single bedroom: the saved width becomes a utility / wash area with the back door (kitchen work area later)
        if master_west:
            add("bedroom", "Bedroom", 0, y0, bw - uw, rear_d)
            add("utility", "Utility / Wash Area", bw - uw, y0, uw, rear_d)
        else:
            add("utility", "Utility / Wash Area", 0, y0, uw, rear_d)
            add("bedroom", "Bedroom", uw, y0, bw - uw, rear_d)
    else:
        if master_west:
            add("bedroom", "Master Bedroom", 0, y0, big, rear_d)
            add("passage", "Passage", big, y0, pw, rear_d)
            add("bedroom", "Bedroom", big + pw, y0, small, rear_d)
        else:
            add("bedroom", "Bedroom", 0, y0, small, rear_d)
            add("passage", "Passage", small, y0, pw, rear_d)
            add("bedroom", "Master Bedroom", small + pw, y0, big, rear_d)
    return rooms


def _fix_porch_openings(plan: dict) -> None:
    """toilet door opens to the stair / porch side (outside the house), never into the hall; hall window onto the porch."""
    lv = plan["levels"][0]
    ops = lv["openings"]
    rooms = {r["id"]: r for r in lv["rooms"]}
    wc = next(r for r in lv["rooms"] if r["type"] == "common_toilet")
    st = next(r for r in lv["rooms"] if r["type"] == "stair")
    hall = next(r for r in lv["rooms"] if r["type"] == "hall")
    por = next(r for r in lv["rooms"] if r["type"] == "sitout")
    ops[:] = [o for o in ops if (o["room"] != wc["id"] or o["type"] != "toilet_door") and not (o["room"] == st["id"] and o["type"] == "opening")]
    ops.append({"id": "opx0", "room": st["id"], "type": "opening", "h": 7, "x1": st["x"] if st["x"] > por["x"] else st["x"] + st["w"],
                "y1": 0.75, "x2": st["x"] if st["x"] > por["x"] else st["x"] + st["w"], "y2": 3.75, "w": 3.0})
    xm = wc["x"] + wc["w"] / 2
    ops.append({"id": "opx1", "room": wc["id"], "type": "toilet_door", "h": 7, "x1": round(xm - 1.25, 2), "y1": wc["y"], "x2": round(xm + 1.25, 2), "y2": wc["y"], "w": 2.5})
    pas = next((r for r in lv["rooms"] if r["type"] == "passage"), None)
    din = next((r for r in lv["rooms"] if r["type"] == "dining"), None)
    if pas and din and not any(o["room"] == pas["id"] and o["type"] in ("opening", "door") and abs(o["y1"] - pas["y"]) < 0.01 for o in ops):
        ops.append({"id": "opx3", "room": pas["id"], "type": "opening", "h": 7, "x1": pas["x"], "y1": pas["y"], "x2": round(pas["x"] + pas["w"], 2), "y2": pas["y"], "w": pas["w"]})
    if not any(o["room"] == hall["id"] and o["type"] == "window" for o in ops):
        mainds = [o for o in ops if o["type"] == "main_door"]
        hx0, hx1 = hall["x"], hall["x"] + hall["w"]
        md = mainds[0] if mainds else None
        if md and (md["x1"] + md["x2"]) / 2 > (hx0 + hx1) / 2:
            x1 = hx0 + 0.75
        else:
            x1 = hx1 - 3.75
        ops.append({"id": "opx2", "room": hall["id"], "type": "window", "h": 4, "x1": round(x1, 2), "y1": hall["y"], "x2": round(x1 + 3, 2), "y2": hall["y"], "w": 3})


def plans(req: dict, porch_only: bool | None = None) -> list[dict]:
    if req.get("setbacks_off"):
        return _plans_full(req)
    return _plans_strip(req)


def _plans_full(req: dict) -> list[dict]:
    if not req.get("side_by_side"):      # default: porch design with the passage on one side (bedrooms one behind the other)
        got = _plans_porch_full(req)
        if got:
            return got
    from .geometry import add_openings
    from . import validate
    W, D = float(req["plot_w_ft"]), float(req["plot_d_ft"])
    bw, bd = float(req.get("building_w_ft") or W), float(req.get("building_d_ft") or D)
    beds = int(req["levels"][0].get("bedrooms") or 0)
    out = []
    for label, mirror, master_west, rear_d in (("F1", False, True, 15.0), ("F2", True, True, 15.0), ("F3", False, False, 15.0), ("F4", True, False, 17.0)):
        sk = _skeleton(req, bw, bd, 0.0)
        lv = sk["levels"][0]
        lv["rooms"] = _rooms_full(bw, bd, beds, master_west, rear_d)
        if mirror:   # porch on the east (south-east entrance), stair on the west
            for r in lv["rooms"]:
                if r["type"] in ("sitout", "hall", "stair", "common_toilet"):
                    r["x"] = round(bw - r["x"] - r["w"], 2)
        lv["blind_x"] = [0.0, bw]
        lv["narrow_bed"] = True
        lv["back_door"] = True
        lv["narrow"] = True
        lv.pop("openings", None)
        porch = next(r for r in lv["rooms"] if r["type"] == "sitout")
        sk["site"] = {"sump": True, "rwh": True, "gate": True, "gate_w": porch["w"], "gate_x": porch["x"]}
        sk["requirements"] = {**req, "levels": [dict(req["levels"][0], common_toilets=0, kitchen=False, dining=False)]}
        sk["notes"] = list(sk.get("notes") or []) + [
            f"Building {bw:g} x {bd:g} ft, no setbacks: the house fills the plot width, so the side walls are party walls (no windows). "
            "Porch at the front with the steel gate across it, the staircase beside it and the common toilet UNDER the staircase – both outside the main door.",
            "The two bedrooms are side by side at the back (different sizes) with a 3 ft passage between them to the BACK DOOR; "
            "the kitchen shed is built later behind the back door (outside this building)."]
        plan = add_openings(sk)
        _fix_porch_openings(plan)
        if validate.check(plan)["hard"]:
            continue
        out.append(plan)
    return out


def _plans_strip(req: dict, porch_only: bool | None = None) -> list[dict]:
    """Up to 6 drawings; every one passes the same automatic check as the other plans."""
    from .geometry import add_openings
    from . import validate
    W, D = float(req["plot_w_ft"]), float(req["plot_d_ft"])
    beds = int(req["levels"][0].get("bedrooms") or 0)
    bw = round(W - OPEN_W, 2)
    out = []
    # 1.28.4: smaller hall (12 ft deep) and two UNEQUAL bedrooms (about 60 : 40) – bigger master; (label, strip east, stair east, big bedroom next to hall, hall depth, rear yard)
    for label, open_east, stair_east, swap, F, rear in (("A", True, True, False, 13.5, REAR), ("B", False, True, False, 13.5, REAR),
                                                          ("C", True, True, True, 13.5, REAR), ("D", True, True, False, 13.5, 6.0),
                                                          ("P1", True, True, False, 15.5, 7.0), ("P2", False, True, False, 15.5, 7.0)):
        porch = label.startswith("P")
        F_ = F
        bd = round(min(D - rear, F_ + (11.0 if beds == 1 else (18.5 if porch else 23.0))), 2)
        h1 = None
        if beds == 2 and not porch:
            rest_ = bd - F_
            big = round(rest_ * 0.58 * 2) / 2
            h1 = big if not swap else rest_ - big
        # open strip east: building at the plot's west boundary (x = 0); open strip west: building at x = OPEN_W
        bx = 0.0 if open_east else OPEN_W
        sk = _skeleton(req, bw, bd, bx)
        lv = sk["levels"][0]
        lv["rooms"] = _rooms_porch(bw, bd, beds, None) if porch else _rooms(bw, bd, beds, stair_east, swap, F_, h1)
        if not open_east:   # mirror the whole house: stair beside the west gate, blind wall on the east
            for r in lv["rooms"]:
                r["x"] = round(bw - r["x"] - r["w"], 2)
        lv["blind_x"] = [0.0] if open_east else [bw]
        lv["back_door"] = True
        lv["narrow"] = True
        lv["main_door_end"] = "high" if open_east else "low"   # main door at the staircase end of the hall
        lv.pop("openings", None)
        side = "east" if open_east else "west"
        sk["site"] = {"sump": True, "rwh": True, "gate": True, "gate_w": OPEN_W, "gate_x": (W - OPEN_W) if open_east else 0.0}
        sk["requirements"] = {**req, "levels": [dict(req["levels"][0], common_toilets=0, kitchen=False, dining=False)]}
        sk["notes"] = list(sk.get("notes") or []) + [
            f"The house is built {OPEN_W:g} ft short of the {side} boundary: that open strip runs from the front steel GATE to the rear yard "
            "(light and air for the bedrooms, way to the back). The wall on the other boundary has no windows.",
            f"Rear {rear:g} ft is left open for the kitchen shed to be built later (roofed shed, back door from the passage) and for the "
            "septic tank / soak pit / sump / RWH pit.",
            ("Porch at the front, staircase beside it and the common toilet UNDER the staircase – both outside the main door; "
             "the toilet door opens to the porch / stair side, not into the hall." if porch else "Common toilet is under the staircase (upper flight).")]
        plan = add_openings(sk)
        if porch:
            _fix_porch_openings(plan)
        chk = validate.check(plan)
        if chk["hard"]:
            continue
        out.append(plan)
    return out


def _plans_porch_full(req: dict) -> list[dict]:
    """1.28.9: the porch + stair + toilet-under-stair design (passage on the blind side, bedrooms one behind the other)
    drawn on the full 17 x 41 building, 4 variants."""
    from .geometry import add_openings
    from . import validate
    W, D = float(req["plot_w_ft"]), float(req["plot_d_ft"])
    bw, bd = float(req.get("building_w_ft") or W), float(req.get("building_d_ft") or D)
    beds = int(req["levels"][0].get("bedrooms") or 0)
    out = []
    for mir, h1 in ((False, 11.0), (True, 11.0), (False, 13.0), (True, 13.0)):
        sk = _skeleton(req, bw, bd, 0.0)
        lv = sk["levels"][0]
        rooms = _rooms_porch(bw, bd, beds, h1 if beds == 2 else None, master_rear=True)
        if mir:
            for r in rooms:
                r["x"] = round(bw - r["x"] - r["w"], 2)
        lv["rooms"] = rooms
        lv["blind_x"] = [0.0, bw]
        lv["back_door"] = True
        lv["narrow"] = True
        lv.pop("openings", None)
        por = next(r for r in rooms if r["type"] == "sitout")
        sk["site"] = {"sump": True, "rwh": True, "gate": True, "gate_w": por["w"], "gate_x": por["x"]}
        sk["requirements"] = {**req, "levels": [dict(req["levels"][0], common_toilets=0, kitchen=False, dining=False)]}
        sk["notes"] = list(sk.get("notes") or []) + [
            f"Building {bw:g} x {bd:g} ft, no setbacks: side walls are party walls (no windows). Porch + steel gate at the front, staircase beside it, "
            "common toilet UNDER the staircase (outside the main door); 3 ft passage along one side to the BACK DOOR; the rear (master) bedroom has the rear window."]
        plan = add_openings(sk)
        _fix_porch_openings(plan)
        if validate.check(plan)["hard"]:
            continue
        out.append(plan)
    return out

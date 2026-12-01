"""1.27.9 – optional drawing add-ons for the approval set (each one is a switch, off by default):

  * Key plan / location plan  – plan["keyplan"]      all data typed by the owner (landmarks, roads, distances, survey no.)
  * Column position + footing layout + design calculation – plan["column_addon"]  uses the existing structural engine; the
    soil bearing capacity and the seismic zone are NEVER assumed – they must be typed in, otherwise the sheet says what is missing.

Nothing here invents data: the key plan only draws what was entered and says "not to scale"."""
from __future__ import annotations

import math

COMPASS = {"N": (0.0, 1.0), "NE": (0.7071, 0.7071), "E": (1.0, 0.0), "SE": (0.7071, -0.7071),
           "S": (0.0, -1.0), "SW": (-0.7071, -0.7071), "W": (-1.0, 0.0), "NW": (-0.7071, 0.7071)}
FT = 0.3048


def _s(v, n=60) -> str:
    return str(v or "").strip()[:n]


def _num(v, lo, hi):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return round(max(lo, min(hi, x)), 2) if x == x else None


def clean_keyplan(raw) -> dict | None:
    if not isinstance(raw, dict) or not raw.get("on"):
        return None
    out = {"on": True}
    for k in ("place", "taluk", "district", "survey_no", "plot_no", "ward", "road_name"):
        out[k] = _s(raw.get(k))
    roads, marks = [], []
    for r in (raw.get("roads") or [])[:6]:
        if isinstance(r, dict) and _s(r.get("name")) and r.get("dir") in COMPASS:
            roads.append({"name": _s(r["name"]), "dir": r["dir"]})
    for m in (raw.get("landmarks") or [])[:12]:
        if isinstance(m, dict) and _s(m.get("name")) and m.get("dir") in COMPASS:
            marks.append({"name": _s(m["name"]), "dir": m["dir"], "dist_m": _num(m.get("dist_m"), 0, 20000)})
    out["roads"], out["landmarks"] = roads, marks
    return out


def clean_column(raw) -> dict | None:
    if not isinstance(raw, dict) or not raw.get("on"):
        return None
    out = {"on": True}
    for k, lo, hi in (("sbc_kn_m2", 40, 600), ("foundation_depth_m", 0.9, 4)):
        v = _num(raw.get(k), lo, hi)
        if v is not None:
            out[k] = v
    z = str(raw.get("seismic_zone") or "").upper().replace("ZONE", "").strip()
    if z in ("II", "III", "IV", "V"):
        out["seismic_zone"] = z
    for k, ok in (("fck", (20, 25, 30)), ("fy", (415, 500, 550))):
        try:
            if int(raw.get(k)) in ok:
                out[k] = int(raw[k])
        except (TypeError, ValueError):
            pass
    return out


# ------------------------------------------------------------------ key plan drawing
def _to_xy(plan: dict, de: float, dn: float) -> tuple[float, float]:
    """compass vector (east, north) → drawing x (to the right) / y (up) for this plan's orientation."""
    up, right = plan["compass"]["up"], plan["compass"]["right"]
    return de * right[0] + dn * right[1], de * up[0] + dn * up[1]


def key_plan(plan: dict):
    from .sheets import Dwg, _north
    kp = plan.get("keyplan") or {}
    d = Dwg("Key Plan")
    plot = plan["plot"]
    W0, D0 = float(plot["w"]), float(plot["d"])
    k = 22.0 / max(W0, D0)
    W, D = W0 * k, D0 * k
    cx, cy = W / 2, D / 2
    d.rect(0, 0, W, D, "PLOT", "#fef9c3")
    d.text(cx, cy + 0.5, "SITE", 1.2, bold=True, layer="ROOMTEXT")
    d.text(cx, cy - 1.0, f"{W0:g}' x {D0:g}'", 0.8, layer="ROOMTEXT")
    if kp.get("survey_no"):
        d.text(cx, cy - 2.3, f"S.No. {kp['survey_no']}", 0.7, layer="ROOMTEXT")
    # the road on the road side of the plot (front = bottom of the sheet)
    d.rect(-6, -9, W + 12, 5, "ROAD", "#e2e8f0")
    d.line(-6, -6.5, W + 6, -6.5, "CENTRE")
    road_w = (plan.get("requirements") or {}).get("road_width_m") or (plan.get("setbacks") or {}).get("road_width_m")
    d.text(cx, -8.3, ((kp.get("road_name") or "ROAD") + (f"  ({road_w:g} m wide)" if isinstance(road_w, (int, float)) else "")).upper()[:60], 0.8, bold=True)
    # other roads the owner entered (a strip on that side)
    for r in kp.get("roads", []):
        de, dn = COMPASS[r["dir"]]
        vx, vy = _to_xy(plan, de, dn)
        if abs(vy + 1) < 0.01 and abs(vx) < 0.01:      # same side as the front road – it is already drawn
            continue
        R = (max(W, D) / 2) + 11
        px, py = cx + vx * R, cy + vy * R
        ex, ey = -vy, vx
        d.line(px - ex * 17, py - ey * 17, px + ex * 17, py + ey * 17, "CENTRE")
        d.line(px - ex * 17 + vx * 1.2, py - ey * 17 + vy * 1.2, px + ex * 17 + vx * 1.2, py + ey * 17 + vy * 1.2, "ROAD")
        d.line(px - ex * 17 - vx * 1.2, py - ey * 17 - vy * 1.2, px + ex * 17 - vx * 1.2, py + ey * 17 - vy * 1.2, "ROAD")
        d.text(px + vx * 2.6, py + vy * 2.6 - 0.3, r["name"].upper()[:30], 0.7, bold=True)
    # landmarks: direction as entered, distance as entered in the label (placing is only schematic)
    for i, m in enumerate(kp.get("landmarks", [])):
        de, dn = COMPASS[m["dir"]]
        vx, vy = _to_xy(plan, de, dn)
        dist = m.get("dist_m")
        R = (max(W, D) / 2) + 16 + (min(dist, 1000.0) / 1000.0 * 10 if dist is not None else 4)
        # fan out landmarks that share a direction so their labels do not overlap
        same = sum(1 for q in kp["landmarks"][:i] if q["dir"] == m["dir"])
        px, py = cx + vx * R + (-vy) * same * 4.5, cy + vy * R + vx * same * 4.5
        d.arc(px, py, 0.7, 0, 360, "MARK")
        d.line(cx + vx * (max(W, D) / 2 + 2), cy + vy * (max(W, D) / 2 + 2), px, py, "HATCH")
        lab = m["name"].upper()[:28] + (f" – {m['dist_m']:g} m" if dist is not None else "")
        d.text(px, py + 1.2, lab, 0.65, layer="ROOMTEXT", bold=True)
    lx = cx + 48                                           # particulars: a column at the right, clear of the roads / landmarks
    _north(d, plan, lx + 6, D + 6)
    lines = [("Place / village", kp.get("place")), ("Taluk", kp.get("taluk")), ("District", kp.get("district")),
             ("Survey no.", kp.get("survey_no")), ("Plot no.", kp.get("plot_no")), ("Ward / block", kp.get("ward"))]
    d.text(lx, D - 2.5, "LOCATION", 0.8, anchor="start", bold=True)
    for i, (a_, b_) in enumerate(lines):
        d.text(lx, D - 4.5 - i * 1.7, f"{a_}: {b_ if b_ else '____________'}", 0.7, anchor="start", layer="ROOMTEXT")
    d.text(cx, cy - 46, "KEY PLAN / LOCATION PLAN  (not to scale - directions and distances as entered)", 0.8, bold=True)
    return d


# ------------------------------------------------------------------ column + footing add-on
def column_result(plan: dict):
    """(structural result or None, questions). Soil SBC + seismic zone must be typed by the owner – never assumed."""
    ca = plan.get("column_addon")
    if not ca or not ca.get("on"):
        return None, []
    from ..structural import engine
    try:
        return engine.design(plan, {k: v for k, v in ca.items() if k != "on"}), []
    except engine.NeedInfo as e:
        return None, list(e.questions)
    except Exception as e:   # never break the whole drawing set because of an add-on
        return None, [f"Column & footing sheet could not be designed for this plan: {e}"]


def column_dwgs(res: dict, plan: dict):
    from ..structural import sheets as ss
    return ss.column_layout(res, plan), ss.foundation_plan(res, plan)


def calc_lines(res: dict) -> list[dict]:
    """Worked column and footing checks, one per mark (first member of each mark), same formulas as the structural engine."""
    from ..structural.engine import BAR_AREA, ast_req, tau_c
    inp = res["inputs"]
    fck, fy, sbc = inp["fck"], inp["fy"], inp["sbc_kn_m2"]
    rows = []
    seen = set()
    for c, f in zip(res["columns"], res["footings"]):
        if f["mark"] in seen:
            continue
        seen.add(f["mark"])
        P = c["P_kn"]
        Pf = P * 1.1
        B = f["B_m"]
        area_req = Pf / sbc
        qu = 1.5 * P / (B * B)
        a, bc = c["b_mm"] / 1000, c["D_mm"] / 1000
        d = max(0.2, (f["D_mm"] - 56) / 1000)
        b0 = 2 * ((a + d) + (bc + d))
        tp = qu * (B * B - (a + d) * (bc + d)) / (b0 * d) / 1000
        cant = (B - min(a, bc)) / 2
        t1 = qu * B * max(0.0, cant - d) / (B * d) / 1000
        mu = qu * B * cant * cant / 2
        ast_r = max(ast_req(mu, B * 1000, d * 1000, fck, fy), 0.0012 * B * 1000 * (d * 1000 + 60)) / B
        ast_p = 1000 * BAR_AREA[f["dia"]] / f["s"]
        ag, asc = c["b_mm"] * c["D_mm"], c["nb"] * BAR_AREA[c["db"]]
        cap = (0.4 * fck * (ag - asc) + 0.67 * fy * asc) / 1000
        rows.append({
            "col": c["mark"], "foot": f["mark"], "size": f"{c['b_mm']} x {c['D_mm']} mm", "P": round(P, 1), "Pu": c["Pu_kn"],
            "Pcap": round(cap, 1), "bars": c["bars"], "ties": c["ties"],
            "Pf": round(Pf, 1), "A_req": round(area_req, 2), "B": B, "pressure": round(Pf / (B * B), 1),
            "qu": round(qu, 1), "d_mm": round(d * 1000), "tp": round(tp, 2), "tp_all": round(0.25 * math.sqrt(fck), 2),
            "t1": round(t1, 2), "t1_all": round(tau_c(0.25, fck), 2), "mu": round(mu, 1),
            "ast_r": round(ast_r), "ast_p": round(ast_p), "steel": f["steel"], "D": f["D_mm"],
            "ok": bool(cap >= c["Pu_kn"] and Pf / (B * B) <= sbc + 1e-6 and ast_p + 1e-6 >= ast_r),
        })
    return rows


# ------------------------------------------------------------------ 1.28 approval-set sheets: terrace plan + septic / soak pit / RWH details
def _top_extent(plan: dict):
    lv = plan["levels"][-1]
    rs = [r for r in lv["rooms"] if r["type"] not in ("terrace_void",)]
    x0, x1 = min(r["x"] for r in rs), max(r["x"] + r["w"] for r in rs)
    y0, y1 = min(r["y"] for r in rs), max(r["y"] + r["d"] for r in rs)
    fill = sum(r["w"] * r["d"] for r in rs) / max((x1 - x0) * (y1 - y0), 1e-6)
    return lv, rs, x0, x1, y0, y1, fill


def _arrow(d, x1, y1, x2, y2, layer="MARK"):
    import math
    d.line(x1, y1, x2, y2, layer)
    a = math.atan2(y2 - y1, x2 - x1)
    for s in (0.45, -0.45):
        d.line(x2, y2, x2 - 1.1 * math.cos(a + s), y2 - 1.1 * math.sin(a + s), layer)


def terrace_plan(plan: dict):
    """Terrace (roof) plan: slab outline with parapet, roof slope 1:100 to the rain-water outlets, stair head room,
    a marked position for a solar water heater. Drawn from the top floor; nothing is added that is not on the plan."""
    from math import ceil
    from .sheets import Dwg, _north
    d = Dwg("Terrace Plan")
    lv, rs, x0, x1, y0, y1, fill = _top_extent(plan)
    W_, D_ = x1 - x0, y1 - y0
    if fill < 0.97:
        for r in rs:
            d.rect(r["x"], r["y"], r["w"], r["d"], "BUILDING", "#fafafa")
    else:
        d.rect(x0 - 0.4, y0 - 0.4, W_ + 0.8, D_ + 0.8, "BUILDING", "#ffffff")
        d.rect(x0, y0, W_, D_, "OUTLINE", "#fafafa")
    d.hatch(x0, y0, W_, D_, 2.0)
    d.text((x0 + x1) / 2, y0 + D_ * 0.78 + 1.2, "TERRACE (ROOF SLAB)", 0.9, layer="ROOMTEXT", bold=True, mask=True)
    d.text((x0 + x1) / 2, y0 + D_ * 0.78 - 0.4, "SLOPE 1:100 TOWARDS THE RAIN-WATER OUTLETS", 0.55, layer="ROOMTEXT", mask=True)
    n_out = max(2, ceil(W_ * D_ * 0.0929 / 50.0))
    pts = [(x0 + 1.2, y1 - 1.2), (x1 - 1.2, y1 - 1.2), (x0 + 1.2, y0 + 1.2), (x1 - 1.2, y0 + 1.2), ((x0 + x1) / 2, y1 - 1.2), ((x0 + x1) / 2, y0 + 1.2)]
    for (px, py) in pts[:n_out]:
        d.arc(px, py, 0.55, 0, 360, "COLUMN")
        d.text(px, py + 0.9, "RWP", 0.45, layer="ROOMTEXT", bold=True)
        cx_, cy_ = (x0 + x1) / 2, (y0 + y1) / 2
        _arrow(d, cx_ + (px - cx_) * 0.25, cy_ + (py - cy_) * 0.25, cx_ + (px - cx_) * 0.8, cy_ + (py - cy_) * 0.8)
    stair = [r for r in lv["rooms"] if r["type"] == "stair"]
    es = plan.get("ext_stair") or {}
    if stair and len(plan["levels"]) >= 1 and (len(plan["levels"]) > 1 or plan.get("requirements", {}).get("staircase_asked")):
        r = stair[0]
        d.rect(r["x"], r["y"], r["w"], r["d"], "BUILDING", "#e7e5e4")
        d.text(r["x"] + r["w"] / 2, r["y"] + r["d"] / 2, "STAIR HEAD ROOM", 0.5, layer="ROOMTEXT", bold=True)
    elif es.get("on"):
        sw, sl = float(es["w"]), float(es["len"])
        sx = x1 + 0.05 if es["side"] == "right" else x0 - 0.05 - sw
        d.rect(sx, y0 + 2.0 + sl - 3.0, sw, 3.0, "BUILDING", "#e7e5e4")
        d.text(sx + sw / 2, y0 + 2.0 + sl - 1.5, "LANDING", 0.4, layer="ROOMTEXT", bold=True)
    d.rect(x0 + 3.0, y0 + 3.0, 6.0, 3.6, "COLUMN", None, 1)
    d.text(x0 + 6.0, y0 + 5.0, "SOLAR WATER HEATER", 0.36, layer="ROOMTEXT", bold=True, mask=True)
    d.text(x0 + 6.0, y0 + 4.0, "(position, if required)", 0.36, layer="ROOMTEXT", mask=True)
    d.dim_h(x0, x1, y0 - 2.0, f"{W_:g}'")
    d.dim_v(x0 - 2.0, y0, y1, f"{D_:g}'")
    _north(d, plan, x1 + 6, y1 - 2)
    d.text((x0 + x1) / 2, y1 + 3.5, "TERRACE PLAN  (parapet wall all round)", 0.9, layer="ROOMTEXT", bold=True)
    return d


def septic_dims(plan: dict) -> dict:
    """Same sizing rule as the site plan (users from bedrooms): returns sizes in feet for the detail sheet."""
    beds = sum(1 for lv in plan["levels"] for r in lv["rooms"] if r["type"] == "bedroom")
    users = max(3, beds * 2 + 1)
    sw, sd = (4.9, 2.5) if users <= 5 else (6.6, 3.0) if users <= 10 else (9.5, 3.3)
    return {"users": users, "w": sw, "d": sd}


def site_details(plan: dict):
    """Plan + section of the septic tank, soak pit and rain-water harvesting pit (indicative standard details)."""
    from .sheets import Dwg
    d = Dwg("Site Details")
    site = plan.get("site") or {}
    sp = septic_dims(plan)
    x = 0.0
    if not site.get("ugd"):
        sw, sd = sp["w"], sp["d"]
        S = 2.2  # draw the small tank larger so the details can be read (labelled "not to scale")
        W_, D_ = sw * S, sd * S
        d.text(x + W_ / 2, 22.5, f"SEPTIC TANK  {sw * 0.3048:.1f} x {sd * 0.3048:.2f} m  ({sp['users']} users)", 0.9, layer="ROOMTEXT", bold=True)
        d.rect(x, 12.0, W_, D_, "BUILDING", "#e0f2fe")
        d.line(x + W_ * 0.66, 12.0, x + W_ * 0.66, 12.0 + D_, "BUILDING")
        for cxm in (x + W_ * 0.33, x + W_ * 0.83):
            d.arc(cxm, 12.0 + D_ / 2, 1.0, 0, 360, "BUILDING")
        d.text(x + W_ * 0.33, 12.0 + D_ / 2 - 2.0, "MANHOLE", 0.5, layer="ROOMTEXT")
        d.text(x - 0.5, 12.0 + D_ / 2, "INLET", 0.5, anchor="end", layer="ROOMTEXT", bold=True)
        d.text(x + W_ + 0.5, 12.0 + D_ / 2, "OUTLET", 0.5, anchor="start", layer="ROOMTEXT", bold=True)
        d.text(x + W_ / 2, 12.0 - 1.4, "PLAN", 0.6, layer="ROOMTEXT")
        # section
        H_ = 11.0
        d.rect(x, -H_ + 4.0, W_, H_, "BUILDING", "#ffffff")
        d.rect(x, 4.0 - 0.9, W_, 0.9, "BUILDING", "#d4d4d8")             # RCC cover slab
        d.line(x, 4.0 - 3.0, x + W_, 4.0 - 3.0, "CENTRE")                # liquid level
        d.line(x + W_ * 0.66, -H_ + 4.0, x + W_ * 0.66, 4.0 - 1.4, "BUILDING")   # baffle wall
        d.rect(x, -H_ + 4.0 - 0.8, W_, 0.8, "BUILDING", "#a1a1aa")       # PCC bed
        d.text(x + W_ / 2, 4.0 + 1.0, "SECTION", 0.6, layer="ROOMTEXT")
        d.text(x + W_ / 2, -H_ + 4.0 - 2.2, "RCC COVER SLAB · 230 mm BRICK WALLS · PCC 1:4:8 BED", 0.5, layer="ROOMTEXT")
        d.text(x + 0.4, 4.0 - 2.7, "LIQUID LEVEL", 0.4, anchor="start", layer="ROOMTEXT")
        x += W_ + 10.0
    # soak pit
    R = 3.2
    d.text(x + R, 22.5, "SOAK PIT  1.2 m dia", 0.9, layer="ROOMTEXT", bold=True)
    d.arc(x + R, 12.0 + R, R, 0, 360, "BUILDING")
    d.arc(x + R, 12.0 + R, R - 0.8, 0, 360, "HATCH")
    d.arc(x + R, 12.0 + R, 0.8, 0, 360, "BUILDING")
    d.text(x + R, 12.0 - 1.4, "PLAN", 0.6, layer="ROOMTEXT")
    Hs = 12.0
    d.rect(x, 4.0 - Hs, 2 * R, Hs, "BUILDING", "#ffffff")
    d.hatch(x + 0.8, 4.0 - Hs + 0.4, 2 * R - 1.6, Hs - 1.4, 0.7)
    d.rect(x - 0.1, 4.0 - 0.7, 2 * R + 0.2, 0.7, "BUILDING", "#d4d4d8")
    d.text(x + R, 4.0 + 1.0, "SECTION", 0.6, layer="ROOMTEXT")
    d.text(x + R, 4.0 - Hs - 1.8, "BRICK HONEYCOMB LINING · BRICK-BAT / GRAVEL FILL", 0.5, layer="ROOMTEXT")
    d.text(x - 0.6, 4.0 - 1.6, "INLET FROM SEPTIC TANK", 0.4, anchor="end", layer="ROOMTEXT")
    x += 2 * R + 12.0
    # rain-water harvesting pit
    R2 = 2.6
    d.text(x + R2, 22.5, "RAIN WATER HARVESTING PIT  1.0 m dia", 0.9, layer="ROOMTEXT", bold=True)
    d.arc(x + R2, 12.0 + R2, R2, 0, 360, "BUILDING")
    d.arc(x + R2, 12.0 + R2, 0.7, 0, 360, "BUILDING")
    d.text(x + R2, 12.0 - 1.4, "PLAN", 0.6, layer="ROOMTEXT")
    Hr = 11.0
    d.rect(x, 4.0 - Hr, 2 * R2, Hr, "BUILDING", "#ffffff")
    for k, (a_, b_, t_) in enumerate(((0.0, 0.28, "COARSE SAND"), (0.28, 0.58, "GRAVEL / JELLY"), (0.58, 1.0, "BOULDERS"))):
        d.line(x, 4.0 - Hr + (1 - b_) * (Hr - 1.0), x + 2 * R2, 4.0 - Hr + (1 - b_) * (Hr - 1.0), "HATCH")
        d.text(x + R2, 4.0 - 1.0 - (a_ + b_) / 2 * (Hr - 1.0) - 0.15, t_, 0.4, layer="ROOMTEXT")
    d.rect(x - 0.1, 4.0 - 0.7, 2 * R2 + 0.2, 0.7, "BUILDING", "#d4d4d8")
    d.text(x + R2, 4.0 + 1.0, "SECTION", 0.6, layer="ROOMTEXT")
    d.text(x - 0.6, 4.0 - 1.6, "FROM TERRACE (RWP)", 0.4, anchor="end", layer="ROOMTEXT")
    d.text(x + R2, 4.0 - Hr - 1.8, "FILTER MEDIA · OVERFLOW TO DRAIN / SUMP", 0.5, layer="ROOMTEXT")
    d.text(x / 2, -16.0, "SEPTIC TANK, SOAK PIT AND RAIN WATER HARVESTING DETAILS  (indicative – not to scale; sizes as on the site plan)", 0.8, layer="ROOMTEXT", bold=True)
    return d

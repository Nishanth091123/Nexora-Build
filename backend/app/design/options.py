"""1.28 Layout options: several GOOD plans for the same plot and the same rooms, each with its own purpose.

How it works (rules + scoring, nothing to train):
  1. collect every plan the engines can make that passes the automatic check (layout.COLLECT),
     plus the mirror image of each (kitchen / master / pooja move to the other side - a real change for Vastu and light);
  2. score each plan like an architect would - circulation, adjacency, light & ventilation, privacy, room proportions, Vastu;
  3. drop near-duplicates, keep the best DISTINCT plans (up to n), and give each one the purpose it is best at.
If the plot only allows fewer really different layouts, fewer are returned and the answer says so - nothing is padded.
"""
from __future__ import annotations

import copy

from . import layout
from .geometry import add_openings
from .validate import check

HAB = ("bedroom", "hall", "kitchen", "dining", "lounge")


def _rooms(plan: dict, li: int = 0) -> list[dict]:
    return plan["levels"][li]["rooms"]


def _ext(plan: dict) -> tuple[float, float]:
    rs = [r for lv in plan["levels"] for r in lv["rooms"]]
    return max(r["x"] + r["w"] for r in rs), max(r["y"] + r["d"] for r in rs)


def mirror(plan: dict) -> dict | None:
    """Left-right mirror image of a plan (road side stays at the front). None when it fails the check."""
    p = copy.deepcopy(plan)
    W, _ = _ext(p)
    for lv in p["levels"]:
        for r in lv["rooms"]:
            r["x"] = round(W - r["x"] - r["w"], 2)
        lv.pop("openings", None)
    es = p.get("ext_stair")
    if es and es.get("on"):
        es["side"] = "left" if es.get("side") == "right" else "right"
    p["notes"] = [n for n in (p.get("notes") or []) if not n.startswith("Mirror")]
    try:
        add_openings(p)
        res = check(p)
    except Exception:
        return None
    if res["hard"]:
        return None
    p["checks"] = {"passed": True, "soft": res["soft"]}
    return p


def _touch(a: dict, b: dict, tol: float = 0.1) -> float:
    """Length of the shared wall between two rooms."""
    ox = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
    oy = min(a["y"] + a["d"], b["y"] + b["d"]) - max(a["y"], b["y"])
    if abs(a["x"] + a["w"] - b["x"]) < tol or abs(b["x"] + b["w"] - a["x"]) < tol:
        return max(oy, 0.0)
    if abs(a["y"] + a["d"] - b["y"]) < tol or abs(b["y"] + b["d"] - a["y"]) < tol:
        return max(ox, 0.0)
    return 0.0


def _outer_wall(r: dict, W: float, D: float, tol: float = 0.15) -> float:
    """Length of this room's wall that is on the outside of the building."""
    L = 0.0
    if r["x"] <= tol:
        L += r["d"]
    if r["x"] + r["w"] >= W - tol:
        L += r["d"]
    if r["y"] <= tol:
        L += r["w"]
    if r["y"] + r["d"] >= D - tol:
        L += r["w"]
    return L


def vastu_fit(plan: dict) -> float:
    """0..1 share of Vastu direction preferences met (kitchen SE, pooja NE, master SW, stair SW/S, ...)."""
    comp = plan.get("compass") or {}
    up, right = comp.get("up"), comp.get("right")
    if not up or not right:
        return 0.5
    rs = _rooms(plan)
    W, D = _ext(plan)
    cx, cy = W / 2, D / 2
    tot, n = 0.0, 0
    for r in rs:
        pref = layout.PREF.get(r["type"])
        if not pref or r["type"] in ("hall", "parking_car"):
            continue
        dx, dy = r["x"] + r["w"] / 2 - cx, r["y"] + r["d"] / 2 - cy
        dE = dx * right[0] + dy * up[0]
        dN = dx * right[1] + dy * up[1]
        nrm = (dE * dE + dN * dN) ** 0.5 or 1.0
        pn = (pref[0] ** 2 + pref[1] ** 2) ** 0.5 or 1.0
        cos = (dE * pref[0] + dN * pref[1]) / (nrm * pn)
        tot += max(0.0, cos)
        n += 1
    return round(tot / n, 2) if n else 0.5


def metrics(plan: dict) -> dict:
    rs = _rooms(plan)
    W, D = _ext(plan)
    built = sum(r["w"] * r["d"] for r in rs) or 1.0
    passage = sum(r["w"] * r["d"] for r in rs if r["type"] == "passage")
    pass_pct = round(100 * passage / built, 1)
    hab = [r for r in rs if r["type"] in HAB and not r.get("parent")]
    lit = sum(1 for r in hab if _outer_wall(r, W, D) >= 3.0)
    beds = [r for r in rs if r["type"] == "bedroom" and not r.get("parent")]
    hall = next((r for r in rs if r["type"] == "hall"), None)
    kit = next((r for r in rs if r["type"] == "kitchen"), None)
    din = next((r for r in rs if r["type"] == "dining"), None)
    # adjacency
    adj = 0.0
    pts = 0.0
    if kit and din:
        pts += 1
        adj += 1.0 if _touch(kit, din) >= 3 else 0.0
    elif kit and hall:
        pts += 1
        adj += 0.6 if _touch(kit, hall) >= 3 else 0.0
    if hall:
        pts += 1
        adj += 1.0 if hall["y"] <= 0.3 else (0.5 if hall["y"] <= 14 else 0.0)   # hall near the entrance (road side)
    atts = [r for r in rs if r["type"] == "toilet" and r.get("parent")]
    commons = [r for r in rs if r["type"] == "common_toilet"]
    for t in commons:
        pts += 1
        near = [x for x in rs if x["type"] in ("hall", "dining", "passage") and _touch(t, x) >= 2.5]
        adj += 1.0 if near else 0.0
    adj_s = adj / pts if pts else 0.7
    # privacy: bedrooms deeper in the plan than the hall; none in the very front row
    priv = 1.0
    if hall and beds:
        front_beds = sum(1 for b in beds if b["y"] < hall["y"] + hall["d"] - 0.5 and b["y"] <= 0.3)
        priv = 1.0 - front_beds / len(beds) * 0.6
        # bedroom cluster tightness (all bedrooms on one side of the hall = quiet wing)
        ys = [b["y"] + b["d"] / 2 for b in beds]
        xs = [b["x"] + b["w"] / 2 for b in beds]
        spread = (max(xs) - min(xs)) / (W or 1) if len(beds) > 1 else 0.0
        priv -= 0.15 * spread
    # proportions
    bad = sum(1 for r in rs if r["type"] in HAB and min(r["w"], r["d"]) > 0 and max(r["w"], r["d"]) / min(r["w"], r["d"]) > 2.0)
    prop = 1.0 - bad / max(len(hab), 1)
    cent = 0.0
    if hall:
        hx, hy = hall["x"] + hall["w"] / 2, hall["y"] + hall["d"] / 2
        cent = 1 - (abs(hx - W / 2) / (W / 2 or 1)) * 0.5
    circ = max(0.0, 1.0 - max(0.0, pass_pct - 4.0) / 20.0)
    v = vastu_fit(plan)
    score = 100 * (0.24 * circ + 0.22 * adj_s + 0.20 * (lit / max(len(hab), 1)) + 0.14 * max(priv, 0) + 0.10 * prop + 0.10 * v)
    ev = [d for d in (plan.get("warnings") or []) if d]
    score -= 2.0 * len(ev)
    return {"score": round(score, 1), "passage_pct": pass_pct, "passage_sqft": round(passage, 1), "lit": lit, "habitable": len(hab),
            "adjacency": round(adj_s, 2), "privacy": round(max(priv, 0), 2), "proportion": round(prop, 2), "vastu": v,
            "hall_central": round(cent, 2), "circulation": round(circ, 2)}


def _sim(a: dict, b: dict) -> float:
    """How alike two plans are (0..1): per room, best overlap with a room of the same type in the other plan."""
    ra, rb = _rooms(a), _rooms(b)
    tot = n = 0
    for r in ra:
        best = 0.0
        for q in rb:
            if q["type"] != r["type"]:
                continue
            ox = min(r["x"] + r["w"], q["x"] + q["w"]) - max(r["x"], q["x"])
            oy = min(r["y"] + r["d"], q["y"] + q["d"]) - max(r["y"], q["y"])
            if ox <= 0 or oy <= 0:
                continue
            inter = ox * oy
            best = max(best, inter / (r["w"] * r["d"] + q["w"] * q["d"] - inter))
        tot += best
        n += 1
    return tot / n if n else 1.0


PURPOSES = [  # (label, metric key, higher is better, blurb)
    ("Vastu-friendly", "vastu", True, "kitchen, master bedroom, pooja and stair sit in their preferred directions"),
    ("Compact - least passage", "passage_pct", False, "least circulation area, more usable room area for the same built-up"),
    ("Light & ventilation first", "lit", True, "most rooms have an outside wall for window / ventilation"),
    ("Hall at the centre", "hall_central", True, "hall in the middle, rooms around it – easy to move between rooms"),
    ("Bedrooms kept private", "privacy", True, "bedrooms away from the entrance, as one quiet wing"),
]


def _pros_cons(m: dict, rank: list[dict]) -> tuple[str, str]:
    pros, cons = [], []
    pros.append(f"passage only {m['passage_pct']:g}% of the area" if m["passage_pct"] <= 6 else "")
    pros.append(f"{m['lit']} of {m['habitable']} rooms have an outside wall" if m["lit"] >= m["habitable"] - 1 else "")
    pros.append(f"Vastu match {round(m['vastu'] * 100)}%" if m["vastu"] >= 0.7 else "")
    pros.append("hall at the entrance, toilet opens from the hall" if m["adjacency"] >= 0.85 else "")
    cons.append(f"passage {m['passage_pct']:g}% of the area" if m["passage_pct"] > 8 else "")
    cons.append(f"only {m['lit']} of {m['habitable']} rooms have an outside wall" if m["lit"] < m["habitable"] - 1 else "")
    cons.append(f"Vastu match only {round(m['vastu'] * 100)}%" if m["vastu"] < 0.5 else "")
    cons.append("some bedrooms close to the entrance" if m["privacy"] < 0.75 else "")
    pros = [x for x in pros if x][:2]
    cons = [x for x in cons if x][:1]
    return ("; ".join(pros).capitalize() if pros else "Meets every room, door and size check"), \
        ("; ".join(cons).capitalize() if cons else "No major drawback found")


def describe(plan: dict) -> str:
    """Short plain label from the arrangement itself, e.g. 'Kitchen on the right, bedrooms at the back'."""
    rs = _rooms(plan)
    W, D = _ext(plan)
    third = lambda v, L: "left" if v < L / 3 else "right" if v > 2 * L / 3 else "middle"
    bits = []
    kit = next((r for r in rs if r["type"] == "kitchen"), None)
    if kit:
        bits.append(f"kitchen on the {third(kit['x'] + kit['w'] / 2, W)}" if third(kit['x'] + kit['w'] / 2, W) != "middle" else "kitchen in the middle")
    beds = [r for r in rs if r["type"] == "bedroom" and not r.get("parent")]
    if beds:
        ay = sum(b["y"] + b["d"] / 2 for b in beds) / len(beds)
        ax = sum(b["x"] + b["w"] / 2 for b in beds) / len(beds)
        bits.append("bedrooms at the back" if ay > 0.6 * D else "bedrooms toward the front" if ay < 0.4 * D
                    else f"bedrooms to the {third(ax, W)}" if third(ax, W) != "middle" else "bedrooms either side")
    return (", ".join(bits) or "different arrangement").capitalize()


def collect_plans(req: dict) -> list[dict]:
    """Every plan the engines can make for this request that passes the automatic check (plus mirror images)."""
    orig = copy.deepcopy(req)
    layout.COLLECT = []
    try:
        layout._pipeline(copy.deepcopy(req), orig, bool(req.get("allow_adjust")))
        got = list(layout.COLLECT)
    finally:
        layout.COLLECT = None
    extra = []
    for p in got:
        mp = mirror(p)
        if mp:
            extra.append(mp)
    return got + extra


def generate_options(req: dict, n: int = 3) -> dict:
    """-> {"options": [{plan, label, why, pros, cons, metrics}], "found": int, "message": str}"""
    n = max(2, min(5, int(n or 3)))
    from . import narrow
    plans = narrow.plans(req) if narrow.applicable(req) else collect_plans(req)
    if not plans:
        plans = [layout.generate(copy.deepcopy(req))]   # raises the normal LayoutError with the usual options
    scored = []
    for p in plans:
        m = metrics(p)
        scored.append((m["score"], p, m))
    scored.sort(key=lambda t: -t[0])
    # distinct: greedy, a plan is dropped when it is 60 %+ the same as one already kept
    kept: list[tuple[float, dict, dict]] = []
    for sc, p, m in scored:
        if all(_sim(p, k[1]) < 0.6 for k in kept):
            kept.append((sc, p, m))
        if len(kept) >= n:
            break
    options = []
    used: set[str] = set()
    for i, (sc, p, m) in enumerate(kept):
        label = why = None
        if i == 0:
            label, why = "Recommended - best overall", "highest overall score for circulation, adjacency, light, privacy and proportions"
        else:
            for pu in PURPOSES:   # a purpose is given only to the plan that is clearly the best at it
                vals = [k[2][pu[1]] for k in kept]
                best = max(vals) if pu[2] else min(vals)
                strict = sum(1 for v in vals if v == best) == 1
                if strict and m[pu[1]] == best and pu[0] not in used:
                    label, why = pu[0], pu[3]
                    break
        if label is None:
            sim = max(_sim(p, k[1]) for j, k in enumerate(kept) if j != i)
            label, why = describe(p), f"a different room arrangement ({round((1 - sim) * 100)}% of the rooms are placed differently)"
            if label in used:
                label = f"{label} (variant {i})"
        used.add(label)
        pros, cons = _pros_cons(m, [k[2] for k in kept])
        options.append({"plan": p, "label": label, "why": why or "", "pros": pros, "cons": cons, "metrics": m, "score": sc})
    msg = ""
    if len(options) < n:
        msg = (f"Only {len(options)} really different layout{'s' if len(options) != 1 else ''} fit{'s' if len(options) == 1 else ''} this plot with these rooms – "
               "I did not add near-copies. Change the plot, rooms or floors to get more variety.")
    return {"options": options, "found": len(plans), "message": msg}

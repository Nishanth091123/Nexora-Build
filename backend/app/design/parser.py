"""Turns a plain request ("30x40 east facing 2BHK, car parking, G+1, 30 ft road") into
structured requirements. Never guesses essentials: anything missing or ambiguous becomes a question.
Works for English / Tanglish; Tamil direction words are understood too.
"""
from __future__ import annotations

import math
import re

NUM_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "single": 1, "double": 2,
             "oru": 1, "onnu": 1, "rendu": 2, "irandu": 2, "moonu": 3, "munu": 3, "naalu": 4, "nalu": 4,
             "anju": 5, "aaru": 6, "ore": 1, "ஒரு": 1, "ஒன்னு": 1, "ஒண்ணு": 1, "ஒன்று": 1, "ரெண்டு": 2, "இரண்டு": 2,
             "மூணு": 3, "மூன்று": 3, "நாலு": 4, "நான்கு": 4, "அஞ்சு": 5, "ஐந்து": 5}
FACINGS = {
    "north-east": ["north east", "northeast", "north-east", "ne facing", "vadakku kizhakku"],
    "north-west": ["north west", "northwest", "north-west", "nw facing", "vadakku merku"],
    "south-east": ["south east", "southeast", "south-east", "se facing", "therku kizhakku"],
    "south-west": ["south west", "southwest", "south-west", "sw facing", "therku merku"],
    "east": ["east", "kizhakku", "kilakku", "keezhakku", "keelakku", "கிழக்கு", "e facing", "e-facing"],
    "west": ["west", "merku", "merkku", "மேற்கு", "w facing", "w-facing"],
    "north": ["north", "vadakku", "vadakkku", "வடக்கு", "n facing", "n-facing"],
    "south": ["south", "therku", "thekku", "therkku", "தெற்கு", "s facing", "s-facing"],
}


def _num(s: str) -> float | None:
    s = s.strip().lower()
    if s in NUM_WORDS:
        return NUM_WORDS[s]
    try:
        return float(s)
    except ValueError:
        return None


NUM = r"(\d+(?:\.\d+)?|one|two|three|four|five|six|single|oru|ore|onnu|rendu|irandu|moonu|munu|naalu|nalu|anju|aaru|ஒரு|ஒன்னு|ஒண்ணு|ஒன்று|ரெண்டு|இரண்டு|மூணு|மூன்று|நாலு|நான்கு|அஞ்சு|ஐந்து)"


TA_TENS = {"பத்து": 10, "இருபது": 20, "இருபத்தைந்து": 25, "முப்பது": 30, "முப்பத்தைந்து": 35, "நாற்பது": 40,
           "நாற்பத்தைந்து": 45, "ஐம்பது": 50, "அறுபது": 60, "எழுபது": 70, "எண்பது": 80, "தொண்ணூறு": 90, "நூறு": 100,
           "muppathu": 30, "muppadhu": 30, "muppathi": 30, "nalupathu": 40, "naarpathu": 40, "narpathu": 40,
           "irupathu": 20, "irubathu": 20, "irupathi": 20, "aimbathu": 50, "anjupathu": 50, "arupathu": 60,
           "ezhupathu": 70, "nootru": 100, "pathu": 10}
TA_NUM = {"ஒன்று": 1, "ஒரு": 1, "இரண்டு": 2, "ரெண்டு": 2, "மூன்று": 3, "மூணு": 3, "நான்கு": 4, "நாலு": 4,
          "ஐந்து": 5, "அஞ்சு": 5, "ஆறு": 6}


def _pre(t: str) -> str:
    """Normalise Tamil words / separators so one set of rules reads them (all text is already lower-case)."""
    for w, v in sorted(TA_TENS.items(), key=lambda kv: -len(kv[0])):
        t = re.sub(r"(?<![a-z\u0b80-\u0bff])" + re.escape(w) + r"(?=கு|க்கு|\b|\s|$)", f" {v} ", t)
    t = re.sub(r"(\d+)\s*(?:க்கு|ku|ke)\s*(\d+)", r"\1x\2", t)
    t = re.sub(r"(\d+)\s*'\s*(\d+)\s*(?:\"|”|in\b)", lambda m: f"{float(m.group(1)) + float(m.group(2)) / 12:g}", t)
    t = re.sub(r"அடி(?:யில்|ல|யிலான)?", " ft ", t)
    t = re.sub(r"ரோட்டு|ரோடு|ரோட்|சாலை", " road ", t)
    t = re.sub(r"பெட்\s*ரூம்(?:கள்)?|படுக்கை\s*அறை(?:கள்)?|படுக்கையறை", " bedroom ", t)
    for w, v in TA_NUM.items():
        t = re.sub(w + r"\s*மாடி", f" g+{v} ", t)
    # "frontage 30 depth 40" / "depth 40 frontage 30" / "width 30 length 40"
    if not re.search(r"\d\s*(?:x|by)\s*\d", t):
        fr = re.search(r"(?:frontage|front|width|wide)\D{0,10}?(\d+(?:\.\d+)?)", t)
        dp = re.search(r"(?:depth|length|deep|long)\D{0,10}?(\d+(?:\.\d+)?)", t)
        if fr and dp:
            t = t + f" {fr.group(1)}x{dp.group(1)} "
        else:
            t = re.sub(r"(?<![\d.])(\d{2,3})\s*[-/]\s*(\d{2,3})(?![\d])", r"\1x\2", t)
    if not re.search(r"\d\s*(?:x|by)\s*\d", t):   # "30 40 east facing …" – a bare pair of sizes
        t = re.sub(r"(?:^|\s)(\d{2,3})\s+(\d{2,3})(?![\d.]|\s*(?:ft|feet|foot|'|m\b|sq|cent|lakh|l\b|k\b|%))", r" \1x\2", t, count=1)
    return t


_POS_WORDS = {"front": "front", "முன்": "front", "முன்னாடி": "front", "munnadi": "front", "rear": "rear", "back": "rear", "பின்": "rear",
              "பின்னாடி": "rear", "pinnadi": "rear", "centre": "centre", "center": "centre", "middle": "centre", "நடு": "centre",
              "நடுவுல": "centre", "நடுவில்": "centre", "naduvula": "centre", "nadu": "centre", "left": "left", "இடது": "left", "idathu": "left",
              "right": "right", "வலது": "right", "valathu": "right", "nadula": "centre", "nadulaa": "centre", "munne": "front", "pinne": "rear", "pinnadiyil": "rear", "munnadiyil": "front"}
_BLD = r"(?:building|house|home|construction|veedu|kattidam|kattadam|கட்டிடம்|வீடு|கட்டடம்)"


def _big_plot(t: str, d: dict, understood: list) -> None:
    """Plot in cent, building size smaller than the plot, where it sits, setbacks off, layout options, external works."""
    num = r"(\d+(?:\.\d+)?)"
    u = r"(?:\s*(ft|feet|foot|'|mtrs?|meters?|metres?|m)(?![a-z]))?"
    tt = t
    m = (re.search(_BLD + r"\s*(?:size|of|is|:|=)?\s*" + num + r"\s*(?:x|by)\s*" + num + u, tt)
         or re.search(num + r"\s*(?:x|by)\s*" + num + u + r"\s*" + _BLD + r"(?![a-z])", tt))
    if m:
        g = m.groups()
        a, b = float(g[0]), float(g[1])
        unit = g[2] or "ft"
        if unit.startswith("m") and unit != "ft":
            a, b = a / 0.3048, b / 0.3048
        d["building_w_ft"], d["building_d_ft"] = round(a, 2), round(b, 2)
        understood.append(f"Building {a:g} × {b:g} ft (separate from the plot)")
        tt = tt[:m.start()] + " building " + tt[m.end():]
    m = re.search(num + r"\s*(?:cents?|sents?|சென்ட்?|சென்டு)(?![a-z])", tt)
    if m:
        c = float(m.group(1))
        d["plot_cent"] = c
        understood.append(f"Plot {c:g} cent (≈ {c * 435.6:,.0f} sq ft)")
        tt = tt[:m.start()] + " " + tt[m.end():]
    if re.search(r"(?:no|without|skip|zero)\s*set\s*-?\s*backs?|set\s*-?\s*backs?\s*(?:vendam|venda|vendaam|venam|illa|off|not\s*(?:needed|required|applied))|செட்\s*பேக்\s*(?:வேண்டாம்|வேணாம்|இல்லை)", tt):
        d["setbacks_off"] = True
        understood.append("Setbacks OFF for this drawing")
    pm = re.search(_BLD + r"\s*(?:position|placed?|should\s*be|vara\s*num|irukanum)?\s*(?:in|at|on|towards|to)?\s*(?:the)?\s*((?:munnadiyil|pinnadiyil|முன்னாடி|பின்னாடி|naduvula|நடுவில்|nadulaa|munnadi|pinnadi|centre|center|middle|நடுவுல|nadula|front|right|munne|pinne|rear|back|left|முன்|பின்|இடது|வலது)(?:\s*(?:and|&|,|-)?\s*(?:munnadiyil|pinnadiyil|முன்னாடி|பின்னாடி|naduvula|நடுவில்|nadulaa|munnadi|pinnadi|centre|center|middle|நடுவுல|nadula|front|right|munne|pinne|rear|back|left|முன்|பின்|இடது|வலது))?)(?![a-z])", tt) \
        or re.search(r"((?:munnadiyil|pinnadiyil|முன்னாடி|பின்னாடி|naduvula|நடுவில்|nadulaa|munnadi|pinnadi|centre|center|middle|நடுவுல|nadula|front|right|munne|pinne|rear|back|left|முன்|பின்|இடது|வலது)(?:\s*(?:and|&|,|-)?\s*(?:front|rear|back|centre|center|middle|left|right))?)\s*(?:side\s*)?(?:la|ல்|il|-?ல)?\s*" + _BLD + r"\s*(?:vara|varanum|irukanum|place|position|kattu)", tt)
    if not pm and d.get("building_w_ft"):
        pm = re.search(r"(?:\bin\b|\bat\b|\bon\b|\btowards?\b)\s*(?:the\s+)?((?:" + "|".join(_POS_WORDS) + r")(?:\s*(?:and|&|,|-)?\s*(?:" + "|".join(_POS_WORDS) + r"))?)(?![a-z])(?!\s*(?:elevation|view|yard|road|side\s*road))", tt)
    if pm and (d.get("building_w_ft") or d.get("plot_cent") or d.get("plot_w_ft") or True):
        words = [_POS_WORDS[w] for w in re.findall(r"[a-zA-Z\u0b80-\u0bff]+", pm.group(1)) if w in _POS_WORDS]
        pos = {}
        for w in words:
            if w in ("left", "right"):
                pos["x"] = w
            elif w in ("front", "rear"):
                pos["y"] = w
        if "centre" in words:   # "centre" fills whichever axis was not named
            if "x" not in pos:
                pos["x"] = "centre"
            if "y" not in pos:
                pos["y"] = "centre" if "x" in pos and not any(w in ("front", "rear") for w in words) else pos.get("y", "centre")
        if pos:
            pos.setdefault("x", "centre")
            pos.setdefault("y", "front")
        if pos:
            d["building_pos"] = pos
            understood.append(f"Building position: {pos['y']} · {pos['x']}")
    m = re.search(r"(?<!\d)([2-5])\s*(?:options?|layouts?|plans?|models?|designs?|variations?|alternatives?|விருப்பம்|மாடல்)(?![a-z])", tt)
    if m:
        d["options_n"] = int(m.group(1))
        understood.append(f"{m.group(1)} layout options")
    ext = {}
    for key, pat in (("compound_wall", r"compound\s*wall|காம்பவுண்ட்\s*வால்|boundary\s*wall"), ("gate", r"\bgate\b|கேட்"),
                     ("driveway", r"drive\s*way|driveway")):
        mm = re.search(pat, tt)
        if mm:
            before, after = tt[max(0, mm.start() - 9): mm.start()], tt[mm.end(): mm.end() + 14]
            ext[key] = not (re.search(r"\b(?:no|without)\s*$", before) or re.search(r"^\s*(?:vendam|venda|vendaam|venam|illa|வேண்டாம்|வேணாம்)", after))
    if ext:
        d["site_ext"] = ext
        understood.append("External works: " + ", ".join(f"{k.replace('_', ' ')} {'yes' if v else 'no'}" for k, v in ext.items()))
    d["_t_clean"] = tt


def _extras(d: dict) -> dict:
    """1.28 keys passed to the layout engine (only when asked)."""
    out = {}
    if d.get("wc_under_stair"):
        out["wc_under_stair"] = True
    if d.get("back_door"):
        out["back_door"] = True
    if d.get("building_w_ft") and d.get("building_d_ft"):
        out["building_w_ft"], out["building_d_ft"] = d["building_w_ft"], d["building_d_ft"]
    if d.get("building_pos"):
        out["building_pos"] = d["building_pos"]
    if d.get("setbacks_off"):
        out["setbacks_off"] = True
    if d.get("side_by_side"):
        out["side_by_side"] = True
    if d.get("options_n"):
        out["options_n"] = d["options_n"]
    if d.get("site_ext"):
        out["site_ext"] = d["site_ext"]
    if d.get("plot_cent"):
        out["plot_cent"] = d["plot_cent"]
    return out


_ST = r"(?:stair\w*|ஸ்டே\S*|ஸ்டெ\S*|படிக்கட்டு\S*|padikattu|metti)"
_WC = r"(?:toilet\w*|\bwc\b|bath\s*room|டாய்லெட்\S*|கழிவறை\S*)"
_UN = r"(?:under|below|beneath|keezh\w*|kizh\w*|கீழ\S*|அடியில்)"


def _narrow_words(t: str, d: dict, understood: list) -> None:
    """1.28.2: toilet under the staircase, back door, no kitchen / no attached toilet written as a plain negative."""
    if re.search(_WC + r"[^.;]{0,50}?" + _UN + r"[^.;]{0,25}?" + _ST, t) or re.search(_ST + r"[^.;]{0,25}?" + _UN + r"[^.;]{0,40}?" + _WC, t) \
            or re.search(_UN + r"[^.;]{0,15}?" + _ST + r"[^.;]{0,15}?" + _WC, t):
        d["wc_under_stair"] = True
        understood.append("Common toilet UNDER the staircase (staircase at the entrance)")
    if re.search(r"side[ -]?by[ -]?side|பக்கத்து\S*\s*பக்க", t):
        d["side_by_side"] = True
    ml = re.search(r"(\d+(?:\.\d+)?)\s*(?:ft|feet|foot|')?\s*(?:long|length|நீளம்)", t)
    mw = re.search(r"(\d+(?:\.\d+)?)\s*(?:ft|feet|foot|'|அடி)?\s*(?:wide|width|அகலம்)", t)
    if ml is None:
        ml = re.search(r"(\d+(?:\.\d+)?)\s*அடி\s*நீளம்", t)
    if ml and mw and not re.search(r"building|house|veedu|வீடு|கட்டிடம்", t[max(0, ml.start() - 25):ml.start()]):
        d["plot_w_ft"], d["plot_d_ft"] = float(mw.group(1)), float(ml.group(1))
        d["_lw"] = True
        understood.append(f"Plot {mw.group(1)} ft wide (road frontage) × {ml.group(1)} ft long (depth)")
    if re.search(r"(?:back|rear)\s*(?:side\s*)?(?:door|entrance|exit)|பின்\w*\s*(?:பக்க\w*\s*)?(?:டோர்|கதவு|வாசல்)|pinn?adi\s*(?:side\s*)?door|back\s*side\s*la\s*door", t):
        d["back_door"] = True
        understood.append("Back door on the rear wall")
    if re.search(r"\bno\s+kitchen|without\s+(?:a\s+)?kitchen|kitchen\s*(?:venda\w*|illa\w*|vendam)|கிச்சன்\s*(?:வேண்டாம்|இல்ல\w*|கிடையாது)|சமையல\w*\s*(?:வேண்டாம்|இல்ல\w*)", t):
        d["kitchen"] = False
        understood.append("No kitchen in the house (kitchen to be built later at the back)")
    if re.search(r"no\s+attached|without\s+attached|attached\s*(?:toilet\w*\s*)?(?:venda\w*|illa\w*|vendam)|அட்டாச்\S*\s*(?:டாய்லெட்\S*\s*)?(?:வேண்டாம்|இல்ல\w*|கிடையாது)", t):
        d["attached_count"] = 0
        d["_no_att"] = True
        d["attached"] = False
        d.setdefault("_explicit", []).append("attached_count")
        understood.append("No attached toilet")


def parse(text: str, defaults: dict | None = None) -> dict:
    """Return {"requirements": {...}, "questions": [...], "understood": [...]}."""
    d = dict(defaults or {})
    t = " " + (text or "").lower().replace("×", "x").replace("*", "x") + " "
    t = _pre(re.sub(r"\s+", " ", t))
    t = re.sub(r"\s+", " ", t)
    understood, questions = [], []

    # 1.28 large plot / building size & position / setbacks off / options / external works
    _big_plot(t, d, understood)
    t = d.pop("_t_clean", t)
    _narrow_words(t, d, understood)

    # plot size
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:ft|feet|foot|')?\s*(?:x|by)\s*(\d+(?:\.\d+)?)\s*(?:(ft|feet|foot|'|mtrs?|meters?|metres?|m)(?![a-z]))?", t)
    if m and not d.get("_lw"):
        a, b = float(m.group(1)), float(m.group(2))
        unit = m.group(3) or "ft"
        if unit.startswith("m") and unit not in ("ft",):
            a, b = a / 0.3048, b / 0.3048
            understood.append(f"Plot {m.group(1)} × {m.group(2)} m")
        else:
            understood.append(f"Plot {a:g} × {b:g} ft (first = road frontage)")
        d["plot_w_ft"], d["plot_d_ft"] = round(a, 2), round(b, 2)
    if not d.get("plot_w_ft") or not d.get("plot_d_ft"):
        questions.append((f"The plot is {d['plot_cent']:g} cent (≈ {d['plot_cent'] * 435.6:,.0f} sq ft). What are its frontage × depth in feet? "
                          "(e.g. 60 × 145 ft)") if d.get("plot_cent") else "What is the plot size? (frontage × depth, e.g. 30 × 40 ft)")
    if d.get("building_w_ft") and d.get("plot_w_ft") and d.get("plot_d_ft") and not d.get("building_pos") and \
            (d["plot_w_ft"] - d["building_w_ft"] > 6 or d["plot_d_ft"] - d["building_d_ft"] > 6):
        questions.append("Where should the building sit on the plot? Front / Centre / Rear, and Left / Centre / Right "
                         "(e.g. front centre, or left rear).")

    # facing
    for key, words in FACINGS.items():
        if any(re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", t) for w in words):
            d["facing"] = key
            understood.append(f"{key.title()} facing (road on the {key} side)")
            break
    if not d.get("facing"):
        questions.append("Which side is the road (plot facing)? East / West / North / South")

    # road width
    m = re.search(r"(\d+(?:\.\d+)?)\s*(ft|feets?|feet|foot|'|mtrs?|meters?|metres?|m)(?![a-z])\s*(?:wide\s*)?road", t) or \
        re.search(r"road\s*(?:width)?\s*(?:is|of|:|=)?\s*(\d+(?:\.\d+)?)\s*(?:(ft|feets?|feet|foot|'|mtrs?|meters?|metres?|m)(?![a-z]))?", t)
    if m:
        v = float(m.group(1))
        unit = (m.group(2) or "ft")
        road_m = v if unit.startswith("m") else v * 0.3048
        d["road_width_m"] = round(road_m, 2)
        understood.append(f"Road width {v:g} {'m' if unit.startswith('m') else 'ft'} ({road_m:.1f} m)")
    if not d.get("road_width_m"):
        questions.append("How wide is the road in front of the plot? (needed for the Tamil Nadu front setback)")

    # floors
    floors = None
    m = re.search(r"(?:\bg|ground)\s*(?:\+|plus)\s*(\d)", t)
    if m:
        floors = int(m.group(1)) + 1
    elif re.search(r"\bduplex\b|double\s*(?:floor|storey|story)|\bgf\s*\+\s*ff\b", t):
        floors = 2
    elif re.search(r"triple\s*(?:floor|storey|story)", t):
        floors = 3
    elif (mf := re.search(NUM + r"\s*(?:floors?|storey|storeys|story|stories|levels?)\b", t)) and 1 <= (_num(mf.group(1)) or 0) <= 6 and not re.search(r"(?:first|second|ground|each|per|every)\s*$", t[:mf.start()]):
        floors = int(_num(mf.group(1)))
    elif re.search(r"(?:second|2nd)\s*floor|\bsf\b", t):
        floors = 3
    elif re.search(r"(?:first|1st)\s*floor|ground\s*(?:and|&|\+)\s*first|\bff\b|upper\s*floor|upstairs", t):
        floors = 2
    elif re.search(r"(ground\s*floor\s*(?:only|mattum|mattume|matum|மட்டும்)|single floor|single storey|single story|only ground|\bg\s*only\b|\bg\s*(?:mattum|மட்டும்)|கிரவுண்ட்\s*(?:ஃப்ளோர்|ப்ளோர்)?\s*மட்டும்|தரை\s*தளம்\s*மட்டும்)", t):
        floors = 1
    if not floors and re.search(r"ground\s*floor|\bgf\b|\bg\s*floor|தரை\s*தளம்|கிரவுண்ட்", t):
        floors = 1
    m2 = re.search(r"stilt\s*\+\s*(\d)", t)
    if m2:
        floors = int(m2.group(1)) + 1
        d["stilt"] = True
    elif "stilt" in t:
        d["stilt"] = True
    if floors:
        d["floors"] = floors
        understood.append(f"{'Stilt' if d.get('stilt') else 'G'}{'' if floors == 1 else f'+{floors - 1}'} ({floors} level{'s' if floors > 1 else ''})")
    if not d.get("floors"):
        questions.append("How many floors? (G only, G+1, G+2 …)")

    # 1.19: "ground floor … first floor …" → rooms / houses per floor
    fw = floorwise(t, d, understood, questions)
    if fw:
        questions[:] = [q for q in questions if not q.startswith("How many floors")]
    # bedrooms / rooms
    if not fw:
        _bedrooms(t, d, understood, questions)

    # toilets
    m = None if fw else re.search(NUM + r"\s*(?:toilets?|bathrooms?|baths?|restrooms?)", t)
    if m:
        d["toilets"] = int(_num(m.group(1)) or 0)
        understood.append(f"{d['toilets']} toilet(s)")
    TOI = r"(?:toilets?|bath\s*rooms?|baths?|wash\s*rooms?|restrooms?|பாத்ரூம்|பாத்\s*ரூம்|டாய்லெட்|கழிப்பறை|குளியலறை)?"
    ATT = r"(?:attached|attach|attch|atached|அட்டாச்டு|அட்டாச்|அட்டாச்சுடு)"
    COM = r"(?:common|comman|காமன்)"
    ma = re.search(NUM + r"\s*" + ATT + r"\s*" + TOI, t) or re.search(ATT + r"\s*" + TOI + r"\s*(?:x|=|:)?\s*" + NUM + r"(?!\d)", t)
    mc = re.search(NUM + r"\s*" + COM + r"\s*" + TOI, t) or re.search(COM + r"\s*" + TOI + r"\s*(?:x|=|:)?\s*" + NUM + r"(?!\d)", t)
    if re.search(ATT, t) and not d.get("_no_att"):
        d["attached"] = True
        if ma and _num(ma.group(1)) is not None:
            d["attached_count"] = int(_num(ma.group(1)))
            d.setdefault("_explicit", []).append("attached_count")
            understood.append(f"{d['attached_count']} attached toilet(s) – inside the master bedroom first (door from inside the room)")
        else:
            understood.append("Attached toilet inside the master bedroom")
    if re.search(COM + r"\s*" + TOI, t):
        if mc and _num(mc.group(1)) is not None:
            d["common_count"] = int(_num(mc.group(1)))
            d.setdefault("_explicit", []).append("common_count")
            understood.append(f"{d['common_count']} common toilet(s) – small, opens from the hall / passage")
        else:
            understood.append("Common toilet (small, opens from the hall / passage)")
    if re.search(r"\bugd\b|under\s*ground\s+drain\w*|sewer\s+(?:line|connection)", t):
        d["ugd"] = True
        understood.append("Sewage: underground drainage (UGD) connection – no septic tank on the site plan")
    if re.search(r"(?:external|exterior|outside|outer|open)\s+(?:stair\w*|steps)|stair\w*\s+(?:outside|external|exterior)|வெளி\w*\s*(?:ஸ்டேர்|படிக்கட்டு)|veliya\s*stair", t):
        d["external_stair"] = True
        understand_ = "Staircase OUTSIDE the building (external, to the terrace) – no stair room inside"
        understood.append(understand_)
    elif re.search(r"\bstair\w*|\bsteps\b|படிக்கட்டு|ஸ்டேர்|ஸ்டெப்|padikattu|\bmetti", t) and not re.search(r"\bno\s+stair|without\s+stair|stair\w*\s+(?:venda|vendam)", t):
        d["staircase_asked"] = True
        understood.append("Staircase (kept even on a ground-floor-only plan)")

    # extras
    if not fw and re.search(r"car\s*(parking|park)?|car\b", t) and not re.search(r"(?:no|without)\s+car\b|car\s*(?:parking\s*)?(?:vendam|venda|vendaam|venam|illa|வேண்டாம்|வேணாம்)", t):
        d["parking_car"] = True
        understood.append("Car parking")
        d.setdefault("_explicit", []).append("parking_car")
    if re.search(r"bike|two.?wheeler|scooter", t):
        d["parking_bike"] = True
        understood.append("Two-wheeler parking")
        d.setdefault("_explicit", []).append("parking_bike")
    if re.search(r"pooja|puja|prayer|பூஜை", t) and not re.search(r"(?:no|without)\s+(?:pooja|puja|prayer)|(?:pooja|puja|பூஜை)(?:\s*room|\s*அறை)?\s*(?:vendam|venda|vendaam|venam|illa|வேண்டாம்|வேணாம்)", t):
        d["pooja"] = True
        understood.append("Pooja room")
        d.setdefault("_explicit", []).append("pooja")
    if re.search(r"(?:no|without)\s+dining|dining\s+(?:vendam|venda|illa|vendaam)|டைனிங்\s*(?:வேண்டாம்|வேணாம்)", t):
        d["dining"] = False
        understood.append("No separate dining (joined with the hall)")
    elif "dining" in t:
        d["dining"] = True
        d.setdefault("_explicit", []).append("dining")
    if "corner" in t:
        d["corner"] = True
        understood.append("Corner plot")
    if re.search(r"each floor|per floor|every floor|ovvoru floor", t):
        d["same_each_floor"] = True
        understood.append("Same rooms on each floor")

    req = build_requirements(d) if not questions else None
    return {"requirements": req, "partial": d, "questions": questions, "understood": understood}


def _bedrooms(t: str, d: dict, understood: list, questions: list):
    bed = None
    m = re.search(NUM + r"\s*bhk", t)
    if m:
        bed = _num(m.group(1))
        d.setdefault("hall", True)
        d.setdefault("kitchen", True)
    m = re.search(NUM + r"\s*(?:bed\s*rooms?|bedrooms?|beds?\b|br\b|படுக்கை)", t) or \
        re.search(r"bed\s*rooms?\s*[:=-]\s*" + NUM, t)
    if m:
        bed = _num(m.group(1))
    mm = re.search(NUM + r"\s*master\s*(?:bed\s*rooms?)?\s*(?:\+|and|&|plus|,)?\s*" + NUM + r"\s*(?:other\s*|more\s*)?bed\s*rooms?", t)
    mm2 = re.search(r"master\s*(?:bed\s*rooms?)?\s*(?:\+|and|&|plus)\s*" + NUM + r"\s*(?:other\s*|more\s*)?bed\s*rooms?", t)
    if mm and _num(mm.group(1)) is not None and _num(mm.group(2)) is not None:
        bed = _num(mm.group(1)) + _num(mm.group(2))
    elif mm2 and _num(mm2.group(1)) is not None:
        bed = _num(mm2.group(1)) + 1
    if bed is not None:
        d["bedrooms"] = int(bed)
        understood.append(f"{int(bed)} bedroom{'s' if bed != 1 else ''}")
    else:
        m = re.search(NUM + r"\s*rooms?", t)
        if m:
            n = int(_num(m.group(1)) or 0)
            questions.append(f"You said {n} rooms – do you mean {n} BEDROOMS, or {n} rooms in total "
                             f"(bedrooms + hall + kitchen)?")
        elif not d.get("bedrooms"):
            questions.append("How many bedrooms?")
    return bed


def build_requirements(d: dict) -> dict:
    """Distribute rooms over floors with sensible defaults (all shown to the user, all editable)."""
    if d.get("floor_specs"):  # 1.19 floor-by-floor request (houses per floor)
        levels = levels_from_specs(d)
        return {
            "plot_w_ft": d.get("plot_w_ft"), "plot_d_ft": d.get("plot_d_ft"), "facing": d.get("facing"),
            "road_width_m": d.get("road_width_m"), "area_type": d.get("area_type", "other"),
            "corner": bool(d.get("corner")), "side_road_width_m": d.get("side_road_width_m"),
            "floor_height_ft": float(d.get("floor_height_ft") or 10), "stilt": bool(d.get("stilt")),
            "staircase": len(levels) > 1, "levels": levels, "floor_specs": d["floor_specs"],
            **_extras(d),
            "room_sizes": d.get("room_sizes") or {}, "explicit": list(dict.fromkeys(d.get("_explicit", []))),
            "assumptions": list(d.get("_notes", [])) + ["Toilets per house: 1 BHK = 1 common, 2 BHK = 1 attached + 1 common, "
                                                        "3 BHK = 2 attached + 1 common – change them in the table."],
        }
    n = int(d.get("floors") or 1)
    stilt = bool(d.get("stilt"))
    beds = int(d.get("bedrooms") or 0)
    toilets = d.get("toilets")
    if toilets is None:
        toilets = max(1, beds)  # one per bedroom by default (shown to user as an assumption)
    toilets = int(toilets)
    room_levels = n - (1 if stilt else 0)
    same = bool(d.get("same_each_floor"))
    levels = []
    if stilt:
        levels.append({"name": "Stilt / Parking", "stilt": True, "bedrooms": 0, "attached_toilets": 0,
                       "common_toilets": 0, "kitchen": False, "hall": False, "dining": False, "pooja": False,
                       "parking_car": True, "parking_bike": True, "lounge": False})
    if same:
        bed_split = [beds] * room_levels
        toi_split = [toilets] * room_levels
    else:
        first = math.ceil(beds / room_levels) if beds else 0
        bed_split = [first] + [0] * (room_levels - 1)
        rest = beds - first
        for i in range(1, room_levels):
            take = math.ceil(rest / (room_levels - i)) if rest > 0 else 0
            bed_split[i] = take
            rest -= take
        # every floor with bedrooms gets at least one toilet; the rest follow the bedrooms
        toi_split = [1 if bed_split[i] or (i == 0) else 0 for i in range(room_levels)]
        remaining = max(0, toilets - sum(toi_split))
        if toilets < sum(toi_split):
            d.setdefault("_notes", []).append(
                f"Toilets increased to {sum(toi_split)} – one on every floor that has rooms.")
        while remaining > 0:
            gaps = [bed_split[i] - toi_split[i] for i in range(room_levels)]
            k = max(range(room_levels), key=lambda i: gaps[i])
            if gaps[k] <= 0:
                k = 0
            toi_split[k] += 1
            remaining -= 1
    names = ["Ground Floor", "First Floor", "Second Floor", "Third Floor", "Fourth Floor", "Fifth Floor"]
    for i in range(room_levels):
        b, tt = bed_split[i], toi_split[i]
        attached = min(b, tt if (d.get("attached", True)) else 0)
        common = tt - attached
        if b > 0 and attached == tt and tt > 0 and i == 0 and not same and b > 1:
            # keep one common toilet on the ground floor for visitors when possible
            attached, common = tt - 1, 1
        is_main = (i == 0) or same
        levels.append({
            "name": names[i + (1 if stilt else 0)] if i + (1 if stilt else 0) < len(names) else f"Level {i + 1}",
            "stilt": False, "bedrooms": b, "attached_toilets": attached, "common_toilets": common,
            "kitchen": bool(is_main and d.get("kitchen", True)), "hall": bool(is_main and d.get("hall", True)),
            "dining": bool(is_main and d.get("dining", True)), "pooja": bool(i == 0 and d.get("pooja")),
            "parking_car": bool(i == 0 and not stilt and d.get("parking_car")),
            "parking_bike": bool(i == 0 and not stilt and d.get("parking_bike")),
            "lounge": not is_main,
        })
    if d.get("attached_count") is not None or d.get("common_count") is not None:  # 1.24.2: the counts the user wrote win
        a_left = int(d.get("attached_count") or 0)
        c_left = int(d.get("common_count") or 0)
        rl = [lv for lv in levels if not lv.get("stilt")]
        for lv in rl:
            take = min(a_left, int(lv.get("bedrooms") or 0))
            lv["attached_toilets"] = take
            a_left -= take
        for i, lv in enumerate(rl):
            lv["common_toilets"] = 0
        i = 0
        while c_left > 0 and rl:
            rl[i % len(rl)]["common_toilets"] += 1
            c_left -= 1
            i += 1
        if a_left:
            d.setdefault("_notes", []).append(f"{a_left} attached toilet(s) could not be given – there are not enough bedrooms.")
        d.setdefault("_notes", []).append(
            f"Toilets as you asked: {int(d.get('attached_count') or 0)} attached + {int(d.get('common_count') or 0)} common.")
    return {
        "plot_w_ft": d.get("plot_w_ft"), "plot_d_ft": d.get("plot_d_ft"), "facing": d.get("facing"),
        "road_width_m": d.get("road_width_m"), "area_type": d.get("area_type", "other"),
        "corner": bool(d.get("corner")), "side_road_width_m": d.get("side_road_width_m"),
        "floor_height_ft": float(d.get("floor_height_ft") or 10), "stilt": stilt,
        "staircase": (n > 1 or bool(d.get("staircase", True))) and not (d.get("external_stair") and n == 1), "levels": levels,
        "staircase_asked": bool(d.get("staircase_asked")) and not (d.get("external_stair") and n == 1),
        "external_stair": bool(d.get("external_stair")) and n == 1, "ugd": bool(d.get("ugd")), **_extras(d),
        "room_sizes": d.get("room_sizes") or {}, "explicit": list(dict.fromkeys(d.get("_explicit", []))),
        "assumptions": list(dict.fromkeys(d.get("_notes", []))),
    }


# ---------------------------------------------------------------- 1.19 floor-wise requests + several houses per floor
FLOOR_MARKS = [  # (level index, regex) – -1 = stilt
    (-1, r"\bstilt\b|ஸ்டில்ட்"),
    (0, r"ground\s*floor|\bg\.?\s*f\b|\bground\b|keezh?a\s*(?:floor|thalam|veedu)?|kizha\s*(?:floor)?|கீழ்\s*(?:தளம்|வீடு)?|தரை\s*தளம்|கிரவுண்ட்\s*(?:ஃப்ளோர்|ப்ளோர்)?"),
    (1, r"first\s*floor|1st\s*floor|\bf\.?\s*f\b|\bfirst\b|1st\b|mudhal\s*(?:maadi|floor|thalam)|muthal\s*(?:maadi|floor)|முதல்\s*(?:தளம்|மாடி)|ஃபர்ஸ்ட்\s*(?:ஃப்ளோர்|ப்ளோர்)?|பர்ஸ்ட்\s*(?:ஃப்ளோர்|ப்ளோர்)?"),
    (2, r"second\s*floor|2nd\s*floor|\bs\.?\s*f\b|\bsecond\b|2nd\b|rendaam\s*(?:maadi|floor)|irandaam\s*(?:maadi|floor)|இரண்டாம்\s*(?:தளம்|மாடி)|செகண்ட்\s*(?:ஃப்ளோர்|ப்ளோர்)?"),
    (3, r"third\s*floor|3rd\s*floor|\bthird\b|3rd\b|moonaam\s*(?:maadi|floor)|மூன்றாம்\s*(?:தளம்|மாடி)|தேர்ட்\s*(?:ஃப்ளோர்|ப்ளோர்)?"),
]
RENT = r"rent|rental|tenant|lease|vaadagai|vadagai|வாடகை|ரெண்டல|ரென்ட|டெனன்ட|வாடகைக்கு"
OWN = r"owner|own\b|self|sontha|சொந்த|family stay|we stay|owner stay|ஓனர|சொந்தம"
COUNT = r"(\d+|one|two|three|four|five|oru|onnu|rendu|irandu|moonu|munu|naalu|nalu|anju)"


def _floor_segments(t: str) -> list[tuple[int, str]]:
    """Split the request at floor words: [(level index, text about that floor)] – only when 2+ floors are described."""
    hits = []
    for idx, rx in FLOOR_MARKS:
        for m in re.finditer(rx, t):
            hits.append((m.start(), m.end(), idx))
    hits.sort()
    keep, last_end = [], -1
    for s, e, idx in hits:  # drop overlaps ("first floor" vs "first")
        if s >= last_end:
            keep.append((s, e, idx))
            last_end = e
    if len({idx for *_, idx in keep}) < 2:
        return []
    segs = []
    for k, (s, e, idx) in enumerate(keep):
        end = keep[k + 1][0] if k + 1 < len(keep) else len(t)
        segs.append((idx, t[e:end]))
    # the same floor mentioned twice → join its parts
    out: dict[int, str] = {}
    for idx, txt in segs:
        out[idx] = (out.get(idx, "") + " " + txt).strip()
    return sorted(out.items())


def _toilets_for(bhk: int) -> tuple[int, int]:
    """(attached, common) toilets usual for a house of this size (shown to the user, editable)."""
    return {0: (0, 1), 1: (0, 1), 2: (1, 1), 3: (2, 1)}.get(bhk, (bhk - 1, 1))


def _floor_spec(seg: str) -> dict:
    """Rooms / houses asked for on one floor."""
    sp: dict = {}
    units = []
    ms = list(re.finditer(r"(\d)\s*-?\s*bhk|studio", seg))
    SEP = r"(?:\band\b|,|;|\+|&|\bplus\b|\bthen\b|\bum\b)"
    parts_before, parts_after = [], []
    for k, m in enumerate(ms):  # words between two houses: before the last "and / ," → the earlier house, after it → the later one
        lo = ms[k - 1].end() if k else 0
        between = seg[lo:m.start()]
        if k:
            cut = list(re.finditer(SEP, between))
            if cut:
                parts_after.append(between[:cut[-1].start()])
                between = between[cut[-1].end():]
            else:
                parts_after.append("")
        parts_before.append(between)
    if ms:
        parts_after.append(seg[ms[-1].end():])
    for k, m in enumerate(ms):
        bhk = 0 if m.group(0) == "studio" else int(m.group(1))
        before, after = parts_before[k][-40:], parts_after[k]
        cm = re.search(COUNT + r"\s*(?:nos?\.?|x|×)?\s*(?:" + RENT + r"|" + OWN + r"|separate|independent|portion|)?\s*(?:units?\s*(?:of)?\s*)?$", before)
        n = int(_num(cm.group(1)) or 1) if cm else 1
        m2 = re.match(r"\s*(?:units?|houses?|flats?|portions?|veedu)?\s*(?:x|×)\s*" + COUNT, after)
        if m2:
            n = int(_num(m2.group(1)) or 1)
        role = lambda x: "rental" if re.search(RENT, x) else ("owner" if re.search(OWN, x) else "")
        use = role(before) or role(after[:40])
        n = max(1, min(n, 6))
        for _ in range(n):
            units.append({"bhk": bhk, "use": use})
    m = re.search(COUNT + r"\s*(?:rental|separate|independent)?\s*(?:units|houses|flats|portions|veedu)", seg)
    if m and not units:
        units = [{"bhk": 1, "use": "rental" if re.search(RENT, seg) else ""} for _ in range(int(_num(m.group(1)) or 1))]
        sp["_bhk_missing"] = True
    if len(units) >= 2:
        sp["units"] = units
    elif units:
        u = units[0]
        sp["bedrooms"] = u["bhk"]
        sp["use"] = u["use"]
        sp["home"] = True
    else:
        m = re.search(NUM + r"\s*(?:bed\s*rooms?|bedrooms?|beds?\b|படுக்கை)", seg)
        if m:
            sp["bedrooms"] = int(_num(m.group(1)) or 0)
    m = re.search(NUM + r"\s*(?:toilets?|bathrooms?|baths?)", seg)
    if m:
        sp["toilets"] = int(_num(m.group(1)) or 0)
    # 1.24.3 toilets written for THIS floor ("1 bedroom attached toilet", "1 attached, 1 common toilet")
    _TOI = r"(?:toilets?|bath\s*rooms?|baths?|wash\s*rooms?|restrooms?)?"
    _ATT = r"(?:attached|attach|attch|atached|அட்டாச்டு|அட்டாச்|அட்டாச்சுடு)"
    _COM = r"(?:common|comman|காமன்)"
    if re.search(_ATT, seg) or re.search(_COM, seg):
        ma = re.search(NUM + r"\s*" + _ATT, seg) or re.search(_ATT + r"\s*" + _TOI + r"\s*(?:x|=|:)\s*" + NUM + r"(?!\d)", seg)
        mc = re.search(NUM + r"\s*" + _COM, seg) or re.search(_COM + r"\s*" + _TOI + r"\s*(?:x|=|:)\s*" + NUM + r"(?!\d)", seg)
        sp["attached_toilets"] = int(_num(ma.group(1)) or 1) if ma else (1 if re.search(_ATT, seg) else 0)
        sp["common_toilets"] = int(_num(mc.group(1)) or 1) if mc else (1 if re.search(_COM, seg) else 0)
    if re.search(r"car\s*(?:parking|park)?|\bcar\b|கார்", seg):
        sp["parking_car"] = True
    if re.search(r"bike|two.?wheeler|scooter", seg):
        sp["parking_bike"] = True
    if re.search(r"pooja|puja|prayer|பூஜை", seg):
        sp["pooja"] = True
    if re.search(r"kitchen|samayal|சமையல்", seg):
        sp["kitchen"] = True
    if re.search(r"hall\b|living", seg):
        sp["hall"] = True
    if re.search(r"dining", seg):
        sp["dining"] = True
    if re.search(r"stair\w*\s*(?:inside|internal|ulla)|(?:inside|internal|ullaye|ulle)\s*\w*\s*stair|உள்", seg):
        sp["stair_inside"] = True
    if re.search(r"same as (?:the )?ground|same as below|keezha maadhiri|ground floor maadhiri", seg):
        sp["same_as"] = 0
    if re.search(r"open terrace|terrace only|mottai maadi", seg):
        sp["terrace_only"] = True
    return sp


def floorwise(t: str, d: dict, understood: list, questions: list) -> bool:
    """Fill d["floor_specs"] from a floor-by-floor request. True when the request was floor-wise."""
    segs = _floor_segments(t)
    if not segs:
        return False
    specs = {}
    for idx, seg in segs:
        sp = _floor_spec(seg)
        if "same_as" in sp and sp["same_as"] in specs:
            sp = {**specs[sp["same_as"]], **{k: v for k, v in sp.items() if k != "same_as"}}
            sp.pop("parking_car", None)
        specs[idx] = sp
    if not any(sp.get(k) for sp in specs.values() for k in ("bedrooms", "units", "parking_car", "terrace_only", "stair_inside", "pooja", "home")) \
            and re.search(NUM + r"\s*(?:bhk|bed\s*rooms?|bedrooms?)", t):
        return False   # "2 BHK ground floor and first floor": a count for the whole house, not a floor-by-floor list
    if -1 in specs or d.get("stilt"):
        d["stilt"] = True
        if 0 not in specs and any(i >= 1 for i in specs):  # Stilt + 2: the floor above the stilt is called "first floor"
            specs = {(i - 1 if i >= 1 else i): v for i, v in specs.items()}
    ids = sorted(i for i in specs if i >= 0)
    top = max(ids) if ids else 0
    floors = top + 1 + (1 if d.get("stilt") else 0)
    if d.get("floors") and int(d["floors"]) > floors:
        names = ["Ground", "First", "Second", "Third", "Fourth"]
        for i in range(top + 1, int(d["floors"]) - (1 if d.get("stilt") else 0)):
            questions.append(f"What should be on the {names[i] if i < len(names) else f'level {i}'} floor? "
                             f"(rooms / houses, or 'open terrace')")
    else:
        d["floors"] = floors
    for i in range(0, top + 1):
        if i not in specs:
            names = ["Ground", "First", "Second", "Third", "Fourth"]
            questions.append(f"What should be on the {names[i]} floor? (rooms / houses)")
    for idx, sp in specs.items():
        if sp.get("_bhk_missing"):
            questions.append(f"{['Stilt', 'Ground', 'First', 'Second', 'Third', 'Fourth'][idx + 1 + (1 if d.get('stilt') and idx >= 0 else 0)]} floor: how many bedrooms in each house "
                             f"(1 BHK / 2 BHK …)?")
        if idx >= 0 and not sp.get("units") and not sp.get("bedrooms") and not sp.get("terrace_only") and not sp.get("parking_car"):
            questions.append(f"{['Ground', 'First', 'Second', 'Third', 'Fourth'][idx]} floor: which rooms / how many bedrooms?")
    d["floor_specs"] = {str(k): v for k, v in specs.items()}
    d["bedrooms"] = sum(int(sp.get("bedrooms") or 0) + sum(u["bhk"] for u in sp.get("units", [])) for sp in specs.values())
    for idx in sorted(specs):
        sp = specs[idx]
        nm = "Stilt" if idx < 0 else ["Ground floor", "First floor", "Second floor", "Third floor", "Fourth floor"][idx + (1 if d.get("stilt") else 0)]
        bits = []
        if sp.get("parking_car"):
            bits.append("car parking")
        if sp.get("stair_inside"):
            bits.append("staircase inside")
        if sp.get("units"):
            bits += [f"{u['bhk']} BHK{' ' + u['use'] if u['use'] else ''}" for u in sp["units"]]
            bits.append(f"({len(sp['units'])} separate houses, each with its own main door)")
        elif sp.get("bedrooms"):
            bits.append(f"{sp['bedrooms']} BHK{' ' + sp['use'] if sp.get('use') else ''}" if sp.get("home") else f"{sp['bedrooms']} bedrooms")
        if sp.get("pooja"):
            bits.append("pooja")
        understood.append(f"{nm}: {', '.join(bits) or '—'}")
    return True


def unit_rooms(u: dict, label: str) -> dict:
    """Rooms of one house on a shared floor."""
    bhk = int(u.get("bhk") or u.get("bedrooms") or 0)
    att, com = _toilets_for(bhk)
    if u.get("attached_toilets") is not None:
        att, com = int(u["attached_toilets"]), int(u.get("common_toilets") or 0)
    return {"label": label, "use": u.get("use") or "", "bhk": bhk, "bedrooms": bhk, "attached_toilets": min(att, bhk),
            "common_toilets": com, "kitchen": True, "hall": True, "dining": bhk >= 2 and not u.get("no_dining"),
            "pooja": bool(u.get("pooja"))}


def levels_from_specs(d: dict) -> list[dict]:
    specs = {int(k): v for k, v in (d.get("floor_specs") or {}).items()}
    stilt = bool(d.get("stilt"))
    names = ["Ground Floor", "First Floor", "Second Floor", "Third Floor", "Fourth Floor", "Fifth Floor"]
    levels = []
    if stilt:
        sp = specs.get(-1, {})
        levels.append({"name": "Stilt / Parking", "stilt": True, "bedrooms": 0, "attached_toilets": 0, "common_toilets": 0,
                       "kitchen": False, "hall": False, "dining": False, "pooja": False, "parking_car": True,
                       "parking_bike": bool(sp.get("parking_bike", True)), "lounge": False})
    top = max([i for i in specs if i >= 0] or [0])
    first_home = True
    for i in range(0, top + 1):
        sp = specs.get(i, {})
        lv = {"name": names[i + (1 if stilt else 0)] if i + (1 if stilt else 0) < len(names) else f"Level {i + 1}",
              "stilt": False, "bedrooms": 0, "attached_toilets": 0, "common_toilets": 0, "kitchen": False, "hall": False,
              "dining": False, "pooja": bool(sp.get("pooja")), "parking_car": bool(sp.get("parking_car") and i == 0 and not stilt),
              "parking_bike": bool(sp.get("parking_bike") and i == 0 and not stilt), "lounge": False}
        if sp.get("units"):
            letters = "ABCDEF"
            lv["units"] = [unit_rooms(u, letters[k]) for k, u in enumerate(sp["units"])]
            lv["bedrooms"] = sum(u["bedrooms"] for u in lv["units"])
            lv["pooja"] = False
        elif sp.get("terrace_only"):
            lv["lounge"] = True
        else:
            b = int(sp.get("bedrooms") or 0)
            att, com = _toilets_for(b)
            if sp.get("toilets") is not None:
                t_ = int(sp["toilets"])
                att, com = min(b, max(0, t_ - 1)) if t_ > 1 else 0, (1 if t_ >= 1 else 0) if t_ <= b else t_ - min(b, t_ - 1)
            if sp.get("attached_toilets") is not None or sp.get("common_toilets") is not None:  # the floor's own words win
                att, com = min(int(sp.get("attached_toilets") or 0), b), int(sp.get("common_toilets") or 0)
            home = bool(sp.get("home") or sp.get("kitchen") or first_home)
            lv.update({"bedrooms": b, "attached_toilets": att, "common_toilets": com, "kitchen": home, "hall": home,
                       "dining": home and (b >= 2 or bool(sp.get("dining"))), "lounge": not home})
            if sp.get("use"):
                lv["use"] = sp["use"]
            if home:
                first_home = False
        levels.append(lv)
    return levels


def floor_line(lv: dict) -> str:
    """1.19 One readable line per floor for the confirm step."""
    if lv.get("stilt"):
        return f"{lv['name']}: parking (stilt)"
    if lv.get("units"):
        hs = [f"House {u['label']} {u['bhk']} BHK" + (f" ({u['use']})" if u.get("use") else "") for u in lv["units"]]
        return f"{lv['name']}: {len(hs)} separate houses – " + ", ".join(hs)
    bits = [f"{lv.get('bedrooms', 0)} bedroom(s)"]
    t = (lv.get("attached_toilets") or 0) + (lv.get("common_toilets") or 0)
    if t:
        bits.append(f"{t} toilet(s)")
    for k, n in (("hall", "hall"), ("kitchen", "kitchen"), ("dining", "dining"), ("pooja", "pooja"), ("parking_car", "car parking")):
        if lv.get(k):
            bits.append(n)
    return f"{lv['name']}: " + ", ".join(bits)

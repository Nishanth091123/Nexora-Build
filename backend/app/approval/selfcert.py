"""Tamil Nadu Self-Certification (Planning Permission, Single Window Portal) – reference data and checks.

Source: the documents supplied by the owner (Self-certification document check list, approval fee table, set-back rules,
Professional registration list, portal user manuals, sample approved drawing) and TNCDBR 2019 (consolidated 26.10.2026).
Everything here is editable by the owner (stored in the settings table as "selfcert_reference"); the defaults below are
used until it is changed. The app only helps to prepare – the application is made by the owner / engineer on the portal.
"""
from __future__ import annotations

SQM_PER_SQFT = 0.09290304
PORTAL_URL = "https://onlineppa.tn.gov.in/SWP-web/login"

LIMITS = {
    "max_builtup_sqft": 3500, "max_plot_sqft": 2500,
    "ground_or_g1_max_height_m": 7.0, "stilt_g1_g2_max_height_m": 10.0,
    "max_fsi": 2.0, "max_dwellings": 2,
}

CHECKLIST = [  # (key, name, required, tip)
    ("concept_plan", "Concept plan (proposed plan drawing)", True, "Drawing as per the template; sizes must match the site map."),
    ("owner_doc", "Owner document (sale deed / settlement / partition deed)", True, "Name must match the patta and the Aadhaar."),
    ("approved_layout", "Plot approval / approved layout", True, "Approved or regularised layout, or a plot registered on or before 20.10.2016."),
    ("patta", "Patta in the name of the owner", True, "Survey number and sub-division must match the other documents."),
    ("gps_photo", "GPS map camera photo of the site", True, "Photo with latitude / longitude and date printed on it."),
    ("site_map", "Site map (sketch with dimensions and north)", True, "Show abutting road width and the four sides."),
    ("aadhaar", "Owner Aadhaar card", True, "Clear copy; name must match."),
    ("owner_photo", "Owner photo", True, "Recent passport size photograph."),
    ("aadhaar_phone", "Phone number linked with the Aadhaar", True, "The OTP / e-sign comes to this number."),
    ("owner_sign", "Owner signature", True, "Scanned signature on white paper."),
    ("fmb", "FMB sketch", False, "Optional."),
    ("ec", "Encumbrance Certificate (EC)", False, "Optional."),
]
CHECKLIST_TIPS = ["All documents should be clear and valid.", "Details must match across all documents.",
                  "Upload in PDF / JPG as per the portal guidelines.", "Keep the original copies safe for future reference."]

# Self-certification approval fee, ₹ per sq.ft of built-up area, by local body category (as supplied by the owner)
FEES = [
    ("Special Grade 'A' Municipal Corporations", 88), ("Special Grade 'B' Municipal Corporations", 84),
    ("Selection Grade Municipal Corporations", 79), ("Grade I & II Municipal Corporations", 74),
    ("Special & Selection Grade Municipalities", 74), ("Grade I & II Municipalities", 70),
    ("Special Grade Town Panchayats", 70), ("Selection Grade Town Panchayats", 65),
    ("Grade I Town Panchayats", 55), ("Grade II Town Panchayats", 45), ("Village Panchayats", 37),
]
VILLAGE_PANCHAYAT_CATEGORIES = [("Category A", 27), ("Category B", 25), ("Category C", 22), ("Category D", 15)]
FEE_NOTE = ("Village Panchayats are later classified into categories with revised rates (A ₹27, B ₹25, C ₹22, D ₹15 per sq.ft). "
            "Confirm the category of the local body and the latest rate on the portal before paying.")

PROFESSIONAL_DOCS = [("Photo", "Recent passport size photograph"), ("Phone number", "Active mobile number"),
                     ("PAN card", "Permanent Account Number card copy"), ("Mail ID", "Active email ID"),
                     ("Degree certificate", "Degree / diploma certificate"),
                     ("Experience certificate", "Experience certificate from employer")]

SETBACKS = {
    "min_road_width_m": [("Continuous building areas", "1.5 m"), ("Economically weaker section areas", "1.5 m"),
                         ("Other areas", "3.0 m")],
    "front": [("Continuous building areas", "1.5 m"), ("Economically weaker section areas", "1.0 m"),
              ("Other areas – abutting road up to 9.0 m", "1.5 m"), ("Other areas – road above 9.0 m up to 18 m", "3.0 m"),
              ("Other areas – road above 18 m up to 30.5 m", "4.5 m"), ("Other areas – road above 30.5 m", "6.0 m")],
    "side": [("Continuous building areas", "Nil"),
             ("Other areas, height up to 7 m – plot width up to 9 m", "1 m on one side"),
             ("Other areas, height up to 7 m – plot width above 9 m", "1 m on either side"),
             ("Other areas, height above 7 m up to 12 m – plot width up to 6 m", "1 m on one side"),
             ("… above 6 m up to 9 m", "1.5 m on one side"), ("… above 9 m", "1.5 m on either side")],
    "rear": [("Continuous building areas", "Nil"), ("Other areas, height up to 7 m", "Nil"),
             ("Other areas, height above 7 m up to 12 m", "1.5 m")],
    "splay": [("Narrower road up to 7.2 m", "1.5 m × 1.5 m"), ("Above 7.2 m up to 12 m", "3.0 m × 3.0 m"),
              ("Above 12 m up to 30.5 m", "4.5 m × 4.5 m")],
}

WORKFLOW = [
    ("Register", "New Applicant Registration (owner) and New Professional Registration (engineer) on the Single Window Portal."),
    ("Login", f"Login at {PORTAL_URL} → Self Certification → Self Certification list → Create."),
    ("Applicant details", "Agree to the acknowledgement; applicant details come from the registration – add relation type and relation name."),
    ("Plot details", "District, taluk, village, local body type and office, survey number (type, category, number, sub-division) and plot category "
                     "(approved layout / regularised layout / subdivided site / plot registered on or before 20.10.2016)."),
    ("GIS / NOC check", "Locate the site on the GIS map. If any NOC is required (for example Coastal Regulation Zone) self-certification is "
                        "not allowed – apply through the normal Building Plan Permission module."),
    ("Building details", "Type (New / Revision / Additional), purpose, plot area, floors, built-up area (floor-wise), FSI achieved, height, "
                         "what surrounds the site (N/E/W/S), classification of the site, plot frontage and setbacks (front, side 1, side 2, rear) in metres."),
    ("Upload documents", "Upload every document of the check list, one by one."),
    ("Self declaration & e-sign", "Accept the declarations; e-sign the permit letter and the building plan drawing letter with the Aadhaar "
                                  "(OTP / TOTP to the Aadhaar-linked mobile)."),
    ("Pay the fee", "Make the payment on the gateway (card / net banking) – the fee is ₹ per sq.ft of built-up area by local body category."),
    ("Download", "Download the permit order, building plan drawing letter, fees receipt and inspection letter."),
]

DRAWING_ITEMS = [  # what the approved sample drawing (and the DXF templates) show
    "Header: Roc No. / date, L.P.(SWP)/DTCP/… number and RERA number where applicable; QR code",
    "Plan with overall dimensions in metres and feet [ft], North arrow, road, and the site boundary",
    "Area statement (FSI area / non-FSI area / total – sq.ft and sq.m), site area, open space area, FSI %, parking provided",
    "Door / window / ventilator schedule in feet and metres (MD, D, D1, W, W1, W2, V …)",
    "Dwelling units details (floor-wise)",
    "Section on A-A (foundation, PCC, plinth, lintel, roof slab, weathering course, parapet), front elevation, terrace plan",
    "Site / key plan with abutting plots and road width, and survey numbers",
    "Details: septic tank and dispersion trench, foundation, rain water pit, solar water heating, staircase",
    "Title block: owner name, sheet no., title of the work, note, index / scale / date / reference, architect / registered engineer, applicant, e-sign",
]


def default_reference() -> dict:
    return {
        "title": "Self-Certification – Tamil Nadu Single Window Portal", "portal_url": PORTAL_URL, "limits": LIMITS,
        "checklist": [{"key": k, "name": n, "required": r, "tip": t} for k, n, r, t in CHECKLIST],
        "checklist_tips": CHECKLIST_TIPS,
        "fees": [{"body": b, "rate": r} for b, r in FEES],
        "village_categories": [{"category": c, "rate": r} for c, r in VILLAGE_PANCHAYAT_CATEGORIES], "fee_note": FEE_NOTE,
        "professional_docs": [{"name": n, "detail": d} for n, d in PROFESSIONAL_DOCS],
        "setbacks": {k: [{"case": a, "value": b} for a, b in v] for k, v in SETBACKS.items()},
        "workflow": [{"step": i + 1, "title": t, "detail": d} for i, (t, d) in enumerate(WORKFLOW)],
        "drawing_items": DRAWING_ITEMS,
        "disclaimer": "Prepared from the documents supplied and TNCDBR 2019 – rates and rules change. Confirm on the portal / with the local body.",
    }


def fee_rate(ref: dict, body: str, village_category: str = "") -> float | None:
    if village_category and body.lower().startswith("village"):
        for c in ref.get("village_categories", []):
            if c["category"].lower().endswith(village_category.lower().strip()[-1:]):
                return float(c["rate"])
    for f in ref.get("fees", []):
        if f["body"] == body:
            return float(f["rate"])
    return None


def check(ref: dict, *, builtup_sqft: float | None, plot_sqft: float | None, floors: int | None, height_m: float | None,
          stilt: bool = False, dwellings: int | None = None, fsi: float | None = None) -> dict:
    """Is the project inside the self-certification limits? Returns rows [{item, limit, actual, ok}] and an overall verdict."""
    lim = {**LIMITS, **(ref.get("limits") or {})}
    rows = []

    def add(item, limit, actual, ok):
        rows.append({"item": item, "limit": limit, "actual": actual, "ok": ok})

    if builtup_sqft is not None:
        add("Total built-up area", f"up to {lim['max_builtup_sqft']:g} sq.ft", f"{builtup_sqft:,.0f} sq.ft", builtup_sqft <= lim["max_builtup_sqft"])
    if plot_sqft is not None:
        add("Plot area", f"up to {lim['max_plot_sqft']:g} sq.ft", f"{plot_sqft:,.0f} sq.ft", plot_sqft <= lim["max_plot_sqft"])
    if height_m is not None:
        mx = lim["stilt_g1_g2_max_height_m"] if stilt else lim["ground_or_g1_max_height_m"]
        add("Building height", f"up to {mx:g} m ({'Stilt+1 / Stilt+2' if stilt else 'G / G+1'})", f"{height_m:.2f} m", height_m <= mx + 1e-6)
    if floors is not None and not stilt:
        add("Floors", "Ground or Ground + 1", f"{floors} floor(s)", floors <= 2)
    if fsi is not None:
        add("FSI", f"up to {lim['max_fsi']:g}", f"{fsi:.2f}", fsi <= lim["max_fsi"])
    if dwellings is not None:
        add("Dwelling units", f"maximum {lim['max_dwellings']:g}", str(dwellings), dwellings <= lim["max_dwellings"])
    bad = [r for r in rows if not r["ok"]]
    return {"rows": rows, "eligible": not bad,
            "verdict": ("Within the self-certification limits (still subject to the GIS / NOC check on the portal)." if not bad else
                        "Outside the self-certification limits – apply through the normal Building Plan Permission module: "
                        + "; ".join(r["item"] for r in bad) + "."),
            "note": "Self-certification is not allowed if the GIS check shows that any NOC is required (e.g. Coastal Regulation Zone)."}

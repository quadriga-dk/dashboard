# -*- coding: utf-8 -*-
"""
build_json.py
=============
One entry point that converts the QUADRIGA_Aktivitätenregister.xlsx data tabs into
dashboard JSON, replacing register_to_json.py / publikationen_to_json.py /
feedback_to_json.py.

Each dashboard tab is described by one spec block below ("TABS" registry). The shared
boilerplate (workbook lookup, header-skip, cell converters) lives in the helpers, so
adding a new tab is just a new spec entry.

Run:
    python build_json.py                # build ALL registered tabs
    python build_json.py register       # build only one
    python build_json.py register publikationen feedback   # build several

Generated files (in the same folder as the xlsx):
    register.json        + register-stats.json
    publikationen.json   + publikationen-stats.json
    feedback.json                          (no stats file)

States: continues to work if columns are reordered (matched by header text).
Requires:  openpyxl   (pip install openpyxl)
"""
import argparse
import glob
import json
import os
import sys
from datetime import date, datetime

try:
    import openpyxl
except ImportError:
    sys.exit("openpyxl is required.  pip install openpyxl")


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def find_workbook(folder):
    """Locate the register workbook robustly (handles the umlaut mismatch)."""
    hits = [p for p in glob.glob(os.path.join(folder, "*.xlsx"))
            if "Aktivit" in os.path.basename(p) and not os.path.basename(p).startswith("~$")]
    if not hits:
        sys.exit(f"No QUADRIGA_Aktivit*register.xlsx found in {folder}")
    return hits[0]


def cell_to_str(v):
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if float(v).is_integer():
            v = int(v)
    s = str(v).strip()
    return s if s else None


def cell_to_int(v):
    try:
        if v is None or v == "":
            return None
        return int(float(v))
    except (TypeError, ValueError):
        return v


def cell_to_date(v):
    """Normalise an Excel date (datetime/timestamp/str) to 'YYYY-MM-DD' or None."""
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, str):
        s = v.strip()
        return s if s else None
    return None


def cell_to_bool(v):
    s = cell_to_str(v)
    if s is None:
        return None
    return s.lower() in {"ja", "yes", "true", "1"}


def split_list(v):
    """Split '; '-separated (or ','-separated) values into a clean list."""
    if v is None or v == "":
        return []
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    return [s.strip() for s in str(v).split(";") if s.strip()] or \
           [s.strip() for s in str(v).split(",") if s.strip()]


# ---------------------------------------------------------------------------
# per-tab extraction + stats
# ---------------------------------------------------------------------------

# --- Register ---
REGISTER_FIELD_MAP = {
    "ID":                                     "id",
    "Jahr":                                   "year",
    "Datum Beginn":                           "startDate",
    "Datum Ende":                             "endDate",
    "Datum (unscharf)":                       "dateApprox",
    "Veranstaltung":                          "event",
    "Titel / Beschreibung des Beitrags":      "title",
    "Veranstalter (original)":                "organizerOriginal",
    "Veranstalter (normiert)":                "organizer",
    "Veranstalter ist Verbundpartner":        "organizerIsPartner",
    "Kooperationspartner (normiert, „; “)":   "partner",
    "Ausrichtung":                            "orientation",
    "Veranstaltungstyp":                      "eventType",
    "Beitragsformat":                         "format",
    "Antragsformat":                          "applicationFormat",
    "Meilenstein(e)":                         "milestones",
    "Fallstudien-Runde":                      "caseStudyRound",
    "Fallstudie(n)":                          "caseStudy",
    "Verbundpartner (berichtet/beteiligt)":   "verbundPartner",
    "Status":                                 "status",
    "Teilnehmende (n) – aus Teilnahme / OER-Einsatz": "participants",
    "Link / Nachweis":                        "link",
    "Teil von (ID)":                          "teilVon",
}
REGISTER_INT = {"year", "participants", "caseStudyRound"}
REGISTER_DATE = {"startDate", "endDate", "dateApprox"}
REGISTER_LIST = {"partner"}          # Kooperationspartner (normiert, „; “)
# decision columns not emitted
REGISTER_DECIDE = ["Status", "Teil von (ID)", "Ausrichtung", "Im Dashboard"]
IN_DASH_ORIENTATIONS = {"Eigene Veranstaltung", "Ko-Organisation",
                        "Beitrag auf Veranstaltung Dritter"}


def build_register(ws, folder):
    rows = ws.iter_rows(values_only=True)
    next(rows)                      # row 1: group banner
    header = next(rows)             # row 2: real header

    def col_idx(name):
        for i, h in enumerate(header):
            if h == name:
                return i
        raise KeyError(f"Header column not found: {name!r}")

    idx = {field: col_idx(hdr) for hdr, field in REGISTER_FIELD_MAP.items()}
    ii = {name: col_idx(name) for name in REGISTER_DECIDE}

    records, skipped, crosscheck = [], 0, []
    for row in rows:
        rid = row[idx["id"]]
        if rid in (None, ""):
            continue                    # blank trailing row

        status = cell_to_str(row[ii["Status"]])
        orient = cell_to_str(row[ii["Ausrichtung"]])
        teilvon = cell_to_str(row[ii["Teil von (ID)"]])
        cached_ad = cell_to_str(row[ii["Im Dashboard"]])

        # recompute section (mirrors AD + AE formulas)
        in_dash = (status == "durchgeführt"
                   and not teilvon
                   and orient in IN_DASH_ORIENTATIONS)
        if not in_dash:
            skipped += 1
            continue
        section = ("Beiträge auf Veranstaltungen Dritter"
                   if orient == "Beitrag auf Veranstaltung Dritter"
                   else "Eigene Veranstaltungen")

        if cached_ad is not None and cached_ad != "ja":
            crosscheck.append(f"{rid}: recomputed in-dashboard but cached 'Im Dashboard' = {cached_ad!r}")

        rec = {"id": rid, "section": section}
        for hdr, field in REGISTER_FIELD_MAP.items():
            v = row[idx[field]]
            if field in REGISTER_INT:
                rec[field] = cell_to_int(v)
            elif field in REGISTER_DATE:
                rec[field] = cell_to_date(v)
            elif field in REGISTER_LIST:
                rec[field] = split_list(v)
            else:
                rec[field] = cell_to_str(v)
        records.append(rec)

    if crosscheck:
        print("⚠  Register cross-check warnings (recomputed != cached 'Im Dashboard'):")
        for msg in crosscheck:
            print("   -", msg)
        print("   Update the section rule in this script if the Excel formula changed.")
    else:
        print(f"✓ Register cross-check OK on all {len(records)} rows.")

    records.sort(key=lambda r: r["id"])
    return records, {"_n_skipped": skipped}


def build_register_stats(records):
    sections = {"Eigene Veranstaltungen": 0,
                "Beiträge auf Veranstaltungen Dritter": 0}
    by_section = {"Eigene Veranstaltungen": [],
                  "Beiträge auf Veranstaltungen Dritter": []}
    for r in records:
        if r["section"] in sections:
            sections[r["section"]] += 1
            by_section[r["section"]].append(r)

    def count_by(items, field):
        m = {}
        for r in items:
            v = r.get(field)
            vals = v if isinstance(v, list) else ([v] if v else [])
            for x in vals:
                if x:
                    m[x] = m.get(x, 0) + 1
        return m

    def unique_sorted(items, field):
        vals = set()
        for r in items:
            v = r.get(field)
            vals.update(x for x in (v if isinstance(v, list) else [v]) if x)
        return sorted(vals)

    return {
        "_help": {
            "source": "Derived from the 'Register' tab of QUADRIGA_Aktivitätenregister.xlsx by build_json.py.",
            "section": "Dashboard bucket of each row. Computed like columns AD/AE: rows with "
                       "Status='durchgeführt', no 'Teil von (ID)', and Ausrichtung in "
                       "{Eigene Veranstaltung, Ko-Organisation, Beitrag auf Veranstaltung Dritter} are kept; "
                       "Ausrichtung 'Beitrag auf Veranstaltung Dritter'→'Beiträge auf Veranstaltungen Dritter', "
                       "else→'Eigene Veranstaltungen'.",
            "fields": [
                "total / bySection / byYear / byStatus",
                "byEventType / byFormat: count per column, one object per section",
                "veranstalter / kooperationspartner: UNIQUE-sorted lists feeding tag clouds",
                "totalParticipants: sum of 'Teilnehmende (n)'",
            ],
        },
        "total": len(records),
        "bySection": sections,
        "byYear": count_by(records, "year"),
        "byStatus": count_by(records, "status"),
        "byEventType": {
            "Eigene Veranstaltungen": count_by(by_section["Eigene Veranstaltungen"], "eventType"),
            "Beiträge auf Veranstaltungen Dritter": count_by(by_section["Beiträge auf Veranstaltungen Dritter"], "eventType"),
        },
        "byFormat": {
            "Eigene Veranstaltungen": count_by(by_section["Eigene Veranstaltungen"], "format"),
            "Beiträge auf Veranstaltungen Dritter": count_by(by_section["Beiträge auf Veranstaltungen Dritter"], "format"),
        },
        "veranstalter": unique_sorted(by_section["Beiträge auf Veranstaltungen Dritter"], "organizer"),
        "kooperationspartner": unique_sorted(by_section["Eigene Veranstaltungen"], "partner"),
        "totalParticipants": sum(r["participants"] or 0 for r in records),
    }


# --- Publikationen ---
PUB_FIELD_MAP = {
    "Pub-ID":                                  "id",
    "Jahr":                                    "year",
    "Monat":                                   "month",
    "Autor:innen":                             "authors",
    "Titel":                                   "title",
    "Publikationstyp":                         "type",
    "Kategorie (Dashboard)":                   "category",
    "Status":                                  "status",
    "Peer Review":                             "peerReviewed",
    "Erschienen in / Veranstaltung":           "venue",
    "DOI":                                     "doi",
    "URL":                                     "url",
    "Aktivitäts-ID (Register)":                "activityId",
    "Veranstaltung (aus Register)":            "event",
    "Verbundpartner (laut Berichten)":         "verbundPartner",
    "Zotero-Key":                              "zoteroKey",
    "Förderphase (berechnet)":                 "fundingPhase",
}
PUB_INT = {"year", "month"}
PUB_BOOL = {"peerReviewed"}
PUB_LIST = {"authors", "verbundPartner"}
PUB_DECIDE = ["Im Dashboard"]


def build_publikationen(ws, folder):
    rows = ws.iter_rows(values_only=True)
    next(rows)                      # row 1: group banner
    next(rows)                      # row 2: empty row
    header = next(rows)             # row 3: real header

    def col_idx(name):
        for i, h in enumerate(header):
            if h == name:
                return i
        raise KeyError(f"Header column not found: {name!r}")

    idx = {field: col_idx(hdr) for hdr, field in PUB_FIELD_MAP.items()}
    i_in_dash = col_idx("Im Dashboard")

    records, skipped = [], 0
    for row in rows:
        rid = row[idx["id"]]
        if rid in (None, ""):
            continue
        in_dash = (cell_to_str(row[i_in_dash]) or "").lower()
        if in_dash not in {"ja", "yes", "true", "1"}:
            skipped += 1
            continue

        rec = {"id": rid}
        for hdr, field in PUB_FIELD_MAP.items():
            v = row[idx[field]]
            if field in PUB_INT:
                rec[field] = cell_to_int(v)
            elif field in PUB_BOOL:
                rec[field] = cell_to_bool(v)
            elif field in PUB_LIST:
                rec[field] = split_list(v)
            else:
                rec[field] = cell_to_str(v)
        records.append(rec)

    records.sort(key=lambda r: r["id"])
    return records, {"_n_skipped": skipped}


def build_publikationen_stats(records):
    def count_by(items, field):
        m = {}
        for r in items:
            v = r.get(field)
            vals = v if isinstance(v, list) else ([v] if v else [])
            for x in vals:
                if x:
                    m[x] = m.get(x, 0) + 1
        return m

    def unique_sorted(items, field):
        vals = set()
        for r in items:
            v = r.get(field)
            vals.update(x for x in (v if isinstance(v, list) else [v]) if x)
        return sorted(vals)

    def count_by_year_category(records):
        m = {}
        for r in records:
            cat, year = r.get("category"), r.get("year")
            if not cat or not year:
                continue
            m.setdefault(cat, {})
            m[cat][str(year)] = m[cat].get(str(year), 0) + 1
        return m

    return {
        "_help": {
            "source": "Derived from the 'Publikationen' tab of QUADRIGA_Aktivitätenregister.xlsx by build_json.py.",
            "kept": "Rows with 'Im Dashboard' == 'ja'.",
            "fields": [
                "total: number of rows kept for the dashboard.",
                "byYear: count per Jahr (col B).",
                "byType: count per Publikationstyp (col F). Feeds the publication-type donut.",
                "byCategory: count per Kategorie (Dashboard) (col G, the main grouping).",
                "byYearCategory: count per Kategorie x Jahr, {category: {year: count}}. Feeds the stacked bar.",
                "byStatus: count per Status (col H).",
                "verbundpartner / authors: UNIQUE-sorted lists.",
            ],
        },
        "total": len(records),
        "byYear": count_by(records, "year"),
        "byType": count_by(records, "type"),
        "byCategory": count_by(records, "category"),
        "byYearCategory": count_by_year_category(records),
        "byStatus": count_by(records, "status"),
        "verbundpartner": unique_sorted(records, "verbundPartner"),
        "authors": unique_sorted(records, "authors"),
    }


# --- Feedback ---
FEEDBACK_FIELD_MAP = {
    "Kennung":                      "id",
    "Aktivitäts-ID (Register)":     "activityId",
    "Veranstaltung (aus Register)": "event",
    "Fallstudie (Bereich)":         "caseStudyArea",
    "Runde (1–4)":                  "round",
    "Fallstudie (Original)":        "caseStudy",
    "Empfehlungsscore (1–5)":       "score",
    "Kommentar":                    "comment",
}
FEEDBACK_INT = {"round", "score"}


def build_feedback(ws, folder):
    rows = ws.iter_rows(values_only=True)
    next(rows)                      # row 1: group banner
    next(rows)                      # row 2: empty row
    header = next(rows)             # row 3: real header

    def col_idx(name):
        for i, h in enumerate(header):
            if h == name:
                return i
        raise KeyError(f"Header column not found: {name!r}")

    idx = {field: col_idx(hdr) for hdr, field in FEEDBACK_FIELD_MAP.items()}

    records, skipped = [], 0
    for row in rows:
        rid = row[idx["id"]]
        if rid in (None, ""):
            continue                    # blank trailing row
        rec = {"id": rid}
        for hdr, field in FEEDBACK_FIELD_MAP.items():
            v = row[idx[field]]
            if field in FEEDBACK_INT:
                rec[field] = cell_to_int(v)
            else:
                rec[field] = cell_to_str(v)
        records.append(rec)

    records.sort(key=lambda r: r["id"])
    return records, {"_n_skipped": skipped}


# ---------------------------------------------------------------------------
# registry + dispatcher
# ---------------------------------------------------------------------------

TABS = {
    "register": {
        "sheet": "Register",
        "output": "register.json",
        "stats_output": "register-stats.json",
        "build": build_register,
        "stats": build_register_stats,
    },
    "publikationen": {
        "sheet": "Publikationen",
        "output": "publikationen.json",
        "stats_output": "publikationen-stats.json",
        "build": build_publikationen,
        "stats": build_publikationen_stats,
    },
    "feedback": {
        "sheet": "Feedback",
        "output": "feedback.json",
        "build": build_feedback,   # no stats file
    },
}


def run_tab(name, wb, folder):
    spec = TABS[name]
    if spec["sheet"] not in wb.sheetnames:
        sys.exit(f"'%s' sheet not found in workbook" % spec["sheet"])
    records, meta = spec["build"](wb[spec["sheet"]], folder)

    out = os.path.join(folder, spec["output"])
    with open(out, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
    print(f"✓ {spec['output']}: {len(records)} rows" + (f" (skipped {meta.get('_n_skipped', 0)})" if meta.get('_n_skipped') else ""))

    if spec.get("stats"):
        stats = spec["stats"](records)
        out_stats = os.path.join(folder, spec["stats_output"])
        with open(out_stats, "w", encoding="utf-8") as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)
        print(f"✓ {spec['stats_output']}")


def main():
    ap = argparse.ArgumentParser(description="Build QUADRIGA dashboard JSON from the register workbook.")
    ap.add_argument("tabs", nargs="*",
                    help="Tab names to build (default: all). "
                         f"Choices: {', '.join(TABS)}")
    args = ap.parse_args()

    folder = os.path.dirname(os.path.abspath(__file__))
    wb_path = find_workbook(folder)
    wb = openpyxl.load_workbook(wb_path, data_only=True, read_only=True)
    print(f"Workbook: {os.path.basename(wb_path)}\n")

    names = args.tabs or list(TABS)
    unknown = [n for n in names if n not in TABS]
    if unknown:
        sys.exit(f"Unknown tab(s): {', '.join(unknown)}. Choices: {', '.join(TABS)}")
    for name in names:
        print(f"── {name} ──")
        run_tab(name, wb, folder)
        print()


if __name__ == "__main__":
    main()

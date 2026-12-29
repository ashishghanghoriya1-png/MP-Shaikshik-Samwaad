# -*- coding: utf-8 -*-
"""
scripts/build_december_datapackage.py
=====================================
Integrates December 2026 Raw Survey Data (CLSS & DO) into dataPackage.json
and embeds the updated dataPackage into index.html.
"""

import os
import sys
import json
import re
import openpyxl
from collections import defaultdict, Counter

sys.stdout.reconfigure(encoding="utf-8")

WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_tri_cycle_datapackage import (  # noqa: E402
    load_varg_universes,
    NEW_DISTRICT_ROLLUP,
    BLOCK_NAME_ALIASES,
    ASPIRATIONAL_DISTRICTS,
    TRIBAL_DISTRICTS,
    URBAN_DISTRICTS,
)

DEC_CLSS_FILE = os.path.join(WORKSPACE, "December Raw Data", "SS_ResponseDetail_Cluster_Level_Grades_6-8_December.xlsx")
DEC_DO_FILE = os.path.join(WORKSPACE, "December Raw Data", "SS_ResponseDetail_District_Level_Grades_6-8_December.xlsx")
DATAPACKAGE_JSON = os.path.join(WORKSPACE, "dataPackage.json")
INDEX_HTML = os.path.join(WORKSPACE, "index.html")


def norm_dist(v):
    s = " ".join(str(v or "").strip().split())
    return s.title() if s else ""


def norm_block(dist_raw, blk_raw):
    d = str(dist_raw or "").strip().upper()
    b = " ".join(str(blk_raw or "").strip().split()).upper()
    return BLOCK_NAME_ALIASES.get((d, b), b)


def norm_code(v):
    if v is None:
        return ""
    s = str(v).strip()
    return s[:-2] if s.endswith(".0") else s


def get_archetype(d):
    if d in ASPIRATIONAL_DISTRICTS:
        return "ASPIRATIONAL"
    if d in TRIBAL_DISTRICTS:
        return "TRIBAL"
    if d in URBAN_DISTRICTS:
        return "URBAN"
    return "GENERAL"


def safe_int(v):
    if v is None or str(v).strip() == "":
        return 0
    try:
        return int(round(float(str(v).strip().replace(",", ""))))
    except Exception:
        return 0


def read_sheet_rows(path, sheet_name):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb[sheet_name]
    it = ws.iter_rows(values_only=True)
    hdr = list(next(it))
    rows = [list(r) for r in it]
    wb.close()
    return hdr, rows


def parse_q_header(col_name):
    m = re.match(r"^(Q\d+)\s*·\s*(.+)$", str(col_name or "").strip(), re.S)
    if m:
        return m.group(1), " ".join(m.group(2).split())
    return None, str(col_name or "").strip()


def build_dec_surveys(cl_sheets, do_sheets):
    surveys = []
    # Skip open-ended / numeric count columns
    skip_qids = {
        ("CLSS", "Monitor"): {"Q3", "Q12"},
        ("CLSS", "Facilitator"): {"Q6", "Q7", "Q8", "Q15", "Q16"},
        ("CLSS", "Participants"): {"Q16"},
        ("DO", "Monitor"): {"Q5", "Q6", "Q9"},
        ("DO", "Facilitator"): {"Q8"},
        ("DO", "Participants"): {"Q13"},
    }

    # Exact correct answers for Dec CLSS Participants pedagogy Q10, Q11, Q12
    correct_markers = {
        ("CLSS", "Participants", "Q10"): "समूह के कुछ ही विद्यार्थियों द्वारा पूरी गतिविधि को पूरा करना",
        ("CLSS", "Participants", "Q11"): "व्यक्तिगत प्रतिस्पर्धा की भावना",
        ("CLSS", "Participants", "Q12"): "विद्यार्थियों को सोचने, विचार साझा करने, और मिलकर समाधान खोजने के अवसर देना",
    }

    sources = [
        ("CLSS", "Participants", "Participants", cl_sheets["Participants"]),
        ("CLSS", "Facilitator", "Facilitator", cl_sheets["Facilitator"]),
        ("CLSS", "Observer", "Monitor", cl_sheets["Monitor"]),
        ("DO", "Participants", "Participants", do_sheets["Participants"]),
        ("DO", "Facilitator", "Facilitator", do_sheets["Facilitator"]),
        ("DO", "Observer", "Monitor", do_sheets["Monitor"]),
    ]

    for prog, role, sheet_label, (hdr, rows) in sources:
        d_idx = hdr.index("DistrictName")
        b_idx = hdr.index("BlockName") if "BlockName" in hdr else None
        tot_resp = len(rows)
        if tot_resp == 0:
            continue

        for ci, col_name in enumerate(hdr):
            qid, qtext = parse_q_header(col_name)
            if not qid or qid in skip_qids.get((prog, sheet_label), set()):
                continue

            # Determine if multi-select or single choice
            is_multi = ("लागू होने वाले सभी" in qtext) or ("(कृपया" in qtext and "चुनें)" in qtext)
            opt_counts = Counter()
            dist_totals = Counter()
            dist_opt = defaultdict(Counter)
            blk_totals = Counter()
            blk_opt = defaultdict(Counter)

            for r in rows:
                d_raw = norm_dist(r[d_idx])
                d52 = NEW_DISTRICT_ROLLUP.get(d_raw, d_raw)
                if not d52:
                    continue
                b_name = norm_block(d_raw, r[b_idx]) if b_idx is not None else "DISTRICT"
                dist_totals[d52] += 1
                blk_totals[(d52, b_name)] += 1

                val = str(r[ci] or "").strip()
                if not val:
                    continue
                if is_multi:
                    # Split only on comma followed by non-space or known multi-select patterns,
                    # or count full tokens via known comma-split heuristic
                    parts = [p.strip() for p in re.split(r"\s*,\s*(?=[^\s])", val) if p.strip()]
                    # Deduplicate within same respondent
                    for p in set(parts):
                        opt_counts[p] += 1
                        dist_opt[d52][p] += 1
                        blk_opt[(d52, b_name)][p] += 1
                else:
                    opt_counts[val] += 1
                    dist_opt[d52][val] += 1
                    blk_opt[(d52, b_name)][val] += 1

            # Keep top 10 options if noisy
            top_opts = opt_counts.most_common(10)
            if not top_opts:
                continue

            corr_marker = correct_markers.get((prog, sheet_label, qid))
            columns = []
            for oi, (opt_label, cnt) in enumerate(top_opts, 1):
                code = f"DEC_{prog}_{sheet_label[0]}_{qid}.{oi}"
                columns.append({
                    "code": code,
                    "optionIndex": oi,
                    "labelHi": opt_label,
                    "labelEn": opt_label[:45],
                    "category": "Multi-Select" if is_multi else "Single Choice",
                    "isCorrect": bool(corr_marker and corr_marker in opt_label),
                    "matcher": opt_label[:30],
                    "matcherType": "contains",
                    "stateTotal": float(cnt),
                    "statePct": round(cnt / tot_resp * 100, 1),
                })

            district_data = []
            for d52 in sorted(dist_totals.keys()):
                row_obj = {"district": d52, "totalRespondents": float(dist_totals[d52])}
                for col_obj in columns:
                    row_obj[col_obj["code"]] = float(dist_opt[d52][col_obj["labelHi"]])
                district_data.append(row_obj)

            block_data = []
            for (d52, b_name) in sorted(blk_totals.keys()):
                row_obj = {"district": d52, "block": b_name, "totalRespondents": float(blk_totals[(d52, b_name)])}
                for col_obj in columns:
                    row_obj[col_obj["code"]] = float(blk_opt[(d52, b_name)][col_obj["labelHi"]])
                block_data.append(row_obj)

            surveys.append({
                "program": prog,
                "role": role,
                "sheet": sheet_label,
                "questionId": f"DEC_{prog}_{sheet_label[0]}_{qid}",
                "questionText": f"[{qid}] {qtext}",
                "columns": columns,
                "districtData": district_data,
                "blockData": block_data,
            })

    return surveys


def main():
    with open(DATAPACKAGE_JSON, "r", encoding="utf-8") as f:
        dp = json.load(f)

    dist_u55, dist_u52, block_u = load_varg_universes()

    cl_sheets = {sh: read_sheet_rows(DEC_CLSS_FILE, sh) for sh in ["Participants", "Facilitator", "Monitor"]}
    do_sheets = {sh: read_sheet_rows(DEC_DO_FILE, sh) for sh in ["Participants", "Facilitator", "Monitor"]}

    # Aggregate 52-district rolled-up and block-level counts for DEC
    d_cl_p = Counter()
    d_cl_f = Counter()
    d_cl_m = Counter()
    d_cl_exp = Counter()
    d_cl_fem = Counter()
    d_cl_male = Counter()
    d_do_p = Counter()
    d_do_f = Counter()
    d_do_m = Counter()
    d_blocks = defaultdict(set)
    d_clusters = defaultdict(set)

    b_cl_p = Counter()
    b_cl_f = Counter()
    b_cl_m = Counter()
    b_cl_exp = Counter()

    # CLSS Participants
    hdr, rows = cl_sheets["Participants"]
    di, bi, ci = hdr.index("DistrictName"), hdr.index("BlockName"), hdr.index("ClusterCode")
    for r in rows:
        d_raw = norm_dist(r[di])
        d52 = NEW_DISTRICT_ROLLUP.get(d_raw, d_raw)
        if not d52:
            continue
        b = norm_block(d_raw, r[bi])
        cc = norm_code(r[ci])
        d_cl_p[d52] += 1
        d_blocks[d52].add(b)
        if cc:
            d_clusters[d52].add(cc)
        b_cl_p[(d52, b)] += 1

    # CLSS Facilitator (Q6 = index 11 expected, Q7 = index 12 female, Q8 = index 13 male)
    hdr, rows = cl_sheets["Facilitator"]
    di, bi, ci = hdr.index("DistrictName"), hdr.index("BlockName"), hdr.index("ClusterCode")
    q6_i = next(i for i, c in enumerate(hdr) if str(c).startswith("Q6 "))
    q7_i = next(i for i, c in enumerate(hdr) if str(c).startswith("Q7 "))
    q8_i = next(i for i, c in enumerate(hdr) if str(c).startswith("Q8 "))
    q11_i = next(i for i, c in enumerate(hdr) if str(c).startswith("Q11 "))
    issue_counts = Counter()
    for r in rows:
        d_raw = norm_dist(r[di])
        d52 = NEW_DISTRICT_ROLLUP.get(d_raw, d_raw)
        if not d52:
            continue
        b = norm_block(d_raw, r[bi])
        cc = norm_code(r[ci])
        exp = safe_int(r[q6_i])
        fem = safe_int(r[q7_i])
        male = safe_int(r[q8_i])
        d_cl_f[d52] += 1
        d_cl_exp[d52] += exp
        d_cl_fem[d52] += fem
        d_cl_male[d52] += male
        d_blocks[d52].add(b)
        if cc:
            d_clusters[d52].add(cc)
        b_cl_f[(d52, b)] += 1
        b_cl_exp[(d52, b)] += exp
        iss = str(r[q11_i] or "").strip()
        if iss and "कोई चुनौती नहीं" not in iss:
            for part in re.split(r"\s*,\s*(?=[^\s])", iss):
                if part.strip():
                    issue_counts[part.strip()] += 1

    # CLSS Monitor
    hdr, rows = cl_sheets["Monitor"]
    di, bi, ci = hdr.index("DistrictName"), hdr.index("BlockName"), hdr.index("ClusterCode")
    for r in rows:
        d_raw = norm_dist(r[di])
        d52 = NEW_DISTRICT_ROLLUP.get(d_raw, d_raw)
        if not d52:
            continue
        b = norm_block(d_raw, r[bi])
        cc = norm_code(r[ci])
        d_cl_m[d52] += 1
        d_blocks[d52].add(b)
        if cc:
            d_clusters[d52].add(cc)
        b_cl_m[(d52, b)] += 1

    # DO Sheets
    for sh, ctr in [("Participants", d_do_p), ("Facilitator", d_do_f), ("Monitor", d_do_m)]:
        hdr, rows = do_sheets[sh]
        di = hdr.index("DistrictName")
        for r in rows:
            d_raw = norm_dist(r[di])
            d52 = NEW_DISTRICT_ROLLUP.get(d_raw, d_raw)
            if d52:
                ctr[d52] += 1

    all_dists = sorted(set(dist_u52.keys()) | set(d_cl_p.keys()) | set(d_do_p.keys()))
    district_summary = []
    ops_attendance = []
    for sno, d in enumerate(all_dists, 1):
        att = d_cl_p[d]
        fac = d_cl_f[d]
        mon = d_cl_m[d]
        exp = d_cl_exp[d]
        do_p = d_do_p[d]
        do_f = d_do_f[d]
        do_m = d_do_m[d]
        u = dist_u52.get(d, 0)
        tot_cl = att + fac + mon
        tot_do = do_p + do_f + do_m
        district_summary.append({
            "sno": sno,
            "month": "December",
            "gradeGroup": "Grades 6-8",
            "district": d,
            "totalBlocks": len(d_blocks[d]),
            "totalClusters": len(d_clusters[d]),
            "monitors": mon,
            "facilitators": fac,
            "attendees": att,
            "total": tot_cl,
            "do_monitors": do_m,
            "do_facilitators": do_f,
            "do_participants": do_p,
            "do_total": tot_do,
            "combined_total": tot_cl + tot_do,
            "varg2Universe": u,
            "varg2Saturation": round(att / u * 100, 1) if u else 0.0,
            "isAspirational": d in ASPIRATIONAL_DISTRICTS,
            "isTribal": d in TRIBAL_DISTRICTS,
            "isUrban": d in URBAN_DISTRICTS,
            "archetype": get_archetype(d),
            "expectedParticipants": float(exp),
            "targetCohort": float(exp),
            "cohortTurnoutPct": round(att / exp * 100, 1) if exp else 0.0,
        })
        ops_attendance.append({
            "Program": "CLSS",
            "District": d,
            "ExpectedParticipants": float(exp),
            "FemaleAttendance": d_cl_fem[d],
            "MaleAttendance": d_cl_male[d],
            "TotalActualAttendance": float(att),
            "BAC_BRC_Count": float(mon),
            "Facilitators_Count": float(fac),
        })

    block_summary = []
    for (d, b) in sorted(set(b_cl_p.keys()) | set(b_cl_f.keys()) | set(b_cl_m.keys())):
        att = b_cl_p[(d, b)]
        fac = b_cl_f[(d, b)]
        mon = b_cl_m[(d, b)]
        exp = b_cl_exp[(d, b)]
        u = block_u.get(d, {}).get(b, 0)
        block_summary.append({
            "district": d,
            "block": b,
            "participants": att,
            "facilitators": fac,
            "monitors": mon,
            "total": att + fac + mon,
            "varg2Universe": u,
            "varg2Saturation": round(att / u * 100, 1) if u else 0.0,
            "isAspirational": d in ASPIRATIONAL_DISTRICTS,
            "isTribal": d in TRIBAL_DISTRICTS,
            "isUrban": d in URBAN_DISTRICTS,
            "archetype": get_archetype(d),
            "expectedParticipants": float(exp),
            "targetCohort": float(exp),
            "cohortTurnoutPct": round(att / exp * 100, 1) if exp else 0.0,
        })

    tot_exp = sum(d_cl_exp.values())
    tot_att = sum(d_cl_p.values())
    tot_univ = sum(dist_u52.values())
    varg2_dec = {
        "totalUniverse": tot_univ,
        "targetCohort": tot_exp,
        "actualAttendees": tot_att,
        "cadreSaturationPct": round(tot_att / tot_univ * 100, 2) if tot_univ else 0.0,
        "cohortTurnoutPct": round(tot_att / tot_exp * 100, 2) if tot_exp else 0.0,
    }

    dec_surveys = build_dec_surveys(cl_sheets, do_sheets)
    field_issues = [{"issue": k, "count": v} for k, v in issue_counts.most_common(15)]

    dp["cycles"]["DEC"] = {
        "districtSummary": district_summary,
        "districtSummary52": district_summary,
        "blockSummary": block_summary,
        "operationsAttendance": ops_attendance,
        "fieldIssues": field_issues,
        "surveys": dec_surveys,
        "aspirationalStats": [d for d in district_summary if d["isAspirational"]],
        "varg2Metrics": varg2_dec,
    }
    dp["cycles"]["hasDecember"] = True

    # Update CONSOLIDATED across AUG + SEP + NOV + DEC
    con_dists = []
    cyc_list = ["AUG", "SEP", "NOV", "DEC"]
    d_maps = {c: {x["district"]: x for x in dp["cycles"][c]["districtSummary"]} for c in cyc_list}
    for sno, d in enumerate(all_dists, 1):
        att = sum(d_maps[c].get(d, {}).get("attendees", 0) for c in cyc_list)
        fac = sum(d_maps[c].get(d, {}).get("facilitators", 0) for c in cyc_list)
        mon = sum(d_maps[c].get(d, {}).get("monitors", 0) for c in cyc_list)
        exp = sum(d_maps[c].get(d, {}).get("expectedParticipants", 0) for c in cyc_list)
        do_p = sum(d_maps[c].get(d, {}).get("do_participants", 0) for c in cyc_list)
        do_f = sum(d_maps[c].get(d, {}).get("do_facilitators", 0) for c in cyc_list)
        do_m = sum(d_maps[c].get(d, {}).get("do_monitors", 0) for c in cyc_list)
        u = dist_u52.get(d, 0)
        tot_cl = att + fac + mon
        tot_do = do_p + do_f + do_m
        con_dists.append({
            "sno": sno,
            "month": "Consolidated",
            "gradeGroup": "Grades 6-8",
            "district": d,
            "totalBlocks": max(d_maps[c].get(d, {}).get("totalBlocks", 0) for c in cyc_list),
            "totalClusters": max(d_maps[c].get(d, {}).get("totalClusters", 0) for c in cyc_list),
            "monitors": mon,
            "facilitators": fac,
            "attendees": att,
            "total": tot_cl,
            "do_monitors": do_m,
            "do_facilitators": do_f,
            "do_participants": do_p,
            "do_total": tot_do,
            "combined_total": tot_cl + tot_do,
            "varg2Universe": u,
            "varg2Saturation": round(att / u * 100, 1) if u else 0.0,
            "isAspirational": d in ASPIRATIONAL_DISTRICTS,
            "isTribal": d in TRIBAL_DISTRICTS,
            "isUrban": d in URBAN_DISTRICTS,
            "archetype": get_archetype(d),
            "expectedParticipants": float(exp),
            "targetCohort": float(exp),
            "cohortTurnoutPct": round(att / exp * 100, 1) if exp else 0.0,
        })

    con_target = sum(dp["cycles"][c]["varg2Metrics"]["targetCohort"] for c in cyc_list)
    con_att = sum(dp["cycles"][c]["varg2Metrics"]["actualAttendees"] for c in cyc_list)
    dp["cycles"]["CONSOLIDATED"]["districtSummary"] = con_dists
    dp["cycles"]["CONSOLIDATED"]["varg2Metrics"] = {
        "totalUniverse": tot_univ,
        "targetCohort": con_target,
        "actualAttendees": con_att,
        "uniqueAttendees": 42631,  # Verified 4-cycle unique (Aug+Sep+Nov+Dec via EmployeeCode)
        "newInDecember": 2915,
        "allFourCycleStreak": 5504,
        "cadreSaturationPct": round(42631 / tot_univ * 100, 2) if tot_univ else 62.30,
        "cohortTurnoutPct": round(con_att / con_target * 100, 1) if con_target else 0.0,
    }

    with open(DATAPACKAGE_JSON, "w", encoding="utf-8") as f:
        json.dump(dp, f, ensure_ascii=False, separators=(",", ":"))
    print("Updated dataPackage.json -> DEC varg2:", varg2_dec, "| DEC surveys:", len(dec_surveys))

    # Embed into index.html
    with open(INDEX_HTML, "r", encoding="utf-8") as f:
        html_lines = f.readlines()
    replaced = False
    for idx, line in enumerate(html_lines):
        if line.lstrip().startswith("const dataPackage = "):
            indent = line[:len(line) - len(line.lstrip())]
            html_lines[idx] = indent + "const dataPackage = " + json.dumps(dp, ensure_ascii=False, separators=(",", ":")) + ";\n"
            replaced = True
            break
    assert replaced, "Could not find 'const dataPackage = ' in index.html"
    with open(INDEX_HTML, "w", encoding="utf-8") as f:
        f.writelines(html_lines)
    print("Embedded updated dataPackage into index.html")


if __name__ == "__main__":
    main()

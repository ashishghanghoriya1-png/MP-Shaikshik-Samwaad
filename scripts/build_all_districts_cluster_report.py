# -*- coding: utf-8 -*-
"""
scripts/build_all_districts_cluster_report.py
=============================================
Generates the customized Cluster-Wise List for ALL Districts (Aug, Sep, Nov 2026 + 3-Cycle Unique)
without recommendations, with two separate DO columns per cycle:
  1. DO Participated*  (matched to cluster via all-cycle CLSS EmployeeCode lookup; exact district total from DO sheet)
  2. DO Participated Who Facilitated CLSS (do_fac / fac)
Footnote:
  * प्रत्येक जनशिक्षा केंद्र से जिला उन्मुखीकरण में दो सहजकर्ता अपेक्षित हैं।

Outputs:
  1. All_Districts_Cluster_Wise_Nov_2026_Report.xlsx
  2. PDF_Reports/All_Districts_Cluster_Wise_List_Aug_Sep_Nov_2026.pdf
"""

import os
import argparse
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from collections import defaultdict
from playwright.sync_api import sync_playwright
import pymupdf

WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CLSS_FILES = {
    "AUG": os.path.join(WORKSPACE, "SS_ResponseDetail_Cluster Level_Grades 6-8_August.xlsx"),
    "SEP": os.path.join(WORKSPACE, "September_2026_Raw_Data", "SS_ResponseDetail_Cluster Level_Grades 6-8_September.xlsx"),
    "NOV": os.path.join(WORKSPACE, "November Raw Data", "SS_ResponseDetail_Cluster Level_Grades 6-8_November.xlsx"),
    "DEC": os.path.join(WORKSPACE, "December Raw Data", "SS_ResponseDetail_Cluster_Level_Grades_6-8_December.xlsx"),
}

DO_FILES = {
    "AUG": os.path.join(WORKSPACE, "SS_ResponseDetail_District Level_Grades 6-8_August.xlsx"),
    "SEP": os.path.join(WORKSPACE, "September_2026_Raw_Data", "SS_ResponseDetail_District Level_Grades 6-8_September.xlsx"),
    "NOV": os.path.join(WORKSPACE, "November Raw Data", "SS_ResponseDetail_District Level_Grades 6-8_November.xlsx"),
    "DEC": os.path.join(WORKSPACE, "December Raw Data", "SS_ResponseDetail_District_Level_Grades_6-8_December.xlsx"),
}
AUG_DO_EXTRA = os.path.join(WORKSPACE, "data", "DataAnalysis_DO_CLSS_Aug.xlsx")
AUG_NA_DISTRICTS = {"DEWAS", "SEHORE"}
DO_FOOTNOTE = "* प्रत्येक जनशिक्षा केंद्र से जिला उन्मुखीकरण में दो सहजकर्ता अपेक्षित हैं।"


def norm_code(v):
    if v is None:
        return ""
    s = str(v).strip()
    return s[:-2] if s.endswith(".0") else s


def norm_name(v):
    return " ".join(str(v or "").strip().split()).upper()


XLSX_OUT = os.path.join(WORKSPACE, "All_Districts_Cluster_Wise_Nov_2026_Report.xlsx")
HTML_OUT = os.path.join(WORKSPACE, "scratch", "all_districts_cluster_list.html")
PDF_OUT = os.path.join(WORKSPACE, "PDF_Reports", "All_Districts_Cluster_Wise_List_Aug_Sep_Nov_2026.pdf")


def build_emp_cluster_lookup():
    """
    Build (emp_code -> (dist, cluster_code)) and per-cycle preferred lookup across Aug/Sep/Nov CLSS.
    Priority for a given cycle:
      1. Same-cycle Facilitator
      2. Same-cycle Participants / Monitor
      3. Any-cycle Facilitator
      4. Any-cycle Participants / Monitor
    """
    any_fac = {}
    any_other = {}
    cyc_fac = {"AUG": {}, "SEP": {}, "NOV": {}}
    cyc_other = {"AUG": {}, "SEP": {}, "NOV": {}}

    for cyc in ["AUG", "SEP", "NOV"]:
        wb = openpyxl.load_workbook(CLSS_FILES[cyc], read_only=True, data_only=True)
        for sh in ["Participants", "Monitor", "Facilitator"]:
            if sh not in wb.sheetnames:
                continue
            ws = wb[sh]
            rows = ws.iter_rows(values_only=True)
            h = next(rows, None)
            if not h or "EmployeeCode" not in h or "ClusterCode" not in h:
                continue
            ei, ci, di = h.index("EmployeeCode"), h.index("ClusterCode"), h.index("DistrictName")
            for r in rows:
                if not r[ei] or not r[ci]:
                    continue
                emp = str(r[ei]).strip().upper()
                dist = norm_name(r[di])
                cc = norm_code(r[ci])
                if not cc:
                    continue
                if sh == "Facilitator":
                    cyc_fac[cyc][emp] = (dist, cc)
                    any_fac[emp] = (dist, cc)
                else:
                    cyc_other[cyc][emp] = (dist, cc)
                    any_other[emp] = (dist, cc)
        wb.close()

    return cyc_fac, cyc_other, any_fac, any_other


def load_do_data(cyc, emp_lookup):
    """
    Returns:
      do_all_codes: set of all DO EmployeeCodes (Participants + Facilitator + Monitor) for matching CLSS facilitators
      do_part_cluster: dict[cluster_code -> count of DO Participants mapped to that cluster]
      do_part_dist: dict[dist -> count of unique DO Participants in that district]
    """
    cyc_fac, cyc_other, any_fac, any_other = emp_lookup
    do_all_codes = set()
    do_part_cluster = defaultdict(int)
    do_part_dist_seen = defaultdict(set)

    def resolve_cluster(emp, dist):
        for src in (cyc_fac.get(cyc, {}), cyc_other.get(cyc, {}), any_fac, any_other):
            if emp in src:
                d_m, cc_m = src[emp]
                if d_m == dist or not dist:
                    return cc_m
        # fallback without strict district match if district spelling differed
        for src in (cyc_fac.get(cyc, {}), cyc_other.get(cyc, {}), any_fac, any_other):
            if emp in src:
                return src[emp][1]
        return None

    def process_wb(path, only_districts=None):
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        for sh in ["Participants", "Facilitator", "Monitor"]:
            if sh not in wb.sheetnames:
                continue
            ws = wb[sh]
            rows = ws.iter_rows(values_only=True)
            h = next(rows, None)
            if not h or "EmployeeCode" not in h:
                continue
            ei = h.index("EmployeeCode")
            di = h.index("DistrictName") if "DistrictName" in h else None
            for r in rows:
                if not r[ei]:
                    continue
                dist = norm_name(r[di]) if di is not None else ""
                if only_districts is not None and dist not in only_districts:
                    continue
                emp = str(r[ei]).strip().upper()
                do_all_codes.add(emp)
                if sh == "Participants" and dist:
                    if emp not in do_part_dist_seen[dist]:
                        do_part_dist_seen[dist].add(emp)
                        cc = resolve_cluster(emp, dist)
                        if cc:
                            do_part_cluster[cc] += 1
        wb.close()

    process_wb(DO_FILES[cyc])
    if cyc == "AUG" and os.path.exists(AUG_DO_EXTRA):
        process_wb(AUG_DO_EXTRA, only_districts={"ANUPPUR", "KHANDWA"})

    do_part_dist = {d: len(s) for d, s in do_part_dist_seen.items()}
    return do_all_codes, do_part_cluster, do_part_dist


def extract_all_data():
    emp_lookup = build_emp_cluster_lookup()
    clusters = {}
    cyc_stats = {
        c: {
            "exp": defaultdict(int),
            "att": defaultdict(int),
            "mon": defaultdict(int),
            "fac": defaultdict(int),
            "do_fac": defaultdict(int),
            "do_part": defaultdict(int),
        }
        for c in ["AUG", "SEP", "NOV", "DEC"]
    }
    do_part_dist_totals = {"AUG": {}, "SEP": {}, "NOV": {}, "DEC": {}}
    cluster_unique = defaultdict(set)
    block_unique = defaultdict(set)
    dist_unique = defaultdict(set)
    state_unique = set()

    ped_counts = {
        "aug_n": defaultdict(int), "q95_ok": defaultdict(int), "q96_ok": defaultdict(int), "q97_ok": defaultdict(int),
        "sep_n": defaultdict(int), "q177_ok": defaultdict(int), "q178_ok": defaultdict(int), "q179_ok": defaultdict(int),
        "nov_n": defaultdict(int), "q220_ok": defaultdict(int), "q219_ok": defaultdict(int), "q218_ok": defaultdict(int),
        "dec_n": defaultdict(int), "q10_ok": defaultdict(int), "q11_ok": defaultdict(int), "q12_ok": defaultdict(int),
    }

    for cyc in ["AUG", "SEP", "NOV", "DEC"]:
        do_codes, do_part_cluster, do_part_dist = load_do_data(cyc, emp_lookup)
        cyc_stats[cyc]["do_part"] = do_part_cluster
        do_part_dist_totals[cyc] = do_part_dist

        wb = openpyxl.load_workbook(CLSS_FILES[cyc], read_only=True, data_only=True)

        # Participants
        ws_p = wb["Participants"]
        rows_p = ws_p.iter_rows(values_only=True)
        hp = next(rows_p)
        d_i, b_i, c_i, cn_i = (
            hp.index("DistrictName"),
            hp.index("BlockName"),
            hp.index("ClusterCode"),
            hp.index("ClusterName"),
        )
        e_i = hp.index("EmployeeCode") if "EmployeeCode" in hp else None
        q95_i = hp.index("95") if cyc == "AUG" and "95" in hp else None
        q96_i = hp.index("96") if cyc == "AUG" and "96" in hp else None
        q97_i = hp.index("97") if cyc == "AUG" and "97" in hp else None
        q177_i = hp.index("177") if cyc == "SEP" and "177" in hp else None
        q178_i = hp.index("178") if cyc == "SEP" and "178" in hp else None
        q179_i = hp.index("179") if cyc == "SEP" and "179" in hp else None
        q220_i = hp.index("220") if cyc == "NOV" and "220" in hp else None
        q219_i = hp.index("219") if cyc == "NOV" and "219" in hp else None
        q218_i = hp.index("218") if cyc == "NOV" and "218" in hp else None
        q10_i = next((i for i, col in enumerate(hp) if str(col).startswith("Q10 ")), None) if cyc == "DEC" else None
        q11_i = next((i for i, col in enumerate(hp) if str(col).startswith("Q11 ")), None) if cyc == "DEC" else None
        q12_i = next((i for i, col in enumerate(hp) if str(col).startswith("Q12 ")), None) if cyc == "DEC" else None

        for r in rows_p:
            dist = norm_name(r[d_i])
            cc = norm_code(r[c_i])
            if not dist or not cc:
                continue
            blk = norm_name(r[b_i])
            cname = str(r[cn_i] or "").strip()
            clusters[cc] = {"code": cc, "name": cname, "block": blk, "district": dist}

            if cyc == "AUG" and dist in AUG_NA_DISTRICTS:
                continue

            cyc_stats[cyc]["att"][cc] += 1
            if e_i is not None and r[e_i]:
                emp = str(r[e_i]).strip().upper()
                cluster_unique[cc].add(emp)
                block_unique[(dist, blk)].add(emp)
                dist_unique[dist].add(emp)
                state_unique.add(emp)

            if cyc == "AUG":
                ped_counts["aug_n"][cc] += 1
                if q95_i is not None and "बच्चों को अधिक से अधिक गत" in str(r[q95_i] or ""):
                    ped_counts["q95_ok"][cc] += 1
                if q96_i is not None and "उसकी गलतियों को सीखने का" in str(r[q96_i] or ""):
                    ped_counts["q96_ok"][cc] += 1
                if q97_i is not None and "बच्चों को कक्षा की वास्तव" in str(r[q97_i] or ""):
                    ped_counts["q97_ok"][cc] += 1
            elif cyc == "SEP":
                ped_counts["sep_n"][cc] += 1
                if q177_i is not None and "अनुभव कराना → चिंतन/प्रश्" in str(r[q177_i] or ""):
                    ped_counts["q177_ok"][cc] += 1
                if q178_i is not None and "विद्यार्थियों के अनुभवों" in str(r[q178_i] or ""):
                    ped_counts["q178_ok"][cc] += 1
                if q179_i is not None and "विद्यार्थियों के अनुभव और" in str(r[q179_i] or ""):
                    ped_counts["q179_ok"][cc] += 1
            elif cyc == "NOV":
                ped_counts["nov_n"][cc] += 1
                if q220_i is not None and "वीडियो से पहले पूर्व अनुभ" in str(r[q220_i] or ""):
                    ped_counts["q220_ok"][cc] += 1
                if q219_i is not None and "विषय से जुड़ी व्याख्या तो मिलेगी" in str(r[q219_i] or ""):
                    ped_counts["q219_ok"][cc] += 1
                if q218_i is not None and "पाठयोजना मे लिखी जानकारी" in str(r[q218_i] or ""):
                    ped_counts["q218_ok"][cc] += 1
            elif cyc == "DEC":
                ped_counts["dec_n"][cc] += 1
                if q10_i is not None and "समूह के कुछ ही विद्यार्थियों द्वारा पूरी गतिविधि को पूरा करना" in str(r[q10_i] or ""):
                    ped_counts["q10_ok"][cc] += 1
                if q11_i is not None and "व्यक्तिगत प्रतिस्पर्धा की भावना" in str(r[q11_i] or ""):
                    ped_counts["q11_ok"][cc] += 1
                if q12_i is not None and "विद्यार्थियों को सोचने, विचार साझा करने, और मिलकर समाधान खोजने के अवसर देना" in str(r[q12_i] or ""):
                    ped_counts["q12_ok"][cc] += 1

        # Facilitator
        ws_f = wb["Facilitator"]
        rows_f = ws_f.iter_rows(values_only=True)
        hf = next(rows_f)
        fd_i, fb_i, fc_i, fcn_i = (
            hf.index("DistrictName"),
            hf.index("BlockName"),
            hf.index("ClusterCode"),
            hf.index("ClusterName"),
        )
        fe_i = hf.index("EmployeeCode") if "EmployeeCode" in hf else None
        q72_i = hf.index("72") if "72" in hf else next((i for i, col in enumerate(hf) if str(col).startswith("Q6 ")), None)
        q4_do_i = next((i for i, col in enumerate(hf) if str(col).startswith("Q4 ")), None) if cyc == "DEC" else None
        for r in rows_f:
            dist = norm_name(r[fd_i])
            cc = norm_code(r[fc_i])
            if not dist or not cc:
                continue
            blk = norm_name(r[fb_i])
            if cc not in clusters:
                clusters[cc] = {"code": cc, "name": str(r[fcn_i] or "").strip(), "block": blk, "district": dist}
            if cyc == "AUG" and dist in AUG_NA_DISTRICTS:
                continue
            cyc_stats[cyc]["fac"][cc] += 1
            if fe_i is not None and r[fe_i] and str(r[fe_i]).strip().upper() in do_codes:
                cyc_stats[cyc]["do_fac"][cc] += 1
            elif q4_do_i is not None and str(r[q4_do_i] or "").strip() == "हाँ":
                cyc_stats[cyc]["do_fac"][cc] += 1
            if q72_i is not None and r[q72_i] is not None:
                try:
                    cyc_stats[cyc]["exp"][cc] += int(round(float(str(r[q72_i]).strip().replace(",", ""))))
                except Exception:
                    pass

        # Monitor
        ws_m = wb["Monitor"]
        rows_m = ws_m.iter_rows(values_only=True)
        hm = next(rows_m)
        md_i, mb_i, mc_i, mcn_i = (
            hm.index("DistrictName"),
            hm.index("BlockName"),
            hm.index("ClusterCode"),
            hm.index("ClusterName"),
        )
        for r in rows_m:
            dist = norm_name(r[md_i])
            cc = norm_code(r[mc_i])
            if not dist or not cc:
                continue
            if cc not in clusters:
                clusters[cc] = {"code": cc, "name": str(r[mcn_i] or "").strip(), "block": norm_name(r[mb_i]), "district": dist}
            if cyc == "AUG" and dist in AUG_NA_DISTRICTS:
                continue
            cyc_stats[cyc]["mon"][cc] += 1

        wb.close()

    records = []
    for cc, meta in clusters.items():
        aug_n = ped_counts["aug_n"][cc]
        sep_n = ped_counts["sep_n"][cc]
        nov_n = ped_counts["nov_n"][cc]
        aug_ok = ped_counts["q95_ok"][cc] + ped_counts["q96_ok"][cc] + ped_counts["q97_ok"][cc]
        sep_ok = ped_counts["q177_ok"][cc] + ped_counts["q178_ok"][cc] + ped_counts["q179_ok"][cc]
        nov_ok = ped_counts["q220_ok"][cc] + ped_counts["q219_ok"][cc] + ped_counts["q218_ok"][cc]
        dec_n = ped_counts["dec_n"][cc]
        dec_ok = ped_counts["q10_ok"][cc] + ped_counts["q11_ok"][cc] + ped_counts["q12_ok"][cc]

        aug_ped_avg = round(aug_ok / (3 * aug_n) * 100, 1) if aug_n > 0 else None
        sep_ped_avg = round(sep_ok / (3 * sep_n) * 100, 1) if sep_n > 0 else None
        nov_ped_avg = round(nov_ok / (3 * nov_n) * 100, 1) if nov_n > 0 else None
        dec_ped_avg = round(dec_ok / (3 * dec_n) * 100, 1) if dec_n > 0 else None

        q220_pct = round(ped_counts["q220_ok"][cc] / nov_n * 100, 1) if nov_n > 0 else None
        q219_pct = round(ped_counts["q219_ok"][cc] / nov_n * 100, 1) if nov_n > 0 else None
        q218_pct = round(ped_counts["q218_ok"][cc] / nov_n * 100, 1) if nov_n > 0 else None

        records.append({
            "district": meta["district"],
            "block": meta["block"],
            "code": cc,
            "name": meta["name"],
            "aug_exp": cyc_stats["AUG"]["exp"][cc],
            "aug_att": cyc_stats["AUG"]["att"][cc],
            "aug_mon": cyc_stats["AUG"]["mon"][cc],
            "sep_exp": cyc_stats["SEP"]["exp"][cc],
            "sep_att": cyc_stats["SEP"]["att"][cc],
            "sep_mon": cyc_stats["SEP"]["mon"][cc],
            "nov_exp": cyc_stats["NOV"]["exp"][cc],
            "nov_att": cyc_stats["NOV"]["att"][cc],
            "nov_mon": cyc_stats["NOV"]["mon"][cc],
            "dec_exp": cyc_stats["DEC"]["exp"][cc],
            "dec_att": cyc_stats["DEC"]["att"][cc],
            "dec_mon": cyc_stats["DEC"]["mon"][cc],
            "unique": len(cluster_unique[cc]),
            "aug_fac": cyc_stats["AUG"]["fac"][cc],
            "aug_dofac": cyc_stats["AUG"]["do_fac"][cc],
            "aug_dopart": 0 if meta["district"] in AUG_NA_DISTRICTS else cyc_stats["AUG"]["do_part"][cc],
            "sep_fac": cyc_stats["SEP"]["fac"][cc],
            "sep_dofac": cyc_stats["SEP"]["do_fac"][cc],
            "sep_dopart": cyc_stats["SEP"]["do_part"][cc],
            "nov_fac": cyc_stats["NOV"]["fac"][cc],
            "nov_dofac": cyc_stats["NOV"]["do_fac"][cc],
            "nov_dopart": cyc_stats["NOV"]["do_part"][cc],
            "dec_fac": cyc_stats["DEC"]["fac"][cc],
            "dec_dofac": cyc_stats["DEC"]["do_fac"][cc],
            "dec_dopart": cyc_stats["DEC"]["do_part"][cc],
            "aug_n": aug_n, "aug_ok": aug_ok, "aug_ped_avg": aug_ped_avg,
            "sep_n": sep_n, "sep_ok": sep_ok, "sep_ped_avg": sep_ped_avg,
            "nov_n": nov_n, "nov_ok": nov_ok, "nov_ped_avg": nov_ped_avg,
            "dec_n": dec_n, "dec_ok": dec_ok, "dec_ped_avg": dec_ped_avg,
            "q10_ok": ped_counts["q10_ok"][cc],
            "q11_ok": ped_counts["q11_ok"][cc],
            "q12_ok": ped_counts["q12_ok"][cc],
            "q220_ok": ped_counts["q220_ok"][cc],
            "q219_ok": ped_counts["q219_ok"][cc],
            "q218_ok": ped_counts["q218_ok"][cc],
            "q220_pct": q220_pct,
            "q219_pct": q219_pct,
            "q218_pct": q218_pct,
        })

    records.sort(key=lambda x: (x["district"], x["block"], x["name"]))
    return records, block_unique, dist_unique, state_unique, do_part_dist_totals


def pct_str(att, exp):
    return f"{att / exp * 100:.1f}%" if exp > 0 else "0.0%"


def agg_group(rows, unique_count):
    ae = sum(x["aug_exp"] for x in rows)
    aa = sum(x["aug_att"] for x in rows)
    am = sum(x["aug_mon"] for x in rows)
    af = sum(x["aug_fac"] for x in rows)
    ad = sum(x["aug_dofac"] for x in rows)
    adp = sum(x["aug_dopart"] for x in rows)
    an = sum(x["aug_n"] for x in rows)
    aok = sum(x["aug_ok"] for x in rows)

    se = sum(x["sep_exp"] for x in rows)
    sa = sum(x["sep_att"] for x in rows)
    sm = sum(x["sep_mon"] for x in rows)
    sf = sum(x["sep_fac"] for x in rows)
    sd = sum(x["sep_dofac"] for x in rows)
    sdp = sum(x["sep_dopart"] for x in rows)
    sn = sum(x["sep_n"] for x in rows)
    sok = sum(x["sep_ok"] for x in rows)

    ne = sum(x["nov_exp"] for x in rows)
    na = sum(x["nov_att"] for x in rows)
    nm = sum(x["nov_mon"] for x in rows)
    nf = sum(x["nov_fac"] for x in rows)
    nd = sum(x["nov_dofac"] for x in rows)
    ndp = sum(x["nov_dopart"] for x in rows)
    nn = sum(x["nov_n"] for x in rows)
    nok = sum(x["nov_ok"] for x in rows)

    q220 = round(sum(x["q220_ok"] for x in rows) / nn * 100, 1) if nn else None
    q219 = round(sum(x["q219_ok"] for x in rows) / nn * 100, 1) if nn else None
    q218 = round(sum(x["q218_ok"] for x in rows) / nn * 100, 1) if nn else None

    return {
        "n_clus": len(rows),
        "ae": ae, "aa": aa, "am": am, "af": af, "ad": ad, "adp": adp, "an": an,
        "a_ped": round(aok / (3 * an) * 100, 1) if an else None,
        "se": se, "sa": sa, "sm": sm, "sf": sf, "sd": sd, "sdp": sdp, "sn": sn,
        "s_ped": round(sok / (3 * sn) * 100, 1) if sn else None,
        "ne": ne, "na": na, "nm": nm, "nf": nf, "nd": nd, "ndp": ndp, "nn": nn,
        "n_ped": round(nok / (3 * nn) * 100, 1) if nn else None,
        "delta": na - sa,
        "unique": unique_count,
        "q220": q220, "q219": q219, "q218": q218,
    }


def write_excel(records, block_unique, dist_unique, state_unique, do_part_dist_totals):
    wb = openpyxl.Workbook()

    hdr_fill = PatternFill("solid", fgColor="134791")
    tot_fill = PatternFill("solid", fgColor="DBEAFE")
    note_fill = PatternFill("solid", fgColor="FEF9C3")
    green_fill = PatternFill("solid", fgColor="DCFCE7")
    amber_fill = PatternFill("solid", fgColor="FEF3C7")
    hdr_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    bold_font = Font(name="Calibri", size=10, bold=True, color="0F172A")
    reg_font = Font(name="Calibri", size=10, color="0F172A")
    green_font = Font(name="Calibri", size=10, bold=True, color="166534")
    amber_font = Font(name="Calibri", size=10, bold=True, color="92400E")
    note_font = Font(name="Calibri", size=10, bold=True, color="713F12")
    thin = Side(border_style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # Sheet 1: District Summary
    ws1 = wb.active
    ws1.title = "District_Summary"
    s1_headers = [
        "District", "Blocks", "Clusters",
        "Aug Q72", "Aug Att", "Aug %", "Aug Mon", "Aug Pedagogy Avg % (Q95-97)", "Aug DO प्रतिभागी*", "Aug DO प्रतिभागी जो CLSS में सहजकर्ता थे",
        "Sep Q72", "Sep Att", "Sep %", "Sep Mon", "Sep Pedagogy Avg % (Q177-179)", "Sep DO प्रतिभागी*", "Sep DO प्रतिभागी जो CLSS में सहजकर्ता थे",
        "Nov Q72", "Nov Att", "Nov %", "Nov Mon", "Nov Pedagogy Avg % (Q218-220)", "Nov DO प्रतिभागी*", "Nov DO प्रतिभागी जो CLSS में सहजकर्ता थे",
        "Nov vs Sep Δ", "3-Cycle Unique",
        "Nov Q220 Video Pausing (%)", "Nov Q219 AI Prompt Task (%)", "Nov Q218 AI Plan Check (%)",
    ]
    ws1.append(s1_headers)
    for ci in range(1, len(s1_headers) + 1):
        c = ws1.cell(1, ci)
        c.fill = hdr_fill
        c.font = hdr_font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border
    ws1.row_dimensions[1].height = 30

    districts = sorted(set(r["district"] for r in records))
    r_idx = 2
    aug_dist_dp_sum = 0
    sep_dist_dp_sum = 0
    nov_dist_dp_sum = 0
    aug_active_clus = 0

    for dist in districts:
        d_rows = [r for r in records if r["district"] == dist]
        n_blks = len(set(r["block"] for r in d_rows))
        g = agg_group(d_rows, len(dist_unique[dist]))
        is_aug_na = dist in AUG_NA_DISTRICTS

        d_aug_dp = do_part_dist_totals["AUG"].get(dist, 0)
        d_sep_dp = do_part_dist_totals["SEP"].get(dist, 0)
        d_nov_dp = do_part_dist_totals["NOV"].get(dist, 0)
        if not is_aug_na:
            aug_dist_dp_sum += d_aug_dp
            aug_active_clus += g["n_clus"]
        sep_dist_dp_sum += d_sep_dp
        nov_dist_dp_sum += d_nov_dp

        aug_cells = ["NA"] * 7 if is_aug_na else [
            g["ae"], g["aa"], round(g["aa"] / g["ae"] * 100, 1) if g["ae"] else 0.0, g["am"],
            g["a_ped"] if g["a_ped"] is not None else "-",
            d_aug_dp,
            g["ad"],
        ]
        vals = [
            dist, n_blks, len(d_rows),
            *aug_cells,
            g["se"], g["sa"], round(g["sa"] / g["se"] * 100, 1) if g["se"] else 0.0, g["sm"],
            g["s_ped"] if g["s_ped"] is not None else "-",
            d_sep_dp,
            g["sd"],
            g["ne"], g["na"], round(g["na"] / g["ne"] * 100, 1) if g["ne"] else 0.0, g["nm"],
            g["n_ped"] if g["n_ped"] is not None else "-",
            d_nov_dp,
            g["nd"],
            g["delta"], g["unique"],
            g["q220"] if g["q220"] is not None else "-",
            g["q219"] if g["q219"] is not None else "-",
            g["q218"] if g["q218"] is not None else "-",
        ]
        for ci, v in enumerate(vals, 1):
            cell = ws1.cell(r_idx, ci, v)
            cell.font = reg_font
            cell.border = border
            cell.alignment = Alignment(horizontal="left" if ci == 1 else "center", vertical="center")
            if ci in (9, 10, 16, 17, 23, 24) and v != "NA" and isinstance(v, (int, float)):
                if v == 2 * g["n_clus"]:
                    cell.fill = green_fill
                    cell.font = green_font
                else:
                    cell.fill = amber_fill
                    cell.font = amber_font
        r_idx += 1

    sg = agg_group(records, len(state_unique))
    sg["aug_dp_state"] = aug_dist_dp_sum
    sg["sep_dp_state"] = sep_dist_dp_sum
    sg["nov_dp_state"] = nov_dist_dp_sum
    sg["aug_target_dp"] = 2 * aug_active_clus
    sg["sep_target_dp"] = 2 * len(records)
    sg["nov_target_dp"] = 2 * len(records)

    n_all_blks = len(set((r["district"], r["block"]) for r in records))
    st_vals = [
        "MADHYA PRADESH TOTAL", n_all_blks, len(records),
        sg["ae"], sg["aa"], round(sg["aa"] / sg["ae"] * 100, 1) if sg["ae"] else 0.0, sg["am"],
        sg["a_ped"] if sg["a_ped"] is not None else "-", sg["aug_dp_state"], sg["ad"],
        sg["se"], sg["sa"], round(sg["sa"] / sg["se"] * 100, 1) if sg["se"] else 0.0, sg["sm"],
        sg["s_ped"] if sg["s_ped"] is not None else "-", sg["sep_dp_state"], sg["sd"],
        sg["ne"], sg["na"], round(sg["na"] / sg["ne"] * 100, 1) if sg["ne"] else 0.0, sg["nm"],
        sg["n_ped"] if sg["n_ped"] is not None else "-", sg["nov_dp_state"], sg["nd"],
        sg["delta"], sg["unique"],
        sg["q220"] if sg["q220"] is not None else "-",
        sg["q219"] if sg["q219"] is not None else "-",
        sg["q218"] if sg["q218"] is not None else "-",
    ]
    for ci, v in enumerate(st_vals, 1):
        cell = ws1.cell(r_idx, ci, v)
        cell.font = bold_font
        cell.fill = tot_fill
        cell.border = border
        cell.alignment = Alignment(horizontal="left" if ci == 1 else "center", vertical="center")

    # Footnote row in Sheet 1
    note_r1 = r_idx + 2
    ws1.cell(note_r1, 1, DO_FOOTNOTE).font = note_font
    ws1.cell(note_r1, 1).fill = note_fill

    ws1.freeze_panes = "B2"
    ws1.auto_filter.ref = f"A1:{get_column_letter(len(s1_headers))}{r_idx - 1}"
    for ci in range(1, len(s1_headers) + 1):
        ws1.column_dimensions[get_column_letter(ci)].width = 22 if ci == 1 else 14

    # Sheet 2: Cluster-Wise Detail
    ws2 = wb.create_sheet("Cluster_Wise_Detail")
    s2_headers = [
        "District", "Block", "Cluster Code", "Cluster Name",
        "Aug Q72", "Aug Att", "Aug %", "Aug Mon", "Aug Pedagogy Avg % (Q95-97)", "Aug DO प्रतिभागी*", "Aug DO प्रतिभागी जो CLSS में सहजकर्ता थे",
        "Sep Q72", "Sep Att", "Sep %", "Sep Mon", "Sep Pedagogy Avg % (Q177-179)", "Sep DO प्रतिभागी*", "Sep DO प्रतिभागी जो CLSS में सहजकर्ता थे",
        "Nov Q72", "Nov Att", "Nov %", "Nov Mon", "Nov Pedagogy Avg % (Q218-220)", "Nov DO प्रतिभागी*", "Nov DO प्रतिभागी जो CLSS में सहजकर्ता थे",
        "Nov vs Sep Δ", "3-Cycle Unique",
        "Nov Q220 Video Pausing (%)", "Nov Q219 AI Prompt Task (%)", "Nov Q218 AI Plan Check (%)",
    ]
    ws2.append(s2_headers)
    for ci in range(1, len(s2_headers) + 1):
        c = ws2.cell(1, ci)
        c.fill = hdr_fill
        c.font = hdr_font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border
    ws2.row_dimensions[1].height = 30

    row_idx = 2
    for dist in districts:
        d_rows = [r for r in records if r["district"] == dist]
        blocks = sorted(set(r["block"] for r in d_rows))
        for blk in blocks:
            blk_rows = [r for r in d_rows if r["block"] == blk]
            for r in blk_rows:
                aug_cells = ["NA"] * 7 if dist in AUG_NA_DISTRICTS else [
                    r["aug_exp"], r["aug_att"], round(r["aug_att"] / r["aug_exp"] * 100, 1) if r["aug_exp"] else 0.0, r["aug_mon"],
                    r["aug_ped_avg"] if r["aug_ped_avg"] is not None else "-",
                    r["aug_dopart"],
                    r["aug_dofac"],
                ]
                vals = [
                    r["district"], r["block"], r["code"], r["name"],
                    *aug_cells,
                    r["sep_exp"], r["sep_att"], round(r["sep_att"] / r["sep_exp"] * 100, 1) if r["sep_exp"] else 0.0, r["sep_mon"],
                    r["sep_ped_avg"] if r["sep_ped_avg"] is not None else "-",
                    r["sep_dopart"],
                    r["sep_dofac"],
                    r["nov_exp"], r["nov_att"], round(r["nov_att"] / r["nov_exp"] * 100, 1) if r["nov_exp"] else 0.0, r["nov_mon"],
                    r["nov_ped_avg"] if r["nov_ped_avg"] is not None else "-",
                    r["nov_dopart"],
                    r["nov_dofac"],
                    r["nov_att"] - r["sep_att"], r["unique"],
                    r["q220_pct"] if r["q220_pct"] is not None else "-",
                    r["q219_pct"] if r["q219_pct"] is not None else "-",
                    r["q218_pct"] if r["q218_pct"] is not None else "-",
                ]
                for ci, v in enumerate(vals, 1):
                    cell = ws2.cell(row_idx, ci, v)
                    cell.font = reg_font
                    cell.border = border
                    cell.alignment = Alignment(horizontal="left" if ci in (1, 2, 4) else "center", vertical="center")
                    if ci in (10, 11, 17, 18, 24, 25) and v != "NA" and isinstance(v, (int, float)):
                        if v == 2:
                            cell.fill = green_fill
                            cell.font = green_font
                        else:
                            cell.fill = amber_fill
                            cell.font = amber_font
                row_idx += 1

    ws2.cell(row_idx + 1, 1, DO_FOOTNOTE).font = note_font
    ws2.cell(row_idx + 1, 1).fill = note_fill

    ws2.freeze_panes = "E2"
    ws2.auto_filter.ref = f"A1:{get_column_letter(len(s2_headers))}{row_idx - 1}"
    widths = {1: 18, 2: 18, 3: 15, 4: 38}
    for ci in range(1, len(s2_headers) + 1):
        ws2.column_dimensions[get_column_letter(ci)].width = widths.get(ci, 14)

    wb.save(XLSX_OUT)
    print(f"Saved Excel -> {XLSX_OUT}")
    return sg, len(districts), n_all_blks


def write_pdf(records, block_unique, dist_unique, state_unique, sg, n_dists, n_blks, do_part_dist_totals):
    rows_html = []
    districts = sorted(set(r["district"] for r in records))
    for dist in districts:
        d_rows = [r for r in records if r["district"] == dist]
        blocks = sorted(set(r["block"] for r in d_rows))
        rows_html.append(f'<tr class="dist-hdr"><td colspan="23">जिला: {dist} ({len(d_rows)} संकुल • {len(blocks)} विकासखंड)</td></tr>')
        for blk in blocks:
            blk_rows = [r for r in d_rows if r["block"] == blk]
            rows_html.append(f'<tr class="blk-hdr"><td colspan="23">विकासखंड: {blk} ({len(blk_rows)} संकुल)</td></tr>')
            for idx, r in enumerate(blk_rows, 1):
                d_att = r["nov_att"] - r["sep_att"]
                d_col = "#059669" if d_att > 0 else ("#dc2626" if d_att < 0 else "#475569")
                d_str = f"{'+' if d_att > 0 else ''}{d_att}"
                aug_p = f"{r['aug_ped_avg']}%" if r["aug_ped_avg"] is not None else "—"
                sep_p = f"{r['sep_ped_avg']}%" if r["sep_ped_avg"] is not None else "—"
                nov_p = f"{r['nov_ped_avg']}%" if r["nov_ped_avg"] is not None else "—"
                aug_td = (
                    "<td>NA</td><td>NA</td><td>NA</td><td class='ped-col'>NA</td><td class='dop-col'>NA</td><td class='do-col'>NA</td>"
                    if dist in AUG_NA_DISTRICTS else
                    f"<td>{r['aug_exp']}</td><td>{r['aug_att']} ({pct_str(r['aug_att'], r['aug_exp'])})</td><td>{'✓ '+str(r['aug_mon']) if r['aug_mon'] else '—'}</td><td class='ped-col'>{aug_p}</td><td class='{'dop-ok' if r['aug_dopart'] == 2 else 'dop-warn'}'>{r['aug_dopart']}</td><td class='{'dop-ok' if r['aug_dofac'] == 2 else 'dop-warn'}'>{r['aug_dofac']}</td>"
                )
                rows_html.append(
                    f"<tr><td>{idx}</td><td class='mono'>{r['code']}</td><td class='left'><strong>{r['name']}</strong></td>"
                    f"{aug_td}"
                    f"<td>{r['sep_exp']}</td><td>{r['sep_att']} ({pct_str(r['sep_att'], r['sep_exp'])})</td><td>{'✓ '+str(r['sep_mon']) if r['sep_mon'] else '—'}</td><td class='ped-col'>{sep_p}</td><td class='{'dop-ok' if r['sep_dopart'] == 2 else 'dop-warn'}'>{r['sep_dopart']}</td><td class='{'dop-ok' if r['sep_dofac'] == 2 else 'dop-warn'}'>{r['sep_dofac']}</td>"
                    f"<td>{r['nov_exp']}</td><td><strong>{r['nov_att']}</strong> ({pct_str(r['nov_att'], r['nov_exp'])})</td><td>{'✓ '+str(r['nov_mon']) if r['nov_mon'] else '—'}</td><td class='ped-col ped-ok'>{nov_p}</td><td class='{'dop-ok' if r['nov_dopart'] == 2 else 'dop-warn'}'>{r['nov_dopart']}</td><td class='{'dop-ok' if r['nov_dofac'] == 2 else 'dop-warn'}'>{r['nov_dofac']}</td>"
                    f"<td style='color:{d_col};font-weight:700;'>{d_str}</td><td><strong>{r['unique']}</strong></td></tr>"
                )
            bg = agg_group(blk_rows, len(block_unique[(dist, blk)]))
            aug_blk_td = (
                "<td>NA</td><td>NA</td><td>NA</td><td>NA</td><td>NA</td><td>NA</td>"
                if dist in AUG_NA_DISTRICTS else
                f"<td>{bg['ae']}</td><td>{bg['aa']} ({pct_str(bg['aa'], bg['ae'])})</td><td>{bg['am']}</td><td>{bg['a_ped'] if bg['a_ped'] is not None else '—'}%</td><td class='{'dop-ok' if bg['adp'] == 2 * bg['n_clus'] else 'dop-warn'}'>{bg['adp']}</td><td class='{'dop-ok' if bg['ad'] == 2 * bg['n_clus'] else 'dop-warn'}'>{bg['ad']}</td>"
            )
            rows_html.append(
                f"<tr class='blk-sub'><td colspan='3' class='left'>उप-योग: {blk} ({len(blk_rows)} संकुल)</td>"
                f"{aug_blk_td}"
                f"<td>{bg['se']}</td><td>{bg['sa']} ({pct_str(bg['sa'], bg['se'])})</td><td>{bg['sm']}</td><td>{bg['s_ped'] if bg['s_ped'] is not None else '—'}%</td><td class='{'dop-ok' if bg['sdp'] == 2 * bg['n_clus'] else 'dop-warn'}'>{bg['sdp']}</td><td class='{'dop-ok' if bg['sd'] == 2 * bg['n_clus'] else 'dop-warn'}'>{bg['sd']}</td>"
                f"<td>{bg['ne']}</td><td>{bg['na']} ({pct_str(bg['na'], bg['ne'])})</td><td>{bg['nm']}</td><td>{bg['n_ped'] if bg['n_ped'] is not None else '—'}%</td><td class='{'dop-ok' if bg['ndp'] == 2 * bg['n_clus'] else 'dop-warn'}'>{bg['ndp']}</td><td class='{'dop-ok' if bg['nd'] == 2 * bg['n_clus'] else 'dop-warn'}'>{bg['nd']}</td>"
                f"<td>{'+' if bg['delta']>0 else ''}{bg['delta']}</td><td>{bg['unique']}</td></tr>"
            )
        dg = agg_group(d_rows, len(dist_unique[dist]))
        d_aug_dp = do_part_dist_totals["AUG"].get(dist, 0)
        d_sep_dp = do_part_dist_totals["SEP"].get(dist, 0)
        d_nov_dp = do_part_dist_totals["NOV"].get(dist, 0)
        aug_dist_td = (
            "<td>NA</td><td>NA</td><td>NA</td><td>NA</td><td>NA</td><td>NA</td>"
            if dist in AUG_NA_DISTRICTS else
            f"<td>{dg['ae']:,}</td><td>{dg['aa']:,} ({pct_str(dg['aa'], dg['ae'])})</td><td>{dg['am']}</td><td>{dg['a_ped'] if dg['a_ped'] is not None else '—'}%</td><td class='{'dop-ok' if d_aug_dp == 2 * dg['n_clus'] else 'dop-warn'}'>{d_aug_dp:,}</td><td class='{'dop-ok' if dg['ad'] == 2 * dg['n_clus'] else 'dop-warn'}'>{dg['ad']:,}</td>"
        )
        rows_html.append(
            f"<tr class='dist-sub'><td colspan='3' class='left'>जिला योग: {dist} ({len(d_rows)} संकुल • {len(blocks)} ब्लॉक)</td>"
            f"{aug_dist_td}"
            f"<td>{dg['se']:,}</td><td>{dg['sa']:,} ({pct_str(dg['sa'], dg['se'])})</td><td>{dg['sm']}</td><td>{dg['s_ped'] if dg['s_ped'] is not None else '—'}%</td><td class='{'dop-ok' if d_sep_dp == 2 * dg['n_clus'] else 'dop-warn'}'>{d_sep_dp:,}</td><td class='{'dop-ok' if dg['sd'] == 2 * dg['n_clus'] else 'dop-warn'}'>{dg['sd']:,}</td>"
            f"<td>{dg['ne']:,}</td><td>{dg['na']:,} ({pct_str(dg['na'], dg['ne'])})</td><td>{dg['nm']}</td><td>{dg['n_ped'] if dg['n_ped'] is not None else '—'}%</td><td class='{'dop-ok' if d_nov_dp == 2 * dg['n_clus'] else 'dop-warn'}'>{d_nov_dp:,}</td><td class='{'dop-ok' if dg['nd'] == 2 * dg['n_clus'] else 'dop-warn'}'>{dg['nd']:,}</td>"
            f"<td>{'+' if dg['delta']>0 else ''}{dg['delta']}</td><td>{dg['unique']:,}</td></tr>"
        )

    title_line = (
        f"जिलावार आंकड़े शैक्षिक संवाद : उपस्थिति, फीडबैक, अवलोकन एवं शिक्षण गुणवत्ता — {districts[0]}"
        if len(districts) == 1 else
        f"राज्यवार एवं जिलावार आंकड़े शैक्षिक संवाद : उपस्थिति, फीडबैक, अवलोकन एवं शिक्षण गुणवत्ता — सभी {n_dists} जिले"
    )
    state_tot_row = "" if len(districts) == 1 else f"""
      <tr class="state-tot">
        <td colspan="3" class="left">मध्यप्रदेश राज्य कुल योग ({n_dists} जिले • {n_blks} ब्लॉक • {len(records):,} संकुल)</td>
        <td>{sg['ae']:,}</td><td>{sg['aa']:,} ({pct_str(sg['aa'], sg['ae'])})</td><td>{sg['am']:,}</td><td>{sg['a_ped']}%</td><td>{sg['aug_dp_state']:,}</td><td>{sg['ad']:,}</td>
        <td>{sg['se']:,}</td><td>{sg['sa']:,} ({pct_str(sg['sa'], sg['se'])})</td><td>{sg['sm']:,}</td><td>{sg['s_ped']}%</td><td>{sg['sep_dp_state']:,}</td><td>{sg['sd']:,}</td>
        <td>{sg['ne']:,}</td><td>{sg['na']:,} ({pct_str(sg['na'], sg['ne'])})</td><td>{sg['nm']:,}</td><td>{sg['n_ped']}%</td><td>{sg['nov_dp_state']:,}</td><td>{sg['nd']:,}</td>
        <td>{'+' if sg['delta']>0 else ''}{sg['delta']:,}</td>
        <td>{sg['unique']:,}</td>
      </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="utf-8"/>
<style>
  @page {{ size: A4 landscape; margin: 8mm 6mm; }}
  body {{ font-family: "Nirmala UI", "Segoe UI", sans-serif; color: #0f172a; font-size: 8.5px; margin: 0; }}
  .hdr {{ background: #134791; color: #fff; padding: 9px 13px; border-radius: 6px; margin-bottom: 6px; display: flex; justify-content: space-between; align-items: center; }}
  .hdr h1 {{ font-size: 13px; margin: 0 0 2px 0; }}
  .hdr p {{ font-size: 8.8px; margin: 0; opacity: 0.9; }}
  .kpis {{ display: grid; grid-template-columns: repeat(6, 1fr); gap: 5px; margin-bottom: 6px; }}
  .kpi {{ background: #f8fafc; border: 1px solid #cbd5e1; border-top: 3px solid #134791; border-radius: 4px; padding: 4px 7px; }}
  .kpi .lbl {{ font-size: 7.4px; color: #475569; font-weight: 700; text-transform: uppercase; }}
  .kpi .val {{ font-size: 11px; font-weight: 800; color: #0f172a; margin-top: 2px; }}
  .note-bar {{ background: #fef9c3; border: 1px solid #fde047; color: #713f12; font-weight: 700; font-size: 8.2px; padding: 4px 8px; border-radius: 4px; margin-bottom: 6px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 6.5px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 2px 2.3px; text-align: center; }}
  thead th {{ background: #1e3a8a; color: #fff; font-weight: 700; font-size: 6.4px; }}
  .dist-hdr td {{ background: #0f172a; color: #fff; font-weight: 800; text-align: left; padding: 3.5px 6px; font-size: 7.5px; }}
  .blk-hdr td {{ background: #e0f2fe; color: #0c4a6e; font-weight: 800; text-align: left; padding: 3px 6px; }}
  .blk-sub td {{ background: #f1f5f9; font-weight: 800; }}
  .dist-sub td {{ background: #dbeafe; font-weight: 900; }}
  .state-tot td {{ background: #1e3a8a; color: #fff; font-weight: 900; font-size: 7.1px; }}
  .left {{ text-align: left; }}
  .mono {{ font-family: Consolas, monospace; font-size: 6.4px; color: #475569; }}
  .ped-col {{ background: #f8fafc; font-weight: 700; }}
  .dop-col {{ background: #eff6ff; color: #1d4ed8; font-weight: 700; }}
  .dop-ok {{ background: #dcfce7 !important; color: #166534 !important; font-weight: 800; }}
  .dop-warn {{ background: #fef3c7 !important; color: #92400e !important; font-weight: 700; }}
  .do-col {{ background: #faf5ff; color: #6d28d9; font-weight: 700; }}
  .ped-ok {{ color: #047857; }}
</style>
</head>
<body>
  <div class="hdr">
    <div>
      <h1>{title_line}</h1>
      <p>त्रि-चक्र संकुलवार सूची: अगस्त, सितंबर एवं नवंबर 2026 • {len(records):,} संकुल • {n_blks} विकासखंड • 3 नवंबर शिक्षण प्रश्न (Q220, Q219, Q218)</p>
    </div>
    <div style="text-align:right;font-size:8.5px;">
      <strong>स्रोत:</strong> RSKMP पोर्टल (CLSS &amp; DO)<br/>अगस्त + सितंबर + नवंबर 2026
    </div>
  </div>
  <div class="kpis">
    <div class="kpi"><div class="lbl">अगस्त (चक्र 1)</div><div class="val">{sg['aa']:,} / {sg['ae']:,} ({pct_str(sg['aa'], sg['ae'])})</div></div>
    <div class="kpi"><div class="lbl">सितंबर (चक्र 2)</div><div class="val">{sg['sa']:,} / {sg['se']:,} ({pct_str(sg['sa'], sg['se'])})</div></div>
    <div class="kpi"><div class="lbl">नवंबर (चक्र 3)</div><div class="val">{sg['na']:,} / {sg['ne']:,} ({pct_str(sg['na'], sg['ne'])})</div></div>
    <div class="kpi"><div class="lbl">3-चक्र कुल यूनिक शिक्षक</div><div class="val">{sg['unique']:,} शिक्षक</div></div>
    <div class="kpi"><div class="lbl">नवंबर सहजकर्ता व अवलोकन</div><div class="val">{sg['nf']:,} Fac ({sg['nd']:,} DO) · {sg['nm']:,} Mon</div></div>
    <div class="kpi"><div class="lbl">शिक्षण औसत (Aug / Sep / Nov)</div><div class="val">{sg['a_ped']}% / {sg['s_ped']}% / {sg['n_ped']}%</div></div>
  </div>
  <div class="note-bar">{DO_FOOTNOTE}</div>
  <table>
    <thead>
      <tr>
        <th rowspan="2">#</th><th rowspan="2">संकुल कोड</th><th rowspan="2">संकुल का नाम</th>
        <th colspan="6">अगस्त 2026</th>
        <th colspan="6">सितंबर 2026</th>
        <th colspan="6">नवंबर 2026</th>
        <th rowspan="2">नवं-सित Δ</th>
        <th rowspan="2">3-चक्र यूनिक</th>
      </tr>
      <tr>
        <th>लक्ष्य</th><th>उपस्थिति (%)</th><th>अवलोकन</th><th>शिक्षण स्कोर (%)</th><th>DO प्रतिभागी*</th><th>DO प्रतिभागी जो CLSS में सहजकर्ता थे</th>
        <th>लक्ष्य</th><th>उपस्थिति (%)</th><th>अवलोकन</th><th>शिक्षण स्कोर (%)</th><th>DO प्रतिभागी*</th><th>DO प्रतिभागी जो CLSS में सहजकर्ता थे</th>
        <th>लक्ष्य</th><th>उपस्थिति (%)</th><th>अवलोकन</th><th>शिक्षण स्कोर (%)</th><th>DO प्रतिभागी*</th><th>DO प्रतिभागी जो CLSS में सहजकर्ता थे</th>
      </tr>
    </thead>
    <tbody>
      {''.join(rows_html)}
      {state_tot_row}
    </tbody>
  </table>
  <div class="note-bar" style="margin-top:6px;">{DO_FOOTNOTE}</div>
</body>
</html>"""

    os.makedirs(os.path.dirname(HTML_OUT), exist_ok=True)
    os.makedirs(os.path.dirname(PDF_OUT), exist_ok=True)
    with open(HTML_OUT, "w", encoding="utf-8") as f:
        f.write(html)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(f"file:///{HTML_OUT.replace(os.sep, '/')}", wait_until="load")
        page.pdf(path=PDF_OUT, format="A4", landscape=True, print_background=True, margin={"top": "8mm", "bottom": "8mm", "left": "6mm", "right": "6mm"})
        browser.close()

    doc = pymupdf.open(PDF_OUT)
    print(f"Saved PDF -> {PDF_OUT} ({len(doc)} pages)")


def main():
    global XLSX_OUT, HTML_OUT, PDF_OUT
    parser = argparse.ArgumentParser()
    parser.add_argument("--district", type=str, default=None, help="Filter to a single district name, e.g. BETUL")
    args = parser.parse_args()

    records, block_unique, dist_unique, state_unique, do_part_dist_totals = extract_all_data()
    if args.district:
        td = norm_name(args.district)
        records = [r for r in records if r["district"] == td]
        if not records:
            raise ValueError(f"No records found for district: {args.district}")
        state_unique = dist_unique[td]
        slug = td.title().replace(" ", "_")
        XLSX_OUT = os.path.join(WORKSPACE, f"{slug}_Cluster_Wise_Nov_2026_Report.xlsx")
        HTML_OUT = os.path.join(WORKSPACE, "scratch", f"{slug.lower()}_cluster_list.html")
        PDF_OUT = os.path.join(WORKSPACE, "PDF_Reports", f"{slug}_District_Cluster_Wise_List_Aug_Sep_Nov_2026.pdf")

    sg, n_dists, n_blks = write_excel(records, block_unique, dist_unique, state_unique, do_part_dist_totals)
    write_pdf(records, block_unique, dist_unique, state_unique, sg, n_dists, n_blks, do_part_dist_totals)
    print(
        "SUMMARY:",
        f"districts={n_dists}, blocks={n_blks}, clusters={len(records)}, "
        f"aug_dp={sg['aug_dp_state']}/{sg['aug_target_dp']}, sep_dp={sg['sep_dp_state']}/{sg['sep_target_dp']}, nov_dp={sg['nov_dp_state']}/{sg['nov_target_dp']}, "
        f"nov_att={sg['na']}, nov_exp={sg['ne']}, unique={sg['unique']}, nov_fac={sg['nf']}, nov_dofac={sg['nd']}, nov_mon={sg['nm']}"
    )


if __name__ == "__main__":
    main()

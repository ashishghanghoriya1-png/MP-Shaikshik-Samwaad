# -*- coding: utf-8 -*-
"""
scripts/build_cluster_summary.py
================================
Builds data/cluster_summary_compact.json & data/cluster_summary_compact.js
with 3-cycle (Aug, Sep, Nov 2026) cluster-level CLSS & DO-trained facilitator metrics.
"""

import os
import json
import openpyxl
from collections import defaultdict

WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CLSS_FILES = {
    "AUG": os.path.join(WORKSPACE, "SS_ResponseDetail_Cluster Level_Grades 6-8_August.xlsx"),
    "SEP": os.path.join(WORKSPACE, "September_2026_Raw_Data", "SS_ResponseDetail_Cluster Level_Grades 6-8_September.xlsx"),
    "NOV": os.path.join(WORKSPACE, "November Raw Data", "SS_ResponseDetail_Cluster Level_Grades 6-8_November.xlsx"),
}

DO_FILES = {
    "AUG": os.path.join(WORKSPACE, "SS_ResponseDetail_District Level_Grades 6-8_August.xlsx"),
    "SEP": os.path.join(WORKSPACE, "September_2026_Raw_Data", "SS_ResponseDetail_District Level_Grades 6-8_September.xlsx"),
    "NOV": os.path.join(WORKSPACE, "November Raw Data", "SS_ResponseDetail_District Level_Grades 6-8_November.xlsx"),
}

MASTER_LIST = os.path.join(WORKSPACE, "Madhya_Pradesh_All_Clusters_Master_List.xlsx")


def norm_code(v):
    if v is None:
        return ""
    s = str(v).strip()
    if s.endswith(".0"):
        s = s[:-2]
    return s


def load_do_emp_codes(path):
    codes = set()
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    for sh in ["Participants", "Facilitator", "Monitor"]:
        if sh not in wb.sheetnames:
            continue
        ws = wb[sh]
        rows = ws.iter_rows(values_only=True)
        h = next(rows, None)
        if not h or "EmployeeCode" not in h:
            continue
        idx = h.index("EmployeeCode")
        for r in rows:
            if r[idx]:
                codes.add(str(r[idx]).strip().upper())
    wb.close()
    return codes


def main():
    clusters_meta = {}
    if os.path.exists(MASTER_LIST):
        wb_m = openpyxl.load_workbook(MASTER_LIST, read_only=True, data_only=True)
        ws_m = wb_m["All_3030_Clusters"] if "All_3030_Clusters" in wb_m.sheetnames else wb_m.active
        rows_m = ws_m.iter_rows(values_only=True)
        hm = next(rows_m, None)
        if hm:
            ci = hm.index("Cluster_Code")
            ni = hm.index("Cluster_Name")
            bi = hm.index("Block_Name")
            di = hm.index("District_Name")
            for r in rows_m:
                cc = norm_code(r[ci])
                if cc:
                    clusters_meta[cc] = {
                        "name": str(r[ni] or "").strip(),
                        "block": str(r[bi] or "").strip().upper(),
                        "district": str(r[di] or "").strip(),
                    }
        wb_m.close()

    # Cycle tallies per ClusterCode
    cyc_data = {
        cyc: {
            "exp": defaultdict(int),
            "att": defaultdict(int),
            "mon": defaultdict(int),
            "fac": defaultdict(int),
            "do_fac": defaultdict(int),
        }
        for cyc in ["AUG", "SEP", "NOV"]
    }
    cluster_unique_emp = defaultdict(set)

    for cyc in ["AUG", "SEP", "NOV"]:
        print(f"Processing {cyc}...")
        do_codes = load_do_emp_codes(DO_FILES[cyc])
        wb = openpyxl.load_workbook(CLSS_FILES[cyc], read_only=True, data_only=True)

        # Participants
        ws_p = wb["Participants"]
        rows_p = ws_p.iter_rows(values_only=True)
        hp = next(rows_p)
        c_idx = hp.index("ClusterCode")
        cn_idx = hp.index("ClusterName")
        d_idx = hp.index("DistrictName")
        b_idx = hp.index("BlockName")
        e_idx = hp.index("EmployeeCode")
        for r in rows_p:
            cc = norm_code(r[c_idx])
            if not cc:
                continue
            cyc_data[cyc]["att"][cc] += 1
            if r[e_idx]:
                cluster_unique_emp[cc].add(str(r[e_idx]).strip().upper())
            if cc not in clusters_meta:
                clusters_meta[cc] = {
                    "name": str(r[cn_idx] or "").strip(),
                    "block": str(r[b_idx] or "").strip().upper(),
                    "district": str(r[d_idx] or "").strip(),
                }

        # Facilitator (Q72 expected + DO-trained match)
        ws_f = wb["Facilitator"]
        rows_f = ws_f.iter_rows(values_only=True)
        hf = next(rows_f)
        fc_idx = hf.index("ClusterCode")
        fcn_idx = hf.index("ClusterName")
        fd_idx = hf.index("DistrictName")
        fb_idx = hf.index("BlockName")
        fe_idx = hf.index("EmployeeCode")
        q72_idx = hf.index("72")
        for r in rows_f:
            cc = norm_code(r[fc_idx])
            if not cc:
                continue
            cyc_data[cyc]["fac"][cc] += 1
            if r[fe_idx] and str(r[fe_idx]).strip().upper() in do_codes:
                cyc_data[cyc]["do_fac"][cc] += 1
            if r[q72_idx] is not None:
                try:
                    cyc_data[cyc]["exp"][cc] += int(round(float(str(r[q72_idx]).strip().replace(",", ""))))
                except Exception:
                    pass
            if cc not in clusters_meta:
                clusters_meta[cc] = {
                    "name": str(r[fcn_idx] or "").strip(),
                    "block": str(r[fb_idx] or "").strip().upper(),
                    "district": str(r[fd_idx] or "").strip(),
                }

        # Monitor
        ws_m = wb["Monitor"]
        rows_m = ws_m.iter_rows(values_only=True)
        hm = next(rows_m)
        mc_idx = hm.index("ClusterCode")
        for r in rows_m:
            cc = norm_code(r[mc_idx])
            if cc:
                cyc_data[cyc]["mon"][cc] += 1

        wb.close()

    # Build compact rows sorted by District, Block, ClusterName
    rows_out = []
    for cc, meta in clusters_meta.items():
        # Include clusters with any activity across the 3 cycles
        tot_act = sum(
            cyc_data[c]["att"][cc] + cyc_data[c]["fac"][cc] + cyc_data[c]["mon"][cc]
            for c in ["AUG", "SEP", "NOV"]
        )
        if tot_act == 0:
            continue
        rows_out.append([
            cc,
            meta["name"],
            meta["district"],
            meta["block"],
            cyc_data["AUG"]["exp"][cc],
            cyc_data["AUG"]["att"][cc],
            cyc_data["AUG"]["mon"][cc],
            cyc_data["SEP"]["exp"][cc],
            cyc_data["SEP"]["att"][cc],
            cyc_data["SEP"]["mon"][cc],
            cyc_data["NOV"]["exp"][cc],
            cyc_data["NOV"]["att"][cc],
            cyc_data["NOV"]["mon"][cc],
            len(cluster_unique_emp[cc]),
            cyc_data["AUG"]["fac"][cc],
            cyc_data["AUG"]["do_fac"][cc],
            cyc_data["SEP"]["fac"][cc],
            cyc_data["SEP"]["do_fac"][cc],
            cyc_data["NOV"]["fac"][cc],
            cyc_data["NOV"]["do_fac"][cc],
        ])

    rows_out.sort(key=lambda r: (r[2].lower(), r[3].lower(), r[1].lower()))

    payload = {
        "fields": [
            "code", "name", "district", "block",
            "augExp", "augAtt", "augMon",
            "sepExp", "sepAtt", "sepMon",
            "novExp", "novAtt", "novMon",
            "netUnique",
            "augFac", "augDoFac",
            "sepFac", "sepDoFac",
            "novFac", "novDoFac",
        ],
        "count": len(rows_out),
        "rows": rows_out,
    }

    os.makedirs(os.path.join(WORKSPACE, "data"), exist_ok=True)
    json_path = os.path.join(WORKSPACE, "data", "cluster_summary_compact.json")
    js_path = os.path.join(WORKSPACE, "data", "cluster_summary_compact.js")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    with open(js_path, "w", encoding="utf-8") as f:
        f.write("window.CLUSTER_SUMMARY_DATA = ")
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")

    print(f"Saved {len(rows_out)} clusters -> {js_path} ({os.path.getsize(js_path):,} bytes)")


if __name__ == "__main__":
    main()

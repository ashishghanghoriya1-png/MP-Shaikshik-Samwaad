# -*- coding: utf-8 -*-
"""
scripts/build_cluster_summary.py
================================
Builds data/cluster_summary_compact.json & data/cluster_summary_compact.js
with 3-cycle (Aug, Sep, Nov 2026) cluster-level CLSS & DO metrics,
reusing extract_all_data() from build_all_districts_cluster_report.py
for single-source-of-truth parity.
"""

import os
import sys
import json

WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_all_districts_cluster_report import extract_all_data  # noqa: E402


def main():
    records, _block_unique, _dist_unique, _state_unique, do_part_dist_totals = extract_all_data()

    rows_out = []
    for r in records:
        tot_act = (
            r["aug_att"] + r["aug_fac"] + r["aug_mon"]
            + r["sep_att"] + r["sep_fac"] + r["sep_mon"]
            + r["nov_att"] + r["nov_fac"] + r["nov_mon"]
            + r["dec_att"] + r["dec_fac"] + r["dec_mon"]
        )
        if tot_act == 0:
            continue
        rows_out.append([
            r["code"],       # 0
            r["name"],       # 1
            r["district"],   # 2
            r["block"],      # 3
            r["aug_exp"],    # 4
            r["aug_att"],    # 5
            r["aug_mon"],    # 6
            r["sep_exp"],    # 7
            r["sep_att"],    # 8
            r["sep_mon"],    # 9
            r["nov_exp"],    # 10
            r["nov_att"],    # 11
            r["nov_mon"],    # 12
            r["unique"],     # 13
            r["aug_fac"],    # 14
            r["aug_dofac"],  # 15
            r["sep_fac"],    # 16
            r["sep_dofac"],  # 17
            r["nov_fac"],    # 18
            r["nov_dofac"],  # 19
            r["aug_ok"],     # 20
            r["aug_n"],      # 21
            r["sep_ok"],     # 22
            r["sep_n"],      # 23
            r["nov_ok"],     # 24
            r["nov_n"],      # 25
            r["q220_ok"],    # 26
            r["q219_ok"],    # 27
            r["q218_ok"],    # 28
            r["aug_dopart"], # 29
            r["sep_dopart"], # 30
            r["nov_dopart"], # 31
            r["dec_exp"],    # 32
            r["dec_att"],    # 33
            r["dec_mon"],    # 34
            r["dec_fac"],    # 35
            r["dec_dofac"],  # 36
            r["dec_ok"],     # 37
            r["dec_n"],      # 38
            r["q10_ok"],     # 39
            r["q11_ok"],     # 40
            r["q12_ok"],     # 41
            r["dec_dopart"], # 42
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
            "augPedOk", "augN", "sepPedOk", "sepN",
            "novPedOk", "novN", "q220Ok", "q219Ok", "q218Ok",
            "augDoPart", "sepDoPart", "novDoPart",
            "decExp", "decAtt", "decMon", "decFac", "decDoFac",
            "decPedOk", "decN", "q10Ok", "q11Ok", "q12Ok", "decDoPart",
        ],
        "count": len(rows_out),
        "doPartDistTotals": do_part_dist_totals,
        "rows": rows_out,
    }

    for out_dir in [os.path.join(WORKSPACE, "data"), os.path.join(WORKSPACE, "deploy", "data")]:
        os.makedirs(out_dir, exist_ok=True)
        json_path = os.path.join(out_dir, "cluster_summary_compact.json")
        js_path = os.path.join(out_dir, "cluster_summary_compact.js")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
        with open(js_path, "w", encoding="utf-8") as f:
            f.write("window.CLUSTER_SUMMARY_DATA = ")
            json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
            f.write(";\n")
        print(f"Saved {len(rows_out)} clusters -> {js_path} ({os.path.getsize(js_path):,} bytes)")


if __name__ == "__main__":
    main()

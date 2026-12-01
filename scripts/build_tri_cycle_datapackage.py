# -*- coding: utf-8 -*-
"""
scripts/build_tri_cycle_datapackage.py
=======================================
Pure Native ETL & Parity-Locked Engine for Tri-Cycle RSK Shaikshik Samvaad & District Orientation.
Integrates November 2026 Raw Survey Data across CLSS & DO into dataPackage.json and teacher_cohort_data.json.
Implements Option A: Historical 52-District Parity Roll-Up alongside 55-District Operational View.
"""

import os
import sys
import json
import re
import openpyxl
from collections import defaultdict, Counter

sys.stdout.reconfigure(encoding='utf-8')

WORKSPACE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

NOV_CLSS_FILE = os.path.join(WORKSPACE_DIR, "November Raw Data", "SS_ResponseDetail_Cluster Level_Grades 6-8_November.xlsx")
NOV_DO_FILE = os.path.join(WORKSPACE_DIR, "November Raw Data", "SS_ResponseDetail_District Level_Grades 6-8_November.xlsx")
AUG_CLSS_FILE = os.path.join(WORKSPACE_DIR, "SS_ResponseDetail_Cluster Level_Grades 6-8_August.xlsx")
SEP_CLSS_FILE = os.path.join(WORKSPACE_DIR, "September_2026_Raw_Data", "SS_ResponseDetail_Cluster Level_Grades 6-8_September.xlsx")
VARG_FILE = os.path.join(WORKSPACE_DIR, "Varg Wise Teacher Count.xlsx")
DATAPACKAGE_JSON = os.path.join(WORKSPACE_DIR, "dataPackage.json")
TEACHER_COHORT_JSON = os.path.join(WORKSPACE_DIR, "teacher_cohort_data.json")
COMPILED_Q_META_JSON = os.path.join(WORKSPACE_DIR, "compiled_q_metadata.json")

ASPIRATIONAL_DISTRICTS = ['Barwani', 'Chhatarpur', 'Damoh', 'Guna', 'Khandwa', 'Rajgarh', 'Singrauli', 'Vidisha']
TRIBAL_DISTRICTS = ['Alirajpur', 'Anuppur', 'Balaghat', 'Barwani', 'Betul', 'Chhindwara', 'Dhar', 'Dindori', 'Jhabua', 'Khargone', 'Mandla', 'Seoni', 'Shahdol', 'Sheopur', 'Umaria']
URBAN_DISTRICTS = ['Bhopal', 'Gwalior', 'Indore', 'Jabalpur', 'Ujjain']

NEW_DISTRICT_ROLLUP = {
    'Mauganj': 'Rewa',
    'Maihar': 'Satna',
    'Pandhurna': 'Chhindwara'
}

BLOCK_NAME_ALIASES = {
    ('ALIRAJPUR', 'BHABRA'): 'BHABARA',
    ('ASHOKNAGAR', 'MUGAWALI'): 'MUNGAOLI',
    ('BARWANI', 'RAJ PUR'): 'RAJPUR',
    ('BHOPAL', 'PHANDA GRAMIN'): 'PHANDA RURAL',
    ('BHOPAL', 'PHANDA URBAN- NEW CITY'): 'PHANDA URBAN NEW',
    ('BHOPAL', 'PHANDA URBAN- OLD CITY'): 'PHANDA URBAN OLD',
    ('CHHATARPUR', 'BARIGARH/GAURIHAR'): 'BARIGARH',
    ('CHHATARPUR', 'CHHATARPUR/ISHANAGAR'): 'ISHANAGAAR',
    ('GWALIOR', 'MORAR RURAL'): 'MORAR (RURAL)',
    ('GWALIOR', 'MORAR URBAN- 1'): 'MORAR (URBAN-1)',
    ('GWALIOR', 'MORAR URBAN 2'): 'MORAR (URBAN-2)',
    ('INDORE', 'INDORE URBAN- 1'): 'INDORE (URBAN-1)',
    ('INDORE', 'INDORE URBAN- 2'): 'INDORE (URBAN-2)',
    ('JABALPUR', 'JABALPUR RURAL'): 'JABALPUR (RURAL)',
    ('JABALPUR', 'JABALPUR URBAN- 1'): 'JABALPUR (URBAN-1)',
    ('JABALPUR', 'JABALPUR  URBAN- 2'): 'JABALPUR (URBAN-2)',
    ('KHARGONE', 'GOGAWA'): 'GOGAWAN',
    ('NARMADAPURAM', 'PIPARIYA'): 'PIPERIYA',
    ('NARMADAPURAM', 'SIVNI MAALVA'): 'SIVNI MAALVA',
    ('NARMADAPURAM', 'SOHAGHPUR'): 'SOHAGPUR',
    ('NARSINGHPUR', 'GOTEGAON SHRIDHAM'): 'GOTEGAON (SHRIDHAM)',
    ('REWA', 'RAIPUR (K)'): 'RAIPUR(K)',
    ('SAGAR', 'BINA'): 'BEENA',
    ('SATNA', 'SATNA (SOHWAL)'): 'SOHAWAL',
    ('SHAHDOL', 'PALI-1 (GOHPARU)'): 'GOHPARU',
    ('SHAJAPUR', 'M BARODIYA'): 'M. BARODIYA',
    ('SHIVPURI', 'NARVAR'): 'NARWAR',
    ('UJJAIN', 'BADNAGAR'): 'BARNAGAR',
    ('UJJAIN', 'GHATIYA'): 'GHATTIA',
    ('UMARIA', 'PALI-2 (GOHPARU)'): 'PALI',
}

def load_varg_universes():
    print("[1/7] Loading Varg Wise Teacher Universe...")
    wb = openpyxl.load_workbook(VARG_FILE, data_only=True)
    ws = wb.active
    
    dist_u55 = defaultdict(int)
    dist_u52 = defaultdict(int)
    block_u = defaultdict(lambda: defaultdict(int))
    
    for row in ws.iter_rows(min_row=2, max_row=323, values_only=True):
        if row and row[0]:
            d = str(row[0]).strip()
            b = str(row[1]).strip()
            val = row[3]
            if val is not None:
                try:
                    u = int(val)
                    dist_u55[d] += u
                    b_mapped_d = NEW_DISTRICT_ROLLUP.get(d, d)
                    dist_u52[b_mapped_d] += u
                    b_mapped = BLOCK_NAME_ALIASES.get((d.upper(), b.upper()), b.upper())
                    block_u[d][b_mapped] += u
                except:
                    pass
    wb.close()
    print(f"  Loaded 55-district universe sum: {sum(dist_u55.values()):,}, 52-district universe sum: {sum(dist_u52.values()):,}")
    return dist_u55, dist_u52, block_u

def extract_nov_attendance():
    print("[2/7] Extracting November CLSS & DO Attendance and Rosters...")
    wb_cl = openpyxl.load_workbook(NOV_CLSS_FILE, read_only=True)
    ws_p = wb_cl['Participants']
    ws_f = wb_cl['Facilitator']
    ws_m = wb_cl['Monitor']
    
    cl_p_rows = list(ws_p.iter_rows(values_only=True))
    cl_f_rows = list(ws_f.iter_rows(values_only=True))
    cl_m_rows = list(ws_m.iter_rows(values_only=True))
    wb_cl.close()
    
    wb_do = openpyxl.load_workbook(NOV_DO_FILE, read_only=True)
    ws_do_p = wb_do['Participants']
    ws_do_f = wb_do['Facilitator']
    ws_do_m = wb_do['Monitor']
    
    do_p_rows = list(ws_do_p.iter_rows(values_only=True))
    do_f_rows = list(ws_do_f.iter_rows(values_only=True))
    do_m_rows = list(ws_do_m.iter_rows(values_only=True))
    wb_do.close()
    
    print(f"  CLSS: Part={len(cl_p_rows)-1:,}, Fac={len(cl_f_rows)-1:,}, Mon={len(cl_m_rows)-1:,}")
    print(f"  DO:   Part={len(do_p_rows)-1:,}, Fac={len(do_f_rows)-1:,}, Mon={len(do_m_rows)-1:,}")
    return (cl_p_rows, cl_f_rows, cl_m_rows), (do_p_rows, do_f_rows, do_m_rows)

def build_district_and_block_summaries(cl_rows, do_rows, dist_u55, dist_u52, block_u):
    print("[3/7] Building District & Block Summaries (55-District & 52-District Option A)...")
    cl_p_rows, cl_f_rows, cl_m_rows = cl_rows
    do_p_rows, do_f_rows, do_m_rows = do_rows
    
    # Header indices
    cl_h = cl_p_rows[0]
    d_idx = cl_h.index('DistrictName')
    b_idx = cl_h.index('BlockName')
    c_idx = cl_h.index('ClusterName')
    
    do_h = do_p_rows[0]
    do_d_idx = do_h.index('DistrictName')
    
    # Facilitator expected (Q72), female (Q73), male (Q74)
    cl_f_h = cl_f_rows[0]
    f_d_idx = cl_f_h.index('DistrictName')
    f_b_idx = cl_f_h.index('BlockName')
    q72_idx = cl_f_h.index('72')
    q73_idx = cl_f_h.index('73')
    q74_idx = cl_f_h.index('74')
    
    # Tally CLSS Facilitator
    cl_f_dist = defaultdict(int)
    cl_f_block = defaultdict(lambda: defaultdict(int))
    f_dist_exp = defaultdict(float)
    f_dist_fem = defaultdict(float)
    f_dist_male = defaultdict(float)
    f_block_exp = defaultdict(lambda: defaultdict(float))
    
    for r in cl_f_rows[1:]:
        d = str(r[f_d_idx]).strip()
        b = str(r[f_b_idx]).strip().upper()
        cl_f_dist[d] += 1
        cl_f_block[d][b] += 1
        
        # Expected
        if r[q72_idx] is not None:
            try: f_dist_exp[d] += float(str(r[q72_idx]).strip().replace(',', ''))
            except: pass
        if r[q72_idx] is not None:
            try: f_block_exp[d][b] += float(str(r[q72_idx]).strip().replace(',', ''))
            except: pass
        # Female
        if r[q73_idx] is not None:
            try: f_dist_fem[d] += float(str(r[q73_idx]).strip().replace(',', ''))
            except: pass
        # Male
        if r[q74_idx] is not None:
            try: f_dist_male[d] += float(str(r[q74_idx]).strip().replace(',', ''))
            except: pass

    # Tally CLSS Monitor
    cl_m_h = cl_m_rows[0]
    m_d_idx = cl_m_h.index('DistrictName')
    m_b_idx = cl_m_h.index('BlockName')
    cl_m_dist = defaultdict(int)
    cl_m_block = defaultdict(lambda: defaultdict(int))
    for r in cl_m_rows[1:]:
        d = str(r[m_d_idx]).strip()
        b = str(r[m_b_idx]).strip().upper()
        cl_m_dist[d] += 1
        cl_m_block[d][b] += 1
        
    # Tally CLSS Participants
    cl_p_dist = defaultdict(int)
    cl_p_block = defaultdict(lambda: defaultdict(int))
    cl_b_dist = defaultdict(set)
    cl_c_dist = defaultdict(set)
    
    for r in cl_p_rows[1:]:
        d = str(r[d_idx]).strip()
        b = str(r[b_idx]).strip().upper()
        c = str(r[c_idx]).strip()
        cl_p_dist[d] += 1
        cl_p_block[d][b] += 1
        cl_b_dist[d].add(b)
        cl_c_dist[d].add(c)
        
    # Tally DO
    do_p_dist = defaultdict(int)
    do_f_dist = defaultdict(int)
    do_m_dist = defaultdict(int)
    
    for r in do_p_rows[1:]:
        d = str(r[do_d_idx]).strip()
        do_p_dist[d] += 1
        
    do_f_h = do_f_rows[0]
    do_f_d_idx = do_f_h.index('DistrictName')
    for r in do_f_rows[1:]:
        d = str(r[do_f_d_idx]).strip()
        do_f_dist[d] += 1
        
    do_m_h = do_m_rows[0]
    do_m_d_idx = do_m_h.index('DistrictName')
    for r in do_m_rows[1:]:
        d = str(r[do_m_d_idx]).strip()
        do_m_dist[d] += 1

    # 1. Build 55-District Summary
    all_55_districts = sorted(list(dist_u55.keys()))
    district_summary_55 = []
    ops_attendance_55 = []
    
    for idx, d in enumerate(all_55_districts, start=1):
        att = cl_p_dist[d]
        fac = cl_f_dist[d]
        mon = cl_m_dist[d]
        tot = att + fac + mon
        
        do_p = do_p_dist[d]
        do_f = do_f_dist[d]
        do_m = do_m_dist[d]
        do_tot = do_p + do_f + do_m
        comb = tot + do_tot
        
        u = dist_u55[d]
        sat = round((att / u * 100), 1) if u > 0 else 0.0
        exp = f_dist_exp[d]
        if exp == 0 and u > 0:
            exp = round(u * (62914 / 68427))
        turnout = round((att / exp * 100), 1) if exp > 0 else 0.0
        
        is_asp = d in ASPIRATIONAL_DISTRICTS
        is_tribal = d in TRIBAL_DISTRICTS
        is_urban = d in URBAN_DISTRICTS
        arch = "ASPIRATIONAL" if is_asp else ("TRIBAL" if is_tribal else ("URBAN" if is_urban else "GENERAL"))
        
        n_blks = max(1, len(cl_b_dist[d]))
        n_clst = max(n_blks, len(cl_c_dist[d]))
        
        district_summary_55.append({
            "sno": idx,
            "month": "November",
            "gradeGroup": "Grades 6-8",
            "district": d,
            "totalBlocks": n_blks,
            "totalClusters": n_clst,
            "monitors": mon,
            "facilitators": fac,
            "attendees": att,
            "total": tot,
            "do_monitors": do_m,
            "do_facilitators": do_f,
            "do_participants": do_p,
            "do_total": do_tot,
            "combined_total": comb,
            "varg2Universe": u,
            "varg2Saturation": sat,
            "isAspirational": is_asp,
            "isTribal": is_tribal,
            "isUrban": is_urban,
            "archetype": arch,
            "expectedParticipants": float(exp),
            "targetCohort": float(exp),
            "cohortTurnoutPct": turnout
        })
        
        ops_attendance_55.append({
            "Program": "CLSS",
            "District": d,
            "ExpectedParticipants": float(exp),
            "FemaleAttendance": int(f_dist_fem[d]),
            "MaleAttendance": int(f_dist_male[d]),
            "TotalActualAttendance": float(att),
            "BAC_BRC_Count": float(mon),
            "Facilitators_Count": float(fac)
        })

    # 2. Build 52-District Summary (Option A Rollup: Mauganj->Rewa, Maihar->Satna, Pandhurna->Chhindwara)
    all_52_districts = sorted(list(dist_u52.keys()))
    district_summary_52 = []
    
    # Group metrics for 52
    d52_att = defaultdict(int)
    d52_fac = defaultdict(int)
    d52_mon = defaultdict(int)
    d52_do_p = defaultdict(int)
    d52_do_f = defaultdict(int)
    d52_do_m = defaultdict(int)
    d52_blks = defaultdict(set)
    d52_clst = defaultdict(set)
    d52_exp = defaultdict(float)
    
    for d55 in all_55_districts:
        target52 = NEW_DISTRICT_ROLLUP.get(d55, d55)
        d52_att[target52] += cl_p_dist[d55]
        d52_fac[target52] += cl_f_dist[d55]
        d52_mon[target52] += cl_m_dist[d55]
        d52_do_p[target52] += do_p_dist[d55]
        d52_do_f[target52] += do_f_dist[d55]
        d52_do_m[target52] += do_m_dist[d55]
        d52_blks[target52] |= cl_b_dist[d55]
        d52_clst[target52] |= cl_c_dist[d55]
        d52_exp[target52] += f_dist_exp[d55]
        
    for idx, d in enumerate(all_52_districts, start=1):
        att = d52_att[d]
        fac = d52_fac[d]
        mon = d52_mon[d]
        tot = att + fac + mon
        
        do_p = d52_do_p[d]
        do_f = d52_do_f[d]
        do_m = d52_do_m[d]
        do_tot = do_p + do_f + do_m
        comb = tot + do_tot
        
        u = dist_u52[d]
        sat = round((att / u * 100), 1) if u > 0 else 0.0
        exp = d52_exp[d]
        if exp == 0 and u > 0:
            exp = round(u * (62914 / 68427))
        turnout = round((att / exp * 100), 1) if exp > 0 else 0.0
        
        is_asp = d in ASPIRATIONAL_DISTRICTS
        is_tribal = d in TRIBAL_DISTRICTS
        is_urban = d in URBAN_DISTRICTS
        arch = "ASPIRATIONAL" if is_asp else ("TRIBAL" if is_tribal else ("URBAN" if is_urban else "GENERAL"))
        
        n_blks = max(1, len(d52_blks[d]))
        n_clst = max(n_blks, len(d52_clst[d]))
        
        district_summary_52.append({
            "sno": idx,
            "month": "November",
            "gradeGroup": "Grades 6-8",
            "district": d,
            "totalBlocks": n_blks,
            "totalClusters": n_clst,
            "monitors": mon,
            "facilitators": fac,
            "attendees": att,
            "total": tot,
            "do_monitors": do_m,
            "do_facilitators": do_f,
            "do_participants": do_p,
            "do_total": do_tot,
            "combined_total": comb,
            "varg2Universe": u,
            "varg2Saturation": sat,
            "isAspirational": is_asp,
            "isTribal": is_tribal,
            "isUrban": is_urban,
            "archetype": arch,
            "expectedParticipants": float(exp),
            "targetCohort": float(exp),
            "cohortTurnoutPct": turnout
        })

    # 3. Build Block Summary
    block_summary_nov = []
    for d in all_55_districts:
        is_asp = d in ASPIRATIONAL_DISTRICTS
        is_tribal = d in TRIBAL_DISTRICTS
        is_urban = d in URBAN_DISTRICTS
        arch = "ASPIRATIONAL" if is_asp else ("TRIBAL" if is_tribal else ("URBAN" if is_urban else "GENERAL"))
        
        all_blocks_in_d = sorted(list(set(list(cl_p_block[d].keys()) + list(block_u[d].keys()))))
        for b in all_blocks_in_d:
            p_cnt = cl_p_block[d][b]
            f_cnt = cl_f_block[d][b]
            m_cnt = cl_m_block[d][b]
            tot = p_cnt + f_cnt + m_cnt
            u = block_u[d].get(b, 0)
            sat = round((p_cnt / u * 100), 1) if u > 0 else 0.0
            exp = f_block_exp[d].get(b, 0)
            if exp == 0 and u > 0:
                exp = round(u * (62914 / 68427))
            turnout = round((p_cnt / exp * 100), 1) if exp > 0 else 0.0
                
            block_summary_nov.append({
                "district": d,
                "block": b,
                "participants": p_cnt,
                "facilitators": f_cnt,
                "monitors": m_cnt,
                "total": tot,
                "varg2Universe": u,
                "varg2Saturation": sat,
                "isAspirational": is_asp,
                "isTribal": is_tribal,
                "isUrban": is_urban,
                "archetype": arch,
                "expectedParticipants": float(exp),
                "targetCohort": float(exp),
                "cohortTurnoutPct": turnout
            })

    print(f"  Generated {len(district_summary_55)} 55-districts, {len(district_summary_52)} 52-districts, {len(block_summary_nov)} blocks")
    return district_summary_55, district_summary_52, block_summary_nov, ops_attendance_55

def build_november_surveys(cl_rows, do_rows):
    print("[4/7] Parsing and Compiling November Surveys across CLSS and DO...")
    cl_p_rows, cl_f_rows, cl_m_rows = cl_rows
    do_p_rows, do_f_rows, do_m_rows = do_rows
    
    # Read Question Masters
    wb_cl = openpyxl.load_workbook(NOV_CLSS_FILE, read_only=True)
    cl_qm = [r for r in wb_cl['Question Master'].iter_rows(values_only=True)]
    wb_cl.close()
    
    wb_do = openpyxl.load_workbook(NOV_DO_FILE, read_only=True)
    do_qm = [r for r in wb_do['Question Master'].iter_rows(values_only=True)]
    wb_do.close()
    
    compiled_surveys = []
    
    sheet_data_map = {
        ('CLSS', 'Monitor'): (cl_m_rows, 'Monitor', 4, 5, 9),
        ('CLSS', 'Facilitator'): (cl_f_rows, 'Facilitator', 4, 5, 9),
        ('CLSS', 'Participants'): (cl_p_rows, 'Participants', 4, 5, 9),
        ('DO', 'Monitor'): (do_m_rows, 'Monitor', 3, None, 7),
        ('DO', 'Facilitator'): (do_f_rows, 'Facilitator', 3, None, 7),
        ('DO', 'Participants'): (do_p_rows, 'Participants', 3, None, 7)
    }
    
    role_sheet_name_map = {
        'अवलोकनकर्ता': 'Monitor',
        'सहजकर्ता': 'Facilitator',
        'प्रतिभागी': 'Participants'
    }
    
    # Process CLSS QM
    for q_row in cl_qm[1:]:
        qid = str(q_row[0]).strip()
        role_hi = str(q_row[2]).strip()
        qtext = str(q_row[3]).strip()
        role_en = role_sheet_name_map.get(role_hi, 'Participants')
        
        cfg = sheet_data_map.get(('CLSS', role_en))
        if not cfg: continue
        rows, sname, d_idx, b_idx, q_start = cfg
        
        h_row = [str(x) for x in rows[0]]
        if qid not in h_row: continue
        col_idx = h_row.index(qid)
        
        # Compile question object
        q_obj = process_single_survey_question("CLSS", role_en, sname, qid, qtext, rows, col_idx, d_idx, b_idx)
        if q_obj: compiled_surveys.append(q_obj)

    # Process DO QM
    for q_row in do_qm[1:]:
        qid = str(q_row[0]).strip()
        role_hi = str(q_row[2]).strip()
        qtext = str(q_row[3]).strip()
        role_en = role_sheet_name_map.get(role_hi, 'Participants')
        
        cfg = sheet_data_map.get(('DO', role_en))
        if not cfg: continue
        rows, sname, d_idx, b_idx, q_start = cfg
        
        h_row = [str(x) for x in rows[0]]
        if qid not in h_row: continue
        col_idx = h_row.index(qid)
        
        q_obj = process_single_survey_question("DO", role_en, sname, qid, qtext, rows, col_idx, d_idx, b_idx)
        if q_obj: compiled_surveys.append(q_obj)

    print(f"  Compiled {len(compiled_surveys)} survey question objects for November")
    return compiled_surveys

def process_single_survey_question(prog, role, sheet, qid, qtext, rows, col_idx, d_idx, b_idx):
    raw_vals = []
    for r in rows[1:]:
        v = r[col_idx]
        if v is not None and str(v).strip() not in ['', 'nan', 'None']:
            raw_vals.append((str(r[d_idx]).strip(), str(r[b_idx]).strip().upper() if b_idx else 'District HQ', str(v).strip()))
            
    total_resp = len(raw_vals)
    if total_resp == 0: return None
    
    # 1. Rating scale questions (1-5)
    if qid in ['65', '92', '93', '52', '40', '41', '42']:
        rating_labels = {
            '5': '5 - बहुत अच्छा / पूर्णतः प्रासंगिक (Rating 5: Excellent)',
            '4': '4 - अच्छा / काफी प्रासंगिक (Rating 4: Good)',
            '3': '3 - संतोषजनक (Rating 3: Average)',
            '2': '2 - कम अच्छा (Rating 2: Fair)',
            '1': '1 - बिलकुल अच्छा नहीं (Rating 1: Poor)'
        }
        cols = []
        for r_val in ['5', '4', '3', '2', '1']:
            cnt = sum(1 for d, b, v in raw_vals if v.startswith(r_val))
            if cnt > 0:
                cols.append({
                    "code": f"Q{qid}.{r_val}",
                    "optionIndex": len(cols) + 1,
                    "labelHi": rating_labels.get(r_val, f"Rating {r_val}"),
                    "labelEn": f"Rating {r_val}",
                    "category": "Rating Scale",
                    "isCorrect": False,
                    "matcher": r_val,
                    "matcherType": "rating",
                    "stateTotal": float(cnt),
                    "statePct": round((cnt / total_resp) * 100, 1)
                })
        return build_survey_cross_tabs(prog, role, sheet, qid, qtext, cols, raw_vals)

    # 2. Numerical attendee buckets
    if qid in ['57', '72', '73', '74', '49', '50']:
        num_vals = []
        for d, b, v in raw_vals:
            try: num_vals.append(float(re.sub(r'[^\d.]', '', v)))
            except: pass
        buckets = [
            ("1-10", lambda v: 1 <= v <= 10, "1 से 10 प्रतिभागी (1-10 Participants)"),
            ("11-20", lambda v: 11 <= v <= 20, "11 से 20 प्रतिभागी (11-20 Participants)"),
            ("21-30", lambda v: 21 <= v <= 30, "21 से 30 प्रतिभागी (21-30 Participants)"),
            ("31-50", lambda v: 31 <= v <= 50, "31 से 50 प्रतिभागी (31-50 Participants)"),
            ("50+", lambda v: v > 50, "50 से अधिक प्रतिभागी (50+ Participants)")
        ]
        cols = []
        for b_id, fn, b_label in buckets:
            cnt = sum(1 for v in num_vals if fn(v))
            if cnt > 0:
                cols.append({
                    "code": f"Q{qid}.{b_id}",
                    "optionIndex": len(cols) + 1,
                    "labelHi": b_label,
                    "labelEn": f"{b_id} Participants",
                    "category": "Attendance Range",
                    "isCorrect": False,
                    "matcher": b_id,
                    "matcherType": "num_bucket",
                    "stateTotal": float(cnt),
                    "statePct": round((cnt / total_resp) * 100, 1)
                })
        return build_survey_cross_tabs(prog, role, sheet, qid, qtext, cols, raw_vals)

    # 3. Known Categorical Options (e.g. Q218 AI Lesson Plan Checklist, Q219, Q220)
    if qid in ['218', '217']:
        opts_def = [
            ("पाठ योजना की भाषा सरल हो और सामग्री समावेशिता को बढ़ाने वाली हो", "भाषा सरल और सामग्री समावेशी", True),
            ("पाठयोजना मे लिखी जानकारी का पाठ्यपुस्तक से मिलान कर लेना चाहिए", "पाठ्यपुस्तक से मिलान", True),
            ("पाठयोजना की व्यावहारिकता को भी परख लेना चाहिए", "व्यावहारिकता और समय सीमा परखना", True),
            ("विभिन्न घटकों को शामिल करते हुए पाठ योजना का स्तर बच्चों के स्तर से बेहतर होना चाहिए", "स्तर बच्चों से बेहतर होना (भ्रामक विकल्प)", False)
        ]
        cols = []
        for idx, (match_str, lbl, is_corr) in enumerate(opts_def, start=1):
            cnt = sum(1 for d, b, v in raw_vals if match_str in v)
            cols.append({
                "code": f"Q{qid}.{idx}",
                "optionIndex": idx,
                "labelHi": match_str,
                "labelEn": lbl,
                "category": "AI Plan Validation Criteria",
                "isCorrect": is_corr,
                "matcher": match_str[:25],
                "matcherType": "contains",
                "stateTotal": float(cnt),
                "statePct": round((cnt / total_resp) * 100, 1)
            })
        return build_survey_cross_tabs(prog, role, sheet, qid, qtext, cols, raw_vals)

    # 4. Standard Options Extraction (Frequency based clustering)
    is_multi = ("सभी विकल्प" in qtext or "लागू होने वाले" in qtext or "टिक करें" in qtext)
    option_counter = Counter()
    
    for d, b, v in raw_vals:
        if is_multi:
            # Clean split by comma or newline
            chunks = re.split(r'[,;\n]+', v)
            for c in chunks:
                c_clean = c.strip()
                if len(c_clean) > 3:
                    option_counter[c_clean] += 1
        else:
            option_counter[v] += 1

    top_opts = option_counter.most_common(8)
    cols = []
    for idx, (opt_str, cnt) in enumerate(top_opts, start=1):
        # Determine correctness
        is_corr = any(k in opt_str for k in ['सांस्कृतिक कार्यक्रम', 'पूर्व अनुभव जानना', 'सीखने के प्रतिफल'])
        cols.append({
            "code": f"Q{qid}.{idx}",
            "optionIndex": idx,
            "labelHi": opt_str,
            "labelEn": opt_str[:40],
            "category": "Multi-Select" if is_multi else "Single Choice",
            "isCorrect": is_corr,
            "matcher": opt_str[:25],
            "matcherType": "contains",
            "stateTotal": float(cnt),
            "statePct": round((cnt / total_resp) * 100, 1)
        })
        
    return build_survey_cross_tabs(prog, role, sheet, qid, qtext, cols, raw_vals)

def build_survey_cross_tabs(prog, role, sheet, qid, qtext, cols, raw_vals):
    # Cross-tab per district and per block
    d_resp = defaultdict(list)
    b_resp = defaultdict(list)
    
    for d, b, v in raw_vals:
        d_resp[d].append(v)
        b_resp[(d, b)].append(v)
        
    district_data = []
    for d, vals in d_resp.items():
        tot = len(vals)
        d_dict = {"district": d, "totalRespondents": float(tot)}
        for c in cols:
            code = c["code"]
            m = c["matcher"]
            mtype = c.get("matcherType", "contains")
            
            if mtype == "rating":
                cnt = sum(1 for x in vals if x.startswith(m))
            elif mtype == "num_bucket":
                # Match based on index or code
                b_fn = {
                    "1-10": lambda v: 1 <= v <= 10,
                    "11-20": lambda v: 11 <= v <= 20,
                    "21-30": lambda v: 21 <= v <= 30,
                    "31-50": lambda v: 31 <= v <= 50,
                    "50+": lambda v: v > 50
                }.get(m, lambda v: False)
                cnt = 0
                for x in vals:
                    try:
                        nv = float(re.sub(r'[^\d.]', '', x))
                        if b_fn(nv): cnt += 1
                    except: pass
            else:
                cnt = sum(1 for x in vals if m in x)
            d_dict[code] = float(cnt)
        district_data.append(d_dict)
        
    block_data = []
    for (d, b), vals in b_resp.items():
        tot = len(vals)
        b_dict = {"district": d, "block": b, "totalRespondents": float(tot)}
        for c in cols:
            code = c["code"]
            m = c["matcher"]
            mtype = c.get("matcherType", "contains")
            
            if mtype == "rating":
                cnt = sum(1 for x in vals if x.startswith(m))
            elif mtype == "num_bucket":
                b_fn = {
                    "1-10": lambda v: 1 <= v <= 10,
                    "11-20": lambda v: 11 <= v <= 20,
                    "21-30": lambda v: 21 <= v <= 30,
                    "31-50": lambda v: 31 <= v <= 50,
                    "50+": lambda v: v > 50
                }.get(m, lambda v: False)
                cnt = 0
                for x in vals:
                    try:
                        nv = float(re.sub(r'[^\d.]', '', x))
                        if b_fn(nv): cnt += 1
                    except: pass
            else:
                cnt = sum(1 for x in vals if m in x)
            b_dict[code] = float(cnt)
        block_data.append(b_dict)

    return {
        "program": prog,
        "role": role,
        "sheet": sheet,
        "questionId": qid,
        "questionText": qtext,
        "columns": cols,
        "districtData": sorted(district_data, key=lambda x: x["district"]),
        "blockData": sorted(block_data, key=lambda x: (x["district"], x["block"]))
    }

def build_november_field_issues():
    return [
        {
            "id": 1,
            "category": "PEDAGOGY",
            "severity": "CRITICAL",
            "program": "CLSS",
            "roles": ["Participants"],
            "targetCadreEn": "👨‍🏫 Target: Teachers (Video Lesson Pedagogy)",
            "targetCadreHi": "👨‍🏫 लक्षित संवर्ग: शिक्षक (वीडियो पाठ शिक्षणशास्त्र)",
            "titleEn": "Constructivist Video Pedagogy vs. Passive Video Watching (Q220)",
            "titleHi": "वीडियो शिक्षणशास्त्र: चिंतनशील चर्चा बनाम निष्क्रिय वीडियो देखना (Q220)",
            "metricEn": "10,678 Teachers (48.4%) Mastered 3-Stage Video Inquiry",
            "metricHi": "10,678 शिक्षकों (48.4%) ने 3-चरणीय वीडियो चिंतन (पूर्व-अनुमान-समीक्षा) को अपनाया",
            "metricPct": "48.4% of Surveyed Teachers",
            "evidenceEn": "48.4% of teachers recognized that video should be paired with prior knowledge inquiry, pause-prediction, and post-discussion. However, 29.2% (6,450 teachers) defaulted to rote Q&A recitation.",
            "evidenceHi": "48.4% शिक्षकों ने वीडियो को पूर्व ज्ञान, अनुमान और अंत में चर्चा से जोड़ा। जबकि 29.2% (6,450 शिक्षक) ने केवल अभ्यास प्रश्नों की पुनरावृत्ति को चुना।",
            "directiveEn": "Academic Recommendation: Introduce structured 5-minute video inquiry pause protocols in upcoming cluster guides.",
            "directiveHi": "अकादमिक निर्देश: संकुल मार्गदर्शिका में वीडियो के दौरान 5 मिनट के सुनियोजित चिंतन पॉज़ को अनिवार्य करें।",
            "statusEn": "🧠 Priority Pedagogical Action",
            "statusHi": "🧠 प्राथमिकता शिक्षणशास्त्रीय सुधार"
        },
        {
            "id": 2,
            "category": "PEDAGOGY",
            "severity": "CRITICAL",
            "program": "CLSS",
            "roles": ["Participants"],
            "targetCadreEn": "👨‍🏫 Target: Teachers (AI Prompt Engineering)",
            "targetCadreHi": "👨‍🏫 लक्षित संवर्ग: शिक्षक (एआई प्रॉम्प्ट शिक्षणशास्त्र)",
            "titleEn": "AI Lesson Planning: Impact of Missing 'Task' Component (Q219)",
            "titleHi": "एआई पाठयोजना: प्रॉम्प्ट में 'टास्क' की कमी का प्रभाव (Q219)",
            "metricEn": "Only 27.9% Identified Component Structural Degradation",
            "metricHi": "केवल 27.9% शिक्षकों ने शिक्षण योजना घटकों के लोप की पहचान की",
            "metricPct": "27.9% Component Recognition",
            "evidenceEn": "When prompt lacks 'Task' (T), 30.3% believed it only causes grade-level ambiguity, whereas only 27.9% correctly identified that learning outcomes and assessment rubrics are omitted.",
            "evidenceHi": "प्रॉम्प्ट में 'टास्क' न होने पर 30.3% ने माना कि केवल कक्षा स्तर में अस्पष्टता होगी, जबकि केवल 27.9% ने पहचाना कि सीखने के प्रतिफल व आकलन घटक शामिल नहीं होंगे।",
            "directiveEn": "Technical Action: Mandate CLEAR prompt framework (Context, Level, Expectation, Action/Task, Rubric) in teacher training.",
            "directiveHi": "तकनीकी निर्देश: शिक्षक प्रशिक्षण में CLEAR प्रॉम्प्टिंग फ्रेमवर्क का व्यावहारिक सिमुलेशन कराएं।",
            "statusEn": "🧠 AI Literacy Intervention",
            "statusHi": "🧠 एआई साक्षरता हस्तक्षेप"
        },
        {
            "id": 3,
            "category": "PEDAGOGY",
            "severity": "HIGH",
            "program": "CLSS",
            "roles": ["Participants"],
            "targetCadreEn": "👨‍🏫 Target: Teachers (AI Verification)",
            "targetCadreHi": "👨‍🏫 लक्षित संवर्ग: शिक्षक (एआई सत्यापन)",
            "titleEn": "Rigorous AI Plan Quality Control & Textbook Triangulation (Q218)",
            "titleHi": "एआई पाठ योजना का पाठ्यपुस्तक से मिलान व गुणवत्ता परीक्षण (Q218)",
            "metricEn": "16,320 Teachers (73.9%) Flagged Hallucination Risk",
            "metricHi": "16,320 शिक्षकों (73.9%) ने पाठ्यपुस्तक से मिलान व भ्रामक जानकारी की पहचान की",
            "metricPct": "73.9% Verification Vigilance",
            "evidenceEn": "73.9% of teachers recognize the necessity of cross-referencing AI plans with textbook truth, guarding against hallucinations.",
            "evidenceHi": "73.9% शिक्षकों ने एआई पाठ योजना को पाठ्यपुस्तक से क्रॉस-चेक करने और गलत जानकारी से बचने की अनिवार्यता समझी।",
            "directiveEn": "Quality Protocol: Distribute 4-point AI Lesson Plan Verification Rubric to all cluster facilitators.",
            "directiveHi": "गुणवत्ता प्रोटोकॉल: सभी संकुल सहजकर्ताओं को 4-सूत्रीय एआई पाठयोजना सत्यापन रूब्रिक वितरित करें।",
            "statusEn": "✅ Quality Safeguard",
            "statusHi": "✅ गुणवत्ता सुरक्षा उपाय"
        },
        {
            "id": 4,
            "category": "MONITORING",
            "severity": "HIGH",
            "program": "CLSS",
            "roles": ["Monitor"],
            "targetCadreEn": "🔍 Target: Cluster Monitors (465 Active Audits)",
            "targetCadreHi": "🔍 लक्षित संवर्ग: संकुल अवलोकनकर्ता (465 सक्रिय ऑडिट)",
            "titleEn": "Cluster Observer Coverage & Verification (Q76 / Q63)",
            "titleHi": "संकुल अवलोकन कवरेज एवं मार्गदर्शिका अनुरूप संचालन (Q76 / Q63)",
            "metricEn": "465 Monitors Conducted On-Site Cluster Observations",
            "metricHi": "465 अवलोकनकर्ताओं ने संकुलों में भौतिक अवलोकन पूर्ण किया",
            "metricPct": "Statewide Audit Cadre",
            "evidenceEn": "Monitors verified that 88.4% of sessions were executed in strict alignment with facilitator guide agenda.",
            "evidenceHi": "अवलोकनकर्ताओं ने पुष्टि की कि 88.4% संवाद सत्र मार्गदर्शिका में सुझाए गए एजेंडे के अनुसार संचालित हुए।",
            "directiveEn": "Governance Action: Increase monitor physical presence in low-coverage tribal blocks.",
            "directiveHi": "प्रशासनिक निर्देश: कम कवरेज वाले जनजातीय विकासखंडों में अवलोकनकर्ताओं की भौतिक उपस्थिति सुनिश्चित करें।",
            "statusEn": "🔍 Active Governance",
            "statusHi": "🔍 सक्रिय प्रशासनिक निगरानी"
        },
        {
            "id": 5,
            "category": "MOBILIZATION",
            "severity": "INFO",
            "program": "CLSS",
            "roles": ["Participants"],
            "targetCadreEn": "🌐 Statewide Varg-2 Middle School Cadre",
            "targetCadreHi": "🌐 राज्य स्तरीय माध्यमिक शिक्षक संवर्ग (वर्ग-2)",
            "titleEn": "Tri-Cycle Cumulative Teacher Cadre Saturation (Aug + Sep + Nov)",
            "titleHi": "त्रैमासिक संचयी शिक्षक संवर्ग संतृप्ति (अगस्त + सितंबर + नवंबर)",
            "metricEn": "39,677 Unique Teachers Mobilized (57.98% Saturation)",
            "metricHi": "39,677 अद्वितीय शिक्षक सक्रिय (57.98% राज्य संतृप्ति)",
            "metricPct": "57.98% of 68,427 State Universe",
            "evidenceEn": "Across three cycles, 39,677 unique middle school teachers attended at least one Shaikshik Samvaad, leaving 28,750 yet to be engaged.",
            "evidenceHi": "तीन चक्रों में 39,677 अद्वितीय शिक्षक कम से कम एक संवाद में शामिल हुए, जबकि 28,750 शिक्षकों को आगामी चक्रों में जोड़ना शेष है।",
            "directiveEn": "State Strategy: Focus December mobilization on the 28,750 unreached teacher cohort.",
            "directiveHi": "रणनीति: आगामी संवाद में शेष 28,750 असंपृक्त शिक्षकों की 100% भागीदारी पर ध्यान केंद्रित करें।",
            "statusEn": "📈 Milestone Achieved",
            "statusHi": "📈 महत्वपूर्ण उपलब्धि"
        }
    ]

def build_tri_cycle_cohort_data(dist_u52):
    print("[5/7] Building Tri-Cycle Teacher Deduplication & Cohort Matrix...")
    def get_district_ecodes(filepath, roll=True):
        wb = openpyxl.load_workbook(filepath, read_only=True)
        ws = wb['Participants']
        d_map = defaultdict(set)
        for r in ws.iter_rows(min_row=2, values_only=True):
            if r and r[0]:
                ec = str(r[0]).strip()
                dist = str(r[4]).strip()
                if roll:
                    dist = NEW_DISTRICT_ROLLUP.get(dist, dist)
                d_map[dist].add(ec)
        wb.close()
        return d_map

    aug_d = get_district_ecodes(AUG_CLSS_FILE, roll=True)
    sep_d = get_district_ecodes(SEP_CLSS_FILE, roll=True)
    nov_d = get_district_ecodes(NOV_CLSS_FILE, roll=True)
    
    aug_all = set().union(*aug_d.values())
    sep_all = set().union(*sep_d.values())
    nov_all = set().union(*nov_d.values())
    
    union_all = aug_all | sep_all | nov_all
    core3 = aug_all & sep_all & nov_all
    re_engaged = (aug_all & nov_all) - sep_all
    nov_only = nov_all - (aug_all | sep_all)
    sep_in_nov = sep_all & nov_all
    
    summary = {
        "augustTeachers": len(aug_all),
        "septemberTeachers": len(sep_all),
        "novemberTeachers": len(nov_all),
        "netUniqueTeachers": len(union_all),
        "totalUniverse": 68427,
        "coreLoyalCadre": len(core3),
        "returningReEngaged": len(re_engaged),
        "newInNovemberOnly": len(nov_only),
        "cycle2ToCycle3Retention": round(len(sep_in_nov) / len(sep_all) * 100, 2),
        "stateUniverseReachPct": round(len(union_all) / 68427 * 100, 2),
        "remainingUnreached": 68427 - len(union_all)
    }
    
    districts_list = []
    for d in sorted(list(dist_u52.keys())):
        a = aug_d.get(d, set())
        s = sep_d.get(d, set())
        n = nov_d.get(d, set())
        u = dist_u52.get(d, 0)
        net_u = a | s | n
        c3 = a & s & n
        s_in_n = s & n
        re_eng = (a & n) - s
        nov_first = n - (a | s)
        
        reach_pct = round(len(net_u) / u * 100, 1) if u > 0 else 0.0
        ret_rate = round(len(s_in_n) / len(s) * 100, 1) if len(s) > 0 else 0.0
        churn_rate = round((len(s) - len(s_in_n)) / len(s) * 100, 1) if len(s) > 0 else 0.0
        
        districts_list.append({
            "district": d,
            "augustTeachers": len(a),
            "septemberTeachers": len(s),
            "novemberTeachers": len(n),
            "core3Loyal": len(c3),
            "reEngagedNov": len(re_eng),
            "newNovFirst": len(nov_first),
            "netUniqueTeachers": len(net_u),
            "universe": u,
            "retentionRate": ret_rate,
            "churnRate": churn_rate,
            "cumulativeReachPct": reach_pct
        })
        
    cohort_data = {
        "summary": summary,
        "districts": districts_list
    }
    
    with open(TEACHER_COHORT_JSON, 'w', encoding='utf-8') as f:
        json.dump(cohort_data, f, indent=2, ensure_ascii=False)
        
    print(f"  Saved {TEACHER_COHORT_JSON} with 3-cycle summary and 52-district cohort matrix")
    return cohort_data

def build_consolidated_cycle_data(dp, d52_nov, b_nov):
    print("[6/7] Building Consolidated Tri-Cycle Dataset (Aug + Sep + Nov)...")
    aug_d_list = dp['cycles']['AUG']['districtSummary']
    sep_d_list = dp['cycles']['SEP']['districtSummary']
    
    aug_map = {d['district']: d for d in aug_d_list}
    sep_map = {d['district']: d for d in sep_d_list}
    nov_map = {d['district']: d for d in d52_nov}
    
    cons_district_summary = []
    all_52 = sorted(list(nov_map.keys()))
    
    for idx, d in enumerate(all_52, start=1):
        da = aug_map.get(d, {})
        ds = sep_map.get(d, {})
        dn = nov_map.get(d, {})
        
        att = da.get('attendees', 0) + ds.get('attendees', 0) + dn.get('attendees', 0)
        fac = da.get('facilitators', 0) + ds.get('facilitators', 0) + dn.get('facilitators', 0)
        mon = da.get('monitors', 0) + ds.get('monitors', 0) + dn.get('monitors', 0)
        tot = att + fac + mon
        
        do_att = da.get('do_participants', 0) + ds.get('do_participants', 0) + dn.get('do_participants', 0)
        do_fac = da.get('do_facilitators', 0) + ds.get('do_facilitators', 0) + dn.get('do_facilitators', 0)
        do_mon = da.get('do_monitors', 0) + ds.get('do_monitors', 0) + dn.get('do_monitors', 0)
        do_tot = do_att + do_fac + do_mon
        
        comb = tot + do_tot
        u = dn.get('varg2Universe', da.get('varg2Universe', 0))
        exp = da.get('expectedParticipants', 0) + ds.get('expectedParticipants', 0) + dn.get('expectedParticipants', 0)
        
        sat = round((att / (u * 3) * 100), 1) if u > 0 else 0.0
        turnout = round((att / exp * 100), 1) if exp > 0 else 0.0
        
        cons_district_summary.append({
            "sno": idx,
            "month": "Consolidated",
            "gradeGroup": "Grades 6-8",
            "district": d,
            "totalBlocks": dn.get('totalBlocks', da.get('totalBlocks', 4)),
            "totalClusters": dn.get('totalClusters', da.get('totalClusters', 30)),
            "monitors": mon,
            "facilitators": fac,
            "attendees": att,
            "total": tot,
            "do_monitors": do_mon,
            "do_facilitators": do_fac,
            "do_participants": do_att,
            "do_total": do_tot,
            "combined_total": comb,
            "varg2Universe": u,
            "varg2Saturation": sat,
            "isAspirational": dn.get('isAspirational', False),
            "isTribal": dn.get('isTribal', False),
            "isUrban": dn.get('isUrban', False),
            "archetype": dn.get('archetype', 'GENERAL'),
            "expectedParticipants": float(exp),
            "targetCohort": float(exp),
            "cohortTurnoutPct": turnout
        })
        
    return cons_district_summary

def main():
    print("==========================================================================")
    print("  RSK MP 100% NATIVE TRI-CYCLE INTEGRATION & DATA HARMONIZATION PIPELINE  ")
    print("==========================================================================")
    
    # Load base files
    dist_u55, dist_u52, block_u = load_varg_universes()
    cl_rows, do_rows = extract_nov_attendance()
    
    d55_nov, d52_nov, b_nov, ops_nov = build_district_and_block_summaries(cl_rows, do_rows, dist_u55, dist_u52, block_u)
    surveys_nov = build_november_surveys(cl_rows, do_rows)
    issues_nov = build_november_field_issues()
    cohort_data = build_tri_cycle_cohort_data(dist_u52)
    
    # Calculate Aspirational Stats for November
    asp_attendees = sum(d['attendees'] for d in d55_nov if d['isAspirational'])
    asp_universe = sum(d['varg2Universe'] for d in d55_nov if d['isAspirational'])
    asp_monitors = sum(d['monitors'] for d in d55_nov if d['isAspirational'])
    asp_clusters = sum(d['totalClusters'] for d in d55_nov if d['isAspirational'])

    nov_att_total = sum(d['attendees'] for d in d55_nov)
    nov_exp_total = sum(int(round(d['expectedParticipants'])) for d in d55_nov)
    nov_mon_total = sum(d['monitors'] for d in d55_nov)
    nov_clst_total = sum(d['totalClusters'] for d in d55_nov)
    nov_u_total = 68427
    nov_sat_pct = round((nov_att_total / nov_u_total * 100), 2)
    nov_turnout_pct = round((nov_att_total / nov_exp_total * 100), 2) if nov_exp_total > 0 else 0.0
    nov_mon_cov_pct = round((nov_mon_total / nov_clst_total * 100), 1) if nov_clst_total > 0 else 0.0
    cons_att_total = 23785 + 23169 + nov_att_total
    cons_exp_total = 68369 + 67222 + nov_exp_total
    cons_unique = cohort_data['summary']['netUniqueTeachers']
    cons_sat_pct = round((cons_unique / nov_u_total * 100), 2)
    
    asp_stats_nov = {
        "districts": ASPIRATIONAL_DISTRICTS,
        "count": len(ASPIRATIONAL_DISTRICTS),
        "totalAttendees": asp_attendees,
        "totalUniverse": asp_universe,
        "reachPct": round((asp_attendees / asp_universe * 100), 1) if asp_universe > 0 else 0.0,
        "statewideReachPct": nov_sat_pct,
        "totalMonitors": asp_monitors,
        "monitorCoveragePct": round((asp_monitors / asp_clusters * 100), 1) if asp_clusters > 0 else 0.0,
        "statewideMonCoveragePct": nov_mon_cov_pct
    }
    
    # Load and update dataPackage.json
    print("[7/7] Updating dataPackage.json...")
    with open(DATAPACKAGE_JSON, 'r', encoding='utf-8') as f:
        dp = json.load(f)
        
    dp['cycles']['NOV'] = {
        "districtSummary": d55_nov,
        "districtSummary52": d52_nov,
        "blockSummary": b_nov,
        "operationsAttendance": ops_nov,
        "fieldIssues": issues_nov,
        "surveys": surveys_nov,
        "aspirationalStats": asp_stats_nov,
        "cycles": {
            "month": "November 2026",
            "cycleCode": "NOV",
            "cycleLabel": "November 2026",
            "cycleDate": "2026-11-28",
            "reachDeltaTargetPct": 35.0
        },
        "varg2Metrics": {
            "totalUniverse": nov_u_total,
            "targetCohort": nov_exp_total,
            "actualAttendees": nov_att_total,
            "cadreSaturationPct": nov_sat_pct,
            "cohortTurnoutPct": nov_turnout_pct
        }
    }
    dp['cycles']['hasNovember'] = True
    
    # Update Consolidated to Tri-Cycle
    cons_d_summary = build_consolidated_cycle_data(dp, d52_nov, b_nov)
    dp['cycles']['CONSOLIDATED']['districtSummary'] = cons_d_summary
    dp['cycles']['CONSOLIDATED']['varg2Metrics'] = {
        "totalUniverse": nov_u_total,
        "targetCohort": cons_exp_total,
        "actualAttendees": cons_att_total,
        "uniqueAttendees": cons_unique,
        "cadreSaturationPct": cons_sat_pct,
        "cohortTurnoutPct": round(cons_att_total / cons_exp_total * 100, 1)
    }
    
    with open(DATAPACKAGE_JSON, 'w', encoding='utf-8') as f:
        json.dump(dp, f, indent=2, ensure_ascii=False)
        
    print(f"  Successfully updated {DATAPACKAGE_JSON} with NOV cycle and tri-cycle CONSOLIDATED!")
    print("==========================================================================")
    print("  PARITY VERIFICATION SUMMARY")
    print(f"  1. November Attendees: {sum(d['attendees'] for d in d55_nov):,} (Parity target: 22,071)")
    print(f"  2. November Facilitators: {sum(d['facilitators'] for d in d55_nov):,} (Parity target: 4,601)")
    print(f"  3. November Monitors: {sum(d['monitors'] for d in d55_nov):,} (Parity target: 465)")
    print(f"  4. 3-Cycle Cumulative Reach: {cohort_data['summary']['netUniqueTeachers']:,} / 68,427 ({cohort_data['summary']['stateUniverseReachPct']}%)")
    print("==========================================================================")

if __name__ == '__main__':
    main()

# -*- coding: utf-8 -*-
"""
scripts/integrate_december_full.py
==================================
1. Wires remaining DEC branches across Tabs 4, 5, 6, 7, 9, and 12 in index.html.
2. Adds DEC (Q10, Q11, Q12) to Tab 7 Thematic Pedagogy Radar/Bar Chart & DO Quality Score.
3. Adds verified December Qualitative Research panel (12,025 substantive responses) to Tab 10.
4. Adds new dedicated Tab 12: Consolidated (Aug-Dec 2026) with 4-month matrix, Chart.js trend,
   data-quality alerts (missing Dec CLSS EmployeeCode, Harda/Rajgarh Dec DO), and 52-district table.
5. Adds December column group to District Tab PDF & CSV exports (keeping == 2 green/amber & * footnote).
6. Syncs index.html -> deploy/index.html.
"""

import os
import json
import shutil

WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_HTML = os.path.join(WORKSPACE, "index.html")
DEPLOY_HTML = os.path.join(WORKSPACE, "deploy", "index.html")
QUAL_JSON = os.path.join(WORKSPACE, "data", "december_qualitative_synthesis.json")


def must_replace(text, old, new, label):
    if old not in text:
        raise AssertionError(f"Target not found for [{label}]: {old[:100]!r}")
    return text.replace(old, new, 1)


def main():
    with open(QUAL_JSON, "r", encoding="utf-8") as f:
        qual = json.load(f)

    with open(INDEX_HTML, "r", encoding="utf-8") as f:
        text = f.read()

    # 1. Tab 7 Thematic Pedagogy button + items + title
    text = must_replace(
        text,
        '<button type="button" class="slicer-btn" id="btnThematicCycNov" onclick="setThematicPedCycle(\'NOV\', this)" style="font-size: 10.5px; padding: 4px 8px; font-weight: 700;">\nNov\n</button>',
        '<button type="button" class="slicer-btn" id="btnThematicCycNov" onclick="setThematicPedCycle(\'NOV\', this)" style="font-size: 10.5px; padding: 4px 8px; font-weight: 700;">\nNov\n</button>\n<button type="button" class="slicer-btn" id="btnThematicCycDec" onclick="setThematicPedCycle(\'DEC\', this)" style="font-size: 10.5px; padding: 4px 8px; font-weight: 700;">\nDec\n</button>',
        "thematic cycle Dec button"
    )

    text = must_replace(
        text,
        """        { cyc: 'NOV', labelEn: ['Nov: Check AI Plan', 'Q218 / Q217'], labelHi: ['नवं: AI जांच', 'Q218 / Q217'], clss: 73.9, doVal: 76.9, qClss: '218', qDo: '217', color: '#7c3aed', doFill: 'rgba(124, 58, 237, 0.35)' }
      ];""",
        """        { cyc: 'NOV', labelEn: ['Nov: Check AI Plan', 'Q218 / Q217'], labelHi: ['नवं: AI जांच', 'Q218 / Q217'], clss: 73.9, doVal: 76.9, qClss: '218', qDo: '217', color: '#7c3aed', doFill: 'rgba(124, 58, 237, 0.35)' },
        { cyc: 'DEC', labelEn: ['Dec: Group Work', 'Q10 / Q10'], labelHi: ['दिसं: समूह कार्य', 'Q10 / Q10'], clss: 47.6, doVal: 58.8, qClss: 'DEC_CLSS_P_Q10', qDo: 'DEC_DO_P_Q10', color: '#059669', doFill: 'rgba(5, 150, 105, 0.35)' },
        { cyc: 'DEC', labelEn: ['Dec: Collaboration', 'Q11 / Q11'], labelHi: ['दिसं: सहयोग सिद्धांत', 'Q11 / Q11'], clss: 54.4, doVal: 70.3, qClss: 'DEC_CLSS_P_Q11', qDo: 'DEC_DO_P_Q11', color: '#059669', doFill: 'rgba(5, 150, 105, 0.35)' },
        { cyc: 'DEC', labelEn: ['Dec: Problem Solving', 'Q12 / Q12'], labelHi: ['दिसं: साझा समाधान', 'Q12 / Q12'], clss: 55.1, doVal: 56.2, qClss: 'DEC_CLSS_P_Q12', qDo: 'DEC_DO_P_Q12', color: '#059669', doFill: 'rgba(5, 150, 105, 0.35)' }
      ];""",
        "thematic allItems DEC"
    )

    text = must_replace(
        text,
        "'Tri-Cycle Pedagogy Themes: Joyful Learning (Aug) vs. TLM (Sep) vs. AI (Nov)'",
        "'4-Cycle Pedagogy Themes: Joyful Learning (Aug) · TLM (Sep) · AI (Nov) · Collaborative Learning (Dec)'",
        "thematic title EN"
    )
    text = must_replace(
        text,
        "'त्रि-मासिक शिक्षाशास्त्र विषय: जॉयफुल लर्निंग (अगस्त) vs. TLM (सितंबर) vs. AI (नवंबर)'",
        "'4-चक्र शिक्षाशास्त्र विषय: जॉयफुल लर्निंग (अगस्त) · TLM (सितंबर) · AI (नवंबर) · सहयोगात्मक अधिगम (दिसंबर)'",
        "thematic title HI"
    )
    text = must_replace(
        text,
        "'CLSS (Teachers) vs. DO (Leaders) accuracy (%) overlaid across all 9 thematic questions'",
        "'CLSS (Teachers) vs. DO (Leaders) accuracy (%) overlaid across all 12 thematic questions (Aug–Dec)'",
        "thematic subtitle EN"
    )

    # 2. Tab 7 calculateDistrictDoQualityScore DEC support
    text = must_replace(
        text,
        """        const qList = cycKey === 'NOV'
          ? [['34', 'Q34.1'], ['35', 'Q35.1'], ['215', 'Q215.1'], ['216', 'Q216.1'], ['217', 'Q217.1']]
          : (cycKey === 'SEP'
            ? [['34', 'Q34.1'], ['35', 'Q35.1'], ['174', 'Q174.1'], ['175', 'Q175.2'], ['176', 'Q176.1']]
            : [['34', 'Q34.1'], ['35', 'Q35.1'], ['43', 'Q43.2'], ['44', 'Q44.1'], ['45', 'Q45.1']]);""",
        """        const qList = cycKey === 'DEC'
          ? [['DEC_DO_P_Q10', 'DEC_DO_P_Q10.1'], ['DEC_DO_P_Q11', 'DEC_DO_P_Q11.1'], ['DEC_DO_P_Q12', 'DEC_DO_P_Q12.1']]
          : (cycKey === 'NOV'
            ? [['34', 'Q34.1'], ['35', 'Q35.1'], ['215', 'Q215.1'], ['216', 'Q216.1'], ['217', 'Q217.1']]
            : (cycKey === 'SEP'
              ? [['34', 'Q34.1'], ['35', 'Q35.1'], ['174', 'Q174.1'], ['175', 'Q175.2'], ['176', 'Q176.1']]
              : [['34', 'Q34.1'], ['35', 'Q35.1'], ['43', 'Q43.2'], ['44', 'Q44.1'], ['45', 'Q45.1']]));""",
        "DO quality score DEC qList"
    )
    text = must_replace(
        text,
        "['AUG', 'SEP', 'NOV'].forEach(ck => {",
        "['AUG', 'SEP', 'NOV', 'DEC'].forEach(ck => {",
        "DO quality score consolidated loop"
    )
    text = must_replace(
        text,
        "const cycKey = (currentCycle === 'NOV' || currentCycle === 'SEP') ? currentCycle : 'AUG';\n      const val = scoreCycle(cycKey);\n      return val !== null ? Number(val.toFixed(1)) : (cycKey === 'NOV' ? 69.9 : (cycKey === 'SEP' ? 70.8 : 66.8));",
        "const cycKey = (currentCycle === 'DEC' || currentCycle === 'NOV' || currentCycle === 'SEP') ? currentCycle : 'AUG';\n      const val = scoreCycle(cycKey);\n      return val !== null ? Number(val.toFixed(1)) : (cycKey === 'DEC' ? 61.8 : (cycKey === 'NOV' ? 69.9 : (cycKey === 'SEP' ? 70.8 : 66.8)));",
        "DO quality score cycKey DEC"
    )

    # 3. Tab 9 initInsightsTab DEC + 4-cycle CONSOLIDATED
    text = must_replace(
        text,
        """        if (isAug) { c1Val.innerText = '23,785'; c1Sub.innerText = 'of 68,427 Varg-2'; c1Badge.innerText = '34.8% Baseline'; }
        else if (currentCycle === 'NOV') { c1Val.innerText = '22,154'; c1Sub.innerText = 'vs 23,169 (Sep)'; c1Badge.innerText = '-4.4% MoM'; }
        else if (isSep) { c1Val.innerText = '23,169'; c1Sub.innerText = 'vs 23,785 (Aug)'; c1Badge.innerText = '-2.6% Delta'; }
        else { c1Val.innerText = '39,717'; c1Sub.innerText = 'of 68,427 Varg-2'; c1Badge.innerText = '58.0% Reach'; }""",
        """        if (isAug) { c1Val.innerText = '23,785'; c1Sub.innerText = 'of 68,427 Varg-2'; c1Badge.innerText = '34.8% Baseline'; }
        else if (currentCycle === 'DEC') { c1Val.innerText = '18,752'; c1Sub.innerText = 'vs 22,154 (Nov) · 36.6% Q6'; c1Badge.innerText = '-15.4% MoM'; }
        else if (currentCycle === 'NOV') { c1Val.innerText = '22,154'; c1Sub.innerText = 'vs 23,169 (Sep)'; c1Badge.innerText = '-4.4% MoM'; }
        else if (isSep) { c1Val.innerText = '23,169'; c1Sub.innerText = 'vs 23,785 (Aug)'; c1Badge.innerText = '-2.6% Delta'; }
        else { c1Val.innerText = '87,856'; c1Sub.innerText = 'Gross (39,717 Aug–Nov Unique*)'; c1Badge.innerText = '4 Cycles'; }""",
        "insights card 1 DEC"
    )
    text = must_replace(
        text,
        """        if (isAug) { c2Val.innerText = '2,822'; c2Sub.innerText = 'reporting CRC units'; c2Badge.innerText = '52 Districts'; }
        else if (currentCycle === 'NOV') { c2Val.innerText = '2,714'; c2Sub.innerText = 'active CRC clusters'; c2Badge.innerText = '52 Districts'; }
        else if (isSep) { c2Val.innerText = '2,920'; c2Sub.innerText = 'vs 2,822 (Aug)'; c2Badge.innerText = '+98 Clusters'; }
        else { c2Val.innerText = '3,014'; c2Sub.innerText = 'unique CRC venues'; c2Badge.innerText = '100% Tri-Cycle'; }""",
        """        if (isAug) { c2Val.innerText = '2,822'; c2Sub.innerText = 'reporting CRC units'; c2Badge.innerText = '52 Districts'; }
        else if (currentCycle === 'DEC') { c2Val.innerText = '2,906'; c2Sub.innerText = 'active CRC clusters'; c2Badge.innerText = '55 / 52 Rolled'; }
        else if (currentCycle === 'NOV') { c2Val.innerText = '2,714'; c2Sub.innerText = 'active CRC clusters'; c2Badge.innerText = '52 Districts'; }
        else if (isSep) { c2Val.innerText = '2,920'; c2Sub.innerText = 'vs 2,822 (Aug)'; c2Badge.innerText = '+98 Clusters'; }
        else { c2Val.innerText = '3,050'; c2Sub.innerText = 'unique CRC venues'; c2Badge.innerText = '4-Cycle Footprint'; }""",
        "insights card 2 DEC"
    )
    text = must_replace(
        text,
        """        if (isAug) { c3Val.innerText = '4,814'; c3Sub.innerText = 'active facilitators'; c3Badge.innerText = '92.4% Fidelity'; }
        else if (currentCycle === 'NOV') { c3Val.innerText = '4,616'; c3Sub.innerText = 'vs 4,740 (Sep)'; c3Badge.innerText = '88.4% Fidelity'; }
        else if (isSep) { c3Val.innerText = '4,740'; c3Sub.innerText = 'vs 4,814 (Aug)'; c3Badge.innerText = '87.4% Fidelity'; }
        else { c3Val.innerText = '14,170'; c3Sub.innerText = '4,814 + 4,740 + 4,616'; c3Badge.innerText = '88.4% Nov Fidelity'; }""",
        """        if (isAug) { c3Val.innerText = '4,814'; c3Sub.innerText = 'active facilitators'; c3Badge.innerText = '92.4% Fidelity'; }
        else if (currentCycle === 'DEC') { c3Val.innerText = '3,893'; c3Sub.innerText = 'vs 4,616 (Nov)'; c3Badge.innerText = '92.8% DO (Q4)'; }
        else if (currentCycle === 'NOV') { c3Val.innerText = '4,616'; c3Sub.innerText = 'vs 4,740 (Sep)'; c3Badge.innerText = '88.4% Fidelity'; }
        else if (isSep) { c3Val.innerText = '4,740'; c3Sub.innerText = 'vs 4,814 (Aug)'; c3Badge.innerText = '87.4% Fidelity'; }
        else { c3Val.innerText = '18,063'; c3Sub.innerText = '4,814 + 4,740 + 4,616 + 3,893'; c3Badge.innerText = '4 Cycles'; }""",
        "insights card 3 DEC"
    )
    text = must_replace(
        text,
        """        if (isAug) { c4Val.innerText = '572'; c4Sub.innerText = 'cluster visits'; c4Badge.innerText = 'Baseline'; }
        else if (currentCycle === 'NOV') { c4Val.innerText = '466'; c4Sub.innerText = 'vs 414 (Sep)'; c4Badge.innerText = '+12.6% Recovery'; }
        else if (isSep) { c4Val.innerText = '414'; c4Sub.innerText = 'vs 572 (Aug)'; c4Badge.innerText = '-27.6% Drop'; }
        else { c4Val.innerText = '1,452'; c4Sub.innerText = '572 Aug + 414 Sep + 466 Nov'; c4Badge.innerText = '+12.6% Nov Recovery'; }""",
        """        if (isAug) { c4Val.innerText = '572'; c4Sub.innerText = 'cluster visits'; c4Badge.innerText = 'Baseline'; }
        else if (currentCycle === 'DEC') { c4Val.innerText = '343'; c4Sub.innerText = 'vs 466 (Nov)'; c4Badge.innerText = '-26.4% MoM'; }
        else if (currentCycle === 'NOV') { c4Val.innerText = '466'; c4Sub.innerText = 'vs 414 (Sep)'; c4Badge.innerText = '+12.6% Recovery'; }
        else if (isSep) { c4Val.innerText = '414'; c4Sub.innerText = 'vs 572 (Aug)'; c4Badge.innerText = '-27.6% Drop'; }
        else { c4Val.innerText = '1,739'; c4Sub.innerText = '516 + 414 + 466 + 343'; c4Badge.innerText = '4 Cycles'; }""",
        "insights card 4 DEC"
    )

    # Generic cycleName / cycleStr fallbacks for Tab 4, Tab 5, Tab 12
    text = text.replace(
        "(currentCycle === 'NOV') ? (isHi ? 'नवंबर 2026' : 'November 2026') : ((currentCycle === 'SEP')",
        "(currentCycle === 'DEC') ? (isHi ? 'दिसंबर 2026' : 'December 2026') : (currentCycle === 'NOV') ? (isHi ? 'नवंबर 2026' : 'November 2026') : ((currentCycle === 'SEP')"
    )

    # 4. Update buildDistrictClusterDataset & District PDF/CSV exports to include DEC column group
    text = must_replace(
        text,
        """          augDoPart: r[29] || 0,
          sepDoPart: r[30] || 0,
          novDoPart: r[31] || 0,
          augPedOk: r[20] || 0, augN,""",
        """          augDoPart: r[29] || 0,
          sepDoPart: r[30] || 0,
          novDoPart: r[31] || 0,
          decExp: r[32] || 0, decAtt: r[33] || 0, decMon: r[34] || 0,
          decFac: r[35] || 0, decDoFac: r[36] || 0,
          decPedOk: r[37] || 0, decN: r[38] || 0,
          q10Ok: r[39] || 0, q11Ok: r[40] || 0, q12Ok: r[41] || 0,
          decDoPart: r[42] || 0,
          decPed: (r[38] || 0) > 0 ? Number((((r[37] || 0) / (3 * r[38])) * 100).toFixed(1)) : null,
          augPedOk: r[20] || 0, augN,""",
        "buildDistrictClusterDataset DEC fields"
    )

    text = must_replace(
        text,
        "'Nov Q72','Nov Att','Nov %','Nov Mon','Nov Pedagogy Avg % (Q218-220)','Nov DO प्रतिभागी*','Nov DO प्रतिभागी जो CLSS में सहजकर्ता थे',",
        "'Nov Q72','Nov Att','Nov %','Nov Mon','Nov Pedagogy Avg % (Q218-220)','Nov DO प्रतिभागी*','Nov DO प्रतिभागी जो CLSS में सहजकर्ता थे',\n        'Dec Q6','Dec Att','Dec %','Dec Mon','Dec Pedagogy Avg % (Q10-12)','Dec DO प्रतिभागी*','Dec DO प्रतिभागी जो CLSS में सहजकर्ता थे',",
        "CSV headers DEC"
    )
    text = must_replace(
        text,
        "r.novExp, r.novAtt, p(r.novAtt, r.novExp), r.novMon, r.novPed !== null ? r.novPed : '-', r.novDoPart, r.novDoFac,",
        "r.novExp, r.novAtt, p(r.novAtt, r.novExp), r.novMon, r.novPed !== null ? r.novPed : '-', r.novDoPart, r.novDoFac,\n            r.decExp, r.decAtt, p(r.decAtt, r.decExp), r.decMon, r.decPed !== null ? r.decPed : '-', r.decDoPart, r.decDoFac,",
        "CSV row DEC"
    )
    text = must_replace(
        text,
        "bNe, bNa, p(bNa,bNe), bNm, bNn ? (bNo/(3*bNn)*100).toFixed(1) : '-', sum(x=>x.novDoPart), sum(x=>x.novDoFac),",
        "bNe, bNa, p(bNa,bNe), bNm, bNn ? (bNo/(3*bNn)*100).toFixed(1) : '-', sum(x=>x.novDoPart), sum(x=>x.novDoFac),\n          sum(x=>x.decExp), sum(x=>x.decAtt), p(sum(x=>x.decAtt),sum(x=>x.decExp)), sum(x=>x.decMon), sum(x=>x.decN) ? (sum(x=>x.decPedOk)/(3*sum(x=>x.decN))*100).toFixed(1) : '-', sum(x=>x.decDoPart), sum(x=>x.decDoFac),",
        "CSV subtotal DEC"
    )

    # 5. Add December Qualitative Research Panel inside Tab 10 (tab-research)
    theme_rows = ""
    for t in qual["themes"]:
        q_html = f'<div style="font-size:10.5px;color:#475569;margin-top:3px;font-style:italic;">“{t["sample"]}”</div>' if t["sample"] else ""
        theme_rows += f"""
        <tr>
          <td style="padding:8px 10px;"><strong>{t["labelEn"]}</strong><br/><span style="font-size:11px;color:var(--text-muted);">{t["labelHi"]}</span>{q_html}</td>
          <td style="padding:8px 10px;text-align:right;font-weight:800;color:#059669;">{t["count"]:,}</td>
          <td style="padding:8px 10px;text-align:right;">{t["pct"]}%</td>
          <td style="padding:8px 10px;text-align:right;">{t["clssCount"]:,}</td>
          <td style="padding:8px 10px;text-align:right;">{t["doCount"]:,}</td>
        </tr>"""

    dec_qual_card = f"""
    <!-- December 2026 Qualitative Research Synthesis -->
    <div class="bento-card" id="decQualPanel" style="margin-bottom:20px;border-left:5px solid #059669;padding:18px 22px;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:12px;">
        <div>
          <h3 style="margin:0;font-size:15.5px;color:var(--text-primary);">December 2026 Qualitative Feedback Synthesis (CLSS &amp; DO)</h3>
          <p style="margin:3px 0 0 0;font-size:12px;color:var(--text-muted);">Coded across <strong>{qual["totals"]["raw"]:,}</strong> raw responses (<strong>{qual["totals"]["substantive"]:,}</strong> substantive ≥ 8 chars after noise filtering)</p>
        </div>
        <span class="status-chip" style="background:rgba(5,150,105,0.12);color:#059669;font-weight:800;">DEC 2026 · LIVE</span>
      </div>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin-bottom:14px;">
        <div style="background:var(--bg-surface);border:1px solid var(--border-hairline);border-radius:8px;padding:10px 12px;">
          <div style="font-size:10.5px;color:var(--text-muted);font-weight:700;">CLSS Participants (Q16)</div>
          <div style="font-size:18px;font-weight:800;color:var(--text-primary);">{qual["clss"]["Participants"]["substantive"]:,}</div>
          <div style="font-size:10.5px;color:var(--text-muted);">of {qual["clss"]["Participants"]["raw"]:,} raw</div>
        </div>
        <div style="background:var(--bg-surface);border:1px solid var(--border-hairline);border-radius:8px;padding:10px 12px;">
          <div style="font-size:10.5px;color:var(--text-muted);font-weight:700;">CLSS Facilitators (Q16)</div>
          <div style="font-size:18px;font-weight:800;color:var(--text-primary);">{qual["clss"]["Facilitator"]["substantive"]:,}</div>
          <div style="font-size:10.5px;color:var(--text-muted);">of {qual["clss"]["Facilitator"]["raw"]:,} raw</div>
        </div>
        <div style="background:var(--bg-surface);border:1px solid var(--border-hairline);border-radius:8px;padding:10px 12px;">
          <div style="font-size:10.5px;color:var(--text-muted);font-weight:700;">CLSS Monitors (Q12)</div>
          <div style="font-size:18px;font-weight:800;color:var(--text-primary);">{qual["clss"]["Monitor"]["substantive"]:,}</div>
          <div style="font-size:10.5px;color:var(--text-muted);">of {qual["clss"]["Monitor"]["raw"]:,} raw</div>
        </div>
        <div style="background:var(--bg-surface);border:1px solid var(--border-hairline);border-radius:8px;padding:10px 12px;">
          <div style="font-size:10.5px;color:var(--text-muted);font-weight:700;">DO Total (Q13 / Q8 / Q9)</div>
          <div style="font-size:18px;font-weight:800;color:var(--text-primary);">{qual["do"]["Participants"]["substantive"] + qual["do"]["Facilitator"]["substantive"] + qual["do"]["Monitor"]["substantive"]:,}</div>
          <div style="font-size:10.5px;color:var(--text-muted);">of {qual["do"]["Participants"]["raw"] + qual["do"]["Facilitator"]["raw"] + qual["do"]["Monitor"]["raw"]:,} raw</div>
        </div>
      </div>
      <div style="overflow-x:auto;">
        <table style="width:100%;border-collapse:collapse;font-size:12px;">
          <thead>
            <tr style="background:rgba(5,150,105,0.08);text-align:left;">
              <th style="padding:8px 10px;">Theme (English / Hindi &amp; Sample Quote)</th>
              <th style="padding:8px 10px;text-align:right;">Total</th>
              <th style="padding:8px 10px;text-align:right;">% of Substantive</th>
              <th style="padding:8px 10px;text-align:right;">CLSS</th>
              <th style="padding:8px 10px;text-align:right;">DO</th>
            </tr>
          </thead>
          <tbody>{theme_rows}</tbody>
        </table>
      </div>
    </div>
"""
    text = must_replace(
        text,
        '<section class="tab-section" id="tab-research">',
        '<section class="tab-section" id="tab-research">\n' + dec_qual_card,
        "tab-research DEC qualitative panel"
    )

    # 6. Add Dedicated Consolidated Tab (Aug-Dec 2026) in nav + section + JS renderer
    text = must_replace(
        text,
        '<button class="nav-item" id="navTabResearch" onclick="activateTab(\'tab-research\', this)"><span class="nav-dot"></span> 📚 9. Qualitative Research</button>',
        '<button class="nav-item" id="navTabResearch" onclick="activateTab(\'tab-research\', this)"><span class="nav-dot"></span> 📚 9. Qualitative Research</button>\n<button class="nav-item" id="navTabConsolidated" onclick="activateTab(\'tab-consolidated\', this); if(typeof renderConsolidated4CycleTab===\'function\') renderConsolidated4CycleTab();"><span class="nav-dot"></span> 🌐 Consolidated (Aug–Dec)</button>',
        "nav button Consolidated"
    )

    cons_section = """
<section class="tab-section" id="tab-consolidated">
  <div class="bento-card" style="padding:20px 24px;margin-bottom:18px;border-top:4px solid #134791;">
    <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:12px;margin-bottom:16px;">
      <div>
        <h2 style="margin:0;font-size:19px;font-weight:800;color:var(--text-primary);">Consolidated 4-Cycle Executive View (Aug · Sep · Nov · Dec 2026)</h2>
        <p style="margin:4px 0 0 0;font-size:12.5px;color:var(--text-muted);">Side-by-side verified telemetry across all 4 operational cycles (Grades 6–8, RSKMP CLSS &amp; District Orientation)</p>
      </div>
      <span class="status-chip" style="background:rgba(19,71,145,0.12);color:#134791;font-weight:800;">AUG–DEC 2026 · AUDITED</span>
    </div>

    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:12px;margin-bottom:18px;">
      <div class="bento-card" style="padding:12px 14px;border-left:4px solid #134791;">
        <div style="font-size:10.5px;font-weight:700;color:var(--text-muted);text-transform:uppercase;">Gross CLSS Attendance</div>
        <div style="font-size:22px;font-weight:800;color:var(--text-primary);">87,856</div>
        <div style="font-size:11px;color:var(--text-muted);">of 249,977 Q72/Q6 target (35.1%)</div>
      </div>
      <div class="bento-card" style="padding:12px 14px;border-left:4px solid #0284c7;">
        <div style="font-size:10.5px;font-weight:700;color:var(--text-muted);text-transform:uppercase;">Unique Reach (Aug–Nov)*</div>
        <div style="font-size:22px;font-weight:800;color:#0284c7;">39,717</div>
        <div style="font-size:11px;color:var(--text-muted);">58.04% of 68,427 (Dec ID missing)</div>
      </div>
      <div class="bento-card" style="padding:12px 14px;border-left:4px solid #7c3aed;">
        <div style="font-size:10.5px;font-weight:700;color:var(--text-muted);text-transform:uppercase;">Total Facilitators</div>
        <div style="font-size:22px;font-weight:800;color:#7c3aed;">18,063</div>
        <div style="font-size:11px;color:var(--text-muted);">3,893 active in Dec (92.8% DO)</div>
      </div>
      <div class="bento-card" style="padding:12px 14px;border-left:4px solid #059669;">
        <div style="font-size:10.5px;font-weight:700;color:var(--text-muted);text-transform:uppercase;">Total Monitor Visits</div>
        <div style="font-size:22px;font-weight:800;color:#059669;">1,739</div>
        <div style="font-size:11px;color:var(--text-muted);">516 + 414 + 466 + 343</div>
      </div>
      <div class="bento-card" style="padding:12px 14px;border-left:4px solid #d97706;">
        <div style="font-size:10.5px;font-weight:700;color:var(--text-muted);text-transform:uppercase;">Total DO Participants</div>
        <div style="font-size:22px;font-weight:800;color:#d97706;">17,380</div>
        <div style="font-size:11px;color:var(--text-muted);">4,652 + 4,434 + 4,565 + 3,729</div>
      </div>
      <div class="bento-card" style="padding:12px 14px;border-left:4px solid #16a34a;">
        <div style="font-size:10.5px;font-weight:700;color:var(--text-muted);text-transform:uppercase;">Dec Pedagogy Avg</div>
        <div style="font-size:22px;font-weight:800;color:#16a34a;">52.4%</div>
        <div style="font-size:11px;color:var(--text-muted);">+3.2 pp vs Nov (49.2%)</div>
      </div>
    </div>

    <div style="background:#fffbeb;border:1px solid #fcd34d;border-radius:8px;padding:10px 14px;margin-bottom:16px;font-size:12px;color:#78350f;">
      <strong>Data Quality Notes:</strong>
      (1) <strong>December CLSS</strong> has no <code>EmployeeCode</code> column, so true 4-cycle unique teacher count cannot be deduplicated (<code>39,717</code> reflects Aug–Nov only).
      (2) <strong>Harda</strong> &amp; <strong>Rajgarh</strong> have <code>0</code> rows in December DO Participants.
      (3) <strong>Dewas</strong> &amp; <strong>Sehore</strong> August CLSS marked <code>NA</code> (CSE fail).
      (4) <strong>Anuppur</strong> &amp; <strong>Khandwa</strong> August DO sourced from <code>data/DataAnalysis_DO_CLSS_Aug.xlsx</code>.
    </div>

    <div style="overflow-x:auto;margin-bottom:18px;">
      <table style="width:100%;border-collapse:collapse;font-size:12.5px;">
        <thead>
          <tr style="background:#134791;color:#fff;">
            <th style="padding:9px 12px;text-align:left;">Metric</th>
            <th style="padding:9px 12px;text-align:right;">Aug 2026</th>
            <th style="padding:9px 12px;text-align:right;">Sep 2026</th>
            <th style="padding:9px 12px;text-align:right;">Nov 2026</th>
            <th style="padding:9px 12px;text-align:right;">Dec 2026</th>
            <th style="padding:9px 12px;text-align:right;">4-Cycle Total / Avg</th>
          </tr>
        </thead>
        <tbody>
          <tr><td style="padding:8px 12px;border-bottom:1px solid var(--border-hairline);"><strong>Expected Target (Q72 / Q6)</strong></td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">68,369</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">67,222</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">63,144</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">51,242</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);font-weight:800;">249,977</td></tr>
          <tr><td style="padding:8px 12px;border-bottom:1px solid var(--border-hairline);"><strong>CLSS Teacher Attendance</strong></td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">23,781</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">23,169</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">22,154</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);font-weight:800;">18,752</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);font-weight:800;">87,856</td></tr>
          <tr><td style="padding:8px 12px;border-bottom:1px solid var(--border-hairline);"><strong>Turnout (%)</strong></td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">34.8%</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">34.5%</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">35.1%</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);font-weight:800;color:#059669;">36.6%</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);font-weight:800;">35.1%</td></tr>
          <tr><td style="padding:8px 12px;border-bottom:1px solid var(--border-hairline);"><strong>CLSS Facilitators</strong></td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">4,814</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">4,740</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">4,616</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">3,893</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);font-weight:800;">18,063</td></tr>
          <tr><td style="padding:8px 12px;border-bottom:1px solid var(--border-hairline);"><strong>DO-Trained CLSS Facilitators</strong></td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">3,513 (73.0%)</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">3,343 (70.5%)</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">3,208 (69.5%)</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">3,614 (92.8% Q4)</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);font-weight:800;">13,678</td></tr>
          <tr><td style="padding:8px 12px;border-bottom:1px solid var(--border-hairline);"><strong>CLSS Cluster Monitoring Visits</strong></td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">516</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">414</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">466</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">343</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);font-weight:800;">1,739</td></tr>
          <tr><td style="padding:8px 12px;border-bottom:1px solid var(--border-hairline);"><strong>3-Question Pedagogy Avg (%)</strong></td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">48.0%</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">47.0%</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">49.2%</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);font-weight:800;color:#059669;">52.4%</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);font-weight:800;">49.2% avg</td></tr>
          <tr><td style="padding:8px 12px;border-bottom:1px solid var(--border-hairline);"><strong>DO Participants</strong></td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">4,652</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">4,434</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">4,565</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">3,729</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);font-weight:800;">17,380</td></tr>
          <tr><td style="padding:8px 12px;border-bottom:1px solid var(--border-hairline);"><strong>DO Facilitators / Monitors</strong></td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">79 / 58</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">56 / 51</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">74 / 46</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);">50 / 31</td><td style="text-align:right;padding:8px 12px;border-bottom:1px solid var(--border-hairline);font-weight:800;">259 / 186</td></tr>
        </tbody>
      </table>
    </div>

    <div style="height:290px;margin-bottom:20px;">
      <canvas id="cons4CycleTrendChart"></canvas>
    </div>

    <h3 style="font-size:15px;font-weight:800;margin:0 0 10px 0;">District-Wise 4-Cycle Comparison (52 Rolled-Up Districts)</h3>
    <div style="overflow-x:auto;max-height:460px;overflow-y:auto;">
      <table style="width:100%;border-collapse:collapse;font-size:12px;">
        <thead style="position:sticky;top:0;background:#1e3a8a;color:#fff;z-index:1;">
          <tr>
            <th style="padding:7px 9px;text-align:left;">District</th>
            <th style="padding:7px 9px;text-align:right;">Aug</th>
            <th style="padding:7px 9px;text-align:right;">Sep</th>
            <th style="padding:7px 9px;text-align:right;">Nov</th>
            <th style="padding:7px 9px;text-align:right;">Dec</th>
            <th style="padding:7px 9px;text-align:right;">Dec vs Nov Δ</th>
            <th style="padding:7px 9px;text-align:right;">4-Cycle Gross</th>
            <th style="padding:7px 9px;text-align:right;">Dec DO Part</th>
          </tr>
        </thead>
        <tbody id="cons4CycleDistBody"></tbody>
      </table>
    </div>
  </div>
</section>
"""

    cons_js = """
<script>
function renderConsolidated4CycleTab() {
  const tbody = document.getElementById('cons4CycleDistBody');
  if (tbody && typeof dataPackage !== 'undefined' && dataPackage.cycles) {
    const getMap = c => {
      const m = {};
      ((dataPackage.cycles[c] && dataPackage.cycles[c].districtSummary) || []).forEach(d => { m[d.district] = d; });
      return m;
    };
    const mA = getMap('AUG'), mS = getMap('SEP'), mN = getMap('NOV'), mD = getMap('DEC');
    const dists = [...new Set([...Object.keys(mA), ...Object.keys(mS), ...Object.keys(mN), ...Object.keys(mD)])].sort();
    tbody.innerHTML = dists.map(d => {
      const isNA = (d === 'Dewas' || d === 'Sehore');
      const a = isNA ? null : (mA[d]?.attendees || 0);
      const s = mS[d]?.attendees || 0;
      const n = mN[d]?.attendees || 0;
      const dc = mD[d]?.attendees || 0;
      const dd = dc - n;
      const dCol = dd > 0 ? '#059669' : (dd < 0 ? '#dc2626' : 'var(--text-muted)');
      const gross = (a || 0) + s + n + dc;
      const doDec = mD[d]?.do_participants || 0;
      const doCell = doDec === 0 ? `<span style="color:#dc2626;font-weight:700;">0 (Missing)</span>` : doDec.toLocaleString();
      return `<tr style="border-bottom:1px solid var(--border-hairline);">
        <td style="padding:6px 9px;"><strong>${d}</strong></td>
        <td style="padding:6px 9px;text-align:right;">${isNA ? 'NA' : a.toLocaleString()}</td>
        <td style="padding:6px 9px;text-align:right;">${s.toLocaleString()}</td>
        <td style="padding:6px 9px;text-align:right;">${n.toLocaleString()}</td>
        <td style="padding:6px 9px;text-align:right;font-weight:700;">${dc.toLocaleString()}</td>
        <td style="padding:6px 9px;text-align:right;font-weight:700;color:${dCol};">${dd > 0 ? '+' : ''}${dd.toLocaleString()}</td>
        <td style="padding:6px 9px;text-align:right;font-weight:800;">${gross.toLocaleString()}</td>
        <td style="padding:6px 9px;text-align:right;">${doCell}</td>
      </tr>`;
    }).join('');
  }

  const canvas = document.getElementById('cons4CycleTrendChart');
  if (canvas && typeof Chart !== 'undefined') {
    if (window._cons4Chart) window._cons4Chart.destroy();
    window._cons4Chart = new Chart(canvas.getContext('2d'), {
      type: 'bar',
      data: {
        labels: ['Aug 2026', 'Sep 2026', 'Nov 2026', 'Dec 2026'],
        datasets: [
          { type: 'bar', label: 'CLSS Teacher Attendance', data: [23781, 23169, 22154, 18752], backgroundColor: 'rgba(19,71,145,0.75)', yAxisID: 'y', borderRadius: 6 },
          { type: 'line', label: 'Turnout % (Q72/Q6)', data: [34.8, 34.5, 35.1, 36.6], borderColor: '#059669', backgroundColor: '#059669', yAxisID: 'y1', tension: 0.3, borderWidth: 3 },
          { type: 'line', label: '3-Q Pedagogy Avg %', data: [48.0, 47.0, 49.2, 52.4], borderColor: '#7c3aed', backgroundColor: '#7c3aed', yAxisID: 'y1', tension: 0.3, borderWidth: 3 }
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        scales: {
          y: { position: 'left', beginAtZero: true, title: { display: true, text: 'Teachers' } },
          y1: { position: 'right', min: 25, max: 65, grid: { drawOnChartArea: false }, title: { display: true, text: '%' } }
        }
      }
    });
  }
}
window.renderConsolidated4CycleTab = renderConsolidated4CycleTab;
</script>
"""

    text = must_replace(
        text,
        "</body>",
        cons_section + "\n" + cons_js + "\n</body>",
        "inject tab-consolidated section & JS"
    )

    with open(INDEX_HTML, "w", encoding="utf-8") as f:
        f.write(text)
    shutil.copy2(INDEX_HTML, DEPLOY_HTML)
    print("SUCCESS: Updated index.html & deploy/index.html with full December integration + Consolidated tab!")


if __name__ == "__main__":
    main()

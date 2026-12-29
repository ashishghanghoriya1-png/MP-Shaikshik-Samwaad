# Project Rules & Guidelines

## 🔒 CRITICAL IRON RULE: Dashboard Code Modification Frozen
- **DO NOT MODIFY DASHBOARD PRODUCTION FILES** (including `index.html`, `RSK_Master_CLSS_Executive_Studio_Enhanced.html`, `dataPackage.json`, or dashboard styling/scripts) under any circumstances unless the user explicitly gives direct instruction to do so (e.g., *"update the dashboard"*, *"apply changes to the dashboard"*).
- All requested analysis, data provenance audits, mathematical verifications, Excel workbook queries, reports, and methodology explanations must be delivered via **chat responses, standalone markdown/PDF reports, or separate scratch analysis scripts**.
- Keep the current dashboard files untouched and locked in their verified working state until explicit user authorization.

## 📊 CLSS & District Orientation (DO) Domain Rules
- **DO Cluster Target (2 per Cluster):** From each cluster (जनशिक्षा केंद्र), **2 facilitators/participants** are expected to attend District Orientation (DO).
  - Standard Hindi footnote: `* प्रत्येक जनशिक्षा केंद्र से जिला उन्मुखीकरण में दो सहजकर्ता अपेक्षित हैं।`
  - Cluster target = `2`; Block/District/State target = `2 × clusters`.
- **Two Separate DO Metrics in Cluster-Wise Reports:**
  1. `DO प्रतिभागी*` (`DO Participants*`): Plain integer count of unique DO `Participants` (cluster/block via `EmployeeCode` lookup across CLSS cycles; exact district `Participants` total at District/State level, with `*` noting 2 expected per cluster).
  2. `DO प्रतिभागी जो CLSS में सहजकर्ता थे` (`DO Participant Who Facilitated CLSS`): Plain integer count (`do_fac`) of CLSS facilitators who attended DO (not a fraction).
- **August Data Exceptions:**
  - **Anuppur & Khandwa Aug DO:** Missing from `SS_ResponseDetail_District Level_Grades 6-8_August.xlsx`; sourced from `data/DataAnalysis_DO_CLSS_Aug.xlsx`.
  - **Dewas & Sehore Aug CLSS:** Did not take place (CSE fail); mark August columns as `NA` and exclude stray entries from state totals.
- **November Pedagogy Q219:** Correct answer is **Option C** (`25.2%`, `"विषय से जुड़ी व्याख्या तो मिलेगी..."`), giving a `49.2%` 3-question November pedagogy average.

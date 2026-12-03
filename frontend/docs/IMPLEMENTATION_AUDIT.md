# UI implementation audit — source: reconciliation V2 draft (2)
Source files inspected: Route_Mapping.csv, Cross-Screen_Workflows.csv, Access_Control.csv, Menu_Hierarchy.csv, synthetic_revenue.csv. Original images remain private/local. The existing 40 layouts are approximate, with generic visuals, not pixel matches. No browser/build evidence yet. The initial three migrations and five tests were user-verified; later code not verified.

## P0 fixes in this increment
- Register exact 40 proposed route paths and keep legacy ID aliases, using hash navigation for portability. Direct pathname works if host provides SPA fallback. All 35 workflow declarations now surfaced as local navigation previews with explicit required context and security control. No real approval, publication, report saving or scheduling. Only source, action, demo snapshot and filter travel; actual IDs, business unit, date range and authorization remain pending.
- Separate canonical synthetic revenue fixture (420/410, 300/290, 720/700 QAR M) from unrelated reference KPI figures and original pilot. Do not reconcile incompatible dataset periods/definitions silently.
- Tests for route uniqueness, workflow endpoints, revenue consistency and contextual navigation. Tests not yet executed.

## P0 remaining
Build and run locally, collect 80 screenshot captures and compare against native reference dimensions. Fix full screen fidelity, keyboard/focus behavior, exact charts and source-specific tables. Implement source image assets privately; no public publication without approval. Resolve dataset inconsistencies and full workflow payload schemas. S01 executive, S08 inventory, S16 map, S24 lineage, S31 attribution, S38 report builder and S40 schedule are high-priority bespoke components. All 40 routes remain visual prototypes. S05–S10 separate API preview is not the redesigned UI. No claim of production permission enforcement. Integrate providers and real data only after visual acceptance. 

# Power BI / DAX Showcase — advanced modeling on a purpose-built dataset

A star-schema retail model (69,868-row sales fact + 2,707-row returns fact,
200 products, 15 stores over 3 years) with the dataset deliberately shaped
so the advanced DAX has something real to prove:

- 5 of 15 stores open mid-history -> **same-store sales YoY** is a real
  measure that visibly diverges from naive YoY (the report's honest-growth
  story);
- two facts at different grains through shared dims, single-direction
  filters only -> return-rate analysis without bidirectional crutches;
- regional level differences -> **RLS roles** show visibly different numbers;
- customer spend distribution -> **query-time dynamic segmentation** via a
  disconnected table (and why a static segment column is silently wrong).

`generate_data.py` (seeded, deterministic) builds `data/`. Build order:
`docs/MODEL_AND_BUILD_SPEC.md` (model, relationships, RLS, pages) then
`docs/DAX_MEASURES.md` (paste-ready measure library + calculation group).

The .pbix itself is built in Power BI Desktop — after building, export
page screenshots into `docs/img/` and note actuals (visual load times,
model size from DAX Studio VertiPaq analyzer) here.

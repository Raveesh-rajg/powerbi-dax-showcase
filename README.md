# Executive Revenue Intelligence

An editable Power BI project for a synthetic retail business: 69,868 sales rows, 2,707 returns, 200 products and 15 stores.

## What is delivered

- [`ExecutiveRevenue/Revenue.pbip`](ExecutiveRevenue/Revenue.pbip): four report pages, 16 visuals, a semantic model with six single-direction relationships, 17 measures and regional RLS roles.
- [`build_project.py`](build_project.py): rebuilds the model and report, with a local data-folder parameter.
- [`data/`](data/): the seeded source CSVs.
- Five automated checks cover dimension keys, relationships, metric references, date coverage and official Microsoft JSON schemas.

**Validation boundary:** file schemas and data contracts pass locally. Power BI Desktop has not opened/refreshed this project in this audit. DAX execution, View As RLS behavior, layout and performance still need native validation. This is not a claim of a published Power BI service report.

## Reproduce

```sh
python -m pip install -r requirements.txt
python build_project.py --data-folder "C:/absolute/path/powerbi-dax-showcase/data"
python -m pytest tests -q
```

Open `ExecutiveRevenue/Revenue.pbip` in Power BI Desktop with PBIP/PBIR support, refresh, and inspect the four pages. Do not commit a personal filesystem path after configuring `DataFolder`.

The generated pages cover executive totals, product economics, stores/same-store growth and customer detail. Net Sales means gross amount less discount, before refunds; Net Sales After Returns subtracts refund amount. Refunds are dated by return date, so refund ratios describe calendar-period activity, not an order-cohort return rate. The date table includes the latest return date.

## Remaining enhancements and native checks

The original [`model/report specification`](docs/MODEL_AND_BUILD_SPEC.md) also describes a calculation-group slicer, field parameters, disconnected dynamic segments and a decomposition tree. Those enhanced interactions are still specifications; they are not present in the generated four-page report. Static regional RLS roles are authored; dynamic user mapping is not deployed. Record native validation and screenshots only after opening the file in Desktop.

[`docs/DAX_MEASURES.md`](docs/DAX_MEASURES.md) retains the broader DAX reference library. [`tests/schemas/microsoft.json`](tests/schemas/microsoft.json) caches public Microsoft schemas by their original URL for offline validation.

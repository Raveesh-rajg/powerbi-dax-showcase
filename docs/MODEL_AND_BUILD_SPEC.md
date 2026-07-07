# Model & report build spec

## Load (Power Query)
Import the 4 CSVs. In PQ: set types explicitly (dates as Date using en-US
locale, IDs as Text — a numeric store_id will someday get summed by an
auto-aggregation). Add dim_date as a calculated table instead:

```dax
dim_date =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2023, 1, 1 ), DATE ( 2025, 12, 31 ) ),
    "year", YEAR ( [Date] ),
    "month_num", MONTH ( [Date] ),
    "month", FORMAT ( [Date], "mmm" ),
    "year_month", FORMAT ( [Date], "yyyy-mm" ),
    "quarter", "Q" & QUARTER ( [Date] ),
    "day_of_week", FORMAT ( [Date], "ddd" ),
    "is_weekend", WEEKDAY ( [Date], 2 ) > 5
)
```
**Mark as date table** (Table tools > Mark as date table > Date). Time
intelligence silently misbehaves without this; it's the #1 reviewer check.
Sort `month` by `month_num`, `day_of_week` by a weekday number column.

## Relationships (star, all single-direction, all 1:*)
```
dim_date[date]        1 -> * fact_sales[sale_date]
dim_store[store_id]   1 -> * fact_sales[store_id]
dim_product[product_id] 1 -> * fact_sales[product_id]
dim_date[date]        1 -> * fact_returns[return_date]
dim_store / dim_product 1 -> * fact_returns (same keys)
```
No bidirectional filters anywhere: both facts filter THROUGH the shared
dims (that's what makes [Return Rate] sliceable by category/region for
free). No relationship between the facts; sale_id on returns is lineage,
not a filter path.

## RLS
Roles: one per region — `[region] = "West"` on dim_store; plus a
`Region Managers` role driven by a mapping table pattern:
`dim_store[region] = LOOKUPVALUE(rls_map[region], rls_map[upn], USERPRINCIPALNAME())`.
Demo in Desktop: Modeling > View as > role. Screenshot each for the README.

## Report pages
1. **Executive** — KPI cards (Net Sales, YoY %, Margin %, Return Rate) with
   the calc group as a slicer; 12-month trend with rolling-12 line; region map.
2. **Product** — field-parameter measure selector; Top-N slider (what-if
   parameter) driving the RANKX visual; margin vs volume scatter by
   subcategory; decomposition tree (Net Sales by category > sub > product).
3. **Stores** — same-store vs total YoY side by side (the honest-growth
   story: openings inflate the naive number); store table with sparklines.
4. **Customers** — dynamic segmentation visual (disconnected segment table);
   segment counts reacting to slicers, proving query-time segmentation.

UX pass: consistent theme JSON, no default tooltips on final visuals,
hidden helper columns, folder-organized measures.

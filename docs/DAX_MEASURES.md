# DAX measure library

Paste-ready. Organized as they should live in the model: a dedicated
`_Measures` table, folders per group. `[Net Sales]` is the atom everything
else derives from — change the definition once, every measure follows.

## Base

```dax
Net Sales = SUMX ( fact_sales, fact_sales[gross_amount] - fact_sales[discount_amount] )

Total Cost =
SUMX ( fact_sales,
    fact_sales[quantity] * RELATED ( dim_product[unit_cost] ) )

Gross Margin = [Net Sales] - [Total Cost]
Gross Margin % = DIVIDE ( [Gross Margin], [Net Sales] )   -- DIVIDE, never "/": blank over 0/0

Orders = DISTINCTCOUNT ( fact_sales[sale_id] )
Units Sold = SUM ( fact_sales[quantity] )
Avg Order Value = DIVIDE ( [Net Sales], [Orders] )

Refunds = SUM ( fact_returns[refund_amount] )
Return Rate = DIVIDE ( [Refunds], [Net Sales] )
Net Sales After Returns = [Net Sales] - [Refunds]
```

## Time intelligence (requires the marked date table, see MODEL_SPEC)

```dax
Net Sales YTD = TOTALYTD ( [Net Sales], dim_date[date] )
Net Sales PY  = CALCULATE ( [Net Sales], SAMEPERIODLASTYEAR ( dim_date[date] ) )
Net Sales YoY % = DIVIDE ( [Net Sales] - [Net Sales PY], [Net Sales PY] )

Net Sales Rolling 12M =
CALCULATE ( [Net Sales],
    DATESINPERIOD ( dim_date[date], MAX ( dim_date[date] ), -12, MONTH ) )
```

## The hard ones (interview material)

```dax
-- Same-store sales growth: only stores open the FULL comparison window.
-- The naive YoY conflates growth with store openings; this is the measure
-- that separates them (5 of the 15 stores opened mid-2024 on purpose).
Same-Store Net Sales YoY % =
VAR winStart = DATEADD ( STARTOFYEAR ( dim_date[date] ), -1, YEAR )
VAR eligible =
    FILTER ( VALUES ( dim_store[store_id] ),
        CALCULATE ( MIN ( dim_store[opened_date] ) ) <= winStart )
VAR cur = CALCULATE ( [Net Sales], eligible )
VAR py  = CALCULATE ( [Net Sales PY], eligible )
RETURN DIVIDE ( cur - py, py )

-- Top-N products by the measure the user picked, others grouped:
Product Rank = RANKX ( ALLSELECTED ( dim_product[product_name] ), [Selected Measure],, DESC, DENSE )

-- % of total that respects slicers but not the visual's own grouping:
Net Sales % of Total =
DIVIDE ( [Net Sales], CALCULATE ( [Net Sales], ALLSELECTED () ) )

-- Dynamic customer segmentation: segments computed AT QUERY TIME against
-- the current filter context (a static column would freeze segments at
-- refresh time and silently wrong every filtered view):
Customers in Segment =
VAR perCustomer =
    ADDCOLUMNS ( VALUES ( fact_sales[customer_id] ), "@spend", [Net Sales] )
RETURN
    SUMX ( FILTER ( perCustomer,
        [@spend] >= [Segment Min] && [@spend] < [Segment Max] ), 1 )
-- [Segment Min]/[Segment Max] read from a disconnected 'Segment' table
-- (High/Mid/Low rows) via SELECTEDVALUE.
```

## Calculation group (Tabular Editor > new calc group "Time Calc")

Items: Actual `SELECTEDMEASURE()` · YTD `TOTALYTD(SELECTEDMEASURE(), dim_date[date])`
· PY `CALCULATE(SELECTEDMEASURE(), SAMEPERIODLASTYEAR(dim_date[date]))`
· YoY % `DIVIDE(SELECTEDMEASURE() - CALCULATE(SELECTEDMEASURE(), SAMEPERIODLASTYEAR(dim_date[date])), CALCULATE(SELECTEDMEASURE(), SAMEPERIODLASTYEAR(dim_date[date])))`

Why: without it, N measures x M time flavors = N*M copies to maintain.
With it: N measures, 4 items. The dynamic-format-string on YoY % ("0.0%")
is the detail reviewers check.

"""
03_build_excel_workbook.py
----------------------------
Builds excel/Retail_Expansion_Analysis.xlsx — the Excel deliverable for the
project. Raw data sheets are loaded as values (they're source data); the
Location_Score and Financial_Feasibility sheets use LIVE Excel formulas
(INDEX/MATCH, MIN/MAX normalization, RANK, NPV-style math) so the workbook
recalculates if you edit an input.
"""

import pandas as pd
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
OUT = BASE / "excel" / "Retail_Expansion_Analysis.xlsx"

FONT = "Arial"
HEADER_FILL = PatternFill("solid", fgColor="1B5E20")
HEADER_FONT = Font(name=FONT, bold=True, color="FFFFFF", size=10)
INPUT_FONT = Font(name=FONT, color="0000FF", size=10)          # blue = hardcoded input
FORMULA_FONT = Font(name=FONT, color="000000", size=10)         # black = formula
ASSUMPTION_FILL = PatternFill("solid", fgColor="FFFF00")        # yellow = key assumption
TITLE_FONT = Font(name=FONT, bold=True, size=14, color="1B5E20")
THIN = Side(style="thin", color="CCCCCC")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

wb = Workbook()
wb.remove(wb.active)


def write_data_sheet(name, csv_path, freeze="A2"):
    df = pd.read_csv(csv_path)
    ws = wb.create_sheet(name)
    for c, col in enumerate(df.columns, start=1):
        cell = ws.cell(row=1, column=c, value=col.replace("_", " ").title())
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.border = BORDER
    for r, row in enumerate(df.itertuples(index=False), start=2):
        for c, val in enumerate(row, start=1):
            cell = ws.cell(row=r, column=c, value=val)
            cell.font = INPUT_FONT
            cell.border = BORDER
    for c, col in enumerate(df.columns, start=1):
        width = max(14, min(28, df[col].astype(str).str.len().max() + 2 if len(df) else 14))
        ws.column_dimensions[get_column_letter(c)].width = width
    ws.freeze_panes = freeze
    return ws, df


# ---------------------------------------------------------------------------
# Raw data sheets
# ---------------------------------------------------------------------------
ws_loc, loc_df = write_data_sheet("Locations_Master", DATA / "locations_master.csv")
ws_pop, pop_df = write_data_sheet("Population", DATA / "population.csv")
ws_inc, inc_df = write_data_sheet("Income", DATA / "income.csv")
ws_traf, traf_df = write_data_sheet("Traffic", DATA / "traffic.csv")
ws_rent, rent_df = write_data_sheet("Rental_Price", DATA / "rental_price.csv")
ws_comp, comp_df = write_data_sheet("Competitor_Stores", DATA / "competitor_stores.csv")
ws_mall, mall_df = write_data_sheet("Shopping_Malls", DATA / "shopping_mall_data.csv")
ws_foot, foot_df = write_data_sheet("Customer_Footfall", DATA / "customer_footfall.csv")
ws_sales, sales_df = write_data_sheet("Store_Sales", DATA / "store_sales.csv")

N = len(loc_df)  # 30 locations, rows 2..N+1 on every per-location sheet

# ---------------------------------------------------------------------------
# Location_Score sheet — pulls each driver via INDEX/MATCH, normalizes with
# MIN/MAX formulas, applies the 30/20/20/15/15 weights, ranks with RANK.EQ
# ---------------------------------------------------------------------------
ws = wb.create_sheet("Location_Score")
ws["A1"] = "ABC Retail — Weighted Location Score"
ws["A1"].font = TITLE_FONT

headers = [
    "Location ID", "Area Name", "City",
    "Catchment Population", "Avg HH Income (BDT)", "Competitors (1km)",
    "Rent (BDT/sqft/mo)", "Traffic (Veh+Ped)",
    "Score: Population", "Score: Income", "Score: Competitors", "Score: Rent",
    "Score: Traffic", "Weighted Location Score", "Rank",
]
HEADER_ROW = 3
for c, h in enumerate(headers, start=1):
    cell = ws.cell(row=HEADER_ROW, column=c, value=h)
    cell.font = HEADER_FONT
    cell.fill = HEADER_FILL
    cell.border = BORDER
    cell.alignment = Alignment(wrap_text=True, vertical="center")

# Weight assumptions block (yellow, editable)
ws["Q1"] = "Weights (editable)"
ws["Q1"].font = Font(name=FONT, bold=True)
weight_labels = ["Population", "Income", "Competitors", "Rent", "Traffic"]
weight_values = [0.30, 0.20, 0.20, 0.15, 0.15]
for i, (lbl, val) in enumerate(zip(weight_labels, weight_values), start=2):
    ws.cell(row=i, column=17, value=lbl).font = FORMULA_FONT
    wcell = ws.cell(row=i, column=18, value=val)
    wcell.font = INPUT_FONT
    wcell.fill = ASSUMPTION_FILL
    wcell.number_format = "0%"
    wcell.border = BORDER

r0 = HEADER_ROW + 1
for i in range(N):
    r = r0 + i
    loc_r = i + 2  # row in Locations_Master
    ws.cell(row=r, column=1, value=f"=Locations_Master!A{loc_r}")
    ws.cell(row=r, column=2, value=f"=Locations_Master!B{loc_r}")
    ws.cell(row=r, column=3, value=f"=Locations_Master!C{loc_r}")
    lid_ref = f"A{r}"
    ws.cell(row=r, column=4, value=f'=INDEX(Population!E:E,MATCH({lid_ref},Population!A:A,0))')
    ws.cell(row=r, column=5, value=f'=INDEX(Income!B:B,MATCH({lid_ref},Income!A:A,0))')
    ws.cell(row=r, column=6, value=f'=INDEX(Competitor_Stores!B:B,MATCH({lid_ref},Competitor_Stores!A:A,0))')
    ws.cell(row=r, column=7, value=f'=INDEX(Rental_Price!B:B,MATCH({lid_ref},Rental_Price!A:A,0))')
    ws.cell(row=r, column=8,
            value=f'=INDEX(Traffic!B:B,MATCH({lid_ref},Traffic!A:A,0))+INDEX(Traffic!C:C,MATCH({lid_ref},Traffic!A:A,0))')
    for c in range(4, 9):
        ws.cell(row=r, column=c).font = FORMULA_FONT
        ws.cell(row=r, column=c).border = BORDER

# Normalized 0-100 sub-scores (min-max across the 30-row range) + weighted total + rank
rng_end = r0 + N - 1
for i in range(N):
    r = r0 + i
    ws.cell(row=r, column=9,  value=f"=ROUND(100*(D{r}-MIN($D${r0}:$D${rng_end}))/(MAX($D${r0}:$D${rng_end})-MIN($D${r0}:$D${rng_end})),1)")
    ws.cell(row=r, column=10, value=f"=ROUND(100*(E{r}-MIN($E${r0}:$E${rng_end}))/(MAX($E${r0}:$E${rng_end})-MIN($E${r0}:$E${rng_end})),1)")
    ws.cell(row=r, column=11, value=f"=ROUND(100-100*(F{r}-MIN($F${r0}:$F${rng_end}))/(MAX($F${r0}:$F${rng_end})-MIN($F${r0}:$F${rng_end})),1)")
    ws.cell(row=r, column=12, value=f"=ROUND(100-100*(G{r}-MIN($G${r0}:$G${rng_end}))/(MAX($G${r0}:$G${rng_end})-MIN($G${r0}:$G${rng_end})),1)")
    ws.cell(row=r, column=13, value=f"=ROUND(100*(H{r}-MIN($H${r0}:$H${rng_end}))/(MAX($H${r0}:$H${rng_end})-MIN($H${r0}:$H${rng_end})),1)")
    ws.cell(row=r, column=14,
            value=f"=ROUND(I{r}*$R$2+J{r}*$R$3+K{r}*$R$4+L{r}*$R$5+M{r}*$R$6,1)")
    ws.cell(row=r, column=15, value=f"=RANK(N{r},$N${r0}:$N${rng_end},0)")
    for c in range(9, 16):
        ws.cell(row=r, column=c).font = FORMULA_FONT
        ws.cell(row=r, column=c).border = BORDER

for c in range(1, 19):
    ws.column_dimensions[get_column_letter(c)].width = 14
ws.column_dimensions["B"].width = 20
ws.freeze_panes = "A4"

# ---------------------------------------------------------------------------
# Financial_Feasibility sheet — Store A/B/C (top 3 ranked locations),
# assumptions block + ROI / NPV / Payback / Break-even formulas
# ---------------------------------------------------------------------------
ws2 = wb.create_sheet("Financial_Feasibility")
ws2["A1"] = "ABC Retail — Financial Feasibility (Top 3 Candidates)"
ws2["A1"].font = TITLE_FONT

# Assumptions block
assumptions = [
    ("Initial CAPEX (BDT)", 8_000_000),
    ("Gross Margin %", 0.32),
    ("Opex per sqft/month (BDT)", 140),
    ("Planned Store Size (sqft)", 2000),
    ("Discount Rate (annual)", 0.10),
    ("Sales Growth Rate (annual)", 0.08),
    ("Tax Rate", 0.225),
]
ws2["A3"] = "Key Assumptions (editable)"
ws2["A3"].font = Font(name=FONT, bold=True)
for i, (label, val) in enumerate(assumptions, start=4):
    ws2.cell(row=i, column=1, value=label).font = FORMULA_FONT
    c = ws2.cell(row=i, column=2, value=val)
    c.font = INPUT_FONT
    c.fill = ASSUMPTION_FILL
    c.number_format = "0%" if val < 1 else "#,##0"
    c.border = BORDER
CAPEX, MARGIN, OPEX_SQFT, SQFT, DISC, GROWTH, TAX = ["$B$4", "$B$5", "$B$6", "$B$7", "$B$8", "$B$9", "$B$10"]

headers2 = [
    "Rank", "Store Label", "Area Name", "City", "Location Score",
    "Avg Daily Footfall", "Purchasing Power Index", "Rent (BDT/sqft/mo)", "Service Charge (BDT/sqft/mo)",
    "Predicted Monthly Sales (BDT)", "Annual Rent+Service (BDT)",
    "Year 1 Sales (BDT)", "Year 1 Net Income (BDT)", "5-Yr Total Net Income (BDT)",
    "ROI % (5yr)", "NPV @ 10% (BDT)", "Break-even Monthly Sales (BDT)", "Feasibility Status",
]
HR2 = 12
for c, h in enumerate(headers2, start=1):
    cell = ws2.cell(row=HR2, column=c, value=h)
    cell.font = HEADER_FONT
    cell.fill = HEADER_FILL
    cell.border = BORDER
    cell.alignment = Alignment(wrap_text=True, vertical="center")

# Sales-per-footfall calibration constants (from python/02_location_scoring_and_feasibility.py,
# fit on 8 existing ABC stores: sales_per_footfall = SLOPE*purchasing_power + INTERCEPT,
# floored at 50% of the benchmark average so no site is modeled below a sane minimum)
SLOPE, INTERCEPT, AVG_SPF = 6.27148, 124.36344, 563.52381
ws2["A25"] = "Calibration constants (from Python model)"
ws2["A25"].font = Font(name=FONT, bold=True)
ws2["A26"] = "Slope (BDT per PP-point)"
ws2["B26"] = SLOPE
ws2["A27"] = "Intercept (BDT)"
ws2["B27"] = INTERCEPT
ws2["A28"] = "Benchmark avg sales/footfall (BDT)"
ws2["B28"] = AVG_SPF
for rr in (26, 27, 28):
    ws2.cell(row=rr, column=1).font = FORMULA_FONT
    c = ws2.cell(row=rr, column=2)
    c.font = INPUT_FONT
    c.fill = ASSUMPTION_FILL
    c.number_format = "#,##0.00"
SLOPE_C, INTERCEPT_C, AVGSPF_C = "$B$26", "$B$27", "$B$28"

store_labels = ["Store A", "Store B", "Store C"]
r0b = HR2 + 1
score_rng = f"Location_Score!$N${r0}:$N${rng_end}"
for i in range(3):
    r = r0b + i
    rank_val = i + 1
    ws2.cell(row=r, column=1, value=rank_val)
    # find the location whose Rank == rank_val on Location_Score sheet
    ws2.cell(row=r, column=2, value=store_labels[i])
    ws2.cell(row=r, column=3,
             value=f'=INDEX(Location_Score!$B${r0}:$B${rng_end},MATCH(A{r},Location_Score!$O${r0}:$O${rng_end},0))')
    ws2.cell(row=r, column=4,
             value=f'=INDEX(Location_Score!$C${r0}:$C${rng_end},MATCH(A{r},Location_Score!$O${r0}:$O${rng_end},0))')
    ws2.cell(row=r, column=5,
             value=f'=INDEX(Location_Score!$N${r0}:$N${rng_end},MATCH(A{r},Location_Score!$O${r0}:$O${rng_end},0))')
    lid_formula = f'INDEX(Location_Score!$A${r0}:$A${rng_end},MATCH(A{r},Location_Score!$O${r0}:$O${rng_end},0))'
    ws2.cell(row=r, column=6, value=f'=INDEX(Customer_Footfall!B:B,MATCH({lid_formula},Customer_Footfall!A:A,0))')
    ws2.cell(row=r, column=7, value=f'=INDEX(Income!E:E,MATCH({lid_formula},Income!A:A,0))')
    ws2.cell(row=r, column=8, value=f'=INDEX(Rental_Price!B:B,MATCH({lid_formula},Rental_Price!A:A,0))')
    ws2.cell(row=r, column=9, value=f'=INDEX(Rental_Price!D:D,MATCH({lid_formula},Rental_Price!A:A,0))')
    # predicted monthly sales = footfall * MAX(slope*PP+intercept, 50% of benchmark avg)
    ws2.cell(row=r, column=10, value=f'=F{r}*MAX({SLOPE_C}*G{r}+{INTERCEPT_C},0.5*{AVGSPF_C})')
    ws2.cell(row=r, column=11, value=f'=(H{r}+I{r})*{SQFT}*12')
    ws2.cell(row=r, column=12, value=f'=J{r}*12')
    ws2.cell(row=r, column=13,
             value=f'=(L{r}*{MARGIN}-({OPEX_SQFT}*{SQFT}*12+K{r}))*(1-{TAX})')
    # 5-year total net income with 8% annual growth applied to sales each year
    ws2.cell(
        row=r, column=14,
        value=(
            f'=SUMPRODUCT((L{r}*(1+{GROWTH})^({{0,1,2,3,4}}))*{MARGIN}'
            f'-({OPEX_SQFT}*{SQFT}*12+K{r}))*(1-{TAX})'
        ),
    )
    ws2.cell(row=r, column=15, value=f'=(N{r}-{CAPEX})/{CAPEX}')
    ws2.cell(
        row=r, column=16,
        value=(
            f'=-{CAPEX}+SUMPRODUCT((L{r}*(1+{GROWTH})^({{0,1,2,3,4}})*{MARGIN}'
            f'-({OPEX_SQFT}*{SQFT}*12+K{r}))*(1-{TAX})/(1+{DISC})^{{1,2,3,4,5}})'
        ),
    )
    ws2.cell(row=r, column=17, value=f'=({OPEX_SQFT}*{SQFT}+(H{r}+I{r})*{SQFT})/{MARGIN}')
    ws2.cell(row=r, column=18, value=f'=IF(P{r}>0,"Feasible","Needs Review")')

    for c in range(1, 19):
        ws2.cell(row=r, column=c).font = FORMULA_FONT if c > 2 else INPUT_FONT
        ws2.cell(row=r, column=c).border = BORDER
    for c in [10, 11, 12, 13, 14, 16, 17]:
        ws2.cell(row=r, column=c).number_format = "#,##0"
    ws2.cell(row=r, column=15).number_format = "0.0%"

for c in range(1, 19):
    ws2.column_dimensions[get_column_letter(c)].width = 16
ws2.column_dimensions["B"].width = 12
ws2.freeze_panes = "A13"

note = ws2.cell(row=r0b + 4, column=1,
                 value="Note: Predicted sales use the same calibrated sales-per-footfall model as "
                       "python/02_location_scoring_and_feasibility.py (fit on 8 existing ABC stores' history).")
note.font = Font(name=FONT, italic=True, size=9, color="666666")

# ---------------------------------------------------------------------------
# README / Cover sheet (placed first)
# ---------------------------------------------------------------------------
cover = wb.create_sheet("README", 0)
cover["B2"] = "ABC Retail — Store Location Expansion Analysis"
cover["B2"].font = Font(name=FONT, bold=True, size=16, color="1B5E20")
cover["B4"] = "Business Question: Which of 30 candidate locations across Bangladesh should ABC open its next store in?"
cover["B4"].font = Font(name=FONT, size=11, italic=True)
guide = [
    ("Locations_Master", "30 candidate locations — area, city, division, tier"),
    ("Population", "Density, catchment population, household count, growth rate"),
    ("Income", "Household income, purchasing power index"),
    ("Traffic", "Vehicle/pedestrian counts, accessibility scores"),
    ("Rental_Price", "Commercial rent, available space, service charge"),
    ("Competitor_Stores", "Competitor count, distance, market share"),
    ("Shopping_Malls", "Nearby malls and estimated mall footfall"),
    ("Customer_Footfall", "Estimated daily footfall at each candidate site"),
    ("Store_Sales", "24 months of sales history for ABC's 8 existing stores"),
    ("Location_Score", "LIVE formulas: weighted 30/20/20/15/15 scoring model + rank"),
    ("Financial_Feasibility", "LIVE formulas: ROI, NPV, payback, break-even for the Top 3"),
]
r = 6
cover.cell(row=r, column=2, value="Sheet").font = HEADER_FONT
cover.cell(row=r, column=2).fill = HEADER_FILL
cover.cell(row=r, column=3, value="Contents").font = HEADER_FONT
cover.cell(row=r, column=3).fill = HEADER_FILL
for name, desc in guide:
    r += 1
    cover.cell(row=r, column=2, value=name).font = FORMULA_FONT
    cover.cell(row=r, column=3, value=desc).font = FORMULA_FONT
cover.column_dimensions["B"].width = 22
cover.column_dimensions["C"].width = 75

wb.save(OUT)
print(f"Saved {OUT}")

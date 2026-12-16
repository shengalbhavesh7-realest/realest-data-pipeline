import openpyxl

META_ROWS = [
    ("KEY", "VALUE"),
    ("project_name", "Atul Life Phase 1 — Nahur, Mulund West"),
    ("locality", "Nahur / Mulund West"),
    ("rera_id", "P51800055779"),
    ("valuation_date", "Nov 2026"),
    ("comps_window", "May–Nov 2026"),
    ("verdict", "RENEGOTIATE"),
    ("asking_benchmark", 27638),
    ("benchmark_config", "2 BHK"),
    ("land_area", "9,496 sq.m."),
    ("sanctioned_bua", "52,372 sq.m."),
    ("total_inventory", "632 (436 2B, 196 3B)"),
    ("unsold_inventory", "450 Units (71% Rem.)"),
    ("unsold_count", 450),
    ("bear_velocity", 5),
    ("base_velocity", 10),
    ("bull_velocity", 15),
    ("lender_name", "Kotak Mahindra Bank"),
    ("lender_charge_cr", 150),
]

FILES = [
    r"clients\atul_life_phase_1\Atul_Life_Phase_I_Feasibility_Model_V2.xlsx",
    r"engine\Feasibility_Model_Template.xlsx",
]

for path in FILES:
    wb = openpyxl.load_workbook(path)
    if "META" in wb.sheetnames:
        del wb["META"]
    ws = wb.create_sheet("META")
    for row in META_ROWS:
        ws.append(row)
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 45
    wb.save(path)
    print(f"Added META tab to {path}")
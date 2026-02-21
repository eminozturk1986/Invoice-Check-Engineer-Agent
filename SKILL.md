# Invoice Check Engineer - MRO Invoice Audit Agent v1.0

## Purpose
Automate aviation MRO invoice verification by cross-checking invoiced items against historical data, approved material prices, quotations, and warranty records. Flags discrepancies and generates audit reports for engineer review.

**The engineer reviews flagged items -- the agent handles the data comparison.**

## Quick Start Commands

| You Say | What Happens |
|---------|--------------|
| "Check this invoice" + PDF path | Full 6-check audit with report |
| "Check man-hours on invoice" | MH historical comparison only |
| "Check prices on invoice" | Material price validation only |
| "Compare invoice to quotation" | Quotation line match + totals |
| "Check warranty items" | Warranty cross-check only |
| "Check for duplicates" | Duplicate line detection only |
| "Generate audit report" | Markdown report from last check |

## CLI Usage

```bash
# Full audit with quotation comparison
python agent.py <invoice.pdf> -q <quotation.json>

# Full audit without quotation
python agent.py <invoice.pdf>

# Specific checks only
python agent.py <invoice.pdf> --checks mh,price

# Skip report generation
python agent.py <invoice.pdf> --no-report
```

## File Locations

```
invoice-check-engineer-agent/
├── SKILL.md                           <- This file
├── agent.py                           <- Main 7-step orchestrator
├── requirements.txt                   <- pdfplumber, reportlab, python-dateutil
├── config/
│   └── thresholds.json                <- Configurable thresholds
├── modules/
│   ├── pdf_extractor.py               <- PDF text + table extraction
│   ├── mh_comparator.py               <- Man-hour historical comparison
│   ├── price_checker.py               <- Material price validation
│   ├── quotation_matcher.py           <- Quotation vs invoice comparison
│   ├── warranty_checker.py            <- Warranty item detection
│   ├── duplicate_detector.py          <- Duplicate line detection
│   └── report_generator.py            <- Markdown audit report
├── data/
│   ├── historical_invoices/
│   │   └── mh_history.csv             <- Historical MH records
│   ├── approved_prices.csv            <- Pre-approved material prices
│   ├── warranty_database.csv          <- Active warranty records
│   └── quotations/
│       └── QUO-2026-0001.json         <- Sample quotation
├── scripts/
│   └── generate_sample_invoice.py     <- Generate test invoice PDF
├── demo/
│   └── audit_report.html              <- Live demo report (GitHub Pages)
└── output/
    └── audit_reports/                 <- Generated HTML audit reports
```

## Agent Workflow (7 Steps)

```
STEP 1: Extract Invoice Data
  -> pdfplumber reads PDF tables + text
  -> Outputs: header, labor_lines, material_lines, parts_used, totals

STEP 2: Man-Hour Discrepancy Check
  -> Compares invoiced MH per task vs historical average
  -> Flags if variance > 20% (configurable)

STEP 3: Material Price Comparison
  -> Compares invoiced prices vs approved price list
  -> Flags if variance > 15% (configurable)

STEP 4: Quotation vs Invoice Comparison
  -> Matches line items between invoice and quotation
  -> Flags out-of-scope work + total variance > 2%

STEP 5: Warranty Item Detection
  -> Cross-checks parts against warranty database
  -> Flags items under active warranty (should not be charged)

STEP 6: Duplicate Line Item Detection
  -> Exact key match + fuzzy description match (90% threshold)
  -> Flags potential double-billing

STEP 7: Generate Audit Report
  -> HTML report with tables, flag indicators, and recommended actions
  -> Saved to output/audit_reports/
```

## Configurable Thresholds (config/thresholds.json)

| Parameter | Default | Description |
|-----------|---------|-------------|
| mh_variance_threshold_pct | 20 | Flag if MH exceeds avg by this % |
| price_variance_threshold_pct | 15 | Flag if price exceeds approved by this % |
| quotation_total_tolerance_pct | 2 | Acceptable quote vs invoice total difference |
| duplicate_similarity_threshold | 0.90 | Fuzzy text match threshold (0-1) |
| warranty_max_days | 730 | Max warranty period in days |
| warranty_max_hours | 800 | Max warranty period in flight hours |

## Data File Formats

### mh_history.csv
```
task_code,description,vendor,aircraft_type,hours,invoice_number,invoice_date
R&R-DFCC,Remove and Replace DFCC,Skyline MRO,PC-12/47E,4.5,INV-2025-000891,2025-06-15
```

### approved_prices.csv
```
part_number,description,approved_unit_price,currency,vendor,last_updated,po_reference
4077690-901,Digital Flight Control Computer,28500.00,USD,Collins,2025-12-01,PO-2025-0456
```

### warranty_database.csv
```
part_number,serial_number,description,vendor,install_date,warranty_expiry,warranty_hours,aircraft_reg,aircraft_type,warranty_type,claim_portal_url
4077690-901,DFCC-45678,DFCC,Collins Aerospace,2025-08-15,2027-08-15,800,N12345,PC-12/47E,Standard 2yr/800FH,portal.rockwellcollins.com
```

### Quotation JSON
Standard JSON with labor_lines, material_lines, and grand_total_estimate fields.

## Output Report

HTML format with sections:
- Invoice metadata table
- Executive summary with flag counts per check
- Detailed findings per check (tables with flag indicators)
- Recommended actions per flagged item
- Disclaimer and timestamp

## Testing with Sample Data

```bash
# 1. Install dependencies
pip install pdfplumber reportlab python-dateutil

# 2. Generate sample invoice (has 5 embedded discrepancies)
python scripts/generate_sample_invoice.py

# 3. Run full audit
python agent.py data/sample_invoice_INV-2026-001234.pdf -q data/quotations/QUO-2026-0001.json
```

Expected flags from sample invoice:
1. R&R-DFCC: 6.0 MH vs 4.4 avg (+36%) -> MH flag
2. SW-032: $18.75 vs $12.50 approved (+50%) -> price flag
3. INSP-NDT: not in quotation -> out-of-scope flag
4. DFCC-45678: warranty active until 2027 -> warranty flag
5. Two R&R-DFCC entries -> duplicate flag

## Important Notes

- All invoice data used in development is dummy/anonymized
- Agent output is for engineer review only -- no automated payment decisions
- Thresholds are configurable per airline policy
- Final payment decision always remains with the responsible engineer
- PDF extraction accuracy depends on invoice formatting; regex tuning may be needed per vendor

---
*Invoice Check Engineer Agent v1.0 | Built with Claude Code | @agenticaviation*

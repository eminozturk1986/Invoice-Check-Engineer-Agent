"""
Generate Sample MRO Invoice PDF for Testing
=============================================
Creates a realistic multi-page MRO invoice with intentional
discrepancies for testing the Invoice Check Engineer agent.

Discrepancies embedded:
  1. R&R-DFCC invoiced at 6.0 MH (historical avg ~4.4 MH) -> MH flag
  2. SW-032 invoiced at $18.75 (approved $12.50) -> price flag
  3. INSP-NDT labor not in quotation -> out-of-scope flag
  4. Part 4077690-901 S/N DFCC-45678 -> warranty flag (active until 2027)
  5. Two similar R&R-DFCC descriptions -> duplicate flag

Usage:
  python scripts/generate_sample_invoice.py

Requires: pip install reportlab
"""

import os
import sys
from datetime import datetime

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
except ImportError:
    print("ERROR: reportlab is required.")
    print("Install with: pip install reportlab")
    sys.exit(1)


def generate_sample_invoice():
    """Generate a sample MRO invoice PDF with embedded discrepancies."""

    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    output_dir = os.path.join(project_dir, "data")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "sample_invoice_INV-2026-001234.pdf")

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "InvoiceTitle",
        parent=styles["Heading1"],
        fontSize=18,
        spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        spaceBefore=12,
        spaceAfter=6,
    )
    normal = styles["Normal"]

    elements = []

    # -- HEADER ---------------------------------------------------------

    elements.append(Paragraph("MAINTENANCE INVOICE", title_style))
    elements.append(Spacer(1, 6))

    header_data = [
        ["Invoice Number:", "INV-2026-001234", "Invoice Date:", "02/10/2026"],
        ["From:", "Skyline Aviation MRO", "Work Order:", "WO-2026-0456"],
        ["Vendor Address:", "1200 Airport Blvd, Hangar 7", "Purchase Order:", "PO-2026-0100"],
        ["", "Phoenix AZ 85034", "", ""],
        ["Bill To:", "Regional Air Services LLC", "Aircraft Reg:", "N12345"],
        ["Customer Address:", "500 Corporate Drive, Suite 300", "Aircraft Type:", "Pilatus PC-12/47E"],
        ["", "Denver CO 80202", "MSN:", "1842"],
    ]

    header_table = Table(header_data, colWidths=[1.3 * inch, 2.2 * inch, 1.3 * inch, 2.2 * inch])
    header_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 12))

    # -- LABOR SECTION --------------------------------------------------

    elements.append(Paragraph("LABOR CHARGES", heading_style))

    labor_header = ["Line", "Task Code", "ATA", "Description", "Hours", "Rate", "Total"]
    labor_data = [labor_header]

    labor_items = [
        ["1", "R&R-DFCC", "22", "Remove and Replace Digital Flight Control Computer", "6.0", "$125.00", "$750.00"],
        ["2", "R&R-AHRS", "34", "Remove and Replace AHRS Unit", "2.5", "$125.00", "$312.50"],
        ["3", "FUNC-TEST", "05", "System functional test and ground run", "1.5", "$125.00", "$187.50"],
        ["4", "INSP-NDT", "32", "NDT Inspection - Landing Gear Attach Points", "3.5", "$125.00", "$437.50"],
        ["5", "R&R-DFCC", "22", "Remove/Replace DFCC - Additional troubleshooting", "2.0", "$125.00", "$250.00"],
    ]
    labor_data.extend(labor_items)

    # Labor subtotal row
    labor_data.append(["", "", "", "Labor Subtotal:", "", "", "$1,937.50"])

    labor_table = Table(
        labor_data,
        colWidths=[0.4 * inch, 0.9 * inch, 0.4 * inch, 2.8 * inch, 0.6 * inch, 0.7 * inch, 0.8 * inch],
    )
    labor_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.Color(0.85, 0.85, 0.85)),
        ("GRID", (0, 0), (-1, -2), 0.5, colors.Color(0.7, 0.7, 0.7)),
        ("ALIGN", (4, 0), (-1, -1), "RIGHT"),
        ("FONTNAME", (3, -1), (-1, -1), "Helvetica-Bold"),
        ("LINEABOVE", (0, -1), (-1, -1), 1, colors.black),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
    ]))
    elements.append(labor_table)
    elements.append(Spacer(1, 12))

    # -- MATERIAL SECTION -----------------------------------------------

    elements.append(Paragraph("MATERIAL CHARGES", heading_style))

    mat_header = ["Line", "Part Number", "Description", "Qty", "Unit Price", "Total"]
    mat_data = [mat_header]

    material_items = [
        ["6", "SW-032", "Safety Wire (0.032 inch)", "1", "$18.75", "$18.75"],
        ["7", "BKSHELL-16", "Cannon Plug Backshells Size 16", "4", "$8.75", "$35.00"],
        ["8", "TQSEAL-01", "Torque Seal Lacquer", "1", "$15.00", "$15.00"],
        ["9", "ORING-AS568-120", "O-Ring AS568 Size 120", "3", "$3.25", "$9.75"],
        ["10", "WIRE-MIL-22759", "Wire MIL-W-22759 (12 feet)", "12", "$2.10", "$25.20"],
    ]
    mat_data.extend(material_items)
    mat_data.append(["", "", "Material Subtotal:", "", "", "$103.70"])

    mat_table = Table(
        mat_data,
        colWidths=[0.4 * inch, 1.2 * inch, 2.5 * inch, 0.4 * inch, 0.85 * inch, 0.85 * inch],
    )
    mat_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.Color(0.85, 0.85, 0.85)),
        ("GRID", (0, 0), (-1, -2), 0.5, colors.Color(0.7, 0.7, 0.7)),
        ("ALIGN", (3, 0), (-1, -1), "RIGHT"),
        ("FONTNAME", (2, -1), (-1, -1), "Helvetica-Bold"),
        ("LINEABOVE", (0, -1), (-1, -1), 1, colors.black),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
    ]))
    elements.append(mat_table)
    elements.append(Spacer(1, 12))

    # -- PARTS INSTALLED (with S/N for warranty check) ------------------

    elements.append(Paragraph("PARTS INSTALLED / REMOVED", heading_style))

    parts_header = ["Part Number", "Serial Number", "Description", "Action"]
    parts_data = [parts_header]
    parts_items = [
        ["4077690-901", "S/N DFCC-45678", "Digital Flight Control Computer", "Installed"],
        ["4077690-901", "S/N DFCC-12340", "Digital Flight Control Computer", "Removed"],
        ["822-1304-002", "S/N AHRS-98234", "AHRS Unit", "Installed"],
        ["822-1304-002", "S/N AHRS-55001", "AHRS Unit", "Removed"],
    ]
    parts_data.extend(parts_items)

    parts_table = Table(
        parts_data,
        colWidths=[1.2 * inch, 1.2 * inch, 2.8 * inch, 0.8 * inch],
    )
    parts_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.Color(0.85, 0.85, 0.85)),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.Color(0.7, 0.7, 0.7)),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
    ]))
    elements.append(parts_table)
    elements.append(Spacer(1, 18))

    # -- TOTALS ---------------------------------------------------------

    elements.append(Paragraph("INVOICE TOTALS", heading_style))

    totals_data = [
        ["Labor Total:", "$1,937.50"],
        ["Material Total:", "$103.70"],
        ["Freight / Handling:", "$150.00"],
        ["Subtotal:", "$2,191.20"],
        ["Tax (8.5%):", "$186.25"],
        ["GRAND TOTAL:", "$2,377.45"],
    ]

    totals_table = Table(totals_data, colWidths=[2 * inch, 1.2 * inch])
    totals_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("LINEABOVE", (0, -1), (-1, -1), 1, colors.black),
        ("LINEBELOW", (0, -1), (-1, -1), 2, colors.black),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(totals_table)
    elements.append(Spacer(1, 18))

    # -- FOOTER ---------------------------------------------------------

    elements.append(Paragraph("Payment Terms: Net 30 days", normal))
    elements.append(Paragraph(
        "Please reference invoice number INV-2026-001234 on all correspondence.",
        normal
    ))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(
        "Skyline Aviation MRO | 1200 Airport Blvd, Hangar 7, Phoenix AZ 85034 | (602) 555-0100",
        ParagraphStyle("Footer", parent=normal, fontSize=7, textColor=colors.grey),
    ))

    # Build PDF
    doc.build(elements)
    print(f"  Sample invoice generated: {output_path}")
    print(f"  File size: {os.path.getsize(output_path):,} bytes")
    print()
    print("  Embedded discrepancies for testing:")
    print("    1. R&R-DFCC: 6.0 MH invoiced (historical avg ~4.4) -> MH flag")
    print("    2. SW-032: $18.75 invoiced (approved $12.50) -> price flag")
    print("    3. INSP-NDT: not in quotation -> out-of-scope flag")
    print("    4. DFCC S/N DFCC-45678: active warranty until 2027 -> warranty flag")
    print("    5. Two R&R-DFCC lines: possible duplicate -> duplicate flag")

    return output_path


if __name__ == "__main__":
    print("\n  Generating sample MRO invoice PDF...")
    print("  " + "=" * 50)
    path = generate_sample_invoice()
    print("  " + "=" * 50)
    print(f"\n  Run audit with:")
    print(f"    python agent.py \"{path}\" -q data/quotations/QUO-2026-0001.json")

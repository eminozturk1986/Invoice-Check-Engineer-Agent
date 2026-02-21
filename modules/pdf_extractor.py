"""
Invoice PDF Extractor Module
=============================
Extract structured line items from MRO invoice PDFs.
Uses pdfplumber for text and table extraction.

Output structure:
  {
    "header": { invoice_number, invoice_date, vendor_name, ... },
    "labor_lines": [ { line, task_code, description, hours, rate, total }, ... ],
    "material_lines": [ { line, part_number, description, qty, unit_price, total }, ... ],
    "parts_used": [ { part_number, serial_number, description }, ... ],
    "totals": { labor_total, material_total, freight, subtotal, tax, grand_total },
    "raw_text": "...",
  }
"""

import os
import re
import json
from datetime import datetime

try:
    import pdfplumber
except ImportError:
    pdfplumber = None


class InvoicePDFExtractor:
    """Extract structured data from MRO invoice PDFs."""

    def __init__(self, pdf_path):
        self.pdf_path = pdf_path
        self.raw_text = ""
        self.pages_text = []
        self.tables = []
        self.extracted = {}

    # -- TEXT + TABLE EXTRACTION ----------------------------------------

    def _extract_text_and_tables(self):
        """Extract all text and tables from every PDF page."""
        if pdfplumber is None:
            raise ImportError(
                "pdfplumber is required. Install with: pip install pdfplumber"
            )
        with pdfplumber.open(self.pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                self.pages_text.append(page_text)
                self.raw_text += page_text + "\n"

                page_tables = page.extract_tables() or []
                for table in page_tables:
                    self.tables.append(table)

    # -- HEADER EXTRACTION ----------------------------------------------

    def _extract_header(self):
        """Extract invoice metadata from text."""
        header = {
            "invoice_number": "",
            "invoice_date": "",
            "vendor_name": "",
            "vendor_address": "",
            "customer_name": "",
            "aircraft_reg": "",
            "aircraft_type": "",
            "aircraft_msn": "",
            "work_order": "",
            "purchase_order": "",
        }

        text = self.raw_text

        # Invoice number patterns
        inv_match = re.search(
            r'(?:Invoice\s*(?:No|Number|#|Num)[.:]*\s*)(INV[\w-]+|\d{4,}[\w-]*)',
            text, re.IGNORECASE
        )
        if inv_match:
            header["invoice_number"] = inv_match.group(1).strip()

        # Invoice date
        date_match = re.search(
            r'(?:Invoice\s*Date|Date)[.:]*\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\w+\s+\d{1,2},?\s+\d{4})',
            text, re.IGNORECASE
        )
        if date_match:
            header["invoice_date"] = date_match.group(1).strip()

        # Vendor / Bill From
        vendor_match = re.search(
            r'(?:From|Vendor|MRO Provider|Bill From)[.:]*\s*(.+?)(?:\n|$)',
            text, re.IGNORECASE
        )
        if vendor_match:
            header["vendor_name"] = vendor_match.group(1).strip()

        # Customer / Bill To
        cust_match = re.search(
            r'(?:Bill\s*To|Customer|Operator)[.:]*\s*(.+?)(?:\n|$)',
            text, re.IGNORECASE
        )
        if cust_match:
            header["customer_name"] = cust_match.group(1).strip()

        # Aircraft registration
        reg_match = re.search(
            r'(?:Registration|Aircraft\s*Reg|Reg)[.:]*\s*([A-Z]-?[A-Z0-9]{1,5}|N\d{1,5}[A-Z]{0,2})',
            text, re.IGNORECASE
        )
        if reg_match:
            header["aircraft_reg"] = reg_match.group(1).strip()

        # Aircraft type
        type_match = re.search(
            r'(?:Aircraft\s*Type|Type|Model)[.:]*\s*(.+?)(?:\n|$)',
            text, re.IGNORECASE
        )
        if type_match:
            header["aircraft_type"] = type_match.group(1).strip()

        # MSN
        msn_match = re.search(
            r'(?:MSN|Serial\s*Number|S/N)[.:]*\s*(\d+)',
            text, re.IGNORECASE
        )
        if msn_match:
            header["aircraft_msn"] = msn_match.group(1).strip()

        # Work order
        wo_match = re.search(
            r'(?:Work\s*Order|WO|W/O)[.:]*\s*(WO[\w-]+|\d{4,}[\w-]*)',
            text, re.IGNORECASE
        )
        if wo_match:
            header["work_order"] = wo_match.group(1).strip()

        # Purchase order
        po_match = re.search(
            r'(?:Purchase\s*Order|PO|P/O)[.:]*\s*(PO[\w-]+|\d{4,}[\w-]*)',
            text, re.IGNORECASE
        )
        if po_match:
            header["purchase_order"] = po_match.group(1).strip()

        return header

    # -- LABOR LINE EXTRACTION ------------------------------------------

    def _extract_labor_lines(self):
        """Extract labor line items from tables and text."""
        labor_lines = []
        line_num = 0

        # Try table-based extraction first
        for table in self.tables:
            if not table or len(table) < 2:
                continue
            headers = [str(h).lower().strip() if h else "" for h in table[0]]

            # Detect labor table by column names
            has_hours = any("hour" in h or "mh" in h or "man" in h for h in headers)
            has_rate = any("rate" in h for h in headers)
            if not has_hours:
                continue

            for row in table[1:]:
                if not row or all(not cell for cell in row):
                    continue
                line_num += 1
                labor = self._parse_labor_row(row, headers, line_num)
                if labor:
                    labor_lines.append(labor)

        # Fallback: regex-based extraction from text
        if not labor_lines:
            labor_lines = self._extract_labor_from_text()

        return labor_lines

    def _parse_labor_row(self, row, headers, line_num):
        """Parse a single labor table row into structured dict."""
        labor = {
            "line": line_num,
            "task_code": "",
            "description": "",
            "ata_chapter": "",
            "hours": 0.0,
            "rate": 0.0,
            "total": 0.0,
        }

        for i, header in enumerate(headers):
            if i >= len(row):
                break
            val = str(row[i]).strip() if row[i] else ""

            if "task" in header or "code" in header:
                labor["task_code"] = val
            elif "desc" in header:
                labor["description"] = val
            elif "ata" in header or "chapter" in header:
                labor["ata_chapter"] = val
            elif "hour" in header or "mh" in header or "man" in header:
                labor["hours"] = self._parse_number(val)
            elif "rate" in header:
                labor["rate"] = self._parse_number(val)
            elif "total" in header or "amount" in header:
                labor["total"] = self._parse_number(val)

        # Calculate total if missing
        if labor["total"] == 0 and labor["hours"] > 0 and labor["rate"] > 0:
            labor["total"] = round(labor["hours"] * labor["rate"], 2)

        return labor if labor["hours"] > 0 or labor["description"] else None

    def _extract_labor_from_text(self):
        """Fallback: extract labor lines from raw text using regex."""
        labor_lines = []
        # Pattern: task_code  description  hours  rate  total
        pattern = re.compile(
            r'([A-Z][A-Z0-9/-]+)\s+'       # task code
            r'(.+?)\s+'                      # description
            r'(\d+\.?\d*)\s+'                # hours
            r'\$?([\d,]+\.?\d*)\s+'          # rate
            r'\$?([\d,]+\.?\d*)',             # total
            re.MULTILINE
        )
        for idx, match in enumerate(pattern.finditer(self.raw_text), 1):
            labor_lines.append({
                "line": idx,
                "task_code": match.group(1).strip(),
                "description": match.group(2).strip(),
                "ata_chapter": "",
                "hours": self._parse_number(match.group(3)),
                "rate": self._parse_number(match.group(4)),
                "total": self._parse_number(match.group(5)),
            })
        return labor_lines

    # -- MATERIAL LINE EXTRACTION ---------------------------------------

    def _extract_material_lines(self):
        """Extract material line items from tables and text."""
        material_lines = []
        line_num = 0

        for table in self.tables:
            if not table or len(table) < 2:
                continue
            headers = [str(h).lower().strip() if h else "" for h in table[0]]

            # Detect material table by column names
            has_part = any("part" in h or "p/n" in h for h in headers)
            has_qty = any("qty" in h or "quantity" in h for h in headers)
            # Skip parts installed/removed tables (not material charges)
            has_action = any("action" in h or "installed" in h or "removed" in h for h in headers)
            has_serial = any("serial" in h or "s/n" in h for h in headers)
            if not has_part or has_action:
                continue
            # Skip tables that have serial numbers but no quantity (parts tracking, not billing)
            if has_serial and not has_qty:
                continue

            for row in table[1:]:
                if not row or all(not cell for cell in row):
                    continue
                line_num += 1
                material = self._parse_material_row(row, headers, line_num)
                if material:
                    material_lines.append(material)

        # Fallback: regex-based extraction
        if not material_lines:
            material_lines = self._extract_materials_from_text()

        return material_lines

    def _parse_material_row(self, row, headers, line_num):
        """Parse a single material table row."""
        material = {
            "line": line_num,
            "part_number": "",
            "description": "",
            "quantity": 0,
            "unit_price": 0.0,
            "total": 0.0,
        }

        for i, header in enumerate(headers):
            if i >= len(row):
                break
            val = str(row[i]).strip() if row[i] else ""

            if "part" in header or "p/n" in header:
                material["part_number"] = val
            elif "desc" in header:
                material["description"] = val
            elif "qty" in header or "quantity" in header:
                material["quantity"] = int(self._parse_number(val))
            elif "unit" in header or "price" in header:
                material["unit_price"] = self._parse_number(val)
            elif "total" in header or "amount" in header:
                material["total"] = self._parse_number(val)

        # Calculate total if missing
        if material["total"] == 0 and material["quantity"] > 0 and material["unit_price"] > 0:
            material["total"] = round(material["quantity"] * material["unit_price"], 2)

        return material if material["part_number"] else None

    def _extract_materials_from_text(self):
        """Fallback: extract material lines from raw text."""
        material_lines = []
        pattern = re.compile(
            r'([\w-]{5,})\s+'                # part number
            r'(.+?)\s+'                       # description
            r'(\d+)\s+'                       # quantity
            r'\$?([\d,]+\.?\d*)\s+'           # unit price
            r'\$?([\d,]+\.?\d*)',              # total
            re.MULTILINE
        )
        for idx, match in enumerate(pattern.finditer(self.raw_text), 1):
            material_lines.append({
                "line": idx,
                "part_number": match.group(1).strip(),
                "description": match.group(2).strip(),
                "quantity": int(self._parse_number(match.group(3))),
                "unit_price": self._parse_number(match.group(4)),
                "total": self._parse_number(match.group(5)),
            })
        return material_lines

    # -- PARTS USED EXTRACTION ------------------------------------------

    def _extract_parts_used(self):
        """Extract parts with serial numbers for warranty cross-check."""
        parts = []
        # Look for serial number patterns in the text
        sn_pattern = re.compile(
            r'([\w-]{5,})\s+.*?(?:S/N|Serial|SN)[.:]*\s*([\w-]+)',
            re.IGNORECASE
        )
        for match in sn_pattern.finditer(self.raw_text):
            parts.append({
                "part_number": match.group(1).strip(),
                "serial_number": match.group(2).strip(),
                "description": "",
            })

        # Also extract from material lines if serial numbers are embedded
        for table in self.tables:
            if not table or len(table) < 2:
                continue
            headers = [str(h).lower().strip() if h else "" for h in table[0]]
            has_sn = any("serial" in h or "s/n" in h for h in headers)
            if not has_sn:
                continue

            for row in table[1:]:
                if not row or all(not cell for cell in row):
                    continue
                part = {"part_number": "", "serial_number": "", "description": ""}
                for i, header in enumerate(headers):
                    if i >= len(row):
                        break
                    val = str(row[i]).strip() if row[i] else ""
                    if "part" in header or "p/n" in header:
                        part["part_number"] = val
                    elif "serial" in header or "s/n" in header:
                        part["serial_number"] = val
                    elif "desc" in header:
                        part["description"] = val
                if part["part_number"] and part["serial_number"]:
                    parts.append(part)

        return parts

    # -- TOTALS EXTRACTION ----------------------------------------------

    def _extract_totals(self):
        """Extract subtotal, tax, freight, grand total."""
        totals = {
            "labor_total": 0.0,
            "material_total": 0.0,
            "freight": 0.0,
            "subtotal": 0.0,
            "tax": 0.0,
            "grand_total": 0.0,
        }

        text = self.raw_text

        patterns = {
            "labor_total": r'(?:Labor\s*(?:Sub)?Total|Total\s*Labor)[.:]*\s*\$?([\d,]+\.?\d*)',
            "material_total": r'(?:Material\s*(?:Sub)?Total|Total\s*Material|Parts\s*Total)[.:]*\s*\$?([\d,]+\.?\d*)',
            "freight": r'(?:Freight|Shipping|Handling)[.:]*\s*\$?([\d,]+\.?\d*)',
            "subtotal": r'(?:Sub\s*Total|Subtotal)[.:]*\s*\$?([\d,]+\.?\d*)',
            "tax": r'(?:Tax|Sales\s*Tax|VAT)[.:]*\s*\$?([\d,]+\.?\d*)',
            "grand_total": r'(?:GRAND\s*TOTAL|Grand\s*Total|Total\s*Due|Invoice\s*Total|Amount\s*Due)[.:]*\s*\$?([\d,]+\.?\d*)',
        }

        for key, pattern in patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                totals[key] = self._parse_number(match.group(1))

        return totals

    # -- HELPERS --------------------------------------------------------

    def _parse_number(self, text):
        """Parse a number string, handling commas and currency symbols."""
        if not text:
            return 0.0
        cleaned = re.sub(r'[,$\s]', '', str(text))
        try:
            return float(cleaned)
        except ValueError:
            return 0.0

    # -- MAIN EXTRACT ---------------------------------------------------

    def extract(self):
        """
        Main extraction method.
        Returns structured invoice data dictionary.
        """
        self._extract_text_and_tables()
        self.extracted = {
            "header": self._extract_header(),
            "labor_lines": self._extract_labor_lines(),
            "material_lines": self._extract_material_lines(),
            "parts_used": self._extract_parts_used(),
            "totals": self._extract_totals(),
            "page_count": len(self.pages_text),
            "raw_text": self.raw_text,
        }
        return self.extracted

    # -- SUMMARY --------------------------------------------------------

    def print_summary(self):
        """Print human-readable extraction summary."""
        h = self.extracted.get("header", {})
        t = self.extracted.get("totals", {})
        labor = self.extracted.get("labor_lines", [])
        materials = self.extracted.get("material_lines", [])
        parts = self.extracted.get("parts_used", [])

        print(f"\n  Invoice:       {h.get('invoice_number', 'N/A')}")
        print(f"  Date:          {h.get('invoice_date', 'N/A')}")
        print(f"  Vendor:        {h.get('vendor_name', 'N/A')}")
        print(f"  Customer:      {h.get('customer_name', 'N/A')}")
        print(f"  Aircraft:      {h.get('aircraft_reg', 'N/A')} / {h.get('aircraft_type', 'N/A')}")
        print(f"  Work Order:    {h.get('work_order', 'N/A')}")
        print(f"  Pages:         {self.extracted.get('page_count', 0)}")
        print(f"  Labor Lines:   {len(labor)}")
        print(f"  Material Lines:{len(materials)}")
        print(f"  Parts w/ S/N:  {len(parts)}")
        print(f"  Grand Total:   ${t.get('grand_total', 0):,.2f}")

    def to_json(self, output_path=None):
        """Export extracted data to JSON file."""
        data = dict(self.extracted)
        data.pop("raw_text", None)  # Don't include raw text in JSON
        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        return data

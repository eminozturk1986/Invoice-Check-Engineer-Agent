"""
Warranty Item Detection Module
================================
Cross-checks invoiced parts against warranty database.
Flags items that should be covered under active warranty
and should not be charged to the customer.

Input: invoice_data dict with material_lines and parts_used
Output: CheckResult dict with flagged warranty items
"""

import csv
import os
from datetime import datetime, date


class WarrantyChecker:
    """Detect warranty-covered items on invoice."""

    def __init__(self, warranty_csv, max_days=730, max_hours=800):
        self.max_days = max_days
        self.max_hours = max_hours
        self.warranty_db = self._load_warranty_db(warranty_csv)

    # -- DATA LOADING --------------------------------------------------

    def _load_warranty_db(self, csv_path):
        """
        Load warranty database from CSV.
        Returns list of warranty records.
        """
        records = []

        if not os.path.exists(csv_path):
            print(f"  WARNING: Warranty database not found: {csv_path}")
            return records

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                expiry_str = row.get("warranty_expiry", "")
                try:
                    expiry_date = datetime.strptime(expiry_str, "%Y-%m-%d").date()
                except ValueError:
                    expiry_date = None

                install_str = row.get("install_date", "")
                try:
                    install_date = datetime.strptime(install_str, "%Y-%m-%d").date()
                except ValueError:
                    install_date = None

                records.append({
                    "part_number": row.get("part_number", "").strip().upper(),
                    "serial_number": row.get("serial_number", "").strip().upper(),
                    "description": row.get("description", ""),
                    "vendor": row.get("vendor", ""),
                    "install_date": install_date,
                    "warranty_expiry": expiry_date,
                    "warranty_hours": int(row.get("warranty_hours", 0) or 0),
                    "aircraft_reg": row.get("aircraft_reg", ""),
                    "aircraft_type": row.get("aircraft_type", ""),
                    "warranty_type": row.get("warranty_type", ""),
                    "claim_portal_url": row.get("claim_portal_url", ""),
                })

        return records

    # -- CHECK LOGIC ---------------------------------------------------

    def check(self, invoice_data):
        """
        Check if any invoiced parts are under active warranty.
        Match by part_number or serial_number.
        Returns CheckResult dict.
        """
        results = {
            "check_name": "warranty_detection",
            "flag_count": 0,
            "total_warranty_amount": 0.0,
            "items": [],
        }

        today = date.today()

        # Collect all parts from invoice (materials + parts_used)
        # Deduplicate by part_number to avoid multiple matches
        invoice_parts = []
        seen_parts = set()

        for mat in invoice_data.get("material_lines", []):
            pn = mat.get("part_number", "").strip().upper()
            if pn and pn not in seen_parts:
                seen_parts.add(pn)
                invoice_parts.append({
                    "part_number": pn,
                    "serial_number": "",
                    "description": mat.get("description", ""),
                    "amount": mat.get("total", 0),
                    "line": mat.get("line", 0),
                    "source": "material_line",
                })

        for part in invoice_data.get("parts_used", []):
            pn = part.get("part_number", "").strip().upper()
            sn = part.get("serial_number", "").strip().upper()
            # Clean serial number (remove "S/N" prefix if present)
            sn = sn.replace("S/N ", "").replace("S/N", "").strip()
            # Skip non-part entries (e.g. "ACTION", "REMOVED", "INSTALLED")
            if not pn or len(pn) < 5 or pn in ("ACTION", "REMOVED", "INSTALLED"):
                continue
            key = f"{pn}:{sn}"
            if key not in seen_parts:
                seen_parts.add(key)
                invoice_parts.append({
                    "part_number": pn,
                    "serial_number": sn,
                    "description": part.get("description", ""),
                    "amount": 0,
                    "line": 0,
                    "source": "parts_used",
                })

        # Cross-check against warranty database
        for inv_part in invoice_parts:
            for warranty in self.warranty_db:
                match = False
                match_type = ""

                # Match by serial number (strongest match)
                if (inv_part["serial_number"] and
                        inv_part["serial_number"] == warranty["serial_number"]):
                    match = True
                    match_type = "serial_number"

                # Match by part number
                elif inv_part["part_number"] == warranty["part_number"]:
                    match = True
                    match_type = "part_number"

                if not match:
                    continue

                # Check if warranty is still active
                is_active = False
                days_remaining = 0

                if warranty["warranty_expiry"]:
                    days_remaining = (warranty["warranty_expiry"] - today).days
                    if days_remaining > 0:
                        is_active = True

                if not is_active:
                    continue

                # Flag this item
                item = {
                    "line": inv_part["line"],
                    "part_number": inv_part["part_number"],
                    "serial_number": inv_part.get("serial_number", warranty["serial_number"]),
                    "description": inv_part["description"] or warranty["description"],
                    "warranty_vendor": warranty["vendor"],
                    "warranty_type": warranty["warranty_type"],
                    "install_date": str(warranty["install_date"]) if warranty["install_date"] else "",
                    "warranty_expiry": str(warranty["warranty_expiry"]) if warranty["warranty_expiry"] else "",
                    "days_remaining": days_remaining,
                    "warranty_hours": warranty["warranty_hours"],
                    "aircraft_reg": warranty["aircraft_reg"],
                    "invoiced_amount": inv_part["amount"],
                    "claim_portal_url": warranty["claim_portal_url"],
                    "match_type": match_type,
                    "status": "UNDER_WARRANTY",
                    "recommendation": f"File warranty claim with {warranty['vendor']} before payment",
                }

                results["items"].append(item)
                results["flag_count"] += 1
                results["total_warranty_amount"] += inv_part["amount"]
                break  # One match per invoice part is enough

        results["total_warranty_amount"] = round(results["total_warranty_amount"], 2)
        return results

    # -- DISPLAY --------------------------------------------------------

    def print_results(self, results):
        """Print warranty check results to terminal."""
        items = results.get("items", [])
        flags = results.get("flag_count", 0)

        print(f"\n  Warranty records in database: {len(self.warranty_db)}")
        print(f"  Warranty items detected: {flags}")
        if flags > 0:
            print(f"  Potential warranty amount: ${results.get('total_warranty_amount', 0):,.2f}")

        if not items:
            print("  No warranty-covered items found on this invoice.")
            return

        print(f"\n  {'Part Number':<18}{'S/N':<14}{'Vendor':<20}{'Expiry':<14}{'Days Left':<10}")
        print(f"  {'-'*76}")

        for item in items:
            print(f"  {item['part_number']:<18}{item['serial_number']:<14}"
                  f"{item['warranty_vendor']:<20}{item['warranty_expiry']:<14}"
                  f"{item['days_remaining']}")
            print(f"    -> {item['recommendation']}")

        print(f"\n  >> {flags} item(s) under warranty - DO NOT PAY without verification")

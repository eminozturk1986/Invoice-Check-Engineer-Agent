"""
Material Price Validation Module
=================================
Checks invoiced material prices against an approved price list.
Flags parts where invoiced price exceeds approved price by threshold.

Input: invoice_data dict with material_lines
Output: CheckResult dict with flagged items
"""

import csv
import os


class PriceChecker:
    """Validate invoiced material prices against approved list."""

    def __init__(self, approved_csv, threshold_pct=15):
        self.threshold_pct = threshold_pct
        self.approved_prices = self._load_approved(approved_csv)

    # -- DATA LOADING --------------------------------------------------

    def _load_approved(self, csv_path):
        """
        Load approved price list from CSV.
        Returns dict keyed by part_number.
        """
        prices = {}

        if not os.path.exists(csv_path):
            print(f"  WARNING: Approved price file not found: {csv_path}")
            return prices

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                pn = self._normalize_pn(row.get("part_number", ""))
                if pn:
                    prices[pn] = {
                        "description": row.get("description", ""),
                        "approved_unit_price": float(row.get("approved_unit_price", 0)),
                        "currency": row.get("currency", "USD"),
                        "vendor": row.get("vendor", ""),
                        "last_updated": row.get("last_updated", ""),
                        "po_reference": row.get("po_reference", ""),
                    }

        return prices

    # -- COMPARISON LOGIC ----------------------------------------------

    def check(self, invoice_data):
        """
        Check each material line price against approved price.
        Returns CheckResult dict with flagged items.
        """
        results = {
            "check_name": "material_price_check",
            "threshold_pct": self.threshold_pct,
            "flag_count": 0,
            "total_overcharge": 0.0,
            "items": [],
        }

        material_lines = invoice_data.get("material_lines", [])

        for mat in material_lines:
            pn = self._normalize_pn(mat.get("part_number", ""))
            invoiced_price = mat.get("unit_price", 0)
            quantity = mat.get("quantity", 1)
            description = mat.get("description", "")

            item = {
                "line": mat.get("line", 0),
                "part_number": pn,
                "description": description,
                "quantity": quantity,
                "invoiced_unit_price": invoiced_price,
                "approved_unit_price": None,
                "variance_pct": 0.0,
                "variance_amount": 0.0,
                "total_overcharge": 0.0,
                "flagged": False,
                "severity": "OK",
                "note": "",
                "po_reference": "",
            }

            if pn in self.approved_prices:
                approved = self.approved_prices[pn]
                approved_price = approved["approved_unit_price"]
                item["approved_unit_price"] = approved_price
                item["po_reference"] = approved.get("po_reference", "")

                if approved_price > 0:
                    variance = ((invoiced_price - approved_price) / approved_price) * 100
                    item["variance_pct"] = round(variance, 1)
                    item["variance_amount"] = round(invoiced_price - approved_price, 2)

                    if variance > self.threshold_pct:
                        item["flagged"] = True
                        item["total_overcharge"] = round(
                            (invoiced_price - approved_price) * quantity, 2
                        )
                        item["severity"] = "HIGH" if variance > 30 else "MEDIUM"
                        item["note"] = "Verify against approved PO before payment"
                        results["flag_count"] += 1
                        results["total_overcharge"] += item["total_overcharge"]
            else:
                item["severity"] = "INFO"
                item["note"] = "Part not in approved price list"

            results["items"].append(item)

        results["total_overcharge"] = round(results["total_overcharge"], 2)
        return results

    # -- HELPERS --------------------------------------------------------

    def _normalize_pn(self, part_number):
        """Normalize part number for consistent matching."""
        return part_number.strip().upper()

    # -- DISPLAY --------------------------------------------------------

    def print_results(self, results):
        """Print price check results to terminal."""
        items = results.get("items", [])
        flags = results.get("flag_count", 0)

        print(f"\n  Threshold: >{results.get('threshold_pct', 15)}% above approved price")
        print(f"  Parts checked: {len(items)}")
        print(f"  Flags raised: {flags}")
        if flags > 0:
            print(f"  Total overcharge: ${results.get('total_overcharge', 0):,.2f}")

        if not items:
            print("  No material lines found to check.")
            return

        print(f"\n  {'Line':<6}{'Part Number':<18}{'Invoiced':<12}{'Approved':<12}{'Var %':<10}{'Flag':<6}")
        print(f"  {'-'*64}")

        for item in items:
            approved = item["approved_unit_price"]
            appr_str = f"${approved:,.2f}" if approved is not None else "N/A"
            var_str = f"{item['variance_pct']:+.1f}%" if approved is not None else "N/A"
            flag_str = "!!" if item["flagged"] else item["severity"]

            print(f"  {item['line']:<6}{item['part_number']:<18}"
                  f"${item['invoiced_unit_price']:,.2f}{'':<4}{appr_str:<12}"
                  f"{var_str:<10}{flag_str:<6}")

        if flags > 0:
            print(f"\n  >> {flags} part(s) flagged - verify with procurement")

"""
Quotation vs Invoice Comparison Module
========================================
Compares the final invoice line items and totals against
the original approved maintenance quotation.
Flags out-of-scope work, price differences, and total variance.

Input: invoice_data dict + quotation JSON path
Output: CheckResult dict with flagged items
"""

import json
import os
from difflib import SequenceMatcher


class QuotationMatcher:
    """Compare invoice against approved quotation."""

    def __init__(self, tolerance_pct=2):
        self.tolerance_pct = tolerance_pct

    # -- DATA LOADING --------------------------------------------------

    def _load_quotation(self, quotation_path):
        """Load quotation from JSON file."""
        if not os.path.exists(quotation_path):
            print(f"  WARNING: Quotation file not found: {quotation_path}")
            return None

        with open(quotation_path, "r", encoding="utf-8") as f:
            return json.load(f)

    # -- MATCHING LOGIC ------------------------------------------------

    def match(self, invoice_data, quotation_path):
        """
        Compare invoice to quotation.
        Returns CheckResult dict.
        """
        results = {
            "check_name": "quotation_match",
            "flag_count": 0,
            "quotation_number": "",
            "quotation_total": 0.0,
            "invoice_total": 0.0,
            "total_variance": 0.0,
            "total_variance_pct": 0.0,
            "total_flagged": False,
            "labor_matches": [],
            "material_matches": [],
            "missing_from_quotation": [],
            "missing_from_invoice": [],
        }

        quotation = self._load_quotation(quotation_path)
        if not quotation:
            results["flag_count"] = 1
            results["missing_from_quotation"] = [{"note": "Quotation file could not be loaded"}]
            return results

        results["quotation_number"] = quotation.get("quotation_number", "")
        results["quotation_total"] = quotation.get("grand_total_estimate", 0)
        results["invoice_total"] = invoice_data.get("totals", {}).get("grand_total", 0)

        # Compare totals
        q_total = results["quotation_total"]
        i_total = results["invoice_total"]
        if q_total > 0:
            variance = i_total - q_total
            variance_pct = (variance / q_total) * 100
            results["total_variance"] = round(variance, 2)
            results["total_variance_pct"] = round(variance_pct, 1)
            if abs(variance_pct) > self.tolerance_pct:
                results["total_flagged"] = True
                results["flag_count"] += 1

        # Match labor lines
        results["labor_matches"] = self._match_labor(
            invoice_data.get("labor_lines", []),
            quotation.get("labor_lines", []),
        )

        # Match material lines
        results["material_matches"] = self._match_materials(
            invoice_data.get("material_lines", []),
            quotation.get("material_lines", []),
        )

        # Find items in invoice but not in quotation (out-of-scope)
        q_task_codes = {l.get("task_code", "") for l in quotation.get("labor_lines", [])}
        q_part_numbers = {m.get("part_number", "") for m in quotation.get("material_lines", [])}

        for labor in invoice_data.get("labor_lines", []):
            tc = labor.get("task_code", "")
            if tc and tc not in q_task_codes:
                results["missing_from_quotation"].append({
                    "type": "labor",
                    "task_code": tc,
                    "description": labor.get("description", ""),
                    "amount": labor.get("total", 0),
                })
                results["flag_count"] += 1

        for mat in invoice_data.get("material_lines", []):
            pn = mat.get("part_number", "")
            if pn and pn not in q_part_numbers:
                results["missing_from_quotation"].append({
                    "type": "material",
                    "part_number": pn,
                    "description": mat.get("description", ""),
                    "amount": mat.get("total", 0),
                })
                results["flag_count"] += 1

        return results

    def _match_labor(self, invoice_labor, quotation_labor):
        """Match labor lines between invoice and quotation."""
        matches = []
        q_by_code = {l.get("task_code", ""): l for l in quotation_labor}

        for inv_line in invoice_labor:
            tc = inv_line.get("task_code", "")
            match_result = {
                "task_code": tc,
                "description": inv_line.get("description", ""),
                "invoice_hours": inv_line.get("hours", 0),
                "invoice_total": inv_line.get("total", 0),
                "quotation_hours": None,
                "quotation_total": None,
                "hours_variance": 0,
                "amount_variance": 0,
                "status": "NOT_IN_QUOTE",
            }

            if tc in q_by_code:
                q_line = q_by_code[tc]
                q_hours = q_line.get("estimated_hours", 0)
                q_total = q_line.get("total", 0)
                match_result["quotation_hours"] = q_hours
                match_result["quotation_total"] = q_total
                match_result["hours_variance"] = round(
                    inv_line.get("hours", 0) - q_hours, 2
                )
                match_result["amount_variance"] = round(
                    inv_line.get("total", 0) - q_total, 2
                )

                if match_result["amount_variance"] > 0:
                    match_result["status"] = "OVERCHARGED"
                elif match_result["amount_variance"] < 0:
                    match_result["status"] = "UNDERCHARGED"
                else:
                    match_result["status"] = "MATCH"

            matches.append(match_result)

        return matches

    def _match_materials(self, invoice_materials, quotation_materials):
        """Match material lines between invoice and quotation."""
        matches = []
        q_by_pn = {m.get("part_number", ""): m for m in quotation_materials}

        for inv_line in invoice_materials:
            pn = inv_line.get("part_number", "")
            match_result = {
                "part_number": pn,
                "description": inv_line.get("description", ""),
                "invoice_qty": inv_line.get("quantity", 0),
                "invoice_total": inv_line.get("total", 0),
                "quotation_qty": None,
                "quotation_total": None,
                "amount_variance": 0,
                "status": "NOT_IN_QUOTE",
            }

            if pn in q_by_pn:
                q_line = q_by_pn[pn]
                q_total = q_line.get("total", 0)
                match_result["quotation_qty"] = q_line.get("quantity", 0)
                match_result["quotation_total"] = q_total
                match_result["amount_variance"] = round(
                    inv_line.get("total", 0) - q_total, 2
                )

                if match_result["amount_variance"] > 0:
                    match_result["status"] = "OVERCHARGED"
                elif match_result["amount_variance"] < 0:
                    match_result["status"] = "UNDERCHARGED"
                else:
                    match_result["status"] = "MATCH"

            matches.append(match_result)

        return matches

    def _text_similarity(self, a, b):
        """Calculate text similarity ratio."""
        return SequenceMatcher(None, a.lower(), b.lower()).ratio()

    # -- DISPLAY --------------------------------------------------------

    def print_results(self, results):
        """Print quotation match results to terminal."""
        print(f"\n  Quotation: {results.get('quotation_number', 'N/A')}")
        print(f"  Quotation Total: ${results.get('quotation_total', 0):,.2f}")
        print(f"  Invoice Total:   ${results.get('invoice_total', 0):,.2f}")
        print(f"  Variance:        ${results.get('total_variance', 0):,.2f} "
              f"({results.get('total_variance_pct', 0):+.1f}%)")
        if results.get("total_flagged"):
            print(f"  >> TOTAL VARIANCE EXCEEDS {self.tolerance_pct}% TOLERANCE")

        # Labor matches
        labor_matches = results.get("labor_matches", [])
        if labor_matches:
            print(f"\n  Labor Line Comparison:")
            print(f"  {'Task':<14}{'Inv.Total':<12}{'Quo.Total':<12}{'Variance':<12}{'Status':<14}")
            print(f"  {'-'*64}")
            for m in labor_matches:
                q_str = f"${m['quotation_total']:,.2f}" if m["quotation_total"] is not None else "N/A"
                print(f"  {m['task_code']:<14}"
                      f"${m['invoice_total']:,.2f}{'':<4}{q_str:<12}"
                      f"${m['amount_variance']:,.2f}{'':<4}{m['status']:<14}")

        # Out-of-scope items
        oos = results.get("missing_from_quotation", [])
        if oos:
            print(f"\n  >> OUT-OF-SCOPE ITEMS (in invoice, not in quotation):")
            for item in oos:
                desc = item.get("description", item.get("task_code", item.get("part_number", "")))
                print(f"     - {desc} (${item.get('amount', 0):,.2f})")

        flags = results.get("flag_count", 0)
        if flags > 0:
            print(f"\n  >> {flags} issue(s) flagged - verify authorizations")

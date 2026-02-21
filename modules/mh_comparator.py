"""
Man-Hour Historical Comparison Module
=======================================
Compares invoiced labor hours against historical averages
for the same task codes. Flags variance exceeding threshold.

Input: invoice_data dict with labor_lines
Output: CheckResult dict with flagged items
"""

import csv
import os
from collections import defaultdict


class ManHourComparator:
    """Compare invoiced man-hours against historical averages."""

    def __init__(self, history_csv, threshold_pct=20):
        self.threshold_pct = threshold_pct
        self.history = self._load_history(history_csv)

    # -- DATA LOADING --------------------------------------------------

    def _load_history(self, csv_path):
        """
        Load historical MH data from CSV.
        Returns dict keyed by task_code with stats.
        """
        history = defaultdict(list)

        if not os.path.exists(csv_path):
            print(f"  WARNING: History file not found: {csv_path}")
            return {}

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                task_code = row.get("task_code", "").strip()
                hours = float(row.get("hours", 0))
                if task_code and hours > 0:
                    history[task_code].append({
                        "hours": hours,
                        "vendor": row.get("vendor", ""),
                        "invoice_number": row.get("invoice_number", ""),
                        "invoice_date": row.get("invoice_date", ""),
                    })

        # Calculate statistics per task code
        stats = {}
        for task_code, records in history.items():
            hours_list = [r["hours"] for r in records]
            stats[task_code] = {
                "avg_hours": round(sum(hours_list) / len(hours_list), 2),
                "min_hours": min(hours_list),
                "max_hours": max(hours_list),
                "sample_count": len(hours_list),
                "records": records,
            }

        return stats

    # -- COMPARISON LOGIC ----------------------------------------------

    def compare(self, invoice_data):
        """
        Compare each labor line's hours against historical average.
        Returns CheckResult dict with flagged items.
        """
        results = {
            "check_name": "man_hour_comparison",
            "threshold_pct": self.threshold_pct,
            "flag_count": 0,
            "items": [],
        }

        labor_lines = invoice_data.get("labor_lines", [])

        for labor in labor_lines:
            task_code = labor.get("task_code", "")
            invoiced_hours = labor.get("hours", 0)
            description = labor.get("description", "")

            item = {
                "line": labor.get("line", 0),
                "task_code": task_code,
                "description": description,
                "invoiced_hours": invoiced_hours,
                "historical_avg": None,
                "historical_min": None,
                "historical_max": None,
                "historical_count": 0,
                "variance_pct": 0.0,
                "flagged": False,
                "severity": "OK",
                "note": "",
            }

            if task_code in self.history:
                hist = self.history[task_code]
                avg = hist["avg_hours"]
                item["historical_avg"] = avg
                item["historical_min"] = hist["min_hours"]
                item["historical_max"] = hist["max_hours"]
                item["historical_count"] = hist["sample_count"]

                if avg > 0:
                    variance = ((invoiced_hours - avg) / avg) * 100
                    item["variance_pct"] = round(variance, 1)

                    if variance > self.threshold_pct:
                        item["flagged"] = True
                        item["severity"] = "HIGH" if variance > 50 else "MEDIUM"
                        item["note"] = "Request detailed labor breakdown from MRO"
                        results["flag_count"] += 1
                    elif variance < -self.threshold_pct:
                        item["severity"] = "INFO"
                        item["note"] = "Below average - verify work completed"
            else:
                item["severity"] = "INFO"
                item["note"] = "No historical data available for comparison"

            results["items"].append(item)

        return results

    # -- DISPLAY --------------------------------------------------------

    def print_results(self, results):
        """Print man-hour comparison results to terminal."""
        items = results.get("items", [])
        flags = results.get("flag_count", 0)

        print(f"\n  Threshold: >{results.get('threshold_pct', 20)}% above historical average")
        print(f"  Items checked: {len(items)}")
        print(f"  Flags raised: {flags}")

        if not items:
            print("  No labor lines found to compare.")
            return

        print(f"\n  {'Line':<6}{'Task':<14}{'Invoiced':<10}{'Hist.Avg':<10}{'Variance':<10}{'Flag':<6}")
        print(f"  {'-'*56}")

        for item in items:
            avg = item["historical_avg"]
            avg_str = f"{avg:.1f}h" if avg is not None else "N/A"
            var_str = f"{item['variance_pct']:+.1f}%" if avg is not None else "N/A"
            flag_str = "!!" if item["flagged"] else item["severity"]

            print(f"  {item['line']:<6}{item['task_code']:<14}"
                  f"{item['invoiced_hours']:.1f}h{'':<5}{avg_str:<10}"
                  f"{var_str:<10}{flag_str:<6}")

        if flags > 0:
            print(f"\n  >> {flags} item(s) flagged - review required")

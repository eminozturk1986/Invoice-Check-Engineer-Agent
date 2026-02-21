"""
Duplicate Line Item Detection Module
======================================
Finds duplicate charges within the same invoice.
Uses exact match on part_number/task_code and fuzzy match
on description text using stdlib SequenceMatcher.

Input: invoice_data dict with labor_lines and material_lines
Output: CheckResult dict with flagged duplicate pairs
"""

from difflib import SequenceMatcher
from itertools import combinations


class DuplicateDetector:
    """Detect duplicate line items within an invoice."""

    def __init__(self, similarity_threshold=0.90):
        self.similarity_threshold = similarity_threshold

    # -- HELPERS --------------------------------------------------------

    def _text_similarity(self, a, b):
        """Calculate text similarity ratio (0.0 to 1.0)."""
        if not a or not b:
            return 0.0
        return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()

    # -- DETECTION LOGIC -----------------------------------------------

    def detect(self, invoice_data):
        """
        Scan all line items (labor + material) for duplicates.
        Returns CheckResult dict.
        """
        results = {
            "check_name": "duplicate_detection",
            "flag_count": 0,
            "total_duplicate_amount": 0.0,
            "items": [],
        }

        # Combine all line items with a type tag
        all_items = []
        for labor in invoice_data.get("labor_lines", []):
            all_items.append({
                "type": "labor",
                "line": labor.get("line", 0),
                "key": labor.get("task_code", ""),
                "description": labor.get("description", ""),
                "amount": labor.get("total", 0),
                "hours": labor.get("hours", 0),
                "quantity": 1,
            })
        for mat in invoice_data.get("material_lines", []):
            all_items.append({
                "type": "material",
                "line": mat.get("line", 0),
                "key": mat.get("part_number", ""),
                "description": mat.get("description", ""),
                "amount": mat.get("total", 0),
                "hours": 0,
                "quantity": mat.get("quantity", 1),
            })

        # Compare all pairs
        seen_pairs = set()
        for item_a, item_b in combinations(all_items, 2):
            pair_key = (item_a["line"], item_b["line"])
            if pair_key in seen_pairs:
                continue

            match_type = None
            similarity = 0.0

            # Exact key match (task_code or part_number)
            if (item_a["key"] and item_b["key"] and
                    item_a["key"].upper() == item_b["key"].upper()):
                match_type = "exact_key"
                similarity = 1.0

            # Fuzzy description match
            elif item_a["description"] and item_b["description"]:
                sim = self._text_similarity(
                    item_a["description"], item_b["description"]
                )
                if sim >= self.similarity_threshold:
                    match_type = "fuzzy_description"
                    similarity = sim

            if match_type:
                seen_pairs.add(pair_key)
                dup = {
                    "item_a": {
                        "line": item_a["line"],
                        "type": item_a["type"],
                        "key": item_a["key"],
                        "description": item_a["description"],
                        "amount": item_a["amount"],
                    },
                    "item_b": {
                        "line": item_b["line"],
                        "type": item_b["type"],
                        "key": item_b["key"],
                        "description": item_b["description"],
                        "amount": item_b["amount"],
                    },
                    "match_type": match_type,
                    "similarity": round(similarity, 3),
                    "combined_amount": round(item_a["amount"] + item_b["amount"], 2),
                    "severity": "HIGH" if match_type == "exact_key" else "MEDIUM",
                }
                results["items"].append(dup)
                results["flag_count"] += 1
                results["total_duplicate_amount"] += min(
                    item_a["amount"], item_b["amount"]
                )

        results["total_duplicate_amount"] = round(results["total_duplicate_amount"], 2)
        return results

    # -- DISPLAY --------------------------------------------------------

    def print_results(self, results):
        """Print duplicate detection results to terminal."""
        items = results.get("items", [])
        flags = results.get("flag_count", 0)

        print(f"\n  Similarity threshold: {self.similarity_threshold:.0%}")
        print(f"  Duplicate pairs found: {flags}")

        if not items:
            print("  No duplicate line items detected.")
            return

        if flags > 0:
            print(f"  Potential duplicate amount: ${results.get('total_duplicate_amount', 0):,.2f}")

        for i, dup in enumerate(items, 1):
            a = dup["item_a"]
            b = dup["item_b"]
            print(f"\n  Pair {i} ({dup['match_type']}, {dup['similarity']:.0%} match):")
            print(f"    Line {a['line']}: [{a['type']}] {a['key']} - {a['description']} (${a['amount']:,.2f})")
            print(f"    Line {b['line']}: [{b['type']}] {b['key']} - {b['description']} (${b['amount']:,.2f})")
            print(f"    Combined: ${dup['combined_amount']:,.2f}")

        print(f"\n  >> {flags} potential duplicate(s) - verify with MRO provider")

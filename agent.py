"""
Invoice Check Engineer - MRO Invoice Audit Agent
==================================================
Automates MRO invoice verification by cross-referencing
invoiced items against historical data, approved prices,
quotations, and warranty records.

Usage:
  python agent.py <invoice.pdf>
  python agent.py <invoice.pdf> -q <quotation.json>
  python agent.py <invoice.pdf> --checks mh,price
  python agent.py <invoice.pdf> --no-report

Version: 1.0
Author: Emin Ozturk | Agentic Aviation
"""

import argparse
import os
import sys
import json
from datetime import datetime

# Add modules to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "modules"))

from pdf_extractor import InvoicePDFExtractor
from mh_comparator import ManHourComparator
from price_checker import PriceChecker
from quotation_matcher import QuotationMatcher
from warranty_checker import WarrantyChecker
from duplicate_detector import DuplicateDetector
from report_generator import AuditReportGenerator


class InvoiceCheckAgent:
    """
    Main orchestrator for MRO invoice audit checks.
    Coordinates extraction, comparison, and report generation.

    Steps:
      1. Extract invoice data from PDF
      2. Man-hour discrepancy check
      3. Material price comparison
      4. Quotation vs invoice comparison
      5. Warranty item detection
      6. Duplicate line item detection
      7. Generate audit report
    """

    def __init__(self, invoice_pdf_path, quotation_path=None,
                 checks="all", generate_report=True):
        self.invoice_pdf_path = os.path.abspath(invoice_pdf_path)
        self.quotation_path = quotation_path
        self.requested_checks = checks
        self.generate_report = generate_report
        self.project_dir = os.path.dirname(os.path.abspath(__file__))
        self.config = self._load_config()
        self.invoice_data = None
        self.results = {}
        self.start_time = None

    # -- HELPERS --------------------------------------------------------

    def _load_config(self):
        """Load thresholds and paths from config file."""
        config_path = os.path.join(self.project_dir, "config", "thresholds.json")
        if not os.path.exists(config_path):
            print("  WARNING: Config file not found, using defaults")
            return {
                "mh_variance_threshold_pct": 20,
                "price_variance_threshold_pct": 15,
                "quotation_total_tolerance_pct": 2,
                "duplicate_similarity_threshold": 0.90,
                "warranty_max_days": 730,
                "warranty_max_hours": 800,
                "report_format": "markdown",
                "output_dir": "output/audit_reports",
                "data_dir": "data",
                "currency_symbol": "$",
            }
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _step_header(self, step_num, title):
        """Print a formatted step header."""
        print(f"\n{'=' * 60}")
        print(f"  STEP {step_num}: {title}")
        print(f"{'=' * 60}")

    def _should_run(self, check_name):
        """Determine if a specific check should run."""
        if self.requested_checks == "all":
            return True
        return check_name in self.requested_checks.split(",")

    def _data_path(self, relative):
        """Resolve a path relative to project data/ directory."""
        return os.path.join(self.project_dir, "data", relative)

    # -- STEP 1: EXTRACT INVOICE DATA -----------------------------------

    def step1_extract_invoice(self):
        """Extract structured data from invoice PDF."""
        self._step_header(1, "Extracting Invoice Data")
        print(f"  Source: {self.invoice_pdf_path}")

        extractor = InvoicePDFExtractor(self.invoice_pdf_path)
        self.invoice_data = extractor.extract()

        if not self.invoice_data:
            print("  ERROR: Failed to extract invoice data")
            return False

        extractor.print_summary()
        return True

    # -- STEP 2: MAN-HOUR CHECK ----------------------------------------

    def step2_manhour_check(self):
        """Compare invoiced man-hours against historical averages."""
        if not self._should_run("mh"):
            return True

        self._step_header(2, "Man-Hour Discrepancy Check")
        comparator = ManHourComparator(
            history_csv=self._data_path("historical_invoices/mh_history.csv"),
            threshold_pct=self.config["mh_variance_threshold_pct"],
        )
        self.results["mh"] = comparator.compare(self.invoice_data)
        comparator.print_results(self.results["mh"])
        return True

    # -- STEP 3: PRICE CHECK -------------------------------------------

    def step3_price_check(self):
        """Validate material prices against approved price list."""
        if not self._should_run("price"):
            return True

        self._step_header(3, "Material Price Comparison")
        checker = PriceChecker(
            approved_csv=self._data_path("approved_prices.csv"),
            threshold_pct=self.config["price_variance_threshold_pct"],
        )
        self.results["price"] = checker.check(self.invoice_data)
        checker.print_results(self.results["price"])
        return True

    # -- STEP 4: QUOTATION MATCH ---------------------------------------

    def step4_quotation_match(self):
        """Compare invoice against approved quotation."""
        if not self._should_run("quotation"):
            return True

        if not self.quotation_path:
            print("\n  Skipping quotation check -- no quotation file provided")
            print("  Use --quotation/-q to specify a quotation JSON file")
            return True

        self._step_header(4, "Quotation vs Invoice Comparison")
        matcher = QuotationMatcher(
            tolerance_pct=self.config["quotation_total_tolerance_pct"],
        )
        self.results["quotation"] = matcher.match(
            self.invoice_data, self.quotation_path
        )
        matcher.print_results(self.results["quotation"])
        return True

    # -- STEP 5: WARRANTY CHECK ----------------------------------------

    def step5_warranty_check(self):
        """Cross-check parts against warranty database."""
        if not self._should_run("warranty"):
            return True

        self._step_header(5, "Warranty Item Detection")
        checker = WarrantyChecker(
            warranty_csv=self._data_path("warranty_database.csv"),
            max_days=self.config["warranty_max_days"],
            max_hours=self.config["warranty_max_hours"],
        )
        self.results["warranty"] = checker.check(self.invoice_data)
        checker.print_results(self.results["warranty"])
        return True

    # -- STEP 6: DUPLICATE DETECTION ------------------------------------

    def step6_duplicate_check(self):
        """Detect duplicate line items within the invoice."""
        if not self._should_run("duplicate"):
            return True

        self._step_header(6, "Duplicate Line Item Detection")
        detector = DuplicateDetector(
            similarity_threshold=self.config["duplicate_similarity_threshold"],
        )
        self.results["duplicate"] = detector.detect(self.invoice_data)
        detector.print_results(self.results["duplicate"])
        return True

    # -- STEP 7: GENERATE REPORT ----------------------------------------

    def step7_generate_report(self):
        """Generate HTML audit report and open in browser."""
        if not self.generate_report:
            return True

        self._step_header(7, "Generating Audit Report")
        generator = AuditReportGenerator(
            output_dir=os.path.join(self.project_dir, self.config["output_dir"]),
            currency_symbol=self.config.get("currency_symbol", "$"),
        )
        report_path = generator.generate(self.invoice_data, self.results)
        print(f"  Report saved: {report_path}")

        # Auto-open in browser
        import webbrowser
        webbrowser.open(f"file:///{report_path.replace(os.sep, '/')}")
        print("  Report opened in browser.")
        return True

    # -- RUN FULL WORKFLOW ----------------------------------------------

    def run(self):
        """Execute complete invoice audit workflow."""
        self.start_time = datetime.now()

        print("\n" + "=" * 60)
        print("  INVOICE CHECK ENGINEER - MRO INVOICE AUDIT")
        print("=" * 60)
        print(f"  Invoice:  {os.path.basename(self.invoice_pdf_path)}")
        print(f"  Started:  {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Checks:   {self.requested_checks}")
        if self.quotation_path:
            print(f"  Quotation:{os.path.basename(self.quotation_path)}")
        print("=" * 60)

        try:
            if not self.step1_extract_invoice():
                return False

            self.step2_manhour_check()
            self.step3_price_check()
            self.step4_quotation_match()
            self.step5_warranty_check()
            self.step6_duplicate_check()
            self.step7_generate_report()
            self._print_summary()
            return True

        except Exception as e:
            print(f"\n  ERROR: {e}")
            import traceback
            traceback.print_exc()
            return False

    # -- SUMMARY --------------------------------------------------------

    def _print_summary(self):
        """Print final audit summary with flag counts."""
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()

        total_flags = sum(
            r.get("flag_count", 0) for r in self.results.values()
        )

        severity = "HIGH" if total_flags > 3 else "MEDIUM" if total_flags > 0 else "PASS"

        print("\n" + "=" * 60)
        print("  AUDIT COMPLETE")
        print("=" * 60)
        print(f"  Duration:      {duration:.1f} seconds")
        print(f"  Checks run:    {len(self.results)}")
        print(f"  Total flags:   {total_flags}")
        print(f"  Severity:      {severity}")

        if total_flags > 0:
            print(f"\n  RECOMMENDATION: Hold payment pending engineer review")
            print(f"  of {total_flags} flagged item(s).")
        else:
            print(f"\n  RECOMMENDATION: Invoice consistent with records.")
            print(f"  Proceed with payment approval.")

        print("=" * 60)


# -- CLI ----------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Invoice Check Engineer - MRO Invoice Audit Agent v1.0",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python agent.py invoice.pdf
  python agent.py invoice.pdf -q quotation.json
  python agent.py invoice.pdf --checks mh,price
  python agent.py invoice.pdf --no-report

Checks available:
  mh        - Man-hour discrepancy check
  price     - Material price comparison
  quotation - Quotation vs invoice comparison
  warranty  - Warranty item detection
  duplicate - Duplicate line item detection
  all       - Run all checks (default)
        """
    )
    parser.add_argument(
        "invoice_pdf",
        help="Path to MRO invoice PDF file",
    )
    parser.add_argument(
        "--quotation", "-q",
        default=None,
        help="Path to approved quotation JSON file",
    )
    parser.add_argument(
        "--checks", "-c",
        default="all",
        help="Checks to run: all, or comma-separated list (mh,price,quotation,warranty,duplicate)",
    )
    parser.add_argument(
        "--no-report",
        action="store_true",
        help="Skip audit report generation",
    )
    args = parser.parse_args()

    # Validate invoice file
    if not os.path.exists(args.invoice_pdf):
        print(f"ERROR: Invoice file not found: {args.invoice_pdf}")
        sys.exit(1)

    # Resolve quotation path
    quotation_path = None
    if args.quotation:
        if os.path.exists(args.quotation):
            quotation_path = os.path.abspath(args.quotation)
        else:
            print(f"WARNING: Quotation file not found: {args.quotation}")

    agent = InvoiceCheckAgent(
        invoice_pdf_path=args.invoice_pdf,
        quotation_path=quotation_path,
        checks=args.checks,
        generate_report=not args.no_report,
    )
    success = agent.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

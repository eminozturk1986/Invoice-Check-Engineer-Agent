"""
Audit Report Generator Module
================================
Clean, enterprise HTML dashboard using Tailwind CSS (CDN) + IBM Plex.
Features: objection hero, HOLD PAYMENT banner, clickable KPI cards,
collapsible sections (start collapsed), SVG icons, proper print CSS.

Input: invoice_data dict + results dict from all checks
Output: HTML file path
"""

import os
from datetime import datetime


class AuditReportGenerator:

    def __init__(self, output_dir, currency_symbol="$"):
        self.output_dir = output_dir
        self.cs = currency_symbol

    # SVG icons for summary cards
    _ICONS = {
        "mh":        '<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>',
        "price":     '<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 000 7h5a3.5 3.5 0 010 7H6"/></svg>',
        "quotation": '<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>',
        "warranty":  '<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
        "duplicate": '<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
    }

    # -- MAIN GENERATE -------------------------------------------------

    def generate(self, invoice_data, results):
        os.makedirs(self.output_dir, exist_ok=True)
        inv_num   = invoice_data.get("header", {}).get("invoice_number", "UNKNOWN")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename  = f"audit_{inv_num}_{timestamp}.html"
        filepath  = os.path.join(self.output_dir, filename)

        total_flags = sum(r.get("flag_count", 0) for r in results.values() if r)
        severity    = "HIGH" if total_flags > 3 else "MEDIUM" if total_flags > 0 else "PASS"
        objection   = self._compute_objection(results)

        html = self._build_html(invoice_data, results, total_flags, severity, objection)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html)
        return filepath

    # -- OBJECTION CALCULATOR -----------------------------------------

    def _compute_objection(self, results):
        price_oc = results["price"].get("total_overcharge", 0) if results.get("price") else 0
        dup_amt  = results["duplicate"].get("total_duplicate_amount", 0) if results.get("duplicate") else 0

        warranty_amt = 0
        if results.get("warranty"):
            for item in results["warranty"].get("items", []):
                warranty_amt += item.get("invoiced_amount", 0)

        oos_amt = 0
        if results.get("quotation"):
            for item in results["quotation"].get("missing_from_quotation", []):
                oos_amt += item.get("amount", 0)

        return {
            "total":        price_oc + dup_amt + warranty_amt + oos_amt,
            "price":        price_oc,
            "duplicate":    dup_amt,
            "warranty":     warranty_amt,
            "out_of_scope": oos_amt,
        }

    # -- HTML BUILDER --------------------------------------------------

    def _build_html(self, invoice_data, results, total_flags, severity, obj):
        h = invoice_data.get("header", {})
        t = invoice_data.get("totals", {})
        inv_total = t.get("grand_total", 0)

        # Severity tokens
        if severity == "HIGH":
            sev_top_color = "#ef4444"   # red-500
            sev_label_cls = "text-red-600"
            sev_badge_cls = "bg-red-50 text-red-700 border-red-200"
            sev_dot_cls   = "bg-red-500"
            sev_pill      = "HIGH"
            banner_bg     = "#fef2f2"
            banner_border = "#fca5a5"
            banner_text   = "#dc2626"
            banner_icon   = '<svg class="w-5 h-5 flex-shrink-0" fill="none" stroke="currentColor" stroke-width="2.5" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>'
        elif severity == "MEDIUM":
            sev_top_color = "#f59e0b"
            sev_label_cls = "text-amber-600"
            sev_badge_cls = "bg-amber-50 text-amber-700 border-amber-200"
            sev_dot_cls   = "bg-amber-500"
            sev_pill      = "MEDIUM"
            banner_bg     = "#fffbeb"
            banner_border = "#fcd34d"
            banner_text   = "#d97706"
            banner_icon   = '<svg class="w-5 h-5 flex-shrink-0" fill="none" stroke="currentColor" stroke-width="2.5" viewBox="0 0 24 24"><path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>'
        else:
            sev_top_color = "#22c55e"
            sev_label_cls = "text-green-600"
            sev_badge_cls = "bg-green-50 text-green-700 border-green-200"
            sev_dot_cls   = "bg-green-500"
            sev_pill      = "PASS"
            banner_bg     = "#f0fdf4"
            banner_border = "#86efac"
            banner_text   = "#16a34a"
            banner_icon   = '<svg class="w-5 h-5 flex-shrink-0" fill="none" stroke="currentColor" stroke-width="2.5" viewBox="0 0 24 24"><path d="M22 11.08V12a10 10 0 11-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>'

        rec_text = (
            f"Hold payment &mdash; {total_flags} item(s) require engineer review before approval."
            if total_flags > 0
            else "Invoice consistent with records. Cleared for payment."
        )

        # Scale bars relative to the largest breakdown value
        obj_max = max(obj["price"], obj["duplicate"], obj["out_of_scope"], obj["warranty"], 0.01)
        obj_pct = (obj["total"] / inv_total * 100) if inv_total > 0 else 0

        sections = "\n".join(filter(None, [
            self._summary_cards(results, total_flags),
            self._mh_section(results.get("mh")),
            self._price_section(results.get("price")),
            self._quotation_section(results.get("quotation")),
            self._warranty_section(results.get("warranty")),
            self._duplicate_section(results.get("duplicate")),
        ]))

        aircraft_info = f"{h.get('aircraft_reg','N/A')} &middot; {h.get('aircraft_type','N/A')}"

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Audit Report &mdash; {h.get("invoice_number","N/A")}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    :root {{
      --font-sans: 'IBM Plex Sans', system-ui, sans-serif;
      --font-mono: 'IBM Plex Mono', 'Courier New', monospace;
    }}
    body {{
      font-family: var(--font-sans);
      background: #f1f5f9;
    }}
    .font-mono, code, .mono {{
      font-family: var(--font-mono);
    }}
    .section-arrow {{
      transition: transform .2s ease;
      display: inline-block;
    }}
    .section-arrow.collapsed {{
      transform: rotate(-90deg);
    }}
    /* Truncate long descriptions, show full on hover */
    .desc-cell {{
      max-width: 220px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    /* KPI cards: pointer + subtle lift on hover */
    .kpi-card {{
      cursor: pointer;
      transition: transform .15s ease, box-shadow .15s ease;
    }}
    .kpi-card:hover {{
      transform: translateY(-2px);
      box-shadow: 0 4px 12px rgba(0,0,0,0.08);
    }}
    @media print {{
      .no-print        {{ display: none !important; }}
      body             {{ background: white !important; font-size: 10px; }}
      .section-content {{ display: block !important; }}
      .page-card       {{ box-shadow: none !important; border: 1px solid #e2e8f0 !important; }}
      tr               {{ break-inside: avoid; }}
      .section-block   {{ break-inside: avoid; page-break-inside: avoid; }}
      thead            {{ display: table-header-group; }}
      /* Fix: prevent overflow-x-auto from clipping table columns in print */
      .overflow-x-auto {{ overflow: visible !important; }}
      table            {{ font-size: 8.5px !important; width: 100% !important; }}
      th               {{ padding: 3px 5px !important; font-size: 7.5px !important; white-space: normal !important; }}
      td               {{ padding: 3px 5px !important; }}
      /* Fix: show full description text in print instead of truncating with ellipsis */
      .desc-cell       {{ max-width: none !important; white-space: normal !important;
                          overflow: visible !important; text-overflow: clip !important;
                          word-break: break-word; }}
      @page            {{ margin: 1.2cm 1cm; }}
    }}
  </style>
</head>
<body class="text-slate-800 min-h-screen">

<!-- HEADER -->
<div style="border-top: 4px solid {sev_top_color};">
  <div class="bg-white border-b border-slate-200">
    <div class="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between gap-4">
      <div class="flex items-center gap-4 min-w-0">
        <svg class="w-6 h-6 text-slate-400 flex-shrink-0" fill="none" stroke="currentColor" stroke-width="1.5" viewBox="0 0 24 24">
          <path d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"/>
        </svg>
        <div class="min-w-0">
          <div class="font-bold text-slate-900 text-base leading-tight">Invoice Audit Report</div>
          <div class="text-xs text-slate-400 mt-0.5 truncate">
            {h.get("invoice_number","N/A")} &nbsp;&middot;&nbsp;
            {h.get("vendor_name","N/A")} &nbsp;&middot;&nbsp;
            {h.get("invoice_date","N/A")} &nbsp;&middot;&nbsp;
            WO: {h.get("work_order","N/A")}
          </div>
        </div>
      </div>
      <div class="flex items-center gap-3 flex-shrink-0">
        <span class="text-xs text-slate-400 hidden sm:inline">{datetime.now().strftime("%Y-%m-%d %H:%M")}</span>
        <span class="flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-full border {sev_badge_cls}">
          <span class="w-1.5 h-1.5 rounded-full {sev_dot_cls}"></span>
          {sev_pill}
        </span>
        <button onclick="window.print()"
          class="no-print flex items-center gap-1.5 bg-slate-100 hover:bg-slate-200
                 text-slate-600 text-xs font-semibold px-3 py-1.5 rounded-lg transition-colors">
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
            <path d="M6 9V2h12v7M6 18H4a2 2 0 01-2-2v-5a2 2 0 012-2h16a2 2 0 012 2v5a2 2 0 01-2 2h-2M6 14h12v8H6z"/>
          </svg>
          Print
        </button>
      </div>
    </div>
  </div>
</div>

<!-- MAIN -->
<div class="max-w-6xl mx-auto px-6 py-6 space-y-5">

  <!-- HOLD PAYMENT BANNER -->
  <div class="flex items-start gap-3 rounded-xl px-5 py-4 border"
       style="background:{banner_bg}; border-color:{banner_border}; color:{banner_text};">
    <span style="color:{banner_text};">{banner_icon}</span>
    <div class="flex-1 min-w-0">
      <div class="font-bold text-sm">{sev_pill} &mdash; {rec_text}</div>
      <div class="text-xs mt-0.5" style="opacity:0.75;">
        Potential objection: {self.cs}{obj["total"]:,.2f} ({obj_pct:.1f}% of invoice total)
      </div>
    </div>
    <div class="text-2xl font-black flex-shrink-0" style="font-family:var(--font-mono);">
      {self.cs}{obj["total"]:,.2f}
    </div>
  </div>

  <!-- HERO: OBJECTION + KPIs -->
  <div class="grid grid-cols-1 lg:grid-cols-3 gap-4">

    <!-- Potential Objection Card -->
    <div class="lg:col-span-2 bg-white rounded-xl shadow-sm p-6 page-card"
         style="border: 1px solid #e2e8f0;">
      <div class="text-xs font-semibold text-slate-400 uppercase tracking-widest mb-1">
        Potential Objection Breakdown
      </div>
      <div class="flex items-end gap-4 mb-5">
        <div class="text-5xl font-black {sev_label_cls}"
             style="font-family:var(--font-mono);">{self.cs}{obj["total"]:,.2f}</div>
        <div class="text-sm text-slate-400 mb-1.5 font-medium">
          {obj_pct:.1f}% of invoice total
        </div>
      </div>
      <div class="space-y-2.5">
        {self._obj_row("Price Overcharge",   obj["price"],       obj_max, "#ef4444")}
        {self._obj_row("Duplicate Billing",  obj["duplicate"],   obj_max, "#f97316")}
        {self._obj_row("Out-of-Scope Items", obj["out_of_scope"],obj_max, "#f59e0b")}
        {self._obj_row("Warranty Recovery",  obj["warranty"],    obj_max, "#3b82f6")}
      </div>
    </div>

    <!-- Right KPI column -->
    <div class="space-y-4">
      <div class="bg-white rounded-xl shadow-sm px-5 py-4 page-card"
           style="border: 1px solid #e2e8f0;">
        <div class="text-xs font-semibold text-slate-400 uppercase tracking-widest mb-1">
          Invoice Total
        </div>
        <div class="text-3xl font-black text-slate-900"
             style="font-family:var(--font-mono);">{self.cs}{inv_total:,.2f}</div>
        <div class="text-xs text-slate-400 mt-1">{aircraft_info}</div>
      </div>
      <div class="bg-white rounded-xl shadow-sm px-5 py-4 page-card"
           style="border: 1px solid #e2e8f0; border-left: 4px solid {sev_top_color};">
        <div class="text-xs font-semibold uppercase tracking-widest mb-1 {sev_label_cls}">
          Engineer Action
        </div>
        <div class="text-2xl font-black {sev_label_cls}">{total_flags} Flags</div>
        <div class="text-xs text-slate-500 mt-1 leading-relaxed">{rec_text}</div>
      </div>
    </div>
  </div>

  {sections}

  <!-- FOOTER -->
  <div class="bg-white rounded-xl border border-slate-200 px-6 py-4
              text-xs text-slate-400 flex flex-wrap justify-between items-center gap-2">
    <span>
      Automated audit &mdash; all flagged items require engineer verification before payment.
      Final approval is the responsibility of authorized CAMO/finance personnel.
    </span>
    <span class="whitespace-nowrap text-slate-300" style="font-family:var(--font-mono);">
      Generated {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} &nbsp;&middot;&nbsp;
      Invoice Check Engineer v1.0
    </span>
  </div>

</div>

<script>
  function toggleSection(id) {{
    const body  = document.getElementById(id + '-body');
    const arrow = document.getElementById(id + '-arrow');
    const open  = body.style.display !== 'none';
    body.style.display = open ? 'none' : 'block';
    if (open) arrow.classList.add('collapsed');
    else      arrow.classList.remove('collapsed');
    updateToggleBtn();
  }}

  function toggleAll() {{
    const sections = ['mh','price','quotation','warranty','duplicate'];
    const anyOpen = sections.some(id => {{
      const b = document.getElementById(id + '-body');
      return b && b.style.display !== 'none';
    }});
    sections.forEach(id => {{
      const body  = document.getElementById(id + '-body');
      const arrow = document.getElementById(id + '-arrow');
      if (!body) return;
      if (anyOpen) {{
        body.style.display = 'none';
        arrow && arrow.classList.add('collapsed');
      }} else {{
        body.style.display = 'block';
        arrow && arrow.classList.remove('collapsed');
      }}
    }});
    updateToggleBtn();
  }}

  function scrollToSection(id) {{
    const body  = document.getElementById(id + '-body');
    const card  = document.getElementById(id + '-card');
    const arrow = document.getElementById(id + '-arrow');
    if (body && body.style.display === 'none') {{
      body.style.display = 'block';
      arrow && arrow.classList.remove('collapsed');
      updateToggleBtn();
    }}
    card && card.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
  }}

  function updateToggleBtn() {{
    const btn = document.getElementById('toggle-all-btn');
    if (!btn) return;
    const sections = ['mh','price','quotation','warranty','duplicate'];
    const anyOpen = sections.some(id => {{
      const b = document.getElementById(id + '-body');
      return b && b.style.display !== 'none';
    }});
    btn.textContent = anyOpen ? 'Collapse All' : 'Expand All';
  }}
</script>
</body>
</html>"""

    # -- OBJECTION BREAKDOWN ROW (bars scale relative to max category) --

    def _obj_row(self, label, amount, obj_max, bar_color_hex):
        pct   = min((amount / obj_max * 100) if obj_max > 0 else 0, 100)
        dim   = "color:#94a3b8;" if amount == 0 else "color:#334155; font-weight:600;"
        min_w = "min-width:4px;" if amount > 0 else ""
        return f"""
<div>
  <div style="display:flex; justify-content:space-between; font-size:0.75rem; margin-bottom:4px;">
    <span style="color:#64748b;">{label}</span>
    <span style="font-family:var(--font-mono); {dim}">{self.cs}{amount:,.2f}</span>
  </div>
  <div style="width:100%; background:#f1f5f9; border-radius:999px; height:6px;">
    <div style="background:{bar_color_hex}; height:6px; border-radius:999px; width:{pct:.1f}%; {min_w}"></div>
  </div>
</div>"""

    # -- SECTION WRAPPER (starts COLLAPSED, border via inline style) ---

    def _section_card(self, section_id, title, flag_count, content):
        if flag_count > 2:
            left_border = "4px solid #f87171"   # red-400
            badge_style = "background:#fef2f2; color:#dc2626; border:1px solid #fca5a5;"
            dot_style   = "background:#f87171;"
            blbl        = f"{flag_count} Flags"
        elif flag_count > 0:
            left_border = "4px solid #fbbf24"   # amber-400
            badge_style = "background:#fffbeb; color:#d97706; border:1px solid #fcd34d;"
            dot_style   = "background:#fbbf24;"
            blbl        = f"{flag_count} Flag{'s' if flag_count > 1 else ''}"
        else:
            left_border = "4px solid #4ade80"   # green-400
            badge_style = "background:#f0fdf4; color:#16a34a; border:1px solid #86efac;"
            dot_style   = "background:#4ade80;"
            blbl        = "Pass"

        return f"""
<div id="{section_id}-card" class="bg-white rounded-xl shadow-sm overflow-hidden section-block page-card"
     style="border-top:1px solid #e2e8f0; border-right:1px solid #e2e8f0; border-bottom:1px solid #e2e8f0; border-left:{left_border};">
  <div class="flex items-center justify-between px-5 py-3.5 cursor-pointer
              hover:bg-slate-50 transition-colors select-none"
       onclick="toggleSection('{section_id}')">
    <div class="flex items-center gap-2.5">
      <span class="w-2 h-2 rounded-full flex-shrink-0" style="{dot_style}"></span>
      <span class="font-semibold text-slate-800 text-sm">{title}</span>
    </div>
    <div class="flex items-center gap-2">
      <span class="text-xs font-semibold px-2.5 py-1 rounded-full" style="{badge_style}">{blbl}</span>
      <span id="{section_id}-arrow" class="section-arrow text-slate-400 text-xs collapsed">&#9660;</span>
    </div>
  </div>
  <div id="{section_id}-body" class="section-content border-t border-slate-100 px-5 py-4"
       style="display:none;">
    {content}
  </div>
</div>"""

    # -- TABLE --------------------------------------------------------

    def _table(self, headers, rows):
        th_cls = (
            "bg-slate-50 text-slate-500 text-[0.68rem] font-semibold "
            "tracking-[0.06em] uppercase py-2.5 px-4 text-left border-b border-slate-200"
        )
        td_cls      = "py-2.5 px-4 text-[0.82rem] text-slate-700 border-b border-slate-100"
        td_last_cls = "py-2.5 px-4 text-[0.82rem] text-slate-700"

        th = "".join(f'<th class="{th_cls}">{h}</th>' for h in headers)
        tb = ""
        for i, row in enumerate(rows):
            is_last = i == len(rows) - 1
            cls = td_last_cls if is_last else td_cls
            tds = "".join(f'<td class="{cls}">{c}</td>' for c in row)
            tb += f'<tr class="hover:bg-slate-50/60">{tds}</tr>'

        return f"""
<div class="overflow-x-auto rounded-lg border border-slate-200">
  <table class="w-full" style="font-family:var(--font-sans);">
    <thead><tr>{th}</tr></thead>
    <tbody>{tb}</tbody>
  </table>
</div>"""

    def _flag_badge(self, flagged, info=False):
        if flagged:
            return '<span style="background:#fef2f2;color:#dc2626;border:1px solid #fca5a5;padding:2px 8px;border-radius:4px;font-size:0.72rem;font-weight:700;">Flag</span>'
        if info:
            return '<span style="background:#eff6ff;color:#3b82f6;border:1px solid #bfdbfe;padding:2px 8px;border-radius:4px;font-size:0.72rem;">Info</span>'
        return '<span style="background:#f0fdf4;color:#16a34a;border:1px solid #86efac;padding:2px 8px;border-radius:4px;font-size:0.72rem;">OK</span>'

    def _action_box(self, html):
        return f"""
<div class="mt-3 bg-red-50 border border-red-200 rounded-lg px-4 py-3">
  <div class="text-xs font-semibold text-red-600 uppercase tracking-wide mb-1.5">Action Required</div>
  <ul class="space-y-1 text-sm text-slate-700">{html}</ul>
</div>"""

    # -- SUMMARY CARDS -----------------------------------------------

    def _summary_cards(self, results, total_flags):
        checks = [
            ("mh",        "Man-Hour Check",  "mh"),
            ("price",     "Material Prices", "price"),
            ("quotation", "Quotation Match", "quotation"),
            ("warranty",  "Warranty",        "warranty"),
            ("duplicate", "Duplicates",      "duplicate"),
        ]
        cards = ""
        for key, name, icon_key in checks:
            r    = results.get(key)
            icon = self._ICONS.get(icon_key, "")
            if r is None:
                num        = "&ndash;"
                n_color    = "#94a3b8"
                badge_sty  = "background:#f1f5f9; color:#94a3b8; border:1px solid #e2e8f0;"
                blbl       = "Skip"
                card_brd   = "border:1px solid #e2e8f0;"
                icon_color = "#94a3b8"
            else:
                f = r.get("flag_count", 0)
                num = str(f)
                if f > 2:
                    n_color    = "#dc2626"
                    badge_sty  = "background:#fef2f2; color:#dc2626; border:1px solid #fca5a5;"
                    blbl       = "High"
                    card_brd   = "border:1px solid #fca5a5;"
                    icon_color = "#dc2626"
                elif f > 0:
                    n_color    = "#d97706"
                    badge_sty  = "background:#fffbeb; color:#d97706; border:1px solid #fcd34d;"
                    blbl       = "Med"
                    card_brd   = "border:1px solid #fcd34d;"
                    icon_color = "#d97706"
                else:
                    n_color    = "#16a34a"
                    badge_sty  = "background:#f0fdf4; color:#16a34a; border:1px solid #86efac;"
                    blbl       = "Pass"
                    card_brd   = "border:1px solid #e2e8f0;"
                    icon_color = "#16a34a"

            cards += f"""
<div class="kpi-card bg-white rounded-xl shadow-sm p-4 page-card"
     style="{card_brd}"
     onclick="scrollToSection('{key}')"
     title="Click to jump to {name} section">
  <div class="flex justify-between items-start mb-3">
    <span style="color:{icon_color};">{icon}</span>
    <span class="text-xs font-semibold px-2 py-0.5 rounded-full"
          style="{badge_sty}">{blbl}</span>
  </div>
  <div class="text-3xl font-black" style="color:{n_color}; font-family:var(--font-mono);">{num}</div>
  <div class="text-xs text-slate-400 mt-1 uppercase tracking-wide">{name}</div>
</div>"""

        return f"""
<div>
  <div class="flex items-center justify-between mb-3">
    <div class="text-xs font-semibold text-slate-400 uppercase tracking-widest">Check Results</div>
    <button id="toggle-all-btn"
            onclick="toggleAll()"
            class="no-print text-xs text-blue-600 hover:text-blue-700 font-medium
                   px-3 py-1 rounded-lg hover:bg-blue-50 transition-colors">
      Expand All
    </button>
  </div>
  <div class="grid grid-cols-2 md:grid-cols-5 gap-3">{cards}</div>
  <p class="text-xs text-slate-400 mt-2 no-print">Click a card to jump to that section.</p>
</div>"""

    # -- MH SECTION --------------------------------------------------

    def _mh_section(self, r):
        if not r:
            return None
        items  = r.get("items", [])
        thr    = r.get("threshold_pct", 20)
        flags  = r.get("flag_count", 0)
        rows   = []
        for item in items:
            avg     = item.get("historical_avg")
            avg_s   = f"{avg:.1f}h" if avg is not None else "N/A"
            vp      = item.get("variance_pct", 0)
            vp_s    = f"{vp:+.1f}%" if avg is not None else "N/A"
            flagged = item.get("flagged", False)
            info    = avg is not None and vp < -30
            vc      = "color:#dc2626;font-weight:600;" if flagged else ("color:#3b82f6;" if info else "color:#64748b;")
            desc    = item.get("description", "")
            rows.append([
                item["line"],
                f'<span class="font-mono text-xs font-semibold text-slate-700">{item["task_code"]}</span>',
                f'<span class="desc-cell text-slate-500" title="{desc}">{desc}</span>',
                f'<span class="font-mono">{item["invoiced_hours"]:.1f}h</span>',
                f'<span class="font-mono text-slate-400">{avg_s}</span>',
                f'<span class="font-mono" style="{vc}">{vp_s}</span>',
                self._flag_badge(flagged, info),
            ])
        table  = self._table(["#", "Task", "Description", "Invoiced", "Hist. Avg", "Variance", "Status"], rows)
        action = ""
        fi     = [i for i in items if i.get("flagged")]
        if fi:
            li = "".join(
                f'<li><span class="font-semibold text-red-600">Line {i["line"]} ({i["task_code"]})</span>'
                f' &mdash; {i.get("note","Request detailed labor breakdown from MRO")}</li>'
                for i in fi
            )
            action = self._action_box(li)
        note = f'<p class="text-xs text-slate-400 mb-3">Threshold: &gt;{thr}% above historical average</p>'
        return self._section_card("mh", "Man-Hour Discrepancy Check", flags, note + table + action)

    # -- PRICE SECTION -----------------------------------------------

    def _price_section(self, r):
        if not r:
            return None
        items  = r.get("items", [])
        thr    = r.get("threshold_pct", 15)
        flags  = r.get("flag_count", 0)
        oc     = r.get("total_overcharge", 0)
        rows   = []
        for item in items:
            ap   = item.get("approved_unit_price")
            ap_s = f"{self.cs}{ap:,.2f}" if ap is not None else "N/A"
            vp   = item.get("variance_pct", 0)
            vp_s = f"{vp:+.1f}%" if ap is not None else "N/A"
            fg   = item.get("flagged", False)
            vc   = "color:#dc2626;font-weight:600;" if fg else "color:#64748b;"
            desc = item.get("description", "")
            rows.append([
                item["line"],
                f'<span class="font-mono text-xs font-semibold text-slate-700">{item["part_number"]}</span>',
                f'<span class="desc-cell text-slate-500" title="{desc}">{desc}</span>',
                f'<span class="font-mono">{self.cs}{item["invoiced_unit_price"]:,.2f}</span>',
                f'<span class="font-mono text-slate-400">{ap_s}</span>',
                f'<span class="font-mono" style="{vc}">{vp_s}</span>',
                self._flag_badge(fg),
            ])
        table  = self._table(["#", "Part No.", "Description", "Invoiced", "Approved", "Variance", "Status"], rows)
        oc_box = ""
        if oc > 0:
            oc_box = f"""
<div class="mt-3 flex justify-between items-center bg-red-50 border border-red-200 rounded-lg px-4 py-3">
  <span class="text-sm text-red-600 font-semibold">Total Overcharge</span>
  <span class="text-xl font-black text-red-600 font-mono">{self.cs}{oc:,.2f}</span>
</div>"""
        note = f'<p class="text-xs text-slate-400 mb-3">Threshold: &gt;{thr}% above approved price</p>'
        return self._section_card("price", "Material Price Check", flags, note + table + oc_box)

    # -- QUOTATION SECTION -------------------------------------------

    def _quotation_section(self, r):
        if not r:
            return None
        flags = r.get("flag_count", 0)
        qt    = r.get("quotation_total", 0)
        it    = r.get("invoice_total", 0)
        var   = r.get("total_variance", 0)
        vp    = r.get("total_variance_pct", 0)
        vc    = "text-red-600" if abs(vp) > 2 else "text-green-600"

        totals = f"""
<div class="grid grid-cols-3 gap-3 mb-4">
  <div class="bg-blue-50 border border-blue-100 rounded-lg p-3 text-center">
    <div class="text-xs text-slate-400 mb-1">Quotation Total</div>
    <div class="text-xl font-black text-blue-700 font-mono">{self.cs}{qt:,.2f}</div>
  </div>
  <div class="bg-slate-50 border border-slate-200 rounded-lg p-3 text-center">
    <div class="text-xs text-slate-400 mb-1">Invoice Total</div>
    <div class="text-xl font-black text-slate-800 font-mono">{self.cs}{it:,.2f}</div>
  </div>
  <div class="bg-white border border-slate-200 rounded-lg p-3 text-center">
    <div class="text-xs text-slate-400 mb-1">Variance</div>
    <div class="text-xl font-black {vc} font-mono">{vp:+.1f}%</div>
    <div class="text-xs {vc} font-mono">{self.cs}{var:,.2f}</div>
  </div>
</div>"""

        labor_matches = r.get("labor_matches", [])
        labor_tbl = ""
        if labor_matches:
            sb = {
                "MATCH":        '<span style="background:#f0fdf4;color:#16a34a;border:1px solid #86efac;padding:2px 8px;border-radius:4px;font-size:0.72rem;">Match</span>',
                "OVERCHARGED":  '<span style="background:#fef2f2;color:#dc2626;border:1px solid #fca5a5;padding:2px 8px;border-radius:4px;font-size:0.72rem;font-weight:700;">Overcharged</span>',
                "UNDERCHARGED": '<span style="background:#eff6ff;color:#3b82f6;border:1px solid #bfdbfe;padding:2px 8px;border-radius:4px;font-size:0.72rem;">Undercharged</span>',
                "NOT_IN_QUOTE": '<span style="background:#fffbeb;color:#d97706;border:1px solid #fcd34d;padding:2px 8px;border-radius:4px;font-size:0.72rem;font-weight:700;">Out of Scope</span>',
            }
            rows = []
            for m in labor_matches:
                qs  = f"{self.cs}{m['quotation_total']:,.2f}" if m.get("quotation_total") is not None else "N/A"
                vv  = m.get("amount_variance", 0)
                vc2 = "color:#dc2626;" if vv > 0 else ("color:#3b82f6;" if vv < 0 else "color:#16a34a;")
                rows.append([
                    f'<span class="font-mono text-xs font-semibold text-slate-700">{m["task_code"]}</span>',
                    f'<span class="font-mono">{self.cs}{m["invoice_total"]:,.2f}</span>',
                    f'<span class="font-mono text-slate-400">{qs}</span>',
                    f'<span class="font-mono" style="{vc2}">{self.cs}{vv:,.2f}</span>',
                    sb.get(m["status"], m["status"]),
                ])
            labor_tbl = (
                '<p class="text-xs text-slate-400 mb-2">Labor line comparison</p>'
                + self._table(["Task", "Invoice", "Quotation", "Variance", "Status"], rows)
            )

        oos     = r.get("missing_from_quotation", [])
        oos_html = ""
        if oos:
            oos_rows = "".join(
                f'<div class="flex justify-between py-2 border-b border-slate-100 last:border-0 text-sm">'
                f'<span class="text-slate-600">{i.get("description", i.get("task_code", i.get("part_number","?")))}</span>'
                f'<span class="font-semibold text-amber-600 font-mono">{self.cs}{i.get("amount",0):,.2f}</span></div>'
                for i in oos
            )
            oos_html = f"""
<div class="mt-3 border border-amber-200 bg-amber-50 rounded-lg px-4 py-3">
  <div class="text-xs font-semibold text-amber-600 uppercase tracking-wide mb-2">
    Out-of-Scope Items
  </div>
  {oos_rows}
  <p class="text-xs text-slate-400 mt-2">Verify authorization and additional work orders.</p>
</div>"""

        return self._section_card("quotation", "Quotation vs Invoice Comparison", flags,
                                  totals + labor_tbl + oos_html)

    # -- WARRANTY SECTION --------------------------------------------

    def _warranty_section(self, r):
        if not r:
            return None
        items = r.get("items", [])
        flags = r.get("flag_count", 0)
        total = sum(i.get("invoiced_amount", 0) for i in items)

        if not items:
            content = '<p class="text-sm text-green-600">&#10003; No warranty-covered items detected.</p>'
            return self._section_card("warranty", "Warranty Item Detection", 0, content)

        rows = []
        for item in items:
            days = item.get("days_remaining", 0)
            dc   = "color:#dc2626;font-weight:600;" if days < 90 else "color:#d97706;"
            amt  = item.get("invoiced_amount", 0)
            amt_s = f'<span class="font-mono">{self.cs}{amt:,.2f}</span>'
            rows.append([
                f'<span class="font-mono text-xs text-slate-700">{item["part_number"]}</span>',
                f'<span class="font-mono text-xs text-slate-400">{item["serial_number"]}</span>',
                f'<span class="text-slate-600">{item.get("warranty_vendor","N/A")}</span>',
                f'<span class="font-mono text-slate-400 text-xs">{item.get("warranty_expiry","N/A")}</span>',
                f'<span class="font-mono" style="{dc}">{days}d</span>',
                amt_s,
            ])
        table = self._table(["Part No.", "Serial No.", "Vendor", "Expiry", "Days Left", "Amount"], rows)

        zero_note = ""
        if total == 0:
            zero_note = """
<div class="mt-2 mb-1 flex items-start gap-2 text-xs text-slate-500">
  <svg class="w-3.5 h-3.5 flex-shrink-0 mt-0.5 text-blue-400" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
  <span>Amounts show <strong>$0.00</strong> because these parts were repaired under warranty &mdash;
  the MRO should not be charging for them. File warranty claims with the vendors listed above
  to recover costs if billed.</span>
</div>"""

        alert = f"""
{zero_note}
<div class="mt-3 flex justify-between items-center bg-blue-50 border border-blue-200 rounded-lg px-4 py-3">
  <div>
    <div class="text-sm font-semibold text-blue-700">Potential Warranty Recovery</div>
    <div class="text-xs text-slate-500 mt-0.5">
      Contact vendors and file warranty claims before approving payment.
    </div>
  </div>
  <div class="text-2xl font-black text-blue-600 font-mono">{self.cs}{total:,.2f}</div>
</div>"""
        return self._section_card("warranty", "Warranty Item Detection", flags, table + alert)

    # -- DUPLICATE SECTION -------------------------------------------

    def _duplicate_section(self, r):
        if not r:
            return None
        items = r.get("items", [])
        flags = r.get("flag_count", 0)
        total = r.get("total_duplicate_amount", 0)

        if not items:
            content = '<p class="text-sm text-green-600">&#10003; No duplicate line items detected.</p>'
            return self._section_card("duplicate", "Duplicate Line Item Detection", 0, content)

        pairs = ""
        for i, dup in enumerate(items, 1):
            a   = dup["item_a"]
            b   = dup["item_b"]
            pct = int(dup["similarity"] * 100)
            pairs += f"""
<div class="border border-slate-200 rounded-lg overflow-hidden mb-3">
  <div class="bg-slate-50 px-4 py-2 flex justify-between items-center border-b border-slate-200">
    <span class="text-xs font-semibold text-slate-500 uppercase tracking-wide">
      Pair #{i} &mdash; {dup.get("match_type","").replace("_"," ").title()}
    </span>
    <span style="background:#fef2f2;color:#dc2626;border:1px solid #fca5a5;
                 font-size:0.72rem;font-weight:700;padding:2px 8px;border-radius:4px;">{pct}% match</span>
  </div>
  <div class="px-4 py-3 space-y-2">
    <div class="flex items-center gap-2 text-sm">
      <span class="bg-slate-100 text-slate-500 text-xs px-2 py-0.5 rounded font-mono flex-shrink-0">L{a["line"]}</span>
      <span class="text-slate-600 min-w-0 truncate">[{a["type"]}] <strong>{a["key"]}</strong> &mdash; {a["description"]}</span>
      <span class="ml-auto font-mono font-semibold flex-shrink-0">{self.cs}{a["amount"]:,.2f}</span>
    </div>
    <div class="flex items-center gap-2 text-sm">
      <span class="bg-slate-100 text-slate-500 text-xs px-2 py-0.5 rounded font-mono flex-shrink-0">L{b["line"]}</span>
      <span class="text-slate-600 min-w-0 truncate">[{b["type"]}] <strong>{b["key"]}</strong> &mdash; {b["description"]}</span>
      <span class="ml-auto font-mono font-semibold flex-shrink-0">{self.cs}{b["amount"]:,.2f}</span>
    </div>
    <div class="flex justify-between pt-2 border-t border-slate-100 text-xs">
      <span class="text-slate-400">Combined amount</span>
      <span class="font-bold font-mono" style="color:#dc2626;">{self.cs}{dup["combined_amount"]:,.2f}</span>
    </div>
  </div>
</div>"""

        summary = ""
        if total > 0:
            summary = f"""
<div class="flex justify-between items-center bg-red-50 border border-red-200 rounded-lg px-4 py-3">
  <span class="text-sm font-semibold text-red-600">Potential Double-Billing</span>
  <span class="text-xl font-black text-red-600 font-mono">{self.cs}{total:,.2f}</span>
</div>"""
        return self._section_card("duplicate", "Duplicate Line Item Detection", flags, pairs + summary)

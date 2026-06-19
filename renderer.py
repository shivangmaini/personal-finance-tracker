"""renderer.py -- Pure Python HTML Rendering Engine (Phase 7)."""
import html as html_mod
from datetime import date
from theme import CSS as _CSS, JS_CHARTS as _JS_CHARTS


def _h(s):
    return html_mod.escape(str(s)) if s else ""


def _flash(messages):
    if not messages:
        return ""
    icons = {
        "success": "bi-check-circle-fill",
        "danger":  "bi-exclamation-circle-fill",
        "warning": "bi-exclamation-triangle-fill",
        "info":    "bi-info-circle-fill",
    }
    items = ""
    for cat, msg in messages:
        icon = icons.get(cat, "bi-info-circle-fill")
        items += (
            '<div class="alert alert-{0}">'
            '<i class="bi {1} me-2"></i>{2}'
            '<button class="close" onclick="this.parentElement.remove()">&times;</button>'
            '</div>'
        ).format(cat, icon, _h(msg))
    return '<div class="flash-stack">{0}</div>'.format(items)


def _sidebar(u, ep=""):
    if not u or not u.is_authenticated:
        return ""
    av      = u.username[0].upper() if u.username else "?"
    is_upl  = "upload." in ep
    is_tx   = "transactions." in ep
    is_dash = ep in ("main.dashboard", "main.index", "") or not ep

    # Phase 7: removed "Add Transaction" link (manual entry no longer exists)
    links = [
        ("Dashboard",    "/dashboard",     "bi-speedometer2",     is_dash),
        ("Transactions", "/transactions/", "bi-arrow-left-right", is_tx),
    ]
    nav = ""
    for label, href, icon, active in links:
        cls = "sidebar-link active" if active else "sidebar-link"
        nav += (
            '<li><a href="{0}" class="{1}">'
            '<i class="bi {2}"></i><span>{3}</span>'
            '</a></li>'
        ).format(href, cls, icon, label)

    nav += (
        '<li class="sidebar-divider"><hr></li>'
        '<li class="sidebar-section-label">AI Documents</li>'
    )
    cls = "sidebar-link active" if is_upl else "sidebar-link"
    nav += (
        '<li><a href="/upload/" class="{0}">'
        '<i class="bi bi-cloud-upload"></i><span>Upload Documents</span>'
        '</a></li>'
    ).format(cls)

    user_block = (
        '<div class="sidebar-footer">'
        '<div class="sidebar-user">'
        '<div class="user-avatar">{0}</div>'
        '<div class="user-meta">'
        '<span class="user-name">{1}</span>'
        '<span class="user-email">{2}</span>'
        '</div></div>'
        '<a href="/auth/logout" class="sidebar-link sidebar-logout">'
        '<i class="bi bi-box-arrow-right"></i><span>Sign Out</span>'
        '</a></div>'
    ).format(_h(av), _h(u.username), _h(u.email))

    return (
        '<aside class="sidebar">'
        '<div class="sidebar-brand">'
        '<i class="bi bi-wallet2"></i><span>FinTrack</span></div>'
        '<nav class="sidebar-nav-wrapper">'
        '<ul class="sidebar-nav">{0}</ul></nav>'
        '{1}</aside>'
    ).format(nav, user_block)


# ── LAYOUT (base page wrapper) ────────────────────────────────────────────
def layout(title, body, current_user=None, endpoint="", messages=None, topbar_actions=""):
    if messages is None:
        from flask import get_flashed_messages
        messages = get_flashed_messages(with_categories=True)
    msgs = _flash(messages)

    if current_user and current_user.is_authenticated:
        sb = _sidebar(current_user, endpoint)
        tb = (
            '<header class="topbar">'
            '<h1 class="topbar-title">{0}</h1>'
            '<div class="d-flex gap-2">{1}</div>'
            '</header>'
        ).format(_h(title), topbar_actions)
        lh = (
            '<div class="app-layout">{0}'
            '<main class="main-content">{1}{2}'
            '<div class="page-content">{3}</div>'
            '</main></div>'
        ).format(sb, tb, msgs, body)
    else:
        lh = msgs + body

    return (
        '<!DOCTYPE html><html lang="en"><head>'
        '<meta charset="UTF-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1.0">'
        '<title>{0} &mdash; FinTrack</title>'
        '<link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">'
        '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">'
        '{1}</head><body>{2}{3}</body></html>'
    ).format(_h(title), _CSS, lh, _JS_CHARTS)


# ══════════════════════════════════════════════════════════
# AUTH PAGES  (unchanged in Phase 7)
# ══════════════════════════════════════════════════════════

def page_login(csrf_token=""):
    body = (
        '<div class="auth-wrapper"><div class="auth-card">'
        '<div class="auth-brand"><i class="bi bi-wallet2"></i><span>FinTrack</span></div>'
        '<h2 class="auth-heading">Welcome back</h2>'
        '<p class="auth-subheading">Sign in to your account</p>'
        '<form method="POST" action="/auth/login">'
        '<input type="hidden" name="csrf_token" value="{0}">'
        '<div class="form-group"><label class="form-label">Email</label>'
        '<input class="form-control" type="email" name="email" '
        'placeholder="you@example.com" autocomplete="email" autofocus required></div>'
        '<div class="form-group"><label class="form-label">Password</label>'
        '<input class="form-control" type="password" name="password" '
        'placeholder="\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022" '
        'autocomplete="current-password" required></div>'
        '<button type="submit" class="btn btn-primary w-100" '
        'style="height:46px;font-size:.9rem;font-weight:600;justify-content:center">'
        '<i class="bi bi-box-arrow-in-right me-1"></i>Sign In</button></form>'
        '<p class="auth-switch">Don\'t have an account? '
        '<a href="/auth/register">Create one</a></p>'
        '</div></div>'
    ).format(_h(csrf_token))
    return layout("Sign In", body)


def page_register(csrf_token=""):
    body = (
        '<div class="auth-wrapper"><div class="auth-card">'
        '<div class="auth-brand"><i class="bi bi-wallet2"></i><span>FinTrack</span></div>'
        '<h2 class="auth-heading">Create Account</h2>'
        '<p class="auth-subheading">Start tracking your finances</p>'
        '<form method="POST" action="/auth/register">'
        '<input type="hidden" name="csrf_token" value="{0}">'
        '<div class="form-group"><label class="form-label">Username</label>'
        '<input class="form-control" type="text" name="username" '
        'minlength="3" maxlength="80" placeholder="Your name" '
        'autocomplete="username" autofocus required></div>'
        '<div class="form-group"><label class="form-label">Email</label>'
        '<input class="form-control" type="email" name="email" '
        'placeholder="you@example.com" autocomplete="email" required></div>'
        '<div class="form-group"><label class="form-label">Password</label>'
        '<input class="form-control" type="password" name="password" '
        'minlength="6" placeholder="Min 6 chars" '
        'autocomplete="new-password" required></div>'
        '<div class="form-group"><label class="form-label">Confirm Password</label>'
        '<input class="form-control" type="password" name="confirm_password" '
        'minlength="6" placeholder="Repeat password" '
        'autocomplete="new-password" required></div>'
        '<button type="submit" class="btn btn-primary w-100" '
        'style="height:46px;font-size:.9rem;font-weight:600;justify-content:center">'
        '<i class="bi bi-person-plus me-1"></i>Create Account</button></form>'
        '<p class="auth-switch">Already have an account? '
        '<a href="/auth/login">Sign in</a></p>'
        '</div></div>'
    ).format(_h(csrf_token))
    return layout("Create Account", body)


# ══════════════════════════════════════════════════════════
# SHARED TRANSACTION ROW HELPER  (Phase 7: shows source PDF)
# ══════════════════════════════════════════════════════════

def _txn_row(t, show_source=False, show_individual=False):
    tt  = t.type
    ic  = "bi-arrow-down" if tt == "income" else "bi-arrow-up"
    sg  = "+" if tt == "income" else "\u2212"
    co  = "text-success" if tt == "income" else "text-danger"
    cat = (
        '<span class="badge badge-light">'
        '<i class="bi {0}"></i> {1}</span>'.format(
            _h(t.category.icon), _h(t.category.name)
        ) if t.category else '<span class="text-muted small">&mdash;</span>'
    )

    individual_chip = ""
    if show_individual and getattr(t, "individual", None):
        individual_chip = (
            '<span class="badge badge-info ms-1" style="font-size:.65rem">'
            '<i class="bi bi-person me-1"></i>{0}</span>'
        ).format(_h(t.individual.name))

    source_line = ""
    if show_source and getattr(t, "document", None):
        source_line = (
            '<div style="font-size:.7rem;color:var(--text2);margin-top:2px">'
            '<i class="bi bi-file-earmark-pdf me-1"></i>{0}'
            '</div>'
        ).format(_h(t.document.original_name))

    return (
        '<tr>'
        '<td class="ps-3"><div class="d-flex align-center gap-2" style="flex-wrap:wrap">'
        '<span class="type-badge {0}"><i class="bi {1}"></i></span>'
        '<div><span class="fw-medium">{2}</span>{3}{4}</div>'
        '</div></td>'
        '<td>{5}</td>'
        '<td class="text-muted small">{6}</td>'
        '<td class="text-end pe-3 fw-semibold {7}">{8}\u20b9{9:.2f}</td>'
        '</tr>'
    ).format(tt, ic, _h(t.title), individual_chip, source_line, cat,
             t.date.strftime("%d %b %Y"), co, sg, t.amount)


# ══════════════════════════════════════════════════════════
# DASHBOARD  (Phase 7: charts removed per user request)
# ══════════════════════════════════════════════════════════

def page_dashboard(current_user, stats):
    sel   = stats.get("selected_month", "")
    today = date.today().strftime("%Y-%m")

    opts = ""
    for opt in stats.get("month_options", []):
        sa = "selected" if opt.get("selected") else ""
        opts += '<option value="{0}" {1}>{2}</option>'.format(
            _h(opt["value"]), sa, _h(opt["label"])
        )
    pm = _h(stats.get("prev_month", today))
    nm = _h(stats.get("next_month", today))
    cl = _h(stats.get("current_month_label", ""))
    nd = "disabled" if stats.get("is_current_month") else ""

    sel_indiv     = stats.get("selected_individual")
    sel_indiv_str = str(sel_indiv) if sel_indiv else "all"
    scope_label   = _h(stats.get("scope_label", "Family View"))

    ind_opts = ""
    for opt in stats.get("individual_options", []):
        sa = "selected" if opt.get("selected") else ""
        ind_opts += '<option value="{0}" {1}>{2}</option>'.format(
            _h(opt["value"]), sa, _h(opt["label"])
        )

    indiv_qs = ("&individual=" + _h(sel_indiv_str)) if sel_indiv else ""

    selector_row = (
        '<div class="d-flex align-center justify-between flex-wrap mb-4 gap-3">'

        '<div class="d-flex align-center gap-2">'
        '<i class="bi bi-people text-primary" style="font-size:1.1rem"></i>'
        '<form method="GET" action="/dashboard" style="display:inline">'
        '<input type="hidden" name="month" value="{0}">'
        '<select name="individual" class="month-select" '
        'style="min-width:220px" onchange="this.form.submit()">{1}</select>'
        '</form>'
        '</div>'

        '<div class="month-nav">'
        '<a href="?month={2}{3}" class="btn btn-outline-secondary btn-sm" '
        'style="width:34px;height:34px;padding:0;justify-content:center">'
        '<i class="bi bi-chevron-left"></i></a>'

        '<form method="GET" action="/dashboard" style="display:inline">'
        '<input type="hidden" name="individual" value="{4}">'
        '<select name="month" class="month-select" onchange="this.form.submit()">{5}</select>'
        '</form>'

        '<a href="?month={6}{3}" class="btn btn-outline-secondary btn-sm" '
        'style="width:34px;height:34px;padding:0;justify-content:center" {7}>'
        '<i class="bi bi-chevron-right"></i></a>'
        '</div>'

        '<small class="text-muted">Viewing <strong>{8}</strong> &middot; <strong>{9}</strong>'
        '&nbsp;<a href="/dashboard" style="color:var(--primary);font-weight:600">Reset</a></small>'
        '</div>'
    ).format(
        sel, ind_opts,
        pm, indiv_qs,
        _h(sel_indiv_str), opts,
        nm, nd,
        scope_label, cl,
    )

    bal     = stats.get("total_balance", 0)
    mi      = stats.get("monthly_income", 0)
    me      = stats.get("monthly_expense", 0)
    net     = stats.get("net_monthly", 0)
    bal_cls = "text-success" if bal >= 0 else "text-danger"
    net_cls = "text-success" if net >= 0 else "text-danger"
    net_bg  = "bg-success-soft" if net >= 0 else "bg-danger-soft"
    ns      = "+" if net >= 0 else ""

    kpis = (
        '<div class="kpi-grid">'

        '<div class="kpi-card balance-card">'
        '<div class="kpi-icon bg-primary-soft">'
        '<i class="bi bi-wallet2 text-primary"></i></div>'
        '<div class="kpi-body"><span class="kpi-label">{0} Balance</span>'
        '<span class="kpi-value {1}">\u20b9{2:.2f}</span></div></div>'

        '<div class="kpi-card income-card">'
        '<div class="kpi-icon bg-success-soft">'
        '<i class="bi bi-arrow-down-circle text-success"></i></div>'
        '<div class="kpi-body"><span class="kpi-label">Income &middot; {3}</span>'
        '<span class="kpi-value text-success">\u20b9{4:.2f}</span></div></div>'

        '<div class="kpi-card expense-card">'
        '<div class="kpi-icon bg-danger-soft">'
        '<i class="bi bi-arrow-up-circle text-danger"></i></div>'
        '<div class="kpi-body"><span class="kpi-label">Expenses &middot; {5}</span>'
        '<span class="kpi-value text-danger">\u20b9{6:.2f}</span></div></div>'

        '<div class="kpi-card net-card">'
        '<div class="kpi-icon {7}">'
        '<i class="bi bi-graph-up-arrow {8}"></i></div>'
        '<div class="kpi-body"><span class="kpi-label">Net &middot; {9}</span>'
        '<span class="kpi-value {10}">{11}\u20b9{12:.2f}</span></div></div>'

        '</div>'
    ).format(scope_label, bal_cls, bal, cl, mi, cl, me, net_bg, net_cls, cl, net_cls, ns, net)

    txns       = stats.get("month_transactions", [])
    show_indiv = stats.get("selected_individual") is None
    if txns:
        rows = "".join(
            _txn_row(t, show_source=True, show_individual=show_indiv) for t in txns
        )
        tsec = (
            '<div class="card"><div class="card-body">'
            '<div class="d-flex justify-between align-center mb-3">'
            '<h6 class="card-title mb-0">'
            '<i class="bi bi-arrow-left-right me-1 text-primary"></i>'
            'Transactions &mdash; {0} &nbsp;'
            '<span class="badge badge-secondary">{1}</span></h6>'
            '<a href="/transactions/" class="btn btn-outline-primary btn-sm">'
            'All <i class="bi bi-arrow-right ms-1"></i></a></div>'
            '<div class="table-wrap"><table>'
            '<thead><tr>'
            '<th class="ps-3">Description</th><th>Category</th>'
            '<th>Date</th><th class="text-end pe-3">Amount</th>'
            '</tr></thead><tbody>{2}</tbody></table></div>'
            '</div></div>'
        ).format(scope_label, len(txns), rows)
    else:
        tsec = (
            '<div class="card"><div class="card-body">'
            '<div class="empty-state">'
            '<i class="bi bi-calendar-x"></i>'
            '<p class="mt-2">No transactions for {0} in {1}.</p>'
            '<a href="/upload/" class="btn btn-primary btn-sm mt-1">'
            '<i class="bi bi-cloud-upload me-1"></i>Upload a bank statement</a>'
            '</div></div></div>'
        ).format(scope_label, cl)

    doc_analytics        = stats.get("doc_analytics", [])
    doc_transactions_map = stats.get("doc_transactions_map", {})
    doc_sec              = ""

    if doc_analytics:
        di_sum     = sum(d["income"]  for d in doc_analytics)
        de_sum     = sum(d["expense"] for d in doc_analytics)
        dn_sum     = di_sum - de_sum
        dn_cls     = "text-success" if dn_sum >= 0 else "text-danger"
        dn_pfx     = "+" if dn_sum >= 0 else ""
        total_docs = stats.get("total_documents", len(doc_analytics))
        total_txns = sum(d["txn_count"] for d in doc_analytics)

        doc_sec += (
            '<div class="card"><div class="card-body">'
            '<div class="d-flex justify-between align-center mb-3">'
            '<div>'
            '<h6 class="card-title mb-0">'
            '<i class="bi bi-file-earmark-text me-2 text-primary"></i>'
            'Uploaded Bank Statements &mdash; {0}</h6>'
            '<p class="text-muted small mt-1 mb-0">'
            '{1} document(s) &middot; {2} transactions</p></div>'
            '<a href="/upload/" class="btn btn-outline-primary btn-sm">'
            '<i class="bi bi-cloud-upload me-1"></i>Upload</a></div>'

            '<div class="grid-3 mb-4">'
            '<div class="p-3 rounded" style="background:var(--income-light)">'
            '<small style="font-size:.65rem;font-weight:600;text-transform:uppercase;'
            'letter-spacing:.5px;color:var(--text2)">'
            '<i class="bi bi-arrow-down-circle me-1 text-success"></i>Total Income</small>'
            '<div class="fw-bold fs-5 text-success">\u20b9{3:.2f}</div></div>'

            '<div class="p-3 rounded" style="background:var(--expense-light)">'
            '<small style="font-size:.65rem;font-weight:600;text-transform:uppercase;'
            'letter-spacing:.5px;color:var(--text2)">'
            '<i class="bi bi-arrow-up-circle me-1 text-danger"></i>Total Expenses</small>'
            '<div class="fw-bold fs-5 text-danger">\u20b9{4:.2f}</div></div>'

            '<div class="p-3 rounded" style="background:var(--primary-glow)">'
            '<small style="font-size:.65rem;font-weight:600;text-transform:uppercase;'
            'letter-spacing:.5px;color:var(--text2)">'
            '<i class="bi bi-graph-up-arrow me-1 text-primary"></i>Net Savings</small>'
            '<div class="fw-bold fs-5 {5}">{6}\u20b9{7:.2f}</div></div>'
            '</div>'
        ).format(scope_label, total_docs, total_txns, di_sum, de_sum,
                 dn_cls, dn_pfx, abs(dn_sum))

        for da in doc_analytics:
            doc_txns = doc_transactions_map.get(da["id"], [])
            st_cls = {
                "completed":  "badge-success",
                "processing": "badge-info",
                "failed":     "badge-danger",
                "pending":    "badge-secondary",
            }.get(da["status"], "badge-secondary")
            net_cls = "text-success" if da["net"] >= 0 else "text-danger"
            net_pfx = "+" if da["net"] >= 0 else ""

            doc_sec += (
                '<div style="border:1px solid var(--border);border-radius:12px;'
                'margin-bottom:1.25rem;overflow:hidden">'
                '<div style="background:#f8fafc;padding:.85rem 1rem;'
                'border-bottom:1px solid var(--border);'
                'display:flex;align-items:center;'
                'justify-content:space-between;flex-wrap:wrap;gap:.5rem">'
                '<div class="d-flex align-center gap-2">'
                '<i class="bi bi-file-earmark-pdf" style="font-size:1.2rem;color:var(--primary)"></i>'
                '<div><span class="fw-semibold" style="font-size:.875rem">{0}</span>'
                '<div style="font-size:.75rem;color:var(--text2);margin-top:1px">'
                '<i class="bi bi-person me-1"></i>{1} &middot; {2} &middot; {3} txns</div></div></div>'
                '<div class="d-flex gap-2 align-center flex-wrap">'
                '<span class="text-success fw-semibold" style="font-size:.8rem">'
                '+\u20b9{4:.2f}</span>'
                '<span style="color:var(--text3)">|</span>'
                '<span class="text-danger fw-semibold" style="font-size:.8rem">'
                '\u2212\u20b9{5:.2f}</span>'
                '<span style="color:var(--text3)">|</span>'
                '<span class="{6} fw-semibold" style="font-size:.8rem">'
                '{7}\u20b9{8:.2f}</span>'
                '<span class="badge {9}" style="margin-left:.25rem">{10}</span>'
                '<a href="/upload/document/{11}" '
                'class="btn btn-outline-primary btn-xs">Details</a>'
                '</div></div>'
            ).format(
                _h(da["name"]),
                _h(da.get("individual", da["account_holder"])),
                _h(da["bank_name"]),
                da["txn_count"],
                da["income"], da["expense"],
                net_cls, net_pfx, abs(da["net"]),
                st_cls, da["status"], da["id"],
            )

            if doc_txns:
                t_rows = "".join(_txn_row(t) for t in doc_txns)
                doc_sec += (
                    '<div style="overflow-x:auto"><table style="margin:0">'
                    '<thead><tr>'
                    '<th class="ps-3">Description</th><th>Category</th>'
                    '<th>Date</th><th class="text-end pe-3">Amount</th>'
                    '</tr></thead><tbody>{0}</tbody></table></div>'
                ).format(t_rows)
            else:
                status_msg = (
                    "Processing failed &mdash; could not extract transactions."
                    if da["status"] == "failed"
                    else "No transactions found in this document."
                )
                doc_sec += (
                    '<div class="empty-state" style="padding:2rem">'
                    '<i class="bi bi-inbox"></i>'
                    '<p class="mt-2 small text-muted">{0}</p>'
                    '</div>'
                ).format(status_msg)

            doc_sec += '</div>'

        doc_sec += '</div></div>'

    body = selector_row + kpis + tsec + doc_sec

    return layout(
        "Dashboard", body, current_user, "main.dashboard",
        topbar_actions=(
            '<a href="/upload/" class="btn btn-primary btn-sm">'
            '<i class="bi bi-cloud-upload me-1"></i>Upload</a>'
        ),
    )


# ══════════════════════════════════════════════════════════
# TRANSACTIONS LIST  (Phase 7: read-only)
# ══════════════════════════════════════════════════════════

def page_transaction_list(txns_page, type_filter, current_user):
    fb = '<div class="d-flex gap-2 flex-wrap mb-3">'
    for v, l in [("all", "All"), ("income", "Income"), ("expense", "Expenses")]:
        cls = "btn-primary" if type_filter == v else "btn-outline-secondary"
        fb += '<a href="/transactions/?type={0}" class="btn {1} btn-sm">{2}</a>'.format(
            v, cls, l
        )
    fb += "</div>"

    txns = txns_page.items if hasattr(txns_page, "items") else txns_page

    if not txns:
        return layout(
            "Transactions",
            fb + (
                '<div class="card"><div class="card-body">'
                '<div class="empty-state"><i class="bi bi-inbox"></i>'
                '<p>No transactions found.</p>'
                '<p class="small text-muted">'
                'Upload a bank statement to see transactions here.</p>'
                '<a href="/upload/" class="btn btn-primary btn-sm mt-1">'
                '<i class="bi bi-cloud-upload me-1"></i>Upload PDF</a>'
                '</div></div></div>'
            ),
            current_user, "transactions.index",
        )

    rows = "".join(
        _txn_row(t, show_source=True, show_individual=True) for t in txns
    )

    pag = ""
    if hasattr(txns_page, "pages") and txns_page.pages > 1:
        p   = txns_page
        pag = (
            '<div class="d-flex gap-1" '
            'style="justify-content:center;margin-top:1rem">'
        )
        for pn in range(1, p.pages + 1):
            cls = "btn-primary" if pn == p.page else "btn-outline-secondary"
            pag += (
                '<a href="/transactions/?type={0}&page={1}" '
                'class="btn {2} btn-xs">{3}</a>'
            ).format(type_filter, pn, cls, pn)
        pag += "</div>"

    table = (
        '<div class="card"><div class="card-body">'
        '<h6 class="card-title mb-3">'
        '<i class="bi bi-list-ul me-1 text-primary"></i>All Transactions</h6>'
        '<div class="table-wrap"><table>'
        '<thead><tr>'
        '<th class="ps-3">Description</th><th>Category</th>'
        '<th>Date</th><th class="text-end pe-3">Amount</th>'
        '</tr></thead><tbody>{0}</tbody></table></div>'
        '{1}</div></div>'
    ).format(rows, pag)

    return layout(
        "Transactions", fb + table, current_user, "transactions.index",
    )


# ══════════════════════════════════════════════════════════
# UPLOAD PAGE
# ──────────────────────────────────────────────────────────
# BUG FIX (file input was unclickable):
#   Old approach hid the <input type=file> 9999px off-screen and tried
#   to wire a click handler from the drop zone via JavaScript. If ANY
#   JS error happened earlier on the page, that wiring failed and the
#   file picker became unreachable.
#
#   New approach uses a native <label for="fileInput"> that WRAPS the
#   drop zone. Browsers natively focus and click-trigger the associated
#   input — no JavaScript required. The file input is also shown as a
#   plain visible field below as a fallback, so even with JS disabled
#   the user can pick files.
#
# ALSO ADDED:
#   "Reset all previous uploads" checkbox. When checked, the backend
#   wipes ALL prior documents+transactions before processing this batch
#   — addresses the "history not refreshing" complaint.
# ══════════════════════════════════════════════════════════

def page_upload(csrf_token, recent_docs, ti, te, current_user):
    cc = sum(1 for d in recent_docs if d.processing_status == "completed")

    dr = ""
    if recent_docs:
        for doc in recent_docs:
            scc = {
                "completed":  "badge-success",
                "processing": "badge-info",
                "failed":     "badge-danger",
                "pending":    "badge-secondary",
            }.get(doc.processing_status, "badge-secondary")
            dt = (doc.document_type or "").replace("_", " ").title() or "&mdash;"
            bk = (
                _h(doc.bank_name)
                if doc.bank_name and doc.bank_name != "Unknown Bank"
                else "&mdash;"
            )
            indv = _h(doc.individual.name) if doc.individual else "&mdash;"
            dr += (
                '<tr>'
                '<td><div class="d-flex align-center gap-2">'
                '<i class="bi bi-file-earmark-pdf fs-5 text-muted"></i>'
                '<span class="fw-medium text-truncate" style="max-width:200px">'
                '{0}</span></div></td>'
                '<td><span class="badge badge-info"><i class="bi bi-person me-1"></i>{1}</span></td>'
                '<td><span class="badge badge-light">{2}</span></td>'
                '<td class="small">{3}</td>'
                '<td><span class="badge {4}">{5}</span></td>'
                '<td class="fw-semibold">{6}</td>'
                '<td class="small text-muted">{7}</td>'
                '<td>'
                '<a href="/upload/document/{8}" '
                'class="btn btn-outline-primary btn-xs">'
                '<i class="bi bi-eye"></i></a>&nbsp;'
                '<form method="POST" action="/upload/document/{8}/delete" '
                'style="display:inline" '
                'onsubmit="return confirm(\'Delete this document and its transactions?\')">'
                '<input type="hidden" name="csrf_token" value="{9}">'
                '<button type="submit" class="btn btn-outline-danger btn-xs">'
                '<i class="bi bi-trash"></i></button></form>'
                '</td></tr>'
            ).format(
                _h(doc.original_name), indv, dt, bk,
                scc, doc.processing_status,
                doc.total_imported,
                doc.uploaded_at.strftime("%d %b %Y, %I:%M %p"),
                doc.id, _h(csrf_token),
            )
    else:
        dr = (
            '<tr><td colspan="8" class="text-center py-4 text-muted">'
            'No documents uploaded yet.</td></tr>'
        )

    # ── Upload form ────────────────────────────────────────────────────
    # KEY FIX: <label for="fileInput"> wraps the drop zone.
    # Clicking anywhere inside the label opens the OS file picker via
    # the browser's native input-label association — no JS required.
    # The input itself is also shown below as a visible fallback.
    body = (
        '<div class="card"><div class="card-body">'
        '<h6 class="card-title">'
        '<i class="bi bi-cloud-upload me-2 text-primary"></i>'
        'Upload Bank Statements</h6>'
        '<p class="text-muted small mb-3">'
        'Supported: <strong>PDF</strong> (text-based bank statements only) &mdash; '
        'Max 50 MB per file. The system automatically detects the account '
        'holder and groups statements by person.</p>'

        '<form method="POST" action="/upload/" '
        'enctype="multipart/form-data" id="uploadForm">'
        '<input type="hidden" name="csrf_token" value="{0}">'

        # Native <label> wrapper — browser opens file picker on any click
        # inside this element, no JS handler needed.
        '<label for="fileInput" class="upload-zone" id="uploadZone" '
        'style="display:block;cursor:pointer">'
        '<i class="bi bi-cloud-arrow-up upload-zone-icon"></i>'
        '<p class="upload-zone-text">Click anywhere here to choose PDF files</p>'
        '<small class="text-muted">or drag &amp; drop &middot; PDF only</small>'
        '</label>'

        # Visible file input (fallback + always works even if drop zone fails)
        '<div class="form-group mt-3">'
        '<label class="form-label" for="fileInput">'
        '<i class="bi bi-paperclip me-1"></i>Or select files directly:</label>'
        '<input type="file" name="statements" id="fileInput" '
        'accept="application/pdf,.pdf" multiple '
        'class="form-control" required>'
        '<div id="fileList" class="small text-muted mt-2"></div>'
        '</div>'

        # NEW: reset-before-upload checkbox
        '<div class="form-group" style="margin-top:.75rem">'
        '<label style="display:flex;align-items:center;gap:8px;cursor:pointer;'
        'font-size:.85rem;color:var(--text2);user-select:none">'
        '<input type="checkbox" name="reset_first" value="1" '
        'style="width:16px;height:16px;cursor:pointer;accent-color:var(--primary)">'
        '<span><strong>Clear previous uploads first</strong> '
        '&mdash; wipes all existing documents and transactions before '
        'processing this batch (use this if totals look wrong).</span>'
        '</label></div>'

        '<div class="d-flex gap-2 mt-3">'
        '<button type="submit" class="btn btn-primary" id="uploadBtn">'
        '<i class="bi bi-cloud-upload me-1"></i>Upload &amp; Process</button>'
        '<button type="reset" class="btn btn-outline-secondary" '
        'onclick="document.getElementById(\'fileList\').innerHTML=\'\';">'
        '<i class="bi bi-x-lg me-1"></i>Clear</button>'
        '</div></form></div></div>'
    ).format(_h(csrf_token))

    body += (
        '<div class="kpi-grid mt-4">'
        '<div class="kpi-card income-card">'
        '<div class="kpi-icon bg-success-soft">'
        '<i class="bi bi-arrow-down-circle text-success"></i></div>'
        '<div class="kpi-body"><span class="kpi-label">Imported Income</span>'
        '<span class="kpi-value text-success">\u20b9{0:.2f}</span></div></div>'

        '<div class="kpi-card expense-card">'
        '<div class="kpi-icon bg-danger-soft">'
        '<i class="bi bi-arrow-up-circle text-danger"></i></div>'
        '<div class="kpi-body"><span class="kpi-label">Imported Expenses</span>'
        '<span class="kpi-value text-danger">\u20b9{1:.2f}</span></div></div>'

        '<div class="kpi-card balance-card">'
        '<div class="kpi-icon bg-info-soft">'
        '<i class="bi bi-file-earmark-text text-info"></i></div>'
        '<div class="kpi-body"><span class="kpi-label">Documents</span>'
        '<span class="kpi-value">{2}</span></div></div>'

        '<div class="kpi-card net-card">'
        '<div class="kpi-icon bg-primary-soft">'
        '<i class="bi bi-check-circle text-primary"></i></div>'
        '<div class="kpi-body"><span class="kpi-label">Processed</span>'
        '<span class="kpi-value">{3}</span></div></div>'
        '</div>'
    ).format(ti, te, len(recent_docs), cc)

    body += (
        '<div class="card"><div class="card-body">'
        '<h6 class="card-title">'
        '<i class="bi bi-clock-history me-2 text-primary"></i>'
        'Uploaded Documents</h6>'
        '<div class="table-wrap"><table>'
        '<thead><tr>'
        '<th>Filename</th><th>Individual</th><th>Type</th><th>Bank</th>'
        '<th>Status</th><th>Txns</th><th>Uploaded</th><th>Actions</th>'
        '</tr></thead><tbody>{0}</tbody></table></div>'
        '</div></div>'
    ).format(dr)

    # Minimal enhancement JS — adds drag-and-drop + file count display.
    # If this script fails for ANY reason, the file input still works
    # because the <label for="fileInput"> handles the click natively
    # and the input is a visible standard form-control.
    body += """<script>
(function(){
  var inp  = document.getElementById('fileInput');
  var zone = document.getElementById('uploadZone');
  var list = document.getElementById('fileList');
  if (!inp || !zone || !list) return;

  // Drag-and-drop into the label drop zone
  ['dragenter','dragover','dragleave','drop'].forEach(function(ev){
    zone.addEventListener(ev, function(e){ e.preventDefault(); e.stopPropagation(); });
  });
  zone.addEventListener('dragenter', function(){ this.classList.add('drag-over'); });
  zone.addEventListener('dragover',  function(){ this.classList.add('drag-over'); });
  zone.addEventListener('dragleave', function(){ this.classList.remove('drag-over'); });
  zone.addEventListener('drop', function(e){
    this.classList.remove('drag-over');
    if (e.dataTransfer && e.dataTransfer.files.length > 0) {
      inp.files = e.dataTransfer.files;
      inp.dispatchEvent(new Event('change'));
    }
  });

  // Live count of selected files
  inp.addEventListener('change', function(){
    var f = this.files;
    if (!f || f.length === 0) { list.innerHTML = ''; return; }
    var names = [];
    for (var i = 0; i < f.length; i++) {
      var sz = (f[i].size / 1048576).toFixed(1);
      names.push('<i class="bi bi-file-earmark-pdf"></i> ' + f[i].name +
                 ' <span style="color:#94a3b8">(' + sz + ' MB)</span>');
    }
    list.innerHTML = '<strong>' + f.length + ' file(s) selected:</strong><br>' +
                     names.join('<br>');
  });
})();
</script>"""

    return layout("Upload Documents", body, current_user, "upload.upload_documents")


# ══════════════════════════════════════════════════════════
# DOCUMENT DETAIL
# ══════════════════════════════════════════════════════════

def page_document_detail(doc, transactions, csrf_token, current_user):
    scc = {
        "completed":  "badge-success",
        "failed":     "badge-danger",
        "processing": "badge-info",
        "pending":    "badge-secondary",
    }.get(doc.processing_status, "badge-secondary")

    tr = ""
    ti = te = 0.0
    for t in (transactions or []):
        tt = t.type
        sg = "+" if tt == "income" else "\u2212"
        co = "text-success" if tt == "income" else "text-danger"
        ic = "bi-arrow-down" if tt == "income" else "bi-arrow-up"
        cat = (
            '<span class="badge badge-light">'
            '<i class="bi {0}"></i> {1}</span>'.format(
                _h(t.category.icon), _h(t.category.name)
            ) if t.category else '<span class="text-muted small">&mdash;</span>'
        )
        tr += (
            '<tr>'
            '<td class="ps-3"><div class="d-flex align-center gap-2">'
            '<span class="type-badge {0}"><i class="bi {1}"></i></span>'
            '<span class="fw-medium">{2}</span></div></td>'
            '<td>{3}</td>'
            '<td class="text-muted small">{4}</td>'
            '<td class="text-end pe-3 fw-semibold {5}">{6}\u20b9{7:.2f}</td>'
            '</tr>'
        ).format(tt, ic, _h(t.title), cat,
                 t.date.strftime("%d %b %Y"), co, sg, t.amount)
        if tt == "income": ti += t.amount
        else:              te += t.amount

    if transactions:
        tsec = (
            '<div class="card"><div class="card-body">'
            '<h6 class="card-title">'
            '<i class="bi bi-arrow-left-right me-2 text-primary"></i>'
            'Imported Transactions &nbsp;'
            '<span class="badge badge-secondary">{0}</span></h6>'
            '<div class="table-wrap"><table>'
            '<thead><tr>'
            '<th class="ps-3">Description</th><th>Category</th>'
            '<th>Date</th><th class="text-end pe-3">Amount</th>'
            '</tr></thead><tbody>{1}</tbody>'
            '<tfoot>'
            '<tr style="font-weight:600;background:#f8fafc">'
            '<td colspan="3" class="text-end pe-3">Total Income:</td>'
            '<td class="text-end pe-3 text-success">+\u20b9{2:.2f}</td></tr>'
            '<tr style="font-weight:600;background:#f8fafc">'
            '<td colspan="3" class="text-end pe-3">Total Expenses:</td>'
            '<td class="text-end pe-3 text-danger">\u2212\u20b9{3:.2f}</td></tr>'
            '</tfoot></table></div>'
            '</div></div>'
        ).format(len(transactions), tr, ti, te)
    else:
        msg = (
            "Processing failed &mdash; could not extract transactions."
            if doc.processing_status == "failed"
            else "No recognisable transactions found."
        )
        tsec = (
            '<div class="card"><div class="card-body">'
            '<div class="empty-state"><i class="bi bi-inbox"></i>'
            '<p class="mt-2">No transactions imported.</p>'
            '<p class="text-muted small">{0}</p>'
            '</div></div></div>'
        ).format(msg)

    dn  = _h(doc.original_name)
    dt  = (doc.document_type or "Unknown").replace("_", " ").title()
    bk  = _h(doc.bank_name)      if doc.bank_name      else "&mdash;"
    ind = _h(doc.individual.name) if doc.individual    else "&mdash;"
    ah  = _h(doc.account_holder) if doc.account_holder else "&mdash;"
    ut  = doc.uploaded_at.strftime("%d %B %Y, %I:%M %p")

    meta = (
        '<div class="card"><div class="card-body"><div class="grid-2">'

        '<div><h6 class="card-title">'
        '<i class="bi bi-file-earmark-text me-2 text-primary"></i>'
        'Document Info</h6>'
        '<table style="border:none;font-size:.875rem">'
        '<tr><td style="width:130px;padding:.35rem 0;border:none" class="text-muted">Name</td>'
        '<td style="padding:.35rem 0;border:none" class="fw-medium">{0}</td></tr>'
        '<tr><td style="padding:.35rem 0;border:none" class="text-muted">Type</td>'
        '<td style="padding:.35rem 0;border:none">'
        '<span class="badge badge-light">{1}</span></td></tr>'
        '<tr><td style="padding:.35rem 0;border:none" class="text-muted">Bank</td>'
        '<td style="padding:.35rem 0;border:none">{2}</td></tr>'
        '<tr><td style="padding:.35rem 0;border:none" class="text-muted">Individual</td>'
        '<td style="padding:.35rem 0;border:none">'
        '<span class="badge badge-info"><i class="bi bi-person me-1"></i>{3}</span></td></tr>'
        '<tr><td style="padding:.35rem 0;border:none" class="text-muted">Detected as</td>'
        '<td style="padding:.35rem 0;border:none">{4}</td></tr>'
        '</table></div>'

        '<div><h6 class="card-title">'
        '<i class="bi bi-info-circle me-2 text-primary"></i>Processing</h6>'
        '<table style="border:none;font-size:.875rem">'
        '<tr><td style="width:130px;padding:.35rem 0;border:none" class="text-muted">Status</td>'
        '<td style="padding:.35rem 0;border:none">'
        '<span class="badge {5}">{6}</span></td></tr>'
        '<tr><td style="padding:.35rem 0;border:none" class="text-muted">Transactions</td>'
        '<td style="padding:.35rem 0;border:none" class="fw-semibold">{7}</td></tr>'
        '<tr><td style="padding:.35rem 0;border:none" class="text-muted">Uploaded</td>'
        '<td style="padding:.35rem 0;border:none">{8}</td></tr>'
        '</table></div>'

        '</div></div></div>'
    ).format(dn, dt, bk, ind, ah, scc, doc.processing_status, doc.total_imported, ut)

    return layout(
        "Document: {0}".format(doc.original_name),
        meta + tsec,
        current_user, "upload.document_detail",
        topbar_actions=(
            '<a href="/upload/" class="btn btn-outline-secondary btn-sm">'
            '<i class="bi bi-arrow-left me-1"></i>Back to Uploads</a>'
        ),
    )

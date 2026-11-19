"""
Builds the menu seed from data/menu_hierarchy.md (your ERP menu document)
plus a few extra items the core needs. Edit the markdown to change the menu,
then run `python manage.py seed_menus` again; it is safe to re-run.
"""

import re
from pathlib import Path

from django.utils.text import slugify

MENU_FILE = Path(__file__).parent / "data" / "menu_hierarchy.md"

# Icon names are lucide-react component names, resolved in the frontend.
MODULE_ICONS = {
    "Dashboard": "LayoutDashboard",
    "Admission Management": "ClipboardList",
    "Student Management": "GraduationCap",
    "Accounting Management": "Calculator",
    "HR & Attendance": "Users",
    "Payroll": "Wallet",
    "HR MIS Reports": "FileBarChart",
    "Inventory Management": "Package",
    "Email Notification": "Mail",
    "HR Settings": "Settings2",
    "Master Settings": "ShieldCheck",
    "Basic Settings": "SlidersHorizontal",
    "Student Attendance": "CalendarCheck",
    "School Calendar": "CalendarDays",
    "Library Management": "Library",
    "Incident Management": "AlertTriangle",
    "Meeting Register": "Handshake",
    "Activity Management": "Trophy",
    "Cafeteria": "Coffee",
    "Grade Book Report": "BookOpenCheck",
}

# Screens that exist in the frontend today: code -> route path.
IMPLEMENTED = {
    "dashboard": "/",
    "basic-settings.session-list": "/settings/sessions",
    "basic-settings.class-list": "/settings/classes",
    "basic-settings.section-list": "/settings/sections",
    "basic-settings.subject-type": "/settings/subject-types",
    "basic-settings.subject": "/settings/subjects",
    "master-settings.create-user": "/users/new",
    "master-settings.user-list": "/users",
    "master-settings.role-list": "/roles",
    "master-settings.menu-permission": "/permissions",
    "master-settings.menu-create": "/menus",
}

EXTRA_IMPLEMENTED = {
    "accounting-management.acc-report.trial-balance",
    "accounting-management.acc-report.income-statement",
    "accounting-management.acc-report.balance-sheet",
}


def implemented_codes():
    """Every screen served by an API resource counts as built."""
    from importlib import import_module

    codes = set(IMPLEMENTED) | EXTRA_IMPLEMENTED
    for mod in ("apps.core.api", "apps.hr.api", "apps.students.api", "apps.admissions.api",
                "apps.accounting.api", "apps.inventory.api", "apps.library.api", "apps.campus.api"):
        for r in import_module(mod).RESOURCES:
            codes.update([r.menu] if isinstance(r.menu, str) else r.menu)
    codes.update([
        "student-management.parents-credentials",
        "student-management.students-credentials",
        "master-settings.parent-student-user-list",
    ])
    return codes


# Items the core needs that aren't in the menu document: (parent code, name, insert after).
EXTRA_STAFF_ITEMS = [
    ("master-settings", "Role List", "User List"),
]

PORTAL_MENUS = {
    "student": [
        ("Dashboard", "LayoutDashboard", "/"),
        ("My Profile", "UserRound", "/portal/profile"),
        ("My Attendance", "CalendarCheck", "/portal/attendance"),
        ("Report Card", "BookOpenCheck", "/portal/report-card"),
        ("Fees & Payments", "Wallet", "/portal/fees"),
        ("Worksheets", "FileText", "/portal/worksheets"),
        ("School Calendar", "CalendarDays", "/portal/calendar"),
    ],
    "parent": [
        ("Dashboard", "LayoutDashboard", "/"),
        ("My Profile", "UserRound", "/portal/profile"),
        ("My Children", "Users", "/portal/children"),
        ("Attendance", "CalendarCheck", "/portal/attendance"),
        ("Report Cards", "BookOpenCheck", "/portal/report-card"),
        ("Fees & Payments", "Wallet", "/portal/fees"),
        ("Meeting Requests", "Handshake", "/portal/meetings"),
        ("Consent Forms", "FileSignature", "/portal/consent"),
        ("School Calendar", "CalendarDays", "/portal/calendar"),
    ],
}
PORTAL_IMPLEMENTED = {"/", "/portal/profile", "/portal/calendar"}


def _slug(name):
    s = name.replace("&", "and").replace("/", " ").replace("'", "")
    return slugify(s) or "item"


def parse_menu_markdown(text):
    """
    Returns a list of nodes: {"name", "children": [...]}.
    Reads the nested bullet list: "* **Module**", "  * Item", "    * Sub item".
    """
    roots = []
    stack = []  # (indent, node)
    for raw in text.splitlines():
        m = re.match(r"^(\s*)\*\s+(.*\S)\s*$", raw)
        if not m:
            continue
        indent = len(m.group(1).replace("\t", "    "))
        name = m.group(2).strip().strip("*").strip()
        name = re.sub(r"\.\.\.$", "", name).strip()
        node = {"name": name, "children": []}
        while stack and stack[-1][0] >= indent:
            stack.pop()
        if stack:
            stack[-1][1]["children"].append(node)
        else:
            roots.append(node)
        stack.append((indent, node))
    return roots


def build_staff_seed():
    """Flatten the parsed tree to rows with codes, paths and parent codes."""
    roots = parse_menu_markdown(MENU_FILE.read_text(encoding="utf-8"))
    rows = []

    def walk(nodes, parent_code, depth):
        used = set()
        for order, n in enumerate(nodes, start=1):
            base = _slug(n["name"])
            slug = base
            i = 2
            while slug in used:
                slug = f"{base}-{i}"
                i += 1
            used.add(slug)
            code = f"{parent_code}.{slug}" if parent_code else slug
            is_group = bool(n["children"])
            path = "" if is_group else IMPLEMENTED.get(code, f"/m/{code.replace('.', '/')}")
            rows.append(
                {
                    "name": n["name"],
                    "code": code,
                    "parent_code": parent_code,
                    "order": order * 10,
                    "icon": MODULE_ICONS.get(n["name"], "") if depth == 0 else "",
                    "path": path,
                    "is_implemented": code in IMPLEMENTED,
                }
            )
            walk(n["children"], code, depth + 1)

    built = implemented_codes()
    walk(roots, None, 0)
    for r in rows:
        if r["path"]:
            r["is_implemented"] = r["code"] in built

    # extra items
    for parent_code, name, after in EXTRA_STAFF_ITEMS:
        code = f"{parent_code}.{_slug(name)}"
        if any(r["code"] == code for r in rows):
            continue
        sibling = next(
            (r for r in rows if r["parent_code"] == parent_code and r["name"] == after), None
        )
        rows.append(
            {
                "name": name,
                "code": code,
                "parent_code": parent_code,
                "order": (sibling["order"] + 5) if sibling else 999,
                "icon": "",
                "path": IMPLEMENTED.get(code, f"/m/{code.replace('.', '/')}"),
                "is_implemented": code in IMPLEMENTED,
            }
        )
    return rows


def build_portal_seed():
    rows = []
    for audience, items in PORTAL_MENUS.items():
        for order, (name, icon, path) in enumerate(items, start=1):
            rows.append(
                {
                    "name": name,
                    "code": f"{audience}.{_slug(name)}",
                    "parent_code": None,
                    "order": order * 10,
                    "icon": icon,
                    "path": path,
                    "audience": audience,
                    "is_implemented": path in PORTAL_IMPLEMENTED,
                }
            )
    return rows

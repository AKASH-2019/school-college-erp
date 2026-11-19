from datetime import date, timedelta
from decimal import Decimal

from django.core.management import call_command
from rest_framework.test import APITestCase

from apps.accounting.models import Voucher
from apps.accounts.models import Role, User
from apps.campus.models import Event, Mark
from apps.hr.models import Increment
from apps.inventory.models import Item, StockTransaction
from apps.library.models import BookIssue
from apps.menus.models import Menu, RoleMenuPermission
from apps.students.models import Student


class ModuleTests(APITestCase):
    """Runs against the full demo data set."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_menus", verbosity=0)
        call_command("seed_demo", verbosity=0)
        cls.admin = User.objects.create_user("admin", password="x12345", role=Role.objects.get(code="super_admin"))
        cls.teacher = User.objects.create_user("t1", password="x12345", role=Role.objects.get(code="teacher"))
        cls.accountant = User.objects.create_user("acc", password="x12345", role=Role.objects.get(code="accountant"))
        cls.parent = User.objects.create_user("p1", password="x12345", user_type="parent")

    def as_(self, user):
        self.client.force_authenticate(user)

    # ------------------------------------------------------------------ every resource lists
    def test_every_resource_lists_for_admin(self):
        from importlib import import_module

        self.as_(self.admin)
        for mod, prefix in [
            ("apps.core.api", "/api/"), ("apps.hr.api", "/api/hr/"), ("apps.students.api", "/api/students/"),
            ("apps.admissions.api", "/api/admissions/"), ("apps.accounting.api", "/api/accounting/"),
            ("apps.inventory.api", "/api/inventory/"), ("apps.library.api", "/api/library/"), ("apps.campus.api", "/api/campus/"),
        ]:
            for r in import_module(mod).RESOURCES:
                res = self.client.get(f"{prefix}{r.route}/")
                self.assertEqual(res.status_code, 200, f"{prefix}{r.route}: {res.content[:200]}")
                self.assertGreater(res.data["count"], 0, f"{r.route} has no demo rows")

    def test_labels_and_filters(self):
        self.as_(self.admin)
        cls = Student.objects.first().school_class
        res = self.client.get("/api/students/students/", {"school_class": cls.id, "status": "active"})
        self.assertTrue(all(row["school_class"] == cls.id for row in res.data["results"]))
        self.assertEqual(res.data["results"][0]["school_class_label"], cls.name)
        self.assertIn("gender_display", res.data["results"][0])
        res = self.client.get("/api/students/students/", {"foreign": "true"})
        self.assertTrue(all(r["nationality"] != "Bangladeshi" for r in res.data["results"]))
        res = self.client.get("/api/hr/employee-attendance/", {"date__gte": date.today().isoformat()})
        self.assertEqual(res.status_code, 200)

    # ------------------------------------------------------------------ calendar
    def test_calendar_merges_sources(self):
        self.as_(self.admin)
        today = date.today()
        res = self.client.get("/api/campus/calendar/", {"start": today.replace(day=1), "end": today + timedelta(days=45)})
        kinds = {i["kind"] for i in res.data["items"]}
        self.assertTrue({"event", "exam"} <= kinds, kinds)

    def test_calendar_hides_staff_events_from_parents(self):
        Event.objects.create(title="Secret staff thing", event_type="meeting", audience="staff",
                             start_date=date.today(), end_date=date.today())
        self.as_(self.parent)
        res = self.client.get("/api/campus/calendar/", {"start": date.today(), "end": date.today()})
        titles = [i["title"] for i in res.data["items"]]
        self.assertNotIn("Secret staff thing", titles)
        self.assertFalse(any(i["kind"] == "meeting" for i in res.data["items"]))

    # ------------------------------------------------------------------ permissions with shared resources
    def test_accountant_can_vouchers_not_hr(self):
        self.as_(self.accountant)
        self.assertEqual(self.client.get("/api/accounting/vouchers/").status_code, 200)
        self.assertEqual(self.client.get("/api/hr/employees/").status_code, 403)

    def test_any_granted_screen_unlocks_shared_resource(self):
        role = Role.objects.get(code="teacher")
        menu = Menu.objects.get(code="hr-and-attendance.employee.inactive-employee-list")
        self.as_(self.teacher)
        self.assertEqual(self.client.get("/api/hr/employees/").status_code, 403)
        RoleMenuPermission.objects.create(role=role, menu=menu, can_view=True)
        self.assertEqual(self.client.get("/api/hr/employees/").status_code, 200)
        self.assertEqual(self.client.post("/api/hr/employees/", {}).status_code, 403)

    def test_parent_blocked_from_staff_data(self):
        self.as_(self.parent)
        self.assertEqual(self.client.get("/api/students/students/").status_code, 403)
        self.assertEqual(self.client.get("/api/options/?include=students").status_code, 403)

    # ------------------------------------------------------------------ business rules
    def test_voucher_post_unpost_and_lock(self):
        self.as_(self.admin)
        v = Voucher.objects.filter(is_posted=False).first()
        self.assertEqual(self.client.post(f"/api/accounting/vouchers/{v.id}/post/").status_code, 200)
        v.refresh_from_db()
        self.assertTrue(v.is_posted)
        r = self.client.patch(f"/api/accounting/vouchers/{v.id}/", {"amount": "1"})
        self.assertEqual(r.status_code, 400, "posted vouchers can't be edited")
        self.assertEqual(self.client.post(f"/api/accounting/vouchers/{v.id}/unpost/").status_code, 200)

    def test_voucher_number_and_validation(self):
        self.as_(self.admin)
        cash = self.client.get("/api/options/?include=accounts").data["accounts"][0]["id"]
        r = self.client.post("/api/accounting/vouchers/", {"voucher_type": "cash_payment", "debit_account": cash,
                                                           "credit_account": cash, "amount": "100"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("credit_account", r.data)

    def test_trial_balance_balances(self):
        self.as_(self.admin)
        t = self.client.get("/api/accounting/reports/trial-balance/").data["totals"]
        self.assertEqual(t["debit"], t["credit"])
        b = self.client.get("/api/accounting/reports/balance-sheet/").data["totals"]
        self.assertEqual(b["assets"], b["liabilities_equity"])

    def test_stock_cannot_go_negative(self):
        self.as_(self.admin)
        item = Item.objects.first()
        res = self.client.get(f"/api/inventory/items/{item.id}/")
        on_hand = Decimal(res.data["stock_on_hand"])
        t = StockTransaction.objects.create(kind="issue", item=item, quantity=on_hand + 1)
        r = self.client.post(f"/api/inventory/stock-transactions/{t.id}/post/")
        self.assertEqual(r.status_code, 400)
        self.assertIn("Not enough stock", str(r.data))

    def test_increment_approval_updates_salary(self):
        self.as_(self.admin)
        inc = Increment.objects.filter(status="pending").first()
        expected = inc.previous_salary + inc.increment_amount
        self.client.post(f"/api/hr/increments/{inc.id}/approve/")
        inc.employee.refresh_from_db()
        self.assertEqual(inc.employee.basic_salary, expected)

    def test_book_return_sets_fine_when_late(self):
        self.as_(self.admin)
        issue = BookIssue.objects.filter(status="issued").first()
        issue.due_date = date.today() - timedelta(days=4)
        issue.fine = 0
        issue.save()
        self.client.post(f"/api/library/book-issues/{issue.id}/return-book/")
        issue.refresh_from_db()
        self.assertEqual(issue.status, "returned")
        self.assertEqual(issue.fine, Decimal("20"))

    def test_mark_grade_and_workflow(self):
        self.as_(self.admin)
        m = Mark.objects.filter(status="draft").first()
        m.marks_obtained = Decimal("85")
        m.save()
        self.assertEqual(m.grade, "A+")
        self.assertEqual(self.client.post(f"/api/campus/marks/{m.id}/approve/").status_code, 400, "must be checked first")
        self.assertEqual(self.client.post(f"/api/campus/marks/{m.id}/check/").status_code, 200)
        self.assertEqual(self.client.post(f"/api/campus/marks/{m.id}/approve/").status_code, 200)

    def test_section_must_match_class(self):
        self.as_(self.admin)
        s = Student.objects.filter(section__isnull=False).first()
        other = s.school_class.sections.first()
        wrong = type(other).objects.exclude(school_class=s.school_class).first()
        r = self.client.patch(f"/api/students/students/{s.id}/", {"section": wrong.id})
        self.assertEqual(r.status_code, 400)
        self.assertIn("section", r.data)

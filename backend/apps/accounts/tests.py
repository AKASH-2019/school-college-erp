from django.core.management import call_command
from rest_framework.test import APITestCase

from apps.accounts.models import Role, User
from apps.menus.models import Menu, RoleMenuPermission


class ERPCoreTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_menus", verbosity=0)
        cls.super_role = Role.objects.get(code=Role.SUPER_ADMIN)
        cls.teacher_role = Role.objects.get(code="teacher")
        cls.admin = User.objects.create_user("admin", password="admin123", role=cls.super_role)
        cls.teacher = User.objects.create_user("teacher1", password="teach123", role=cls.teacher_role)
        cls.student = User.objects.create_user("stu1", password="stud123", user_type="student")
        cls.parent = User.objects.create_user("par1", password="pare123", user_type="parent")

    def login(self, username, password):
        r = self.client.post("/api/auth/login/", {"username": username, "password": password})
        self.assertEqual(r.status_code, 200, r.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
        return r.data

    # ---- auth -------------------------------------------------------------
    def test_login_returns_tokens_and_user(self):
        data = self.login("admin", "admin123")
        self.assertIn("refresh", data)
        self.assertTrue(data["user"]["is_super_admin"])

    def test_bad_login(self):
        r = self.client.post("/api/auth/login/", {"username": "admin", "password": "nope"})
        self.assertEqual(r.status_code, 401)

    def test_unauthenticated_blocked(self):
        self.assertEqual(self.client.get("/api/academics/classes/").status_code, 401)

    # ---- menus ------------------------------------------------------------
    def test_super_admin_sees_all_modules(self):
        self.login("admin", "admin123")
        r = self.client.get("/api/auth/me/")
        self.assertEqual(len(r.data["menus"]), 20)
        self.assertTrue(r.data["permissions"]["basic-settings.class-list"]["delete"])

    def test_teacher_sees_only_granted_modules(self):
        self.login("teacher1", "teach123")
        r = self.client.get("/api/auth/me/")
        names = {m["name"] for m in r.data["menus"]}
        self.assertIn("Basic Settings", names)
        self.assertNotIn("Accounting Management", names)
        self.assertNotIn("Master Settings", names)
        self.assertFalse(r.data["permissions"]["basic-settings.class-list"]["add"])

    def test_student_and_parent_get_portal_menu(self):
        self.login("stu1", "stud123")
        r = self.client.get("/api/auth/me/")
        self.assertIn("My Attendance", [m["name"] for m in r.data["menus"]])
        self.login("par1", "pare123")
        r = self.client.get("/api/auth/me/")
        self.assertIn("My Children", [m["name"] for m in r.data["menus"]])

    # ---- permissions enforced by API ---------------------------------------
    def test_teacher_can_view_but_not_create_class(self):
        self.login("teacher1", "teach123")
        self.assertEqual(self.client.get("/api/academics/classes/").status_code, 200)
        r = self.client.post("/api/academics/classes/", {"name": "Class 1", "code": "C1"})
        self.assertEqual(r.status_code, 403)

    def test_student_blocked_from_staff_api(self):
        self.login("stu1", "stud123")
        self.assertEqual(self.client.get("/api/academics/classes/").status_code, 403)
        self.assertEqual(self.client.get("/api/academics/lookups/").status_code, 403)
        self.assertEqual(self.client.get("/api/users/").status_code, 403)

    def test_granting_permission_unlocks_api(self):
        self.login("admin", "admin123")
        menu = Menu.objects.get(code="basic-settings.class-list")
        r = self.client.put(
            f"/api/roles/{self.teacher_role.id}/permissions/",
            [{"menu": menu.id, "can_view": True, "can_add": True, "can_edit": False, "can_delete": False}],
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)
        self.assertTrue(
            RoleMenuPermission.objects.get(role=self.teacher_role, menu=menu).can_add
        )
        self.login("teacher1", "teach123")
        r = self.client.post("/api/academics/classes/", {"name": "Class 1", "code": "C1", "numeric_order": 1})
        self.assertEqual(r.status_code, 201, r.data)

    def test_super_admin_permissions_locked(self):
        self.login("admin", "admin123")
        r = self.client.put(f"/api/roles/{self.super_role.id}/permissions/", [], format="json")
        self.assertEqual(r.status_code, 400)

    # ---- academics CRUD ----------------------------------------------------
    def test_basic_settings_crud_flow(self):
        self.login("admin", "admin123")
        s = self.client.post(
            "/api/academics/sessions/",
            {"name": "2026", "start_date": "2026-01-01", "end_date": "2026-12-31", "is_current": True},
        )
        self.assertEqual(s.status_code, 201, s.data)
        s2 = self.client.post(
            "/api/academics/sessions/",
            {"name": "2027", "start_date": "2027-01-01", "end_date": "2027-12-31", "is_current": True},
        )
        self.assertEqual(s2.status_code, 201)
        r = self.client.get(f"/api/academics/sessions/{s.data['id']}/")
        self.assertFalse(r.data["is_current"], "only one current session allowed")

        c = self.client.post("/api/academics/classes/", {"name": "Class 5", "code": "C5", "numeric_order": 5})
        sec = self.client.post("/api/academics/sections/", {"school_class": c.data["id"], "name": "A"})
        self.assertEqual(sec.status_code, 201, sec.data)
        dup = self.client.post("/api/academics/sections/", {"school_class": c.data["id"], "name": "A"})
        self.assertEqual(dup.status_code, 400)

        st = self.client.post("/api/academics/subject-types/", {"name": "Compulsory"})
        sub = self.client.post(
            "/api/academics/subjects/",
            {"name": "Mathematics", "code": "MATH", "subject_type": st.data["id"], "classes": [c.data["id"]]},
            format="json",
        )
        self.assertEqual(sub.status_code, 201, sub.data)
        self.assertEqual(sub.data["class_names"], ["Class 5"])

        # class in use by a section -> protected delete
        d = self.client.delete(f"/api/academics/classes/{c.data['id']}/")
        self.assertEqual(d.status_code, 400)

        look = self.client.get("/api/academics/lookups/?include=classes,subject_types")
        self.assertEqual(set(look.data), {"classes", "subject_types"})

    # ---- users -------------------------------------------------------------
    def test_user_rules(self):
        self.login("admin", "admin123")
        r = self.client.post("/api/users/", {"username": "x", "password": "secret12", "user_type": "staff"})
        self.assertEqual(r.status_code, 400)  # staff needs role
        r = self.client.post(
            "/api/users/",
            {"username": "p2", "password": "secret12", "user_type": "parent", "role": self.teacher_role.id},
        )
        self.assertEqual(r.status_code, 201, r.data)
        self.assertIsNone(r.data["role"])  # role cleared for non-staff
        r = self.client.delete(f"/api/users/{self.admin.id}/")
        self.assertEqual(r.status_code, 400)  # can't delete self

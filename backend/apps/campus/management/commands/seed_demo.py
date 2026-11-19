"""
Fills every module with realistic demo data (Bangladeshi school context).

    python manage.py seed_demo            # adds data (run once on an empty ERP)
    python manage.py seed_demo --flush    # wipes ERP data first (keeps users, roles, menus)

Dates are centred on the 2026 session so the dashboard calendar has content.
"""

import random
from datetime import date, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.academics.models import AcademicSession, SchoolClass, Section, Subject, SubjectType
from apps.accounting.models import Account, Budget, FeeCollection, FeeStructure, PaymentSchedule, Voucher
from apps.admissions.models import AdmissionApplication, Enquiry
from apps.campus.models import (
    Activity, ActivityEnrollment, CafeteriaItem, CafeteriaSale, ClassTeacher, CommentBank, EmailLog, Event,
    Exam, GradeBoundary, Incident, Mark, Meeting, TeacherSubject,
)
from apps.core.models import LookupItem
from apps.hr.models import (
    Employee, EmployeeAttendance, Holiday, Increment, LeaveApplication, Loan, PayrollAdjustment, Shift,
)
from apps.inventory.models import Item, StockTransaction, Supplier
from apps.library.models import Book, BookIssue
from apps.students.models import (
    DownloadForm, PickupPerson, Student, StudentAttendance, StudentDocument, StudentLeave, StudentSubject, Worksheet,
)

R = random.Random(2026)
D = Decimal

MALE = ["Arif", "Tanvir", "Rafi", "Sakib", "Nayeem", "Fahim", "Rakib", "Imran", "Zahid", "Mahin", "Ayaan", "Rayhan",
        "Shafin", "Tahmid", "Nafis", "Ishraq", "Labib", "Ahnaf", "Sabbir", "Junaid"]
FEMALE = ["Nusrat", "Tasnim", "Farhana", "Sadia", "Raisa", "Anika", "Maliha", "Jannat", "Tahsin", "Ayesha", "Nabila",
          "Mehjabin", "Samira", "Lamia", "Fariha", "Sumaiya", "Tanisha", "Zarin", "Afrin", "Ishita"]
LAST = ["Rahman", "Hossain", "Ahmed", "Islam", "Chowdhury", "Khan", "Uddin", "Karim", "Haque", "Alam", "Sarkar",
        "Talukder", "Mia", "Akter", "Sultana", "Siddique", "Bhuiyan", "Majumder", "Das", "Roy"]
PROFESSIONS = ["Businessman", "Doctor", "Engineer", "Teacher", "Banker", "Govt. service", "Lawyer", "Farmer",
               "Private service", "Expatriate"]
AREAS = ["Agrabad", "GEC Circle", "Nasirabad", "Halishahar", "Khulshi", "Panchlaish", "Chawkbazar", "Bahaddarhat",
         "Patenga", "Muradpur"]
ROUTES = ["Route 1 - Agrabad", "Route 2 - GEC", "Route 3 - Halishahar", "Route 4 - Bahaddarhat"]


def grade(cls):
    """Grade number: Play Group=-2, Nursery=-1, KG=0, Class 1=1 ... Class 10=10."""
    return cls.numeric_order - 3


def phone():
    return "01" + R.choice("3456789") + "".join(R.choice("0123456789") for _ in range(8))


def school_days(start, end):
    d = start
    while d <= end:
        if d.weekday() not in (4, 5):  # Fri, Sat off
            yield d
        d += timedelta(days=1)


class Command(BaseCommand):
    help = "Load demo data into every ERP module."

    def add_arguments(self, parser):
        parser.add_argument("--flush", action="store_true", help="Delete existing ERP data first.")

    @transaction.atomic
    def handle(self, *args, **opts):
        if opts["flush"]:
            self.flush()
        elif Student.objects.exists():
            self.stdout.write(self.style.WARNING("Students already exist. Use --flush to reload demo data."))
            return

        self.today = date.today()
        self.lookups()
        self.academics()
        self.hr()
        self.students()
        self.admissions()
        self.accounting()
        self.inventory()
        self.library()
        self.campus()
        self.stdout.write(self.style.SUCCESS("Demo data loaded."))

    # ------------------------------------------------------------------ helpers
    def flush(self):
        for model in [
            EmailLog, Meeting, Incident, CafeteriaSale, CafeteriaItem, ActivityEnrollment, Activity,
            TeacherSubject, ClassTeacher, CommentBank, Mark, Exam, GradeBoundary, Event,
            BookIssue, Book, StockTransaction, Item, Supplier,
            FeeCollection, PaymentSchedule, FeeStructure, Budget, Voucher, Account,
            AdmissionApplication, Enquiry,
            StudentLeave, StudentAttendance, Worksheet, DownloadForm, PickupPerson, StudentDocument, StudentSubject,
            Student, Loan, PayrollAdjustment, Increment, EmployeeAttendance, LeaveApplication, Holiday, Employee,
            Shift, Subject, SubjectType, Section, SchoolClass, AcademicSession, LookupItem,
        ]:
            if model is Account:  # children first: parent is protected
                Account.objects.filter(parent__isnull=False).delete()
            model.objects.all().delete()
        self.stdout.write("Existing ERP data removed.")

    def lk(self, category, names):
        out = {}
        for i, n in enumerate(names):
            out[n] = LookupItem.objects.create(category=category, name=n, order=i)
        return out

    # ------------------------------------------------------------------ lookups
    def lookups(self):
        C = LookupItem.Category
        self.designations = self.lk(C.DESIGNATION, [
            "Principal", "Vice Principal", "Head of Section", "Senior Teacher", "Assistant Teacher",
            "Accountant", "Librarian", "Office Assistant", "IT Officer", "Driver", "Security Guard", "Cleaner",
        ])
        self.departments = self.lk(C.DEPARTMENT, ["Academic", "Administration", "Accounts", "Library", "IT", "Transport", "Support"])
        self.lk(C.HR_SECTION, ["Junior Section", "Middle Section", "Senior Section", "Office"])
        self.districts = self.lk(C.DISTRICT, ["Chattogram", "Dhaka", "Cumilla", "Cox's Bazar", "Feni", "Noakhali", "Sylhet"])
        self.emp_status = self.lk(C.EMPLOYMENT_STATUS, ["Permanent", "Probation", "Contractual", "Part-time"])
        self.banks = self.lk(C.BANK, ["Dutch-Bangla Bank", "BRAC Bank", "Islami Bank", "City Bank", "Eastern Bank"])
        self.lk(C.HR_MISC, ["Uniform allowance", "Mobile allowance"])
        self.leave_types = self.lk(C.LEAVE_TYPE, ["Casual leave", "Sick leave", "Earned leave", "Maternity leave"])
        self.item_cats = self.lk(C.ITEM_CATEGORY, ["Stationery", "Cleaning", "Lab supplies", "Sports", "IT accessories", "Furniture"])
        self.units = self.lk(C.UNIT, ["Piece", "Box", "Packet", "Ream", "Litre", "Set"])
        self.brands = self.lk(C.BRAND, ["Matador", "Deli", "Faber-Castell", "ACI", "Hatil", "A4Tech"])
        self.stores = self.lk(C.STORE, ["Main Store", "Science Lab Store", "Sports Store"])
        self.lk(C.STORE_DEPARTMENT, ["Academic", "Office", "Maintenance"])
        self.lk(C.STORE_RACK, ["Rack A1", "Rack A2", "Rack B1", "Rack B2"])
        self.cost_centers = self.lk(C.COST_CENTER, ["Junior Section", "Senior Section", "Administration", "Laboratory"])
        self.fee_heads = self.lk(C.FEE_HEAD, ["Tuition fee", "Admission fee", "Exam fee", "Transport fee", "Lab fee", "Sports fee"])
        self.book_cats = self.lk(C.BOOK_CATEGORY, ["Fiction", "Science", "History", "Reference", "Bangla Literature", "Children"])
        self.activity_cats = self.lk(C.ACTIVITY_CATEGORY, ["Sports", "Cultural", "Science club", "Debate", "Field trip"])
        self.comment_cats = self.lk(C.COMMENT_CATEGORY, ["Excellent", "Good progress", "Needs improvement", "Behaviour"])
        self.lk(C.COMMUNICATION_TYPE, ["SMS", "Email", "Phone call", "Letter"])
        self.lk(C.DIVISION, ["Science", "Business Studies", "Humanities"])
        self.lk(C.TEACHER_LABEL, ["Class teacher", "Subject teacher", "Co-ordinator"])
        self.lk(C.MISC, ["Blood groups", "Religions"])

    # ------------------------------------------------------------------ academics
    def academics(self):
        y = self.today.year
        self.prev_session = AcademicSession.objects.create(name=str(y - 1), start_date=date(y - 1, 1, 1), end_date=date(y - 1, 12, 31))
        self.session = AcademicSession.objects.create(name=str(y), start_date=date(y, 1, 1), end_date=date(y, 12, 31), is_current=True)
        AcademicSession.objects.create(name=str(y + 1), start_date=date(y + 1, 1, 1), end_date=date(y + 1, 12, 31))

        names = ["Play Group", "Nursery", "KG"] + [f"Class {i}" for i in range(1, 11)]
        codes = ["PG", "NUR", "KG"] + [f"C{i}" for i in range(1, 11)]
        self.classes = []
        self.sections = {}
        for i, (n, c) in enumerate(zip(names, codes)):
            cls = SchoolClass.objects.create(name=n, code=c, numeric_order=i + 1)
            self.classes.append(cls)
            secs = ["A", "B"] + (["C"] if i in (8, 10, 12) else [])
            self.sections[cls.id] = [
                Section.objects.create(school_class=cls, name=s, capacity=35, room_no=f"{100 + i * 3 + j}")
                for j, s in enumerate(secs)
            ]

        comp = SubjectType.objects.create(name="Compulsory", description="Taken by every student in the class")
        opt = SubjectType.objects.create(name="Optional", description="4th subject")
        SubjectType.objects.create(name="Co-curricular", description="Not counted in GPA")
        spec = [
            ("Bangla", "BAN", comp, 0, 12), ("English", "ENG", comp, 0, 12), ("Mathematics", "MATH", comp, 0, 12),
            ("General Science", "SCI", comp, 3, 10), ("Bangladesh & Global Studies", "BGS", comp, 3, 12),
            ("Religion & Moral Education", "REL", comp, 3, 12), ("ICT", "ICT", comp, 8, 12),
            ("Physics", "PHY", opt, 11, 12), ("Chemistry", "CHEM", opt, 11, 12), ("Higher Mathematics", "HMATH", opt, 11, 12),
            ("Drawing", "DRAW", comp, 0, 5), ("Physical Education", "PE", SubjectType.objects.get(name="Co-curricular"), 3, 12),
        ]
        self.subjects = []
        for name, code, st, lo, hi in spec:
            s = Subject.objects.create(name=name, code=code, subject_type=st, full_marks=100, pass_marks=33)
            s.classes.set(self.classes[lo:hi + 1])
            self.subjects.append(s)

    # ------------------------------------------------------------------ hr
    def hr(self):
        self.staff_shift = Shift.objects.create(name="General", kind="staff", start_time=time(7, 30), end_time=time(15, 0))
        Shift.objects.create(name="Evening support", kind="staff", start_time=time(12, 0), end_time=time(19, 0))
        self.morning = Shift.objects.create(name="Morning", kind="class", start_time=time(7, 45), end_time=time(12, 30))
        self.day = Shift.objects.create(name="Day", kind="class", start_time=time(12, 45), end_time=time(17, 0))

        D_ = self.designations
        plan = [("Principal", "Administration", False, 85000), ("Vice Principal", "Academic", True, 65000)]
        plan += [("Head of Section", "Academic", True, 52000)] * 3
        plan += [("Senior Teacher", "Academic", True, 40000)] * 6
        plan += [("Assistant Teacher", "Academic", True, 28000)] * 10
        plan += [("Accountant", "Accounts", False, 35000), ("Librarian", "Library", False, 26000),
                 ("IT Officer", "IT", False, 38000), ("Office Assistant", "Administration", False, 18000),
                 ("Driver", "Transport", False, 16000), ("Driver", "Transport", False, 16000),
                 ("Security Guard", "Support", False, 13000), ("Cleaner", "Support", False, 11000)]
        self.employees = []
        for i, (desig, dept, teacher, salary) in enumerate(plan, start=1):
            g = R.choice(["male", "female"])
            first = R.choice(MALE if g == "male" else FEMALE)
            e = Employee.objects.create(
                employee_id=f"EMP-{i:03d}", first_name=first, last_name=R.choice(LAST), gender=g,
                date_of_birth=date(R.randint(1970, 1998), R.randint(1, 12), R.randint(1, 28)),
                blood_group=R.choice(["A+", "B+", "O+", "AB+", "O-"]),
                designation=D_[desig], department=self.departments[dept], is_teacher=teacher,
                employment_status=self.emp_status["Permanent" if i < 26 else "Contractual"], shift=self.staff_shift,
                join_date=date(R.randint(2012, 2025), R.randint(1, 12), 1), basic_salary=D(salary),
                phone=phone(), email=f"{first.lower()}{i}@school.edu.bd",
                present_address=f"{R.choice(AREAS)}, Chattogram", district=self.districts["Chattogram"],
                bank=R.choice(list(self.banks.values())), bank_account_no=f"{R.randint(10**11, 10**12 - 1)}",
            )
            self.employees.append(e)
        Employee.objects.create(  # a released employee for the inactive list
            employee_id="EMP-099", first_name="Kamal", last_name="Hossain", gender="male",
            designation=D_["Assistant Teacher"], department=self.departments["Academic"], is_teacher=True,
            join_date=date(2015, 3, 1), basic_salary=D(30000), status="released",
            release_date=date(self.today.year, 6, 30), release_reason="Resigned (moved abroad)",
        )
        self.teachers = [e for e in self.employees if e.is_teacher]

        y = self.today.year
        for title, m, d, n, kind in [
            ("Shaheed Day & International Mother Language Day", 2, 21, 1, "public"),
            ("Independence Day", 3, 26, 1, "public"), ("Eid-ul-Fitr vacation", 3, 29, 6, "public"),
            ("Bengali New Year (Pohela Boishakh)", 4, 14, 1, "public"), ("May Day", 5, 1, 1, "public"),
            ("Eid-ul-Adha vacation", 6, 5, 7, "public"), ("Summer vacation", 7, 1, 10, "school"),
            ("Durga Puja", 10, 1, 1, "public"), ("Victory Day", 12, 16, 1, "public"),
            ("Winter vacation", 12, 24, 8, "school"),
        ]:
            Holiday.objects.create(title=title, holiday_type=kind, start_date=date(y, m, d),
                                   end_date=date(y, m, d) + timedelta(days=n - 1))
        Holiday.objects.create(title="Special leave (wedding)", holiday_type="optional", employee=self.employees[7],
                               start_date=self.today + timedelta(days=12), end_date=self.today + timedelta(days=14))

        lt = list(self.leave_types.values())
        for i in range(14):
            s = self.today + timedelta(days=R.randint(-60, 20))
            LeaveApplication.objects.create(
                employee=R.choice(self.employees), leave_type=R.choice(lt[:3]), start_date=s,
                end_date=s + timedelta(days=R.randint(0, 3)),
                reason=R.choice(["Fever", "Family function", "Personal work", "Medical check-up", "Child's school event"]),
                status=R.choice(["pending", "approved", "approved", "rejected"]) if s < self.today else "pending",
            )

        for d in school_days(self.today - timedelta(days=21), self.today):
            for e in self.employees:
                r = R.random()
                if r < 0.04:
                    EmployeeAttendance.objects.create(employee=e, date=d, status="absent")
                    continue
                late = r > 0.88
                EmployeeAttendance.objects.create(
                    employee=e, date=d, status="late" if late else "present",
                    in_time=time(7, R.randint(40, 59)) if late else time(7, R.randint(5, 29)),
                    out_time=time(15, R.randint(0, 40)),
                )

        for e in R.sample(self.employees, 6):
            Increment.objects.create(employee=e, effective_date=date(y, 7, 1), increment_amount=D(R.choice([1500, 2000, 2500, 3000])),
                                     status=R.choice(["pending", "approved"]), remarks="Annual increment")
        Increment.objects.create(employee=self.teachers[8], kind="promotion", effective_date=date(y, 1, 1),
                                 increment_amount=D(8000), new_designation=D_["Senior Teacher"], status="approved",
                                 remarks="Promoted for outstanding results")

        month = self.today.replace(day=1)
        for e in R.sample(self.employees, 5):
            PayrollAdjustment.objects.create(employee=e, kind="addition", month=month, amount=D(R.choice([1000, 1500, 2000])), title="Extra class allowance")
        for e in [x for x in self.employees if x.designation.name in ("Security Guard", "Driver")]:
            PayrollAdjustment.objects.create(employee=e, kind="night_allowance", month=month, amount=D(1200), title="Night duty")
        for e in R.sample(self.employees, 3):
            PayrollAdjustment.objects.create(employee=e, kind="deduction", month=month, amount=D(R.choice([500, 800])), title="Absent deduction")
        for e in self.employees:
            PayrollAdjustment.objects.create(employee=e, kind="festival_bonus", month=date(y, 3, 1), amount=e.basic_salary,
                                             title="Eid-ul-Fitr bonus", status="paid")
        for e in R.sample(self.employees, 4):
            PayrollAdjustment.objects.create(employee=e, kind="festival_advance", month=date(y, 6, 1), amount=D(5000), title="Eid-ul-Adha advance", status="paid")
        for e in self.employees[2:5]:
            PayrollAdjustment.objects.create(employee=e, kind="team_lead_bonus", month=month, amount=D(3000), title="Section head")
        PayrollAdjustment.objects.create(employee=self.teachers[3], kind="award_bonus", month=month, amount=D(10000), title="Best teacher award")
        PayrollAdjustment.objects.create(employee=self.employees[23], kind="token_money", month=month, amount=D(2000), title="Token")
        for e in R.sample(self.employees, 3):
            Loan.objects.create(employee=e, issued_on=date(y, R.randint(1, 8), 10), amount=D(50000),
                                monthly_installment=D(5000), repaid_amount=D(R.choice([10000, 20000, 30000])))

    # ------------------------------------------------------------------ students
    def students(self):
        self.students_list = []
        n = 0
        for cls in self.classes:
            for sec in self.sections[cls.id]:
                for roll in range(1, R.randint(9, 12)):
                    n += 1
                    g = R.choice(["male", "female"])
                    last = R.choice(LAST)
                    father = f"{R.choice(MALE)} {last}"
                    foreign = n % 47 == 0
                    s = Student.objects.create(
                        admission_no=f"{self.today.year % 100}{n:04d}", roll_no=str(roll),
                        first_name=R.choice(MALE if g == "male" else FEMALE), last_name=last, gender=g,
                        date_of_birth=date(self.today.year - 5 - max(grade(cls), 0) - 1, R.randint(1, 12), R.randint(1, 28)),
                        blood_group=R.choice(["A+", "B+", "O+", "AB+", "B-", "O-"]),
                        religion=R.choices(["Islam", "Hinduism", "Buddhism", "Christianity"], [80, 14, 4, 2])[0],
                        nationality=R.choice(["Indian", "Japanese", "British"]) if foreign else "Bangladeshi",
                        session=self.session, school_class=cls, section=sec,
                        shift=self.morning if grade(cls) <= 5 else self.day,
                        admission_date=date(R.randint(2018, self.today.year), 1, R.randint(2, 20)),
                        father_name=father, father_profession=R.choice(PROFESSIONS), father_phone=phone(),
                        mother_name=f"{R.choice(FEMALE)} {R.choice(['Begum', 'Akter', 'Sultana', 'Khatun'])}",
                        mother_profession=R.choice(["Homemaker", "Teacher", "Doctor", "Banker", "Homemaker"]),
                        mother_phone=phone(), guardian_name=father, guardian_relation="Father",
                        guardian_phone=phone(), guardian_email=f"{father.split()[0].lower()}{n}@mail.com",
                        present_address=f"House {R.randint(1, 99)}, Road {R.randint(1, 20)}, {R.choice(AREAS)}, Chattogram",
                        transport_route=R.choice(ROUTES) if R.random() < 0.35 else "",
                    )
                    if s.transport_route:
                        s.vehicle_no = f"Chatta Metro-Cha {R.randint(11, 99)}-{R.randint(1000, 9999)}"
                        s.pickup_point = R.choice(AREAS)
                        s.save(update_fields=["vehicle_no", "pickup_point"])
                    self.students_list.append(s)

        # siblings: pair some students across classes
        for a, b in zip(self.students_list[5::23], self.students_list[60::23]):
            b.last_name, b.father_name, b.sibling_group = a.last_name, a.father_name, a.admission_no
            a.sibling_group = a.admission_no
            a.save(update_fields=["sibling_group"])
            b.save(update_fields=["last_name", "father_name", "sibling_group"])

        for s in R.sample(self.students_list, 6):
            s.status = "archived"
            s.save(update_fields=["status"])
        for s in R.sample([x for x in self.students_list if x.status == "active"], 2):
            s.status = "deleted"
            s.save(update_fields=["status"])
        self.active_students = [s for s in self.students_list if s.status == "active"]

        senior = [s for s in self.active_students if grade(s.school_class) >= 9]
        opt = [x for x in self.subjects if x.code in ("PHY", "CHEM", "HMATH")]
        for s in senior:
            for sub in opt:
                StudentSubject.objects.create(student=s, subject=sub, session=self.session, is_optional=sub.code == "HMATH")

        for s in R.sample(self.active_students, 25):
            StudentDocument.objects.create(student=s, doc_type="birth_certificate", title="Birth certificate",
                                           reference_no=f"BRN{R.randint(10**9, 10**10)}", received_on=s.admission_date)
        for s in R.sample(self.active_students, 10):
            StudentDocument.objects.create(student=s, doc_type="parent_nid", title="Father's NID copy", received_on=s.admission_date)

        for s in [x for x in self.active_students if grade(x.school_class) <= 4][:30]:
            PickupPerson.objects.create(student=s, name=s.father_name, relation="Father", phone=s.father_phone, card_no=f"PU-{s.admission_no}")
            if R.random() < 0.5:
                PickupPerson.objects.create(student=s, name=s.mother_name, relation="Mother", phone=s.mother_phone, card_no=f"PU-{s.admission_no}-2")

        for i in range(16):
            cls = R.choice(self.classes[3:])
            subs = [x for x in self.subjects if cls in x.classes.all()]
            d = self.today - timedelta(days=R.randint(0, 25))
            sub = R.choice(subs)
            Worksheet.objects.create(
                title=f"{sub.name} worksheet {i + 1}", school_class=cls, subject=sub, teacher=R.choice(self.teachers),
                assigned_on=d, due_date=d + timedelta(days=R.randint(2, 7)), description="Complete all questions in your exercise book.",
            )
        for t, c in [("Admission form", "Admission"), ("Leave application form", "Attendance"), ("Transport request form", "Transport"),
                     ("Transfer certificate request", "Office"), ("Medical information form", "Health")]:
            DownloadForm.objects.create(title=t, category=c, link=f"https://school.example.com/forms/{t.lower().replace(' ', '-')}.pdf")

        for d in school_days(self.today - timedelta(days=13), self.today):
            for s in self.active_students:
                r = R.random()
                st = "absent" if r < 0.06 else "late" if r > 0.93 else "present"
                StudentAttendance.objects.create(
                    student=s, date=d, status=st,
                    in_time=None if st == "absent" else (s.shift.start_time if st == "present" else time(s.shift.start_time.hour, 59)),
                )
        for s in R.sample(self.active_students, 10):
            st = self.today + timedelta(days=R.randint(-20, 10))
            StudentLeave.objects.create(student=s, start_date=st, end_date=st + timedelta(days=R.randint(0, 2)),
                                        reason=R.choice(["Fever", "Family wedding", "Travelling to village", "Doctor appointment"]),
                                        status="pending" if st > self.today else R.choice(["approved", "rejected", "approved"]))

    # ------------------------------------------------------------------ admissions
    def admissions(self):
        for i in range(22):
            g = R.choice(["male", "female"])
            Enquiry.objects.create(
                enquiry_date=self.today - timedelta(days=R.randint(0, 60)),
                student_name=f"{R.choice(MALE if g == 'male' else FEMALE)} {R.choice(LAST)}",
                guardian_name=f"{R.choice(MALE)} {R.choice(LAST)}", phone=phone(), email=f"parent{i}@mail.com",
                class_interested=R.choice(self.classes[:8]), source=R.choice(["walk_in", "phone", "website", "referral", "social"]),
                status=R.choice(["new", "new", "contacted", "visited", "applied", "closed"]),
                follow_up_date=self.today + timedelta(days=R.randint(1, 14)),
            )
        next_session = AcademicSession.objects.get(name=str(self.today.year + 1))
        for i in range(15):
            g = R.choice(["male", "female"])
            cls = R.choice(self.classes[:6])
            AdmissionApplication.objects.create(
                applied_on=self.today - timedelta(days=R.randint(0, 40)),
                student_name=f"{R.choice(MALE if g == 'male' else FEMALE)} {R.choice(LAST)}", gender=g,
                date_of_birth=date(self.today.year - 4 - max(grade(cls), 0), R.randint(1, 12), R.randint(1, 28)),
                session=next_session, school_class=cls, guardian_name=f"{R.choice(MALE)} {R.choice(LAST)}", phone=phone(),
                address=f"{R.choice(AREAS)}, Chattogram", previous_school=R.choice(["", "Sunshine Kindergarten", "Little Star School"]),
                status=R.choice(["pending", "pending", "approved", "rejected", "admitted"]),
            )

    # ------------------------------------------------------------------ accounting
    def accounting(self):
        def acc(code, name, t, parent=None, group=False, cash=False, opening=0):
            return Account.objects.create(code=code, name=name, account_type=t, parent=parent, is_group=group,
                                          is_cash_or_bank=cash, opening_balance=D(opening))

        ca = acc("1000", "Current assets", "asset", group=True)
        fa = acc("1500", "Fixed assets", "asset", group=True)
        cash = acc("1010", "Cash in hand", "asset", ca, cash=True, opening=150000)
        bank = acc("1020", "DBBL current account", "asset", ca, cash=True, opening=1200000)
        acc("1030", "Student fees receivable", "asset", ca)
        acc("1510", "Furniture & fixtures", "asset", fa, opening=850000)
        acc("1520", "Computers & IT equipment", "asset", fa, opening=620000)
        acc("1530", "School bus", "asset", fa, opening=2400000)
        li = acc("2000", "Liabilities", "liability", group=True)
        acc("2010", "Accounts payable", "liability", li, opening=80000)
        acc("2020", "Student security deposits", "liability", li, opening=350000)
        eq = acc("3000", "Equity", "equity", group=True)
        acc("3010", "Capital fund", "equity", eq, opening=4790000)
        inc = acc("4000", "Income", "income", group=True)
        tuition = acc("4010", "Tuition fee income", "income", inc)
        admission = acc("4020", "Admission fee income", "income", inc)
        exam = acc("4030", "Exam fee income", "income", inc)
        transport = acc("4040", "Transport fee income", "income", inc)
        ex = acc("5000", "Expenses", "expense", group=True)
        salary = acc("5010", "Salary & wages", "expense", ex)
        util = acc("5020", "Electricity & utilities", "expense", ex)
        stat = acc("5030", "Stationery & printing", "expense", ex)
        maint = acc("5040", "Repairs & maintenance", "expense", ex)
        fuel = acc("5050", "Bus fuel", "expense", ex)
        events = acc("5060", "Events & programmes", "expense", ex)

        y = self.today.year
        start = date(y, max(self.today.month - 4, 1), 1)
        for m in range(4):
            d = date(start.year, min(start.month + m, 12), 5)
            if d > self.today:
                break
            V = lambda t, dr, cr, amt, who, note, days=0: Voucher.objects.create(
                voucher_type=t, date=d + timedelta(days=days), debit_account=dr, credit_account=cr, amount=D(amt),
                paid_to_received_from=who, narration=note, is_posted=True,
            )
            V("bank_receive", bank, tuition, R.randint(1100, 1300) * 1000, "Students", "Monthly tuition collection")
            V("cash_receive", cash, transport, R.randint(80, 110) * 1000, "Students", "Transport fees", 2)
            V("cash_receive", cash, exam, R.randint(40, 70) * 1000, "Students", "Exam fees", 4)
            V("bank_payment", salary, bank, 980000, "Staff", "Staff salary", 20)
            V("bank_payment", util, bank, R.randint(45, 65) * 1000, "BPDB / KARNAFULI GAS", "Utility bills", 12)
            V("cash_payment", stat, cash, R.randint(8, 20) * 1000, "Paper House", "Printing & stationery", 8)
            V("cash_payment", fuel, cash, R.randint(30, 45) * 1000, "Padma Oil pump", "Bus fuel", 9)
            V("contra", bank, cash, 100000, "", "Cash deposited to bank", 15)
        V("cash_receive", cash, admission, 240000, "New students", "Admission fees")
        V("cash_payment", events, cash, 55000, "Decorators", "Annual sports day")
        V("journal", maint, Account.objects.get(code="2010"), 32000, "Rahim Electric", "Generator servicing on credit")
        # a few drafts waiting to be posted
        for note, dr, cr, amt in [("Classroom fan repair", maint, cash, 6500), ("Science fair materials", events, cash, 12000),
                                  ("Tuition received via bKash", bank, tuition, 45000)]:
            Voucher.objects.create(voucher_type="cash_payment" if cr == cash else "bank_receive", date=self.today,
                                   debit_account=dr, credit_account=cr, amount=D(amt), narration=note)

        for a, amt in [(salary, 12000000), (util, 700000), (stat, 200000), (maint, 300000), (fuel, 450000), (events, 400000),
                       (tuition, 14500000), (transport, 1200000)]:
            Budget.objects.create(session=self.session, account=a, amount=D(amt))

        fh = self.fee_heads
        for cls in self.classes:
            base = 2500 + max(grade(cls), 0) * 300
            FeeStructure.objects.create(session=self.session, school_class=cls, fee_head=fh["Tuition fee"], amount=D(base))
            FeeStructure.objects.create(session=self.session, school_class=cls, fee_head=fh["Exam fee"], amount=D(800), frequency="term")
            FeeStructure.objects.create(session=self.session, school_class=cls, fee_head=fh["Admission fee"], amount=D(15000), frequency="one_time")
            if grade(cls) >= 6:
                FeeStructure.objects.create(session=self.session, school_class=cls, fee_head=fh["Lab fee"], amount=D(1200), frequency="annual")
        for m in range(1, 13):
            PaymentSchedule.objects.create(session=self.session, title=f"Tuition fee - {date(y, m, 1):%B}", fee_head=fh["Tuition fee"],
                                           due_date=date(y, m, 10), late_fine=D(100))
        PaymentSchedule.objects.create(session=self.session, title="First term exam fee", fee_head=fh["Exam fee"], due_date=date(y, 5, 15))
        PaymentSchedule.objects.create(session=self.session, title="Final exam fee", fee_head=fh["Exam fee"], due_date=date(y, 11, 15))

        tuition_by_class = {f.school_class_id: f.amount for f in FeeStructure.objects.filter(fee_head=fh["Tuition fee"])}
        this_month = self.today.replace(day=1)
        last_month = (this_month - timedelta(days=1)).replace(day=1)
        for s in self.active_students:
            amt = tuition_by_class[s.school_class_id]
            FeeCollection.objects.create(student=s, fee_head=fh["Tuition fee"], month=last_month, amount=amt, status="paid",
                                         paid_on=last_month + timedelta(days=R.randint(2, 12)), method=R.choice(["cash", "bank", "mobile"]))
            paid = R.random() < 0.7
            FeeCollection.objects.create(student=s, fee_head=fh["Tuition fee"], month=this_month, amount=amt,
                                         status="paid" if paid else "due",
                                         paid_on=min(this_month + timedelta(days=R.randint(1, 9)), self.today) if paid else None,
                                         method=R.choice(["cash", "bank", "mobile"]))
            if s.transport_route:
                FeeCollection.objects.create(student=s, fee_head=fh["Transport fee"], month=this_month, amount=D(1500),
                                             status=R.choice(["paid", "due"]), method="cash")

    # ------------------------------------------------------------------ inventory
    def inventory(self):
        sup = [Supplier.objects.create(name=n, contact_person=c, phone=phone(), email=e, address=f"{a}, Chattogram")
               for n, c, e, a in [
                   ("Paper House Ltd.", "Jamal Uddin", "sales@paperhouse.com.bd", "Anderkilla"),
                   ("Clean & Care Supplies", "Rina Das", "info@cleancare.com.bd", "Agrabad"),
                   ("Scientific Lab Traders", "Dr. Mostafa", "lab@sltbd.com", "Jamal Khan"),
                   ("Sports World", "Shuvo Barua", "hello@sportsworld.bd", "New Market"),
                   ("Tech Point", "Rafiq Islam", "sales@techpoint.bd", "GEC Circle"),
               ]]
        C, U, B = self.item_cats, self.units, self.brands
        spec = [
            ("ST-001", "A4 paper (80gsm)", "Stationery", "Ream", "Deli", 520, 20),
            ("ST-002", "Whiteboard marker", "Stationery", "Box", "Matador", 450, 10),
            ("ST-003", "Ball pen (blue)", "Stationery", "Box", "Matador", 300, 10),
            ("ST-004", "Exam answer script", "Stationery", "Packet", None, 900, 15),
            ("ST-005", "Chalk (white)", "Stationery", "Box", None, 120, 10),
            ("CL-001", "Floor cleaner", "Cleaning", "Litre", "ACI", 180, 12),
            ("CL-002", "Hand wash", "Cleaning", "Litre", "ACI", 220, 12),
            ("CL-003", "Tissue roll", "Cleaning", "Packet", None, 260, 20),
            ("LB-001", "Test tube set", "Lab supplies", "Set", None, 650, 5),
            ("LB-002", "Litmus paper", "Lab supplies", "Packet", None, 90, 10),
            ("LB-003", "Beaker 250ml", "Lab supplies", "Piece", None, 210, 10),
            ("SP-001", "Football", "Sports", "Piece", None, 1400, 4),
            ("SP-002", "Cricket bat", "Sports", "Piece", None, 2200, 3),
            ("SP-003", "Badminton shuttlecock", "Sports", "Box", None, 750, 5),
            ("IT-001", "Keyboard", "IT accessories", "Piece", "A4Tech", 650, 5),
            ("IT-002", "Mouse", "IT accessories", "Piece", "A4Tech", 380, 5),
            ("IT-003", "Toner cartridge", "IT accessories", "Piece", None, 2800, 3),
            ("FN-001", "Student chair", "Furniture", "Piece", "Hatil", 3200, 0),
        ]
        items = []
        for code, name, cat, unit, brand, price, reorder in spec:
            store = self.stores["Science Lab Store" if cat == "Lab supplies" else "Sports Store" if cat == "Sports" else "Main Store"]
            items.append(Item.objects.create(code=code, name=name, category=C[cat], unit=U[unit], brand=B[brand] if brand else None,
                                             store=store, unit_price=D(price), reorder_level=reorder))
        supplier_for = {"Stationery": sup[0], "Cleaning": sup[1], "Lab supplies": sup[2], "Sports": sup[3], "IT accessories": sup[4], "Furniture": sup[0]}
        cc = list(self.cost_centers.values())
        for it in items:
            s = supplier_for[it.category.name]
            q = R.randint(20, 80)
            d = self.today - timedelta(days=R.randint(30, 80))
            StockTransaction.objects.create(kind="po", date=d - timedelta(days=5), item=it, quantity=q, rate=it.unit_price, supplier=s, status="approved")
            StockTransaction.objects.create(kind="grr", date=d, item=it, quantity=q, rate=it.unit_price, supplier=s, store=it.store,
                                            status="posted", reference=f"INV-{R.randint(1000, 9999)}")
            for _ in range(R.randint(1, 3)):
                StockTransaction.objects.create(kind="issue", date=d + timedelta(days=R.randint(3, 25)), item=it, quantity=R.randint(2, 10),
                                                rate=it.unit_price, store=it.store, cost_center=R.choice(cc),
                                                party=f"{R.choice(self.teachers)}", status="posted")
        for it in R.sample(items, 4):
            StockTransaction.objects.create(kind="requisition", item=it, quantity=R.randint(5, 20), party=str(R.choice(self.teachers)), status="draft")
        for it in R.sample(items, 3):
            StockTransaction.objects.create(kind="issue", item=it, quantity=R.randint(1, 5), rate=it.unit_price, party="Office", status="draft")
        StockTransaction.objects.create(kind="return", item=items[11], quantity=1, rate=items[11].unit_price, party="Sports teacher", status="posted")
        StockTransaction.objects.create(kind="sale", item=items[3], quantity=5, rate=D(950), party="Outside exam centre", status="posted")
        StockTransaction.objects.create(kind="adjustment", item=items[7], quantity=-3, rate=items[7].unit_price, remarks="Damaged in storage", status="draft")

    # ------------------------------------------------------------------ library
    def library(self):
        titles = [
            ("Pather Panchali", "Bibhutibhushan Bandyopadhyay", "Bangla Literature"),
            ("Gitanjali", "Rabindranath Tagore", "Bangla Literature"), ("Agnibina", "Kazi Nazrul Islam", "Bangla Literature"),
            ("Thakurmar Jhuli", "Dakshinaranjan Mitra Majumder", "Children"), ("Harry Potter and the Philosopher's Stone", "J.K. Rowling", "Fiction"),
            ("The Little Prince", "Antoine de Saint-Exupery", "Children"), ("Treasure Island", "R.L. Stevenson", "Fiction"),
            ("A Brief History of Time", "Stephen Hawking", "Science"), ("Cosmos", "Carl Sagan", "Science"),
            ("The Selfish Gene", "Richard Dawkins", "Science"), ("Muktijuddher Itihas", "Muntassir Mamoon", "History"),
            ("Oxford Advanced Learner's Dictionary", "Oxford", "Reference"), ("Banglapedia (Vol 1)", "Asiatic Society", "Reference"),
            ("Amar Bondhu Rashed", "Muhammed Zafar Iqbal", "Children"), ("Hajar Bochor Dhore", "Zahir Raihan", "Bangla Literature"),
            ("Sapiens", "Yuval Noah Harari", "History"), ("Charlotte's Web", "E.B. White", "Children"),
            ("The Old Man and the Sea", "Ernest Hemingway", "Fiction"), ("Physics for Class 9-10", "NCTB", "Science"),
            ("Higher Mathematics Class 9-10", "NCTB", "Science"), ("Feluda Samagra", "Satyajit Ray", "Fiction"),
            ("Himu Samagra", "Humayun Ahmed", "Fiction"), ("World Atlas", "Collins", "Reference"),
            ("The Diary of a Young Girl", "Anne Frank", "History"), ("Wings of Fire", "A.P.J. Abdul Kalam", "History"),
        ]
        books = []
        for i, (t, a, c) in enumerate(titles, start=1):
            books.append(Book.objects.create(
                accession_no=f"LIB-{i:04d}", title=t, author=a, category=self.book_cats[c],
                isbn=f"978{R.randint(10**9, 10**10 - 1)}", publisher=R.choice(["Prothoma", "Anyaprokash", "Penguin", "NCTB", "Oxford"]),
                rack=f"R{R.randint(1, 6)}-{R.randint(1, 4)}", copies=R.randint(1, 4), price=D(R.randint(150, 1500)),
                received_on=date(R.randint(2019, self.today.year), R.randint(1, 12), 1), source=R.choice(["Purchase", "Donation"]),
            ))
        borrowers = [s for s in self.active_students if grade(s.school_class) >= 3]
        for i in range(30):
            b = books[i % len(books)]
            issued = self.today - timedelta(days=R.randint(1, 40))
            due = issued + timedelta(days=14)
            staff = i % 6 == 0
            returned = R.random() < 0.5 and issued < self.today - timedelta(days=5)
            ret_date = issued + timedelta(days=R.randint(5, 20)) if returned else None
            fine = D(5) * max((ret_date - due).days, 0) if returned and ret_date > due else D(0)
            if not returned and BookIssue.objects.filter(book=b, status="issued").count() >= b.copies:
                continue
            BookIssue.objects.create(
                book=b, borrower_type="staff" if staff else "student",
                student=None if staff else R.choice(borrowers), employee=R.choice(self.teachers) if staff else None,
                issue_date=issued, due_date=due, return_date=ret_date, fine=fine, fine_paid=bool(fine) and R.random() < 0.5,
                status="returned" if returned else "issued",
            )

    # ------------------------------------------------------------------ campus
    def campus(self):
        y, t = self.today.year, self.today
        for g, lo, hi, gp, rem in [("A+", 80, 100, 5, "Outstanding"), ("A", 70, 79.99, 4, "Excellent"), ("A-", 60, 69.99, 3.5, "Very good"),
                                   ("B", 50, 59.99, 3, "Good"), ("C", 40, 49.99, 2, "Satisfactory"), ("D", 33, 39.99, 1, "Pass"),
                                   ("F", 0, 32.99, 0, "Fail")]:
            GradeBoundary.objects.create(grade=g, min_percent=D(str(lo)), max_percent=D(str(hi)), grade_point=D(str(gp)), remarks=rem)

        first = Exam.objects.create(name="First Term Examination", term="first_term", session=self.session,
                                    start_date=date(y, 5, 18), end_date=date(y, 5, 28), result_date=date(y, 6, 20), is_published=True)
        mid = Exam.objects.create(name="Mid Term Examination", term="mid_term", session=self.session,
                                  start_date=date(y, 8, 17), end_date=date(y, 8, 26), result_date=date(y, 9, 15), is_published=True)
        final_start = max(t + timedelta(days=10), date(y, 11, 20)) if t.month <= 11 else t + timedelta(days=3)
        Exam.objects.create(name="Annual (Final) Examination", term="final", session=self.session,
                            start_date=final_start, end_date=final_start + timedelta(days=10), result_date=final_start + timedelta(days=30))
        Exam.objects.create(name="SSC Test Examination", term="model_test", session=self.session, school_class=self.classes[-1],
                            start_date=t + timedelta(days=3), end_date=t + timedelta(days=9))
        Exam.objects.create(name="Monthly class test", term="class_test", session=self.session, school_class=self.classes[8],
                            start_date=t + timedelta(days=1), end_date=t + timedelta(days=1))

        for exam in (first, mid):
            for s in [x for x in self.active_students if grade(x.school_class) >= 6]:
                for sub in [x for x in self.subjects if s.school_class in x.classes.all() and x.subject_type.name == "Compulsory"][:5]:
                    m = Mark(exam=exam, student=s, subject=sub, marks_obtained=D(max(min(int(R.gauss(68, 14)), 100), 12)),
                             status=R.choice(["final", "final", "approved", "checked"]) if exam is first else R.choice(["draft", "checked", "approved"]))
                    if m.marks_obtained >= 80:
                        m.subject_comment = "Excellent work, keep it up."
                    elif m.marks_obtained < 40:
                        m.subject_comment = "Needs more practice at home."
                    m.save()

        for cat, texts in [("Excellent", ["Outstanding performance this term.", "A role model for classmates."]),
                           ("Good progress", ["Shows steady improvement.", "Participates well in class."]),
                           ("Needs improvement", ["Should complete homework regularly.", "Needs to focus during lessons."]),
                           ("Behaviour", ["Polite and helpful.", "Must be more punctual."])]:
            for tx in texts:
                CommentBank.objects.create(category=self.comment_cats[cat], text=tx)

        teachers = list(self.teachers)
        i = 0
        for cls in self.classes:
            for sec in self.sections[cls.id]:
                ClassTeacher.objects.create(session=self.session, school_class=cls, section=sec, teacher=teachers[i % len(teachers)])
                i += 1
        for cls in self.classes[3:]:
            for sub in [x for x in self.subjects if cls in x.classes.all()][:6]:
                TeacherSubject.objects.create(session=self.session, teacher=R.choice(teachers), subject=sub, school_class=cls)

        # events across the year + the next weeks so the calendar is busy
        ev = [
            ("New academic year orientation", "event", date(y, 1, 2), 0, "Auditorium", "all"),
            ("Annual Sports Day", "sports", date(y, 2, 10), 0, "School field", "all"),
            ("Independence Day programme", "cultural", date(y, 3, 25), 0, "Auditorium", "all"),
            ("Pohela Boishakh celebration", "cultural", date(y, 4, 13), 0, "School premises", "all"),
            ("First term parent-teacher meeting", "meeting", date(y, 6, 25), 0, "Classrooms", "students"),
            ("Science Fair", "event", date(y, 9, 22), 1, "Science block", "all"),
            ("Staff development workshop", "meeting", date(y, 10, 15), 0, "Staff room", "staff"),
            ("Inter-house debate final", "cultural", t + timedelta(days=2), 0, "Auditorium", "all"),
            ("Final exam fee deadline", "deadline", t + timedelta(days=5), 0, "", "students"),
            ("Parent-teacher meeting (Class 6-10)", "meeting", t + timedelta(days=7), 0, "Classrooms", "students"),
            ("Annual Cultural Programme", "cultural", t + timedelta(days=16), 0, "Auditorium", "all"),
            ("Board meeting", "meeting", t + timedelta(days=4), 0, "Principal's office", "staff"),
            ("Victory Day parade & programme", "cultural", date(y, 12, 16), 0, "School field", "all"),
            ("Result publication & prize giving", "event", date(y, 12, 22), 0, "Auditorium", "all"),
            ("Admission test for next session", "exam", date(y, 12, 5), 0, "Main building", "all"),
            ("Educational tour - Foy's Lake", "event", t - timedelta(days=6), 0, "Foy's Lake", "students"),
        ]
        for title, kind, d, extra, loc, aud in ev:
            Event.objects.create(title=title, event_type=kind, start_date=d, end_date=d + timedelta(days=extra), location=loc,
                                 audience=aud, start_time=time(9, 0) if kind != "deadline" else None,
                                 description=f"{title} at {loc}." if loc else title)

        acts = []
        for name, cat, offset, days, fee, cap, consent in [
            ("Inter-school football tournament", "Sports", -20, 3, 0, 22, True),
            ("Science club: robotics workshop", "Science club", 6, 1, 500, 30, False),
            ("Annual drama: Raktakarabi", "Cultural", 16, 1, 0, 40, False),
            ("Debate championship", "Debate", 2, 1, 0, 16, False),
            ("Field trip to Bangabandhu Sheikh Mujibur Rahman Safari Park", "Field trip", 12, 1, 800, 60, True),
        ]:
            acts.append(Activity.objects.create(name=name, category=self.activity_cats[cat], start_date=t + timedelta(days=offset),
                                                end_date=t + timedelta(days=offset + days - 1), location="", fee=D(fee),
                                                capacity=cap, requires_consent=consent, coordinator=R.choice(self.teachers)))
        for a in acts:
            pool = [s for s in self.active_students if grade(s.school_class) >= 4]
            for s in R.sample(pool, min(a.capacity or 15, 15)):
                past = a.end_date < t
                ActivityEnrollment.objects.create(
                    activity=a, student=s,
                    consent=R.choice(["pending", "sent", "given", "given", "declined"]) if a.requires_consent else "not_required",
                    attended=(R.random() < 0.9) if past else None,
                )

        cafe = [CafeteriaItem.objects.create(name=n, category=c, price=D(p)) for n, c, p in [
            ("Chicken khichuri", "meal", 90), ("Vegetable fried rice", "meal", 80), ("Chicken sandwich", "snack", 60),
            ("Singara", "snack", 15), ("Samosa", "snack", 15), ("Vegetable roll", "snack", 25),
            ("Mango juice", "drink", 30), ("Mineral water", "drink", 20), ("Lassi", "drink", 40), ("Firni", "dessert", 35),
        ]]
        for d in school_days(t - timedelta(days=9), t):
            for _ in range(R.randint(6, 10)):
                it = R.choice(cafe)
                buyer = R.choice(["student", "student", "student", "staff"])
                CafeteriaSale.objects.create(date=d, item=it, quantity=R.randint(1, 3), buyer_type=buyer,
                                             student=R.choice(self.active_students) if buyer == "student" else None,
                                             employee=R.choice(self.employees) if buyer == "staff" else None,
                                             payment=R.choice(["cash", "cash", "card", "account"]))

        for title, kind, sev, status in [
            ("Minor fall during recess", "injury", "low", "resolved"), ("Argument in class", "behaviour", "low", "resolved"),
            ("Broken window in Class 7A", "property", "medium", "in_progress"), ("Repeated teasing reported", "bullying", "high", "open"),
            ("Late pickup after school", "safety", "medium", "resolved"), ("Mobile phone brought to exam", "behaviour", "medium", "open"),
            ("Allergic reaction at canteen", "injury", "high", "resolved"), ("Damaged library book", "property", "low", "resolved"),
        ]:
            Incident.objects.create(date=t - timedelta(days=R.randint(0, 45)), title=title, incident_type=kind, severity=sev,
                                    student=R.choice(self.active_students), location=R.choice(["Classroom", "Playground", "Corridor", "Canteen"]),
                                    description=f"{title}. Details recorded by the duty teacher.", action_taken="Spoke with the student and informed the class teacher." if status != "open" else "",
                                    parent_informed=sev != "low", reported_by=R.choice(self.teachers), status=status)

        for i in range(6):
            s = R.choice(self.active_students)
            Meeting.objects.create(title=f"Meeting with {s.guardian_name}", meeting_type="parent",
                                   date=t + timedelta(days=R.randint(-5, 10)), start_time=time(R.choice([10, 11, 12, 13]), 0),
                                   location="Principal's office", student=s, requested_by=s.guardian_name,
                                   host=R.choice(self.teachers), agenda=R.choice(["Academic progress", "Attendance concern", "Behaviour", "Fee waiver request"]),
                                   status=R.choice(["requested", "requested", "approved", "completed"]))
        for title, offset, hr in [("Weekly academic council", 0, 14), ("Exam committee meeting", 1, 13), ("Admission committee", 3, 11),
                                  ("Transport review", 0, 11)]:
            Meeting.objects.create(title=title, meeting_type="internal", date=t + timedelta(days=offset), start_time=time(hr, 0),
                                   location="Conference room", host=self.employees[0], participants="Section heads, Vice Principal",
                                   agenda=title, status="approved")

        for cat, subj in [("payment_received", "Payment received - thank you"), ("payment_due", "Tuition fee reminder"),
                          ("staff", "Staff meeting on Thursday"), ("student", "Final exam routine published"),
                          ("activity", "Consent needed: field trip"), ("transport", "Bus route 3 timing change"),
                          ("attendance", "Your child was absent today")]:
            for k in range(2):
                EmailLog.objects.create(category=cat, recipients="guardian@example.com, office@example.com", subject=subj,
                                        body=f"Dear recipient,\n\n{subj}.\n\nRegards,\nSchool office",
                                        status="sent" if k == 0 else "queued")

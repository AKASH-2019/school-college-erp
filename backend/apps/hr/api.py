from rest_framework.exceptions import ValidationError

from apps.core.resources import Resource, build_urls

from .models import (
    Employee,
    EmployeeAttendance,
    Holiday,
    Increment,
    LeaveApplication,
    Loan,
    PayrollAdjustment,
    Shift,
)

EMP = "hr-and-attendance.employee."
LEAVE = "hr-and-attendance.leave-management."
INC = "hr-and-attendance.increment."
RPT = "hr-mis-reports.hr-and-attendance-report."


def approve_increment(inc, request):
    if inc.status != "pending":
        raise ValidationError("Only pending increments can be approved.")
    emp = inc.employee
    emp.basic_salary = inc.previous_salary + inc.increment_amount
    if inc.new_designation_id:
        emp.designation_id = inc.new_designation_id
    emp.save(update_fields=["basic_salary", "designation"])
    inc.status = "approved"


def release_employee(emp, request):
    emp.status = "released"
    emp.release_reason = request.data.get("reason", emp.release_reason)
    from django.utils import timezone

    emp.release_date = timezone.localdate()


RESOURCES = [
    Resource(
        "employees",
        Employee,
        menu=[
            EMP + "employee-list", EMP + "create-employee", EMP + "inactive-employee-list",
            EMP + "release-re-appointment", EMP + "update-employee-data",
            RPT + "employee-details", RPT + "employee-list-report", RPT + "id-card-print",
        ],
        search=["employee_id", "first_name", "last_name", "phone", "email"],
        filters={
            "designation": ["exact"], "department": ["exact"], "status": ["exact"], "gender": ["exact"],
            "is_teacher": ["exact"], "employment_status": ["exact"], "shift": ["exact"],
            "join_date": ["gte", "lte"],
        },
        select=["designation", "department", "hr_section", "employment_status", "shift", "district", "bank", "user"],
        transitions={
            "release": release_employee,
            "reappoint": {"status": "active", "release_date": None, "release_reason": ""},
            "deactivate": {"status": "inactive"},
        },
    ),
    Resource(
        "shifts",
        Shift,
        menu=["hr-settings.shift.create-shift", "hr-settings.shift.shift-list",
              "basic-settings.class-shift-setup", "student-management.school-timing"],
        search=["name"],
        filters={"kind": ["exact"], "is_active": ["exact"]},
    ),
    Resource(
        "holidays",
        Holiday,
        menu=["hr-and-attendance.holiday-entry-all", "hr-and-attendance.holiday-emp-wise"],
        search=["title", "description"],
        filters={"holiday_type": ["exact"], "employee": ["exact", "isnull"], "start_date": ["gte", "lte"]},
        select=["employee"],
    ),
    Resource(
        "leaves",
        LeaveApplication,
        menu=[LEAVE + "leave-application", LEAVE + "leave-list-hr", LEAVE + "leave-application-approve",
              LEAVE + "leave-applicationhr", LEAVE + "leave-process", LEAVE + "leave-balance", RPT + "leave-report"],
        search=["employee__first_name", "employee__last_name", "employee__employee_id", "reason"],
        filters={"employee": ["exact"], "leave_type": ["exact"], "status": ["exact"], "start_date": ["gte", "lte"]},
        select=["employee", "leave_type"],
        transitions={"approve": {"status": "approved"}, "reject": {"status": "rejected"}},
    ),
    Resource(
        "employee-attendance",
        EmployeeAttendance,
        menu=["hr-and-attendance.manual-attendance.entry-manual-attendance",
              "hr-and-attendance.manual-attendance.manual-atten-list",
              RPT + "daily-attendance", RPT + "monthly-attendance", RPT + "time-card", "hr-mis-reports.employee-time-card"],
        search=["employee__first_name", "employee__last_name", "employee__employee_id"],
        filters={"employee": ["exact"], "status": ["exact"], "date": ["exact", "gte", "lte"],
                 "employee__department": ["exact"]},
        select=["employee"],
    ),
    Resource(
        "increments",
        Increment,
        menu=[INC + "increment", INC + "increment-and-promotion", INC + "increment-list", INC + "increment-approval"],
        search=["employee__first_name", "employee__last_name", "employee__employee_id"],
        filters={"employee": ["exact"], "kind": ["exact"], "status": ["exact"], "effective_date": ["gte", "lte"]},
        select=["employee", "new_designation"],
        read_only=["previous_salary"],
        transitions={"approve": approve_increment, "reject": {"status": "rejected"}},
    ),
    Resource(
        "payroll-adjustments",
        PayrollAdjustment,
        menu=[
            "payroll.salary-addition.salary-addition-list", "payroll.salary-addition.addition-salary",
            "payroll.salary-addition.night-allowance", "payroll.salary-deduction",
            "payroll.salary-advance.festival-advance", "payroll.salary-advance.token-money",
            "payroll.festival-bonus.festival-bonus-manual", "payroll.festival-bonus.festival-bonus-report",
            "payroll.festival-bonus.bonus-pending",
            "payroll.team-lead-bonus.team-lead-entry", "payroll.team-lead-bonus.team-lead-report",
            "payroll.award-bonus.award-bonus-list", "payroll.award-bonus.award-bonus-report",
        ],
        search=["employee__first_name", "employee__last_name", "employee__employee_id", "title"],
        filters={"employee": ["exact"], "kind": ["exact"], "status": ["exact"], "month": ["gte", "lte"]},
        select=["employee"],
        transitions={"mark_paid": {"status": "paid"}},
    ),
    Resource(
        "loans",
        Loan,
        menu=["payroll.loan-management"],
        search=["employee__first_name", "employee__last_name", "employee__employee_id"],
        filters={"employee": ["exact"], "status": ["exact"]},
        select=["employee"],
        transitions={"close": {"status": "closed"}},
    ),
]

urlpatterns = build_urls(RESOURCES)

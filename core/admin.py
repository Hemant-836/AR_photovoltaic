from django.contrib import admin, messages
from django.conf import settings
from django.urls import path, reverse
from django.utils.html import format_html
from django.http import HttpResponseRedirect
from django.shortcuts import render, get_object_or_404
from urllib.parse import urlencode
from django.db.models import Sum
from decimal import Decimal


def _warn_if_overpayment(request, obj, change):
    """Warn when a customer payment pushes received total above project cost."""
    if not obj.quotation_id or not obj.amount:
        return

    previous = obj.quotation.total_received
    if change:
        previous -= type(obj).objects.filter(pk=obj.pk).values_list(
            "amount", flat=True
        ).first() or Decimal("0.00")

    new_total = previous + obj.amount
    project_cost = obj.quotation.project_cost
    over = new_total - project_cost
    if over > 0:
        messages.warning(
            request,
            (
                f"Alert: is payment ke baad received total ₹{new_total:.2f} "
                f"ho jayega, jo project cost ₹{project_cost:.2f} se "
                f"₹{over:.2f} zyada hai. Kripya amount check karein."
            ),
        )


from .models import (
    ProjectMaterial,
    LabourWorker,
    LabourAttendance,
    LabourPayment,
    CustomerPayment,
    Product,
    Enquiry,
    Quotation,
    JointInspectionReport,
    ProjectCompletionReport,
)

from .quotation_generator import generate_quotation_pdf


# ----------------------------------
# ADMIN HEADER
# ----------------------------------

admin.site.site_header = "AR PHOTOVOLTAIC "
admin.site.site_title = "AR PHOTOVOLTAIC Admin"
admin.site.index_title = "Business Management Dashboard"
admin.site.index_template = "admin/home.html"

# ----------------------------------
# PRODUCT ADMIN
# ----------------------------------

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "category",
        "price",
        "is_active",
    )

    list_filter = ("category", "is_active")
    search_fields = ("name", "description")
    list_editable = ("is_active",)


# ----------------------------------
# ENQUIRY ADMIN
# ----------------------------------

@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "phone",
        "service",
        "city",
        "created_at",
        "contacted",
        "generate_quotation_link",
    )

    list_filter = ("service", "contacted", "created_at")
    search_fields = ("name", "phone", "email", "city")
    list_editable = ("contacted",)
    readonly_fields = ("created_at",)

    @admin.display(description="Generate Quotation")
    def generate_quotation_link(self, obj):

        url = reverse(
            "admin:core_enquiry_generate_quotation",
            args=[obj.pk]
        )

        return format_html(
            '<a class="button" href="{}">Generate Quotation</a>',
            url
        )

    def get_urls(self):

        urls = super().get_urls()

        custom_urls = [
            path(
                "<int:enquiry_id>/generate-quotation/",
                self.admin_site.admin_view(
                    self.generate_quotation_view
                ),
                name="core_enquiry_generate_quotation",
            ),
        ]

        return custom_urls + urls

    def generate_quotation_view(self, request, enquiry_id):

        enquiry = get_object_or_404(
            Enquiry,
            pk=enquiry_id
        )

        quotation_url = reverse("admin:core_quotation_add")

        capacity_kw = ""

        if enquiry.monthly_bill:
            capacity_kw = round(
                enquiry.monthly_bill / (10 * 4.5 * 30), 2
            )

        params = urlencode({
            "customer_name": enquiry.name,
            "phone": enquiry.phone,
            "email": enquiry.email,
            "city": enquiry.city,
            "address": enquiry.address,
            "capacity_kw": capacity_kw,
            "electricity_rate": settings.DEFAULT_ELECTRICITY_RATE,
            "cost_per_kw": settings.DEFAULT_COST_PER_KW,
        })

        return HttpResponseRedirect(
            f"{quotation_url}?{params}"
        )


# ----------------------------------
# QUOTATION ADMIN
# ----------------------------------

class CustomerPaymentInline(admin.TabularInline):
    """Add customer installments directly from the Quotation page."""

    model = CustomerPayment
    extra = 1
    fields = (
        "payment_date",
        "amount",
        "payment_mode",
        "installment_no",
        "transaction_id",
        "received_by",
        "remarks",
    )
    readonly_fields = ("received_by",)

    def save_model(self, request, obj, form, change):
        if not obj.received_by_id:
            obj.received_by = request.user
        _warn_if_overpayment(request, obj, change)
        super().save_model(request, obj, form, change)


@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):

    inlines = (CustomerPaymentInline,)

    list_display = (
        "reference",
        "customer_name",
        "phone",
        "capacity_kw",
        "get_project_cost",
        "approval_badge",
        "project_status",
        "pdf_download",
        "created_at",
    )

    date_hierarchy = "created_at"
    list_per_page = 20

    search_fields = (
        "reference",
        "customer_name",
        "phone",
        "city",
    )

    list_filter = (
        "created_at",
        "approval_status",
        "project_status",
    )

    readonly_fields = (
        "reference",
        "created_at",
        "updated_at",
        "updated_by",
        "pdf_download",
    )

    # PDF is generated automatically; never show it as an upload field.
    exclude = ("pdf",)

    list_select_related = ("updated_by",)

    actions = [
        "generate_quotation_pdfs",
        "approve_selected_quotations",
        "reject_selected_quotations",
    ]

    @admin.display(description="Project Cost")
    def get_project_cost(self, obj):
        return obj.project_cost

    @admin.display(description="Approval")
    def approval_badge(self, obj):
        classes = {
            "PENDING": "badge-pending",
            "APPROVED": "badge-approved",
            "REJECTED": "badge-rejected",
        }
        return format_html(
            '<span class="status-badge {}">{}</span>',
            classes.get(obj.approval_status, "badge-info"),
            obj.get_approval_status_display(),
        )

    @admin.display(description="Quotation PDF")
    def pdf_download(self, obj):
        if not obj.pdf:
            return "Not generated yet"
        url = reverse("download_quotation_pdf", args=[obj.reference])
        return format_html(
            '<a href="{}" target="_blank" rel="noopener">Download PDF ↗</a>',
            url,
        )

    @admin.action(description="Approve selected quotations")
    def approve_selected_quotations(self, request, queryset):
        count = 0
        for quotation in queryset.filter(approval_status="PENDING"):
            quotation.approval_status = "APPROVED"
            quotation.project_status = "Quotation Approved"
            quotation.approval_source = "ADMIN"
            quotation.updated_by = request.user
            quotation.save(update_fields=[
                "approval_status",
                "project_status",
                "approval_source",
                "updated_by",
                "updated_at",
            ])
            count += 1
        self.message_user(request, f"{count} quotation(s) approved.", level=messages.SUCCESS)

    @admin.action(description="Reject selected quotations")
    def reject_selected_quotations(self, request, queryset):
        count = 0
        for quotation in queryset.exclude(approval_status="REJECTED"):
            quotation.approval_status = "REJECTED"
            quotation.project_status = "Quotation Rejected"
            quotation.approval_source = "ADMIN"
            quotation.updated_by = request.user
            quotation.save(update_fields=[
                "approval_status",
                "project_status",
                "approval_source",
                "updated_by",
                "updated_at",
            ])
            count += 1
        self.message_user(request, f"{count} quotation(s) rejected.", level=messages.WARNING)
    # ----------------------------------
    # PROJECT FINANCIAL SUMMARY
    # ----------------------------------

    def get_project_financial_summary(self, obj):

        material_cost = sum(
            (item.total_amount for item in obj.materials.all()),
            Decimal("0.00")
        )

        material_paid = sum(
            (item.paid_amount for item in obj.materials.all()),
            Decimal("0.00")
        )

        labour_cost = sum(
            (item.labour_cost for item in obj.labour_attendance.all()),
            Decimal("0.00")
        )

        labour_paid = obj.labour_payments.aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")

        customer_received = obj.customer_payments.aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")

        total_cost = material_cost + labour_cost
        total_paid = material_paid + labour_paid
        outstanding = total_cost - total_paid

        return {
            "material_cost": material_cost,
            "material_paid": material_paid,
            "labour_cost": labour_cost,
            "labour_paid": labour_paid,
            "total_cost": total_cost,
            "total_paid": total_paid,
            "outstanding": outstanding,
            "project_cost": obj.project_cost,
            "customer_received": customer_received,
            "customer_balance": obj.project_cost - customer_received,
            "payment_count": obj.customer_payments.count(),
        }

    # ----------------------------------
    # CUSTOM ADMIN URLS
    # ----------------------------------

    def get_urls(self):

        urls = super().get_urls()

        custom_urls = [
            path(
                "approved-projects/",
                self.admin_site.admin_view(
                    self.approved_projects_view
                ),
                name="core_approved_projects",
            ),

            path(
                "manage-project/<int:quotation_id>/",
                self.admin_site.admin_view(
                    self.manage_project_view
                ),
                name="core_manage_project",
            ),

            path(
                "financial-summary/",
                self.admin_site.admin_view(
                    self.financial_summary_view
                ),
                name="core_financial_summary",
            ),

            path(
                "customer-payments/",
                self.admin_site.admin_view(
                    self.customer_payments_view
                ),
                name="core_customer_payments",
            ),

            path(
                "labour/",
                self.admin_site.admin_view(
                    self.labour_view
                ),
                name="core_labour",
            ),
        ]

        return custom_urls + urls

    # ----------------------------------
    # APPROVED PROJECTS BUTTON
    # ----------------------------------

    def changelist_view(self, request, extra_context=None):

        extra_context = extra_context or {}

        extra_context["approved_projects_url"] = reverse(
            "admin:core_approved_projects"
        )
        extra_context["financial_summary_url"] = reverse(
            "admin:core_financial_summary"
        )
        extra_context["customer_payments_url"] = reverse(
            "admin:core_customer_payments"
        )

        return super().changelist_view(
            request,
            extra_context=extra_context
        )

    # ----------------------------------
    # APPROVED PROJECTS PAGE
    # ----------------------------------

    def approved_projects_view(self, request):

        projects = Quotation.objects.filter(
            approval_status="APPROVED"
        ).prefetch_related("materials", "customer_payments").order_by("-created_at")

        for project in projects:
            materials = list(project.materials.all())
            if not materials:
                project.purchase_label = "No materials"
                project.purchase_class = "badge-info"
            elif all(m.purchase_status == "PURCHASED" for m in materials):
                project.purchase_label = "Purchased"
                project.purchase_class = "badge-approved"
            else:
                project.purchase_label = "Purchase Pending"
                project.purchase_class = "badge-pending"

        total_projects = projects.count()

        total_capacity = projects.aggregate(
            total=Sum("capacity_kw")
        )["total"] or 0

        total_value = sum(
            (project.project_cost for project in projects),
            0
        )

        context = {
            **self.admin_site.each_context(request),
            "projects": projects,
            "total_projects": total_projects,
            "total_capacity": total_capacity,
            "total_value": total_value,
            "opts": self.model._meta,
            "title": "Approved Projects",
        }

        return render(
            request,
            "admin/core/approved_projects.html",
            context
        )

    # ----------------------------------
    # FINANCIAL SUMMARY PAGE
    # ----------------------------------

    def financial_summary_view(self, request):

        projects = Quotation.objects.filter(
            approval_status="APPROVED"
        ).prefetch_related("materials", "labour_attendance", "labour_payments")

        summary = []
        for project in projects:
            financial = self.get_project_financial_summary(project)
            summary.append({"reference": project.reference, "financial": financial})

        context = {
            **self.admin_site.each_context(request),
            "projects": summary,
            "opts": self.model._meta,
            "title": "Project Financial Summary",
        }

        return render(
            request,
            "admin/core/project_financial_summary.html",
            context
        )

    # ----------------------------------
    # CUSTOMER PAYMENTS PAGE
    # ----------------------------------

    def labour_view(self, request):
        """Single page for labour attendance + labour payments."""

        attendance = LabourAttendance.objects.select_related(
            "quotation", "worker"
        ).order_by("-date", "-id")

        payments = LabourPayment.objects.select_related(
            "quotation", "worker"
        ).order_by("-payment_date", "-id")

        total_cost = sum((a.labour_cost for a in attendance), Decimal("0.00"))
        total_paid = payments.aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")

        context = {
            **self.admin_site.each_context(request),
            "attendance": attendance,
            "payments": payments,
            "total_cost": total_cost,
            "total_paid": total_paid,
            "total_balance": total_cost - total_paid,
            "opts": self.model._meta,
            "title": "Labour (Attendance & Payments)",
        }

        return render(
            request,
            "admin/core/labour.html",
            context
        )

    def customer_payments_view(self, request):

        payments = CustomerPayment.objects.select_related(
            "quotation", "received_by"
        ).order_by("-payment_date", "-created_at")

        # Per-customer roll-up: kitna mila, kitni baar, kitna baaki.
        # Approved projects bhi include karein taaki jinhe abhi payment nahi
        # mila, wo bhi "Pending" me dikhein.
        projects = Quotation.objects.filter(
            approval_status="APPROVED"
        ).prefetch_related("customer_payments")

        all_customers = []
        for quotation in projects:
            all_customers.append({
                "quotation": quotation,
                "count": quotation.customer_payments.count(),
                "received": quotation.total_received,
                "balance": quotation.balance_amount,
                "percent": quotation.paid_percent,
                "complete": quotation.balance_amount <= 0,
                "payments": list(quotation.customer_payments.all()),
            })

        # Filter: kinka balance hai, kinka payment complete ho gaya.
        status_filter = request.GET.get("status", "all")
        if status_filter == "pending":
            customers = [r for r in all_customers if not r["complete"]]
        elif status_filter == "complete":
            customers = [r for r in all_customers if r["complete"]]
        else:
            status_filter = "all"
            customers = all_customers

        # Pie chart ke liye overall numbers.
        total_cost = sum(
            (row["quotation"].project_cost for row in all_customers),
            Decimal("0.00"),
        )
        total_received = sum(
            (row["received"] for row in all_customers),
            Decimal("0.00"),
        )
        total_balance = total_cost - total_received

        if total_cost:
            paid_percent = max(
                0, min(100, int(total_received / total_cost * 100))
            )
        else:
            paid_percent = 0

        pending_count = sum(1 for r in all_customers if not r["complete"])
        complete_count = sum(1 for r in all_customers if r["complete"])

        context = {
            **self.admin_site.each_context(request),
            "payments": payments,
            "customers": customers,
            "all_count": len(all_customers),
            "pending_count": pending_count,
            "complete_count": complete_count,
            "status_filter": status_filter,
            "total_cost": total_cost,
            "total_received": total_received,
            "total_balance": total_balance,
            "paid_percent": paid_percent,
            "opts": self.model._meta,
            "title": "Customer Payments",
        }

        return render(
            request,
            "admin/core/customer_payments.html",
            context
        )

    # ----------------------------------
    # MANAGE PROJECT PAGE
    # ----------------------------------

    def manage_project_view(self, request, quotation_id):

        quotation = get_object_or_404(
            Quotation,
            pk=quotation_id,
            approval_status="APPROVED"
        )

        context = {
            **self.admin_site.each_context(request),
            "quotation": quotation,
            "opts": self.model._meta,
            "title": "Manage Project",
        }

        return render(
            request,
            "admin/core/manage_project.html",
            context
        )

    # ----------------------------------
    # SAVE QUOTATION
    # ----------------------------------

    def save_model(self, request, obj, form, change):

        old_status = None

        if change:
            old_status = Quotation.objects.filter(
                pk=obj.pk
            ).values_list(
                "approval_status", flat=True
            ).first()

        obj.updated_by = request.user

        super().save_model(request, obj, form, change)

        # Approval reminder
        if (
            obj.approval_status == "APPROVED"
            and old_status != "APPROVED"
        ):

            self.message_user(
                request,
                f"MATERIAL PURCHASE REMINDER: {obj.customer_name} "
                f"ka project approve ho gaya hai. "
                f"Capacity: {obj.capacity_kw} KW. "
                f"Is consumer ke liye material purchase karein!",
                level=messages.WARNING
            )

        # Generate quotation PDF
        try:

            pdf_url = generate_quotation_pdf(obj)

            self.message_user(
                request,
                format_html(
                    'Quotation PDF saved: <a href="{}" target="_blank" rel="noopener">Download ↗</a>',
                    pdf_url,
                ),
                level=messages.SUCCESS
            )

        except Exception as error:

            self.message_user(
                request,
                f"PDF generation failed: {error}",
                level=messages.ERROR
            )

    # ----------------------------------
    # BULK PDF GENERATION
    # ----------------------------------

    @admin.action(description="Generate Selected Quotation PDFs")
    def generate_quotation_pdfs(self, request, queryset):

        success_count = 0

        for quotation in queryset:

            try:

                generate_quotation_pdf(quotation)
                success_count += 1

            except Exception as error:

                self.message_user(
                    request,
                    f"{quotation.customer_name}: {error}",
                    level=messages.ERROR
                )

        if success_count:

            self.message_user(
                request,
                f"{success_count} quotation PDF(s) generated successfully.",
                level=messages.SUCCESS
            )


# ----------------------------------
# JOINT INSPECTION REPORT ADMIN
# ----------------------------------

@admin.register(JointInspectionReport)
class JointInspectionReportAdmin(admin.ModelAdmin):

    list_display = (
        "quotation",
        "consumer_name",
        "inspection_date",
        "inspector_name",
    )

    search_fields = (
        "quotation__reference",
        "consumer_name",
        "inspector_name",
    )


# ----------------------------------
# PROJECT COMPLETION REPORT ADMIN
# ----------------------------------

@admin.register(ProjectCompletionReport)
class ProjectCompletionReportAdmin(admin.ModelAdmin):

    list_display = (
        "quotation",
        "financial_year",
        "installation_date",
        "engineer_name",
    )

    search_fields = (
        "quotation__reference",
        "quotation__customer_name",
        "engineer_name",
    )


# ----------------------------------
# PROJECT MATERIAL ADMIN
# ----------------------------------

@admin.register(ProjectMaterial)
class ProjectMaterialAdmin(admin.ModelAdmin):

    list_display = (
        "get_arp_number",
        "get_customer_name",
        "material_name",
        "quantity",
        "unit",
        "rate",
        "total_amount",
        "paid_amount",
        "remaining_amount",
        "purchase_status",
    )

    list_select_related = ("quotation",)
    autocomplete_fields = ("quotation",)
    list_per_page = 20

    list_filter = (
        "purchase_status",
        "purchase_date",
    )

    search_fields = (
        "quotation__reference",
        "quotation__customer_name",
        "quotation__phone",
        "material_name",
        "supplier_name",
    )

    list_editable = ("purchase_status",)

    # ----------------------------------
    # ONLY APPROVED QUOTATIONS IN ADD FORM
    # ----------------------------------

    def formfield_for_foreignkey(self, db_field, request, **kwargs):

        if db_field.name == "quotation":

            kwargs["queryset"] = Quotation.objects.filter(
                approval_status="APPROVED"
            )

        return super().formfield_for_foreignkey(
            db_field,
            request,
            **kwargs
        )

    # ----------------------------------
    # ONLY APPROVED PROJECT MATERIALS
    # ----------------------------------

    def get_queryset(self, request):

        queryset = super().get_queryset(request)

        return queryset.filter(
            quotation__approval_status="APPROVED"
        )

    # ----------------------------------
    # ARP NUMBER
    # ----------------------------------

    @admin.display(
        description="ARP Number",
        ordering="quotation__reference"
    )
    def get_arp_number(self, obj):

        return obj.quotation.reference

    # ----------------------------------
    # CONSUMER NAME
    # ----------------------------------

    @admin.display(
        description="Consumer",
        ordering="quotation__customer_name"
    )
    def get_customer_name(self, obj):

        return obj.quotation.customer_name


# ----------------------------------
# LABOUR WORKER ADMIN
# ----------------------------------

@admin.register(LabourWorker)
class LabourWorkerAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "phone",
        "daily_wage",
        "is_active",
    )

    search_fields = ("name", "phone")
    list_filter = ("is_active",)


# ----------------------------------
# LABOUR ATTENDANCE ADMIN
# ----------------------------------

@admin.register(LabourAttendance)
class LabourAttendanceAdmin(admin.ModelAdmin):

    list_display = (
        "quotation",
        "worker",
        "date",
        "attendance",
        "labour_cost",
    )

    list_filter = ("date", "attendance")
    search_fields = ("worker__name", "quotation__reference")
    list_select_related = ("quotation", "worker")
    autocomplete_fields = ("quotation", "worker")
    list_per_page = 20

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "quotation":
            kwargs["queryset"] = Quotation.objects.filter(
                approval_status="APPROVED"
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.filter(quotation__approval_status="APPROVED")


# ----------------------------------
# LABOUR PAYMENT ADMIN
# ----------------------------------

@admin.register(LabourPayment)
class LabourPaymentAdmin(admin.ModelAdmin):

    list_display = (
        "quotation",
        "worker",
        "payment_date",
        "amount",
        "payment_mode",
    )

    list_filter = ("payment_date", "payment_mode")
    search_fields = ("worker__name", "transaction_id", "quotation__reference")
    list_select_related = ("quotation", "worker")
    autocomplete_fields = ("quotation", "worker")
    list_per_page = 20

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "quotation":
            kwargs["queryset"] = Quotation.objects.filter(
                approval_status="APPROVED"
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.filter(quotation__approval_status="APPROVED")


# ----------------------------------
# CUSTOMER PAYMENT ADMIN
# ----------------------------------

@admin.register(CustomerPayment)
class CustomerPaymentAdmin(admin.ModelAdmin):

    list_display = (
        "get_arp_number",
        "get_customer_name",
        "payment_date",
        "amount",
        "payment_mode",
        "installment_no",
        "transaction_id",
        "received_by",
    )

    list_filter = ("payment_mode", "payment_date")
    search_fields = (
        "quotation__reference",
        "quotation__customer_name",
        "quotation__phone",
        "transaction_id",
    )
    list_select_related = ("quotation", "received_by")
    autocomplete_fields = ("quotation",)
    list_per_page = 20
    readonly_fields = ("received_by", "created_at")

    @admin.display(description="ARP Number", ordering="quotation__reference")
    def get_arp_number(self, obj):
        return obj.quotation.reference

    @admin.display(
        description="Customer",
        ordering="quotation__customer_name",
    )
    def get_customer_name(self, obj):
        return obj.quotation.customer_name

    def _locked_quotation_id(self, request, obj=None):
        """When opened from a specific project's Manage page, lock to that ARP."""
        if obj:
            # Editing: keep the payment attached to its original quotation.
            return obj.quotation_id
        qid = request.GET.get("quotation")
        return int(qid) if qid and str(qid).isdigit() else None

    def get_readonly_fields(self, request, obj=None):
        readonly = list(super().get_readonly_fields(request, obj))
        # Once a payment belongs to an ARP, don't allow moving it to another ARP.
        if obj and "quotation" not in readonly:
            readonly.append("quotation")
        return readonly

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "quotation":
            qid = request.GET.get("quotation")
            if qid and str(qid).isdigit():
                # Coming from Manage Project: show only this ARP.
                kwargs["queryset"] = Quotation.objects.filter(
                    pk=qid, approval_status="APPROVED"
                )
            else:
                kwargs["queryset"] = Quotation.objects.filter(
                    approval_status="APPROVED"
                )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        qid = request.GET.get("quotation")
        if qid and str(qid).isdigit():
            initial["quotation"] = qid
        return initial

    def save_model(self, request, obj, form, change):
        if not obj.received_by_id:
            obj.received_by = request.user
        _warn_if_overpayment(request, obj, change)
        super().save_model(request, obj, form, change)


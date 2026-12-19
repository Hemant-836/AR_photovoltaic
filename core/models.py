import secrets
from django.conf import settings
from django.db import models, transaction, IntegrityError
from decimal import Decimal
from django.db.models import Max

class Product(models.Model):
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=80, blank=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    image_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Enquiry(models.Model):
    SERVICE_CHOICES = [
        ("Residential Solar", "Residential Solar"),
        ("Commercial Solar", "Commercial Solar"),
        ("Industrial Solar", "Industrial Solar"),
        ("Maintenance", "Maintenance"),
        ("Other", "Other"),
    ]

    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    service = models.CharField(max_length=40, choices=SERVICE_CHOICES)
    monthly_bill = models.PositiveIntegerField(null=True, blank=True)
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    contacted = models.BooleanField(default=False)
    address = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} — {self.phone}"



class Quotation(models.Model):

    SYSTEM_TYPE_CHOICES = [
        ("ON GRID", "On-Grid Solar System"),
        ("HYBRID", "Hybrid Solar System"),
        ("OFF GRID", "Off-Grid Solar System"),
        ("BATTERY", "Battery-Based Solar System"),
    ]

    reference = models.CharField(
        max_length=14,
        unique=True,
        blank=True
    )

    customer_name = models.CharField(max_length=150)
    # A customer can have more than one quotation/project, so phone is not unique.
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True, null=True)
    city = models.CharField(max_length=100, blank=True)
    address = models.TextField(blank=True)

    system_type = models.CharField(
        max_length=20,
        choices=SYSTEM_TYPE_CHOICES,
        default="ON GRID"
    )

    capacity_kw = models.DecimalField(
        max_digits=8,
        decimal_places=2
    )

    cost_per_kw = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=45000
    )

    electricity_rate = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=12
    )

    generation_per_kw = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("4.5")
    )

    payment_terms = models.TextField(blank=True)

    approval_status = models.CharField(
        max_length=20,
        choices=[
            ("PENDING", "Pending"),
            ("APPROVED", "Approved"),
            ("REJECTED", "Rejected"),
        ],
        default="PENDING"
    )

    PROJECT_STATUS_CHOICES = [
        ("Quotation Generated", "Quotation Generated"),
        ("Quotation Approved", "Quotation Approved"),
        ("Quotation Rejected", "Quotation Rejected"),
        ("Site Inspection", "Site Inspection"),
        ("Material Purchased", "Material Purchased"),
        ("Installation", "Installation"),
        ("Net Metering", "Net Metering"),
        ("Commissioned", "Commissioned"),
    ]

    project_status = models.CharField(
        max_length=50,
        choices=PROJECT_STATUS_CHOICES,
        default="Quotation Generated"
    )

    validity_days = models.PositiveIntegerField(default=10)

    technical_details = models.JSONField(
        default=dict,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="quotation_updates",
    )

    approval_source = models.CharField(
        max_length=20,
        choices=[
            ("PENDING", "Not approved yet"),
            ("ADMIN", "Approved by admin"),
            ("CUSTOMER_LINK", "Approved by customer link"),
        ],
        default="PENDING",
    )

    pdf = models.FileField(
        upload_to="quotations/",
        blank=True,
        null=True,
    )

        # UNIQUE ARP REFERENCE: 10 LETTERS + NUMBERS

    def save(self, *args, **kwargs):

        # Existing quotation ka reference change nahi hoga
        if self.reference:
            return super().save(*args, **kwargs)

        characters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

        for attempt in range(20):

            code = "".join(
                secrets.choice(characters)
                for _ in range(10)
            )

            self.reference = "ARP-" + code

            try:
                with transaction.atomic():
                    return super().save(*args, **kwargs)

            except IntegrityError:

                # Agar reference duplicate hai to dobara generate karega
                if type(self).objects.filter(
                    reference=self.reference
                ).exists():
                    self.reference = ""

                    if attempt == 19:
                        raise
                else:
                    raise

        raise RuntimeError("Could not generate unique reference.")

    # PROJECT COST
    @property
    def project_cost(self):
        return self.capacity_kw * self.cost_per_kw

    # CUSTOMER PAYMENTS (money received from this customer)
    @property
    def total_received(self):
        return self.customer_payments.aggregate(
            total=models.Sum("amount")
        )["total"] or Decimal("0.00")

    @property
    def balance_amount(self):
        """Project cost minus whatever the customer has paid so far."""
        return self.project_cost - self.total_received

    @property
    def payment_count(self):
        """Number of installments received from the customer."""
        return self.customer_payments.count()

    @property
    def paid_percent(self):
        """How much of the project cost is already paid (for progress bar)."""
        if not self.project_cost:
            return 0
        percent = int(self.total_received / self.project_cost * 100)
        return max(0, min(100, percent))

    # DAILY GENERATION
    @property
    def daily_generation(self):
        return self.capacity_kw * self.generation_per_kw

    # DAILY SAVING
    @property
    def daily_saving(self):
        return self.daily_generation * self.electricity_rate

    # MONTHLY SAVING
    @property
    def monthly_saving(self):
        return self.daily_saving * 30

    # YEARLY SAVING
    @property
    def yearly_saving(self):
        return self.daily_saving * 365

    # PAYBACK PERIOD
    @property
    def payback_years(self):
        if self.yearly_saving:
            return self.project_cost / self.yearly_saving
        return Decimal("0")

    def __str__(self):
        return f"{self.customer_name} - {self.reference}"

    @property
    def approval_token(self):
        """Signed, time-limited token for the public approval link."""
        from django.core.signing import TimestampSigner
        return TimestampSigner().sign(self.reference)

class JointInspectionReport(models.Model):

    quotation = models.OneToOneField(
        Quotation,
        on_delete=models.CASCADE,
        related_name="inspection_report"
    )

    inspection_date = models.DateField()

    consumer_name = models.CharField(max_length=150)

    site_address = models.TextField(blank=True)

    solar_capacity = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True
    )

    panel_details = models.TextField(blank=True)
    inverter_details = models.TextField(blank=True)
    structure_details = models.TextField(blank=True)
    wiring_details = models.TextField(blank=True)
    earthing_details = models.TextField(blank=True)

    inspection_remarks = models.TextField(blank=True)

    inspector_name = models.CharField(max_length=150)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"JIR - {self.quotation.reference}"


class ProjectCompletionReport(models.Model):

    quotation = models.OneToOneField(
        Quotation,
        on_delete=models.CASCADE,
        related_name="completion_report"
    )

    financial_year = models.CharField(
        max_length=10,
        default="2026-27"
    )

    approval_number = models.CharField(
        max_length=100,
        blank=True
    )

    proposal_title = models.CharField(
        max_length=200,
        blank=True
    )

    installed_by = models.CharField(
        max_length=150,
        default="AR Photovoltaic"
    )

    installation_date = models.DateField(
        null=True,
        blank=True
    )

    commissioning_date = models.DateField(
        null=True,
        blank=True
    )

    consumer_category = models.CharField(
        max_length=100,
        blank=True
    )

    discom_name = models.CharField(
        max_length=150,
        blank=True
    )

    consumer_account_number = models.CharField(
        max_length=100,
        blank=True
    )

    sanction_load = models.CharField(
        max_length=50,
        blank=True
    )

    technical_details = models.JSONField(
        default=dict,
        blank=True
    )

    testing_details = models.JSONField(
        default=dict,
        blank=True
    )

    completion_remarks = models.TextField(blank=True)

    engineer_name = models.CharField(
        max_length=150,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"PCR - {self.quotation.reference}"

class ProjectMaterial(models.Model):
    purchase_status = models.CharField(
    max_length=20,
    choices=[
        ("PENDING", "Purchase Pending"),
        ("PURCHASED", "Purchased"),
    ],
    default="PENDING"
)
    quotation = models.ForeignKey(
        Quotation,
        on_delete=models.CASCADE,
        related_name="materials"
    )

    material_name = models.CharField(max_length=150)

    brand = models.CharField(max_length=100, blank=True)

    supplier_name = models.CharField(max_length=150, blank=True)

    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    unit = models.CharField(
        max_length=30,
        default="Piece"
    )

    rate = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    purchase_date = models.DateField()

    paid_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    remarks = models.TextField(blank=True)

    @property
    def total_amount(self):
        return self.quantity * self.rate

    @property
    def remaining_amount(self):
        return self.total_amount - self.paid_amount

    def __str__(self):
        return f"{self.material_name} - {self.quotation.reference}"


class LabourWorker(models.Model):
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20, blank=True)

    daily_wage = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class LabourAttendance(models.Model):
    ATTENDANCE_CHOICES = [
        ("PRESENT", "Present"),
        ("ABSENT", "Absent"),
        ("HALF_DAY", "Half Day"),
    ]

    quotation = models.ForeignKey(
        Quotation,
        on_delete=models.CASCADE,
        related_name="labour_attendance"
    )

    worker = models.ForeignKey(
        LabourWorker,
        on_delete=models.PROTECT,
        related_name="attendance"
    )

    date = models.DateField()

    attendance = models.CharField(
        max_length=15,
        choices=ATTENDANCE_CHOICES,
        default="PRESENT"
    )

    remarks = models.TextField(blank=True)

    class Meta:
        unique_together = ("quotation", "worker", "date")

    @property
    def labour_cost(self):
        if self.attendance == "PRESENT":
            return self.worker.daily_wage
        elif self.attendance == "HALF_DAY":
            return self.worker.daily_wage / 2
        return 0

    def __str__(self):
        return f"{self.worker.name} - {self.date}"


class LabourPayment(models.Model):
    quotation = models.ForeignKey(
        Quotation,
        on_delete=models.CASCADE,
        related_name="labour_payments"
    )

    worker = models.ForeignKey(
        LabourWorker,
        on_delete=models.PROTECT,
        related_name="payments"
    )

    payment_date = models.DateField()

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    payment_mode = models.CharField(
        max_length=30,
        choices=[
            ("CASH", "Cash"),
            ("UPI", "UPI"),
            ("BANK", "Bank Transfer"),
        ],
        default="CASH"
    )

    transaction_id = models.CharField(
        max_length=100,
        blank=True
    )

    remarks = models.TextField(blank=True)

    def __str__(self):
        return f"{self.worker.name} - ₹{self.amount}"


class CustomerPayment(models.Model):
    """Money received from a customer towards a quotation/project.

    One row = one payment/installment. This lets us answer: kitna paisa mila,
    kitni baar diya, kab diya, aur kis mode se diya.
    """

    PAYMENT_MODE_CHOICES = [
        ("CASH", "Cash"),
        ("UPI", "UPI"),
        ("BANK", "Bank Transfer"),
        ("CHEQUE", "Cheque"),
        ("CARD", "Card"),
        ("OTHER", "Other"),
    ]

    quotation = models.ForeignKey(
        Quotation,
        on_delete=models.CASCADE,
        related_name="customer_payments",
    )

    payment_date = models.DateField()

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    payment_mode = models.CharField(
        max_length=20,
        choices=PAYMENT_MODE_CHOICES,
        default="CASH",
    )

    # e.g. 1 =Advance/1st installment, 2 = 2nd, and so on.
    installment_no = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Installment number (1 = advance, 2 = second, ...).",
    )

    transaction_id = models.CharField(
        max_length=100,
        blank=True,
        help_text="UPI/Bank/Cheque reference number, if any.",
    )

    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="customer_payments_received",
    )

    remarks = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-payment_date", "-created_at"]

    def save(self, *args, **kwargs):
        # Auto-assign next installment number for this quotation.
        if not self.installment_no and self.quotation_id:
            last = (
                CustomerPayment.objects.filter(quotation_id=self.quotation_id)
                .exclude(pk=self.pk)
                .aggregate(max_no=Max("installment_no"))["max_no"]
            ) or 0
            self.installment_no = last + 1
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.quotation.customer_name} - ₹{self.amount} "
            f"({self.get_payment_mode_display()})"
        )
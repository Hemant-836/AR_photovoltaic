from django import forms
from .models import Enquiry, Quotation
from .models import JointInspectionReport, ProjectCompletionReport


class EnquiryForm(forms.ModelForm):
    class Meta:
        model = Enquiry
        fields = [
            "name", "phone", "email", "city", "address",
            "service", "monthly_bill", "message"
        ]
        widgets = {
            "address": forms.Textarea(attrs={
                "rows": 2,
                "placeholder": "Full installation address"
            }),
            "message": forms.Textarea(attrs={
                "rows": 4,
                "placeholder": "Tell us what you need..."
            }),
            "monthly_bill": forms.NumberInput(attrs={
                "min": "0",
                "placeholder": "e.g. 2500"
            }),
        }


class QuotationForm(forms.ModelForm):
    enquiry = forms.ModelChoiceField(
        queryset=Enquiry.objects.all(),
        required=False,
        empty_label="New Customer / Select Existing Enquiry"
    )

    class Meta:
        model = Quotation
        fields = [
            "customer_name",
            "phone",
            "email",
            "city",
            "address",
            "capacity_kw",
            "cost_per_kw",
            "electricity_rate",
            "generation_per_kw",
            "payment_terms",
            "validity_days",
        ]

        widgets = {
            "customer_name": forms.TextInput(attrs={
                "placeholder": "Customer Name"
            }),
            "phone": forms.TextInput(attrs={
                "placeholder": "Mobile Number"
            }),
            "email": forms.EmailInput(attrs={
                "placeholder": "Email Address"
            }),
            "city": forms.TextInput(attrs={
                "placeholder": "City"
            }),
            "address": forms.Textarea(attrs={
                "rows": 2,
                "placeholder": "Complete Address"
            }),
            "capacity_kw": forms.NumberInput(attrs={
                "min": "0.1",
                "step": "0.1",
                "placeholder": "Enter kW"
            }),
        }



class JointInspectionReportForm(forms.ModelForm):

    class Meta:
        model = JointInspectionReport

        exclude = ("quotation", "created_at")

        widgets = {
            "inspection_date": forms.DateInput(
                attrs={"type": "date", "class": "vDateField"}
            ),
            "consumer_name": forms.TextInput(
                attrs={"class": "vTextField"}
            ),
            "site_address": forms.Textarea(
                attrs={"rows": 3}
            ),
            "panel_details": forms.Textarea(attrs={"rows": 3}),
            "inverter_details": forms.Textarea(attrs={"rows": 3}),
            "structure_details": forms.Textarea(attrs={"rows": 3}),
            "wiring_details": forms.Textarea(attrs={"rows": 3}),
            "earthing_details": forms.Textarea(attrs={"rows": 3}),
            "inspection_remarks": forms.Textarea(attrs={"rows": 3}),
        }


class ProjectCompletionReportForm(forms.ModelForm):

    class Meta:
        model = ProjectCompletionReport

        exclude = ("quotation", "created_at")

        widgets = {
            "installation_date": forms.DateInput(
                attrs={"type": "date"}
            ),
            "commissioning_date": forms.DateInput(
                attrs={"type": "date"}
            ),
            "technical_details": forms.Textarea(
                attrs={"rows": 10}
            ),
            "testing_details": forms.Textarea(
                attrs={"rows": 10}
            ),
            "completion_remarks": forms.Textarea(
                attrs={"rows": 4}
            ),
        }        
import io
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.urls import reverse

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak
)
COMPANY = {
    "name": "AR PHOTOVOLTAIC",
    "gst": "23FSEPK6885C1ZM",
    "discom": "EZS2025100914",
    "head_office": "01, Sai Nagar, Near IT-Park, Bargi Hills Road, Jabalpur (M.P.) 482008",
    "branch": "Near Mount Litera, Marauhan, Satna (M.P.) 485113",
    "phone": "6265988190, 9131323375",
    "email": "arphotovoltaic@gmail.com",
}


def money(value):
    return f"Rs. {float(value):,.2f}"


# TECHNICAL DETAILS
def get_technical_details(quotation):

    capacity = float(quotation.capacity_kw)

    return [
        ["S.No", "Heads", "Description", "Quantity", "Warranty"],
        ["1", "Solar PV Module", "590-630 Wp Bifacial Topcon / Adani / Waaree / Loom Solar", f"{capacity:g} kW", "12 Years workmanship / 30 Years performance"],
        ["2", "Inverter", "On-Grid Tie 3 Phase Waaree / Loom Solar / Vsole / Servotec", "1 No.", "10 Years Complete Warranty"],
        ["3", "Module Mounting Structure", f"Hot Dip Galvanized Structure for {capacity:g} KW JSW", "1 Set", "5 Years"],
        ["4", "DC Cable - Solar Module to DC Control Panel", "4 Sq mm Copper", "Standard", "5 Years"],
        ["5", "AC Cable - Control Panel to Switch Box Load Panel", "3.5 Core 35 Sq mm Polycab/Havells  ", "As per Site", "5 Years"],
        ["6", "DC Side Control Panel", "6 IN 6 Out with SPD, Havells/L&T 1200V ", "1 No.", "-"],
        ["7", "AC Side Control Panel", "3 Phase with SPD Protection", "1 No.", "-"],
        ["8", "Lightning Arrestor", "Copper Spike Type", "1 No.", "-"],
        ["9", "Earthing", "Copper Bonded Earthing", "3 Nos.", "-"],
        ["10", "Net Meter", "Net Metering Liaisoning Work", "1 No.", "-"],
        ["11", "Earthing Wire/Flat", "4sq mm Copper", "As per Site", "-"],
        ["12", "PVC Pipe", "25 mm", "As per Site", "-"],
        ["13", "Cable Tray", "25 mm", "As per Site", "-"],
        ["14", "Path Way", "-", "As per Site", "-"],
        ["15", "MC4 Connector", "DC Connector", "As per Site", "-"],
        ["16", "Insulation Tape ", "As per Site", "-", "-"],
        ["17", "Lugs", "Copper lugs  ", "As per Site", "-"],
        ["18", "GI Fastner ", "14-16 mm", "NA", "-"],
        ["19", "Base PLate", "GI", "As per Site", "-"],
        ["20", "Nut & Bolts", "08/10 mm Complete SS ", "As per Site", "-"],
        ["21", "Cleaning washing ", "Sprinkler System will install on module based with the pressurized motor for daily wash", "NA", "-"],
        ["22", "Installation", "Testing & Commissioning", "-", "-"],
        ["23", "Labour & Transportation", "Complete Labour and Transportation", "-", "-"],
        
    ]


# HEADER AND FOOTER
def add_page_header(canvas, doc):

    canvas.saveState()

    width, height = A4

    logo_path = (
        Path(settings.BASE_DIR)
        / "core"
        / "static"
        / "core"
        / "images"
        / "ar-logo.webp"
    )

    if logo_path.exists():

        try:
            canvas.drawImage(
                ImageReader(str(logo_path)),
                18 * mm,
                height - 30 * mm,
                width=24 * mm,
                height=22 * mm,
                preserveAspectRatio=True,
                mask="auto"
            )

        except Exception as e:
            print("Logo loading error:", e)

    # COMPANY NAME
    canvas.setFillColor(colors.HexColor("#14532D"))
    canvas.setFont("Helvetica-Bold", 20)

    canvas.drawCentredString(
        width / 2,
        height - 17 * mm,
        COMPANY["name"]
    )

    # GST AND DISCOM
    canvas.setFillColor(colors.black)
    canvas.setFont("Helvetica", 9)

    canvas.drawString(
        18 * mm,
        height - 34 * mm,
        "GSTIN: " + COMPANY["gst"]
    )

    canvas.drawRightString(
        width - 18 * mm,
        height - 34 * mm,
        "DISCOM: " + COMPANY["discom"]
    )

    # HEADER LINE
    canvas.setStrokeColor(colors.HexColor("#218838"))
    canvas.setLineWidth(1.5)

    canvas.line(
        18 * mm,
        height - 38 * mm,
        width - 18 * mm,
        height - 38 * mm
    )

    # WATERMARK
    canvas.saveState()

    canvas.translate(width / 2, height / 2)
    canvas.rotate(45)

    canvas.setFillColor(colors.HexColor("#E8F5E9"))
    canvas.setFont("Helvetica-Bold", 42)

    canvas.drawCentredString(
        0,
        0,
        "AR PHOTOVOLTAIC"
    )

    canvas.restoreState()

    # FOOTER
    canvas.setFillColor(colors.HexColor("#333333"))

    canvas.setFont("Helvetica", 9)

    canvas.drawCentredString(
        width / 2,
        23 * mm,
        COMPANY["head_office"]
    )

    canvas.drawCentredString(
        width / 2,
        17 * mm,
        COMPANY["branch"]
    )

    canvas.setFont("Helvetica-Bold", 11)

    canvas.drawCentredString(
        width / 2,
        10 * mm,
        "Contact: " + COMPANY["phone"]
    )

    canvas.setFont("Helvetica", 9)

    canvas.drawCentredString(
        width / 2,
        5 * mm,
        COMPANY["email"]
    )

    canvas.restoreState()


# MAIN PDF GENERATOR
def generate_quotation_pdf(quotation):

    safe_name = "".join(
        c if c.isalnum() else "_"
        for c in quotation.customer_name
    ).strip("_") or "customer"

    # Reference is unique, so the stored filename is stable and collision-free.
    # The `upload_to="quotations/"` setting already adds the directory.
    filename = f"{quotation.reference}_{safe_name}.pdf"

    buffer = io.BytesIO()

    # DOCUMENT SETTINGS
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=44 * mm,
        bottomMargin=30 * mm,
    )

    styles = getSampleStyleSheet()

    title = ParagraphStyle(
        "TitleCustom",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=15,
        textColor=colors.HexColor("#24552D"),
        spaceAfter=12,
    )

    heading = ParagraphStyle(
        "HeadingCustom",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#24552D"),
        spaceBefore=8,
        spaceAfter=8,
    )

    normal = styles["BodyText"]

    story = []

    # PAGE 1 - CUSTOMER DETAILS

    story.append(
        Paragraph(f"PROPOSAL FOR {float(quotation.capacity_kw):g} KW {quotation.system_type} SOLAR POWER PLANT", title)
    )

    story.append(Paragraph(
        f"<b>Reference:</b> {quotation.reference}"
        f"&nbsp;&nbsp;&nbsp;&nbsp; "
        f"<b>Date:</b> {quotation.created_at.strftime('%d/%m/%Y')}",
        normal
    ))

    story.append(Spacer(1, 12))

    story.append(
        Paragraph("Consumer Details", heading)
    )

    customer_data = [
        ["Customer Name", quotation.customer_name],
        ["Mobile", quotation.phone],
        ["Email", quotation.email or "-"],
        ["Location", quotation.city or "-"],
        ["Address", quotation.address or "-"],
        ["Plant Capacity", f"{quotation.capacity_kw} kW"],
    ]

    table = Table(
        customer_data,
        colWidths=[42 * mm, 125 * mm]
    )

    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EAF1E5")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))

    story.append(table)

    story.append(Spacer(1, 18))

    story.append(
        Paragraph("Dear Sir/Madam,", normal)
    )

    story.append(Spacer(1, 8))

    story.append(Paragraph(
        "We would like to introduce A. R. Photovoltaic as a Jabalpur-based "
        "Solar EPC and government-registered solar vendor specializing "
        "in solar energy generation systems. We are also an MNRE-authorized "
        "vendor, working on grid-tied power plants "
        "under the PM Surya Ghar Muft Bijli Yojana since 5 years.",
        normal
    ))

    story.append(Spacer(1, 15))

    story.append(
        Paragraph("Company Introduction", heading)
    )

    story.append(Paragraph(
        "We occupy a leading market position with business activities in following areas:<br/>"
        "• PM Surya Ghar Muft Bijli Yojana<br/>"
        "• Battery storage systems<br/>"
        "• Hybrid power plants<br/>"
        "• PM-KUSUM 'A'<br/>"
        "• PM-KUSUM 'C'<br/>"
        "• Commercial and Industrial Solar Generating Systems<br/><br/><br/><br/>"
        "This offer consist following details:<br/>" 
        "1.	Considerations<br/>"
        "2.	Technical Details <br/>"
        "3.	Price  <br/>"
        "4.	ROI <br/>"
        "5.	Payment Term <br/>" ,
        normal
    ))

    story.append(PageBreak())

    # PAGE 2 - STANDARD CONSIDERATIONS

    story.append(
        Paragraph("1. Standard Considerations", heading)
    )

    considerations = [
        "Accessibility to the roof/area of installation for installation and maintenance. The owner shall ensure proper site access.",
        "Area should easily be accessible for installation and maintenance.",
        "The Owner/client shall make available full right of access and possession of the site to the Contractor and assigned subcontractors during the complete tenure of the Contract.",
        "Roof/area of installation should be strong enough to bear the system load, flat and shadow-free.",
        "Minimum area for module installation available should be 60 Sq. ft/KW.",
        "Normal structure has been considered. If elevated structure is required, the extra cost will be paid by the customer.",
        "Any change in standard consideration may affect the quoted price/offer and will be borne by the customer.",
    ]

    for index, item in enumerate(considerations, 1):

        story.append(
            Paragraph(f"{index}. {item}", normal)
        )

        story.append(Spacer(1, 8))

    story.append(PageBreak())

    # PAGE 3 - TECHNICAL DETAILS
    # AUTOMATIC TEXT WRAPPING AND MULTI-PAGE TABLE

    story.append(
        Paragraph("2. Technical Details", heading)
    )

    technical_data = get_technical_details(quotation)

    table_header = ParagraphStyle(
        "TableHeader",
        parent=normal,
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        alignment=TA_CENTER,
    )

    table_cell = ParagraphStyle(
        "TableCell",
        parent=normal,
        fontSize=8,
        leading=10,
    )

    wrapped_data = []

    for row_index, row in enumerate(technical_data):

        wrapped_row = []

        for cell in row:

            style = table_header if row_index == 0 else table_cell

            wrapped_row.append(
                Paragraph(str(cell), style)
            )

        wrapped_data.append(wrapped_row)

    technical_table = Table(
        wrapped_data,
        colWidths=[
            10 * mm,
            38 * mm,
            66 * mm,
            23 * mm,
            30 * mm
        ],
        repeatRows=1,
        splitByRow=1,
    )

    technical_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDEBD5")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))

    story.append(technical_table)

    story.append(PageBreak())

    # PAGE 4 - PRICING AND ROI

    story.append(
        Paragraph("3. Pricing", heading)
    )

    project_cost = quotation.project_cost

    daily_generation = quotation.daily_generation
    daily_saving = quotation.daily_saving
    monthly_saving = quotation.monthly_saving
    yearly_saving = quotation.yearly_saving

    pricing_data = [
        ["Description", "Amount"],
        ["Solar PV Project - Supply and Installation", money(project_cost)],
        ["Taxes and Duties", "As applicable / Included as agreed"],
        ["Net Meter Connectivity", "As applicable"],
        ["Total Project Cost", money(project_cost)],
    ]

    pricing_table = Table(
        pricing_data,
        colWidths=[105 * mm, 62 * mm]
    )

    pricing_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDEBD5")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))

    story.append(pricing_table)

    story.append(Spacer(1, 15))

    story.append(
        Paragraph("4. Return on Investment", heading)
    )

    roi_data = [
        ["Particular", "Estimated Value"],
        ["Plant Capacity", f"{quotation.capacity_kw} kW"],
        ["Generation per kW per day", f"{quotation.generation_per_kw} units"],
        ["Total Daily Generation", f"{daily_generation:,.2f} units"],
        ["Electricity Rate", money(quotation.electricity_rate)],
        ["Estimated Daily Saving", money(daily_saving)],
        ["Estimated Monthly Saving (30 days)", money(monthly_saving)],
        ["Estimated Yearly Saving (365 days)", money(yearly_saving)],
        ["Estimated Payback Period", f"{quotation.payback_years:.2f} years"],
    ]

    roi_table = Table(
        roi_data,
        colWidths=[105 * mm, 62 * mm]
    )

    roi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDEBD5")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))

    story.append(roi_table)

    story.append(Spacer(1, 10))

    story.append(Paragraph(
        "Note: Generation and savings are estimates based on the entered "
        "assumptions. Actual performance depends on site conditions, "
        "weather, system design and applicable electricity tariff.",
        normal
    ))

    story.append(PageBreak())
    # PAGE 5 - PAYMENT TERMS AND VALIDITY

    story.append(
        Paragraph("5. Payment Terms", heading)
        
    )
    story.append(Paragraph(
    "The terms of payment for the scope of supply as mentioned in this offer are as follows:- <br/>"
    "1. 10% Advance Against Quotation. <br/>"
    "2. 80% Advance  Structure / wire / Earthing, panel installation work.<br/>"
    "3. 10% at final net meter installation time.  ",
    normal
    ))
    

    story.append(Spacer(1, 15))

    story.append(
        Paragraph("Validity", heading)
    )

    story.append(Paragraph(
    f"This offer is valid for {quotation.validity_days} days "
    f"from the proposal date, subject to reconfirmation thereafter. "
    f"{float(quotation.capacity_kw):g} KW unit installation work completion within 60 working days, apart from net metering.",
    normal
))

    story.append(Spacer(1, 45))

    story.append(Paragraph(
        "<b>For: AR PHOTOVOLTAIC</b>",
        ParagraphStyle(
            "Sign",
            parent=normal,
            alignment=TA_RIGHT
        )
    ))

    story.append(Spacer(1, 35))

    story.append(Paragraph(
        "Authorized Signatory",
        ParagraphStyle(
            "Sign2",
            parent=normal,
            alignment=TA_RIGHT
        )
    ))

    # GENERATE PDF

    doc.build(
        story,
        onFirstPage=add_page_header,
        onLaterPages=add_page_header
    )

    # Replace the old file so repeated saves never leave stale PDFs behind.
    if quotation.pdf:
        quotation.pdf.delete(save=False)

    quotation.pdf.save(
        filename,
        ContentFile(buffer.getvalue()),
        save=False,
    )
    quotation.save(update_fields=["pdf"])

    return reverse("download_quotation_pdf", args=[quotation.reference])
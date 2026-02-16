import os
from fpdf import FPDF


def generate_weekly_pdf(report, insights):

    os.makedirs("reports", exist_ok=True)

    file_path = f"reports/weekly_report_org_{report.org_id}_{report.id}.pdf"

    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Arial", size=12)

    pdf.cell(200, 10, txt="SignalWatch AI - Weekly Report", ln=True)

    pdf.ln(5)
    pdf.cell(
        200, 10, txt=f"Period: {report.period_start} - {report.period_end}", ln=True
    )

    pdf.ln(5)
    pdf.cell(200, 10, txt=f"Total Changes: {report.total_changes}", ln=True)
    pdf.cell(200, 10, txt=f"High Severity: {report.high_severity_count}", ln=True)
    pdf.cell(200, 10, txt=f"Pricing Changes: {report.pricing_changes}", ln=True)
    pdf.cell(200, 10, txt=f"Feature Changes: {report.feature_changes}", ln=True)
    pdf.cell(200, 10, txt=f"Messaging Changes: {report.messaging_changes}", ln=True)

    pdf.ln(10)
    pdf.cell(200, 10, txt="Detailed Insights:", ln=True)

    for insight in insights[:20]:
        pdf.multi_cell(0, 8, f"- {insight.summary}")

    pdf.output(file_path)

    return file_path

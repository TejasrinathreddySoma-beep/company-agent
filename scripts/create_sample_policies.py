"""Generate the fictional HR/IT policy PDFs in documents/.

    python -m pip install reportlab
    python scripts/create_sample_policies.py
"""
from pathlib import Path
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate

POLICIES = {
"Leave_Policy.pdf": [
 ("Casual Leave Entitlement", "Employees are entitled to 12 casual leaves per calendar year. Casual leave accrues at 1 day per month. No more than 3 consecutive casual leaves may be taken at once."),
 ("Sick Leave Entitlement", "Employees are entitled to 10 paid sick leaves per calendar year. A medical certificate is required for sick leave longer than 2 consecutive days."),
 ("Earned Leave and Carry Forward", "Employees receive 15 earned leaves per year. Up to 30 earned leaves may be carried forward. Unused casual leave and sick leave lapse on 31 December."),
 ("Maternity and Paternity Leave", "Eligible employees receive 26 weeks of paid maternity leave and 15 working days of paid paternity leave."),
 ("How to Apply for Leave", "Planned leave must be requested in the HR portal at least 5 working days in advance and approved by the reporting manager."),
],
"Work_From_Home.pdf": [
 ("Remote Work Eligibility", "Employees who have completed probation may work remotely up to 2 days per week, subject to approval from their reporting manager."),
 ("Core Working Hours", "Remote employees must be online and reachable from 10:00 AM to 5:00 PM IST."),
 ("Home Office Allowance", "The company provides a one-time home office allowance of INR 15,000 for a desk, chair or monitor."),
 ("Probation and Exceptions", "Employees on probation are not eligible for regular remote work. Temporary exceptions for medical reasons require HR approval."),
],
"IT_Security_Policy.pdf": [
 ("Password Requirements", "Passwords must be at least 12 characters and include letters, numbers and a symbol. Passwords must be changed every 90 days. The last 5 passwords cannot be reused."),
 ("Password Reset", "To reset a company password, use the Forgot Password link on the company sign-in page and verify with multi-factor authentication. If you are locked out, contact the IT helpdesk, who will verify your identity before resetting it. Never share your password with anyone, including IT staff."),
 ("Multi-Factor Authentication", "Multi-factor authentication is mandatory for email, VPN and all production systems."),
 ("VPN Usage", "The company VPN must be used whenever internal systems are accessed from outside the office or over public Wi-Fi."),
 ("Software Installation", "Only software approved by the IT department may be installed on company devices."),
 ("Reporting Security Incidents", "Suspected phishing, malware or data leaks must be reported to the IT helpdesk within 1 hour of discovery."),
],
"Employee_Benefits.pdf": [
 ("Medical Insurance", "All full-time employees receive health insurance cover of INR 5,00,000 per year for themselves, their spouse and up to two children. Cashless treatment is available at network hospitals."),
 ("Annual Health Checkup", "Employees are eligible for one free health checkup each year, worth up to INR 4,000."),
 ("Provident Fund and Gratuity", "The company contributes 12 percent of basic salary to the provident fund. Gratuity is payable after 5 years of continuous service."),
 ("Learning and Development", "Each employee has an annual learning budget of INR 30,000 for courses, books and certifications."),
],
"Laptop_Policy.pdf": [
 ("Laptop Allocation", "Every full-time employee is issued one company laptop on their joining date. Laptops remain company property."),
 ("Damaged Laptops", "Damage must be reported to IT within 24 hours. Damage from normal use is repaired at company cost. For damage caused by negligence, the employee pays 25 percent of the repair cost, capped at INR 20,000."),
 ("Lost or Stolen Laptops", "A lost or stolen laptop must be reported to IT immediately and a police report submitted within 48 hours so the device can be remotely wiped and an insurance claim filed."),
 ("Replacement Cycle", "Laptops are eligible for replacement every 4 years."),
 ("Return on Exit", "Employees leaving the company must return the laptop and charger on or before their last working day."),
],
"Expense_Policy.pdf": [
 ("Reimbursement Limits", "Business expenses are reimbursed up to INR 25,000 per employee per month. Claims above this limit require approval from the department head."),
 ("Meals During Business Travel", "Meals during business travel are reimbursed up to INR 1,500 per day."),
 ("Hotel Accommodation", "Hotel stays are reimbursed up to INR 6,000 per night in metro cities and INR 4,000 per night in other cities."),
 ("Submitting a Claim", "Claims must be submitted with receipts within 30 days of the expense. Approved claims are paid with the next payroll cycle."),
 ("Non-Reimbursable Expenses", "Alcohol, traffic fines and personal entertainment are not reimbursable."),
],
}

out = Path(__file__).resolve().parent.parent / "documents"
out.mkdir(exist_ok=True)
s = getSampleStyleSheet()
for name, sections in POLICIES.items():
    story = [Paragraph(name[:-4].replace("_", " "), s["Title"]),
             Paragraph("Acme Technologies Pvt. Ltd. (fictional company). Effective 1 January 2026.", s["Italic"])]
    for n, (heading, body) in enumerate(sections, 1):
        story += [Paragraph(f"{n}. {heading}", s["Heading2"]), Paragraph(body, s["BodyText"])]
    SimpleDocTemplate(str(out / name)).build(story)
    print("created", out / name)

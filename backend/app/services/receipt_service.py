from zoneinfo import ZoneInfo

from fpdf import FPDF

from app.models import Bill

IST = ZoneInfo("Asia/Kolkata")


def _money(value) -> str:
    return f"Rs. {value:,.2f}"


def build_receipt_pdf(bill: Bill) -> bytes:
    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, "NEXUS INVENTORY", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 7, "Purchase Receipt", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(6)

    purchase_date = bill.created_at.astimezone(IST).strftime("%d-%m-%Y %H:%M")
    details = [
        ("Invoice No", bill.invoice_number),
        ("Customer ID", str(bill.customer_id)),
        ("Customer Name", bill.customer_name),
        ("Purchase Date", purchase_date),
        ("Payment Status", bill.payment_status.upper()),
    ]
    for label, value in details:
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(45, 7, label)
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(0, 7, value, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    # Table header
    widths = [75, 20, 35, 35]
    pdf.set_font("Helvetica", "B", 10)
    for w, title in zip(widths, ["Product", "Qty", "Unit Price", "Line Total"]):
        pdf.cell(w, 8, title, border=1, align="C")
    pdf.ln()

    # Rows (bill_items ka snapshot: purchase ke time ka naam aur price)
    pdf.set_font("Helvetica", "", 10)
    for it in bill.items:
        pdf.cell(widths[0], 8, f"{it.product_name} ({it.sku})"[:38], border=1)
        pdf.cell(widths[1], 8, str(it.quantity), border=1, align="C")
        pdf.cell(widths[2], 8, _money(it.unit_price), border=1, align="R")
        pdf.cell(widths[3], 8, _money(it.line_total), border=1, align="R")
        pdf.ln()
    pdf.ln(4)

    # Totals
    totals = [
        ("Subtotal", bill.subtotal),
        ("Discount", -bill.discount_amount),
        ("Tax (GST)", bill.tax_amount),
    ]
    for label, value in totals:
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(130, 7, label, align="R")
        pdf.cell(40, 7, _money(value), align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(130, 9, "TOTAL", align="R")
    pdf.cell(40, 9, _money(bill.total), align="R", new_x="LMARGIN", new_y="NEXT")

    method = bill.payments[0].method.upper() if bill.payments else "-"
    pdf.ln(4)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 7, f"Payment Method: {method}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)
    pdf.set_font("Helvetica", "I", 9)
    pdf.cell(0, 6, "Thank you for your purchase.", align="C")

    return bytes(pdf.output())

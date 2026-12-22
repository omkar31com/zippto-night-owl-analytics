from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    HRFlowable,
)
from pypdf import PdfReader


OUTPUT_DIR = Path("reports/m6")
OUTPUT_FILE = OUTPUT_DIR / "cfo_memo.pdf"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FONT_REGULAR = Path("C:/Windows/Fonts/arial.ttf")
FONT_BOLD = Path("C:/Windows/Fonts/arialbd.ttf")

if not FONT_REGULAR.exists() or not FONT_BOLD.exists():
    raise FileNotFoundError("Arial fonts were not found in C:/Windows/Fonts.")

pdfmetrics.registerFont(TTFont("ArialCustom", str(FONT_REGULAR)))
pdfmetrics.registerFont(TTFont("ArialCustom-Bold", str(FONT_BOLD)))

PAGE_WIDTH, PAGE_HEIGHT = A4

doc = SimpleDocTemplate(
    str(OUTPUT_FILE),
    pagesize=A4,
    rightMargin=17 * mm,
    leftMargin=17 * mm,
    topMargin=14 * mm,
    bottomMargin=13 * mm,
    title="Zippto CFO Executive Memo",
    author="Zippto Night Owl Analytics",
)

styles = getSampleStyleSheet()

styles.add(ParagraphStyle(
    name="MemoTitle",
    fontName="ArialCustom-Bold",
    fontSize=17,
    leading=20,
    alignment=TA_LEFT,
    textColor=colors.HexColor("#14243A"),
    spaceAfter=3,
))

styles.add(ParagraphStyle(
    name="Meta",
    fontName="ArialCustom",
    fontSize=8.5,
    leading=11,
    textColor=colors.HexColor("#43546A"),
    spaceAfter=2,
))

styles.add(ParagraphStyle(
    name="Section",
    fontName="ArialCustom-Bold",
    fontSize=10,
    leading=12,
    textColor=colors.HexColor("#14243A"),
    spaceBefore=5,
    spaceAfter=3,
))

styles.add(ParagraphStyle(
    name="BodyCustom",
    fontName="ArialCustom",
    fontSize=8.4,
    leading=11,
    alignment=TA_LEFT,
    textColor=colors.HexColor("#263445"),
    spaceAfter=3,
))

styles.add(ParagraphStyle(
    name="BulletCustom",
    fontName="ArialCustom",
    fontSize=8.2,
    leading=10.4,
    leftIndent=11,
    firstLineIndent=-8,
    textColor=colors.HexColor("#263445"),
    spaceAfter=2,
))

styles.add(ParagraphStyle(
    name="FinalDecision",
    fontName="ArialCustom-Bold",
    fontSize=9,
    leading=12,
    textColor=colors.HexColor("#14243A"),
    borderColor=colors.HexColor("#AAB8C8"),
    borderWidth=0.7,
    borderPadding=6,
    spaceBefore=3,
))

story = []

story.append(Paragraph("ZIPPTO — CFO EXECUTIVE MEMO", styles["MemoTitle"]))
story.append(Paragraph(
    "<b>Subject:</b> Midnight-to-4 AM Delivery Expansion",
    styles["Meta"],
))
story.append(Paragraph(
    "<b>Decision:</b> CONDITIONAL PIVOT",
    styles["Meta"],
))
story.append(Paragraph(
    "<b>Analysis period:</b> 28 September – 23 November 2026",
    styles["Meta"],
))
story.append(Spacer(1, 3))
story.append(HRFlowable(
    width="100%",
    thickness=1,
    color=colors.HexColor("#AAB8C8"),
))

story.append(Paragraph("EXECUTIVE DECISION", styles["Section"]))
story.append(Paragraph(
    "Do not expand the current night-delivery model across all stores. "
    "Continue through a controlled, city-level operational pivot. Night "
    "demand exists, but the current operating model is loss-making. Free "
    "delivery increases order frequency without improving contribution "
    "margin per assigned customer.",
    styles["BodyCustom"],
))

story.append(Paragraph("THREE PIECES OF EVIDENCE", styles["Section"]))

story.append(Paragraph(
    "<b>1. Night operations are loss-making.</b> Zippto recorded 29,343 "
    "post-launch night orders. Night contribution margin was "
    "<b>-₹6,68,313</b>, equivalent to <b>-₹22.78 per order</b>, after rider "
    "costs, packaging and fixed night-store overhead. Daytime orders "
    "(04:00–23:59 IST) generated approximately ₹97.17 contribution "
    "margin per order.",
    styles["BodyCustom"],
))

story.append(Paragraph(
    "<b>2. Free delivery increases frequency, not profitability.</b> "
    "The free-delivery group generated 3.17% more orders per assigned "
    "customer than control. However, its unadjusted contribution margin "
    "was ₹7.47 lower per assigned customer. The adjusted model estimated "
    "a negative impact of ₹10.06 per assigned customer, statistically "
    "significant at the 5% level.",
    styles["BodyCustom"],
))

story.append(Paragraph(
    "<b>3. Night demand has operational value, but economics vary.</b> "
    "Night orders represented 16.89% of post-launch delivered orders. "
    "Night on-time delivery was 80.31%, compared with 66.58% during the "
    "day. However, city-level night economics differ, making a uniform "
    "expansion decision inappropriate.",
    styles["BodyCustom"],
))

story.append(Paragraph("RECOMMENDED ACTIONS", styles["Section"]))

actions = [
    "Pause expansion of the existing free-delivery night model.",
    "Pilot revised night operations in selected locations and time windows.",
    "Test minimum basket values, delivery-fee structures and targeted promotions.",
    "Track contribution margin per order, per assigned customer, repeat behaviour and on-time delivery.",
    "Reassess expansion only after sustained positive contribution margin, including fixed night overhead.",
]

for action in actions:
    story.append(Paragraph(f"• {action}", styles["BulletCustom"]))

story.append(Paragraph("KEY RISKS AND LIMITATIONS", styles["Section"]))

risks = [
    "Pre-launch conversion rates showed a statistically significant baseline imbalance. Adjusted results account for pre-launch conversion and city, but cannot eliminate every possible source of confounding.",
    "Early customer behaviour may include novelty effects.",
    "Fixed night-store overhead continues even when a store receives no night orders.",
    "Results describe the observed launch period and should not automatically be treated as long-term forecasts.",
]

for risk in risks:
    story.append(Paragraph(f"• {risk}", styles["BulletCustom"]))

story.append(Spacer(1, 3))
story.append(Paragraph(
    "<b>FINAL RECOMMENDATION — CONDITIONAL PIVOT</b><br/>"
    "Preserve the opportunity to serve night customers, but redesign "
    "the economics before scaling.",
    styles["FinalDecision"],
))


def draw_page(canvas, document):
    canvas.saveState()
    canvas.setFont("ArialCustom", 7)
    canvas.setFillColor(colors.HexColor("#66758A"))

    # Correct English brand spelling in the footer.
    canvas.drawString(
        17 * mm,
        7 * mm,
        "ZIPPTO | NIGHT OWL ANALYTICS",
    )

    canvas.drawRightString(
        PAGE_WIDTH - 17 * mm,
        7 * mm,
        "CONFIDENTIAL — EXECUTIVE REVIEW",
    )
    canvas.restoreState()


doc.build(story, onFirstPage=draw_page)

reader = PdfReader(str(OUTPUT_FILE))
page_count = len(reader.pages)

print(f"PDF created: {OUTPUT_FILE}")
print(f"Page count: {page_count}")

if page_count != 1:
    OUTPUT_FILE.unlink(missing_ok=True)
    raise RuntimeError(
        f"M6 requires exactly one page, but generated {page_count} pages. "
        "The PDF was removed."
    )

extracted_text = reader.pages[0].extract_text()

if "ZIPPTO | NIGHT OWL ANALYTICS" not in extracted_text:
    raise RuntimeError("Footer branding validation failed.")

if "FINAL RECOMMENDATION" not in extracted_text:
    raise RuntimeError("Final recommendation is missing from the PDF.")

print("Footer branding validation: PASSED")
print("Final recommendation validation: PASSED")
print("M6 PDF validation: PASSED — exactly one page.")

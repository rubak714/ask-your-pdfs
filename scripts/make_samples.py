"""Create the fictional sample PDFs in samples/. Needs the dev extra (reportlab)."""

import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

OUT = Path(__file__).parent.parent / "samples"

HANDBOOK = [
    (
        "Working hours",
        [
            "Harbour & Pine is a fictional furniture maker with 42 employees. This handbook applies to "
            "everyone on a permanent or fixed-term contract.",
            "The standard week is 38 hours. Core time is 10:00 to 15:00, Monday to Thursday. Outside "
            "core time you choose when you work, as long as you agree it with your team.",
            "Overtime must be approved in advance by your team lead. Approved overtime is returned as "
            "time off within three months. It is paid out only when you leave the company.",
        ],
    ),
    (
        "Annual leave",
        [
            "Full-time employees receive 29 days of paid leave per calendar year. Part-time employees "
            "receive a share in proportion to their working days.",
            "Ask for leave of more than five days at least four weeks ahead. Shorter leave needs one "
            "week of notice.",
            "Up to six unused days move into the next year. They expire on 31 March. Days you could "
            "not take because of illness or parental leave do not expire.",
        ],
    ),
    (
        "Sickness",
        [
            "Tell your team lead before 09:30 on the first day you are ill. A phone call or a message "
            "is enough. You do not need to say what is wrong.",
            "A doctor's certificate is needed from the fourth calendar day of illness.",
            "If you fall ill during a holiday, the days covered by a certificate are given back to "
            "your leave balance.",
        ],
    ),
    (
        "Remote work",
        [
            "Office staff may work from home up to three days a week. Workshop staff may do so for "
            "planning and training days.",
            "Working from another country is possible for at most 20 days a year and only inside the "
            "European Union. Request it from the people team six weeks before you travel.",
            "The company pays a single amount of 350 euros towards a desk, chair or screen at home. "
            "Keep the receipt and claim it within 60 days of the purchase.",
        ],
    ),
    (
        "Travel and expenses",
        [
            "Take the train for any trip under five hours. Flights need approval from a director.",
            "Hotels are covered up to 130 euros a night, or 170 euros in capital cities. Meals are "
            "covered at 32 euros for a full day away.",
            "Submit expenses by the 10th of the following month. Claims under 25 euros do not need a "
            "receipt, but do need a short note.",
        ],
    ),
    (
        "Leaving the company",
        [
            "During the six-month probation period, either side can end the contract with two weeks "
            "of notice. After probation the notice period is two months to the end of a month.",
            "Return your laptop, keys and access card on your last working day. Your email account is "
            "closed the same evening and deleted after 90 days.",
        ],
    ),
]

MANUAL = [
    (
        "Before first use",
        [
            "This manual describes the Tidewell D6, a fictional dishwasher.",
            "Set the water hardness first. Hold the Program button for five seconds until H appears, "
            "then press Start to step from 1 (soft) to 6 (hard). The factory setting is 3.",
            "Fill the salt container with 1.2 kg of dishwasher salt. Add one litre of water the first "
            "time only.",
        ],
    ),
    (
        "Programs",
        [
            "Eco 50: 3 hours 25 minutes, 9.5 litres, 0.74 kWh. Use it for normal daily loads.",
            "Intensive 70: 2 hours 10 minutes, 14 litres, 1.35 kWh. Use it for pots and baked-on food.",
            "Glass 40: 1 hour 35 minutes, 11 litres, 0.62 kWh. Use it for delicate glasses.",
            "Quick 45: 29 minutes, 10 litres, 0.55 kWh. Use it for lightly soiled dishes. This program "
            "does not dry.",
        ],
    ),
    (
        "Care",
        [
            "Clean the filter once a month. Turn it to the left, lift it out and rinse it under warm "
            "water. Never run the machine without the filter.",
            "Every three months, run Intensive 70 empty with a machine cleaner to remove grease and "
            "limescale.",
            "Take the spray arms off twice a year and clear the holes with a wooden toothpick.",
        ],
    ),
    (
        "Error codes",
        [
            "E15: water in the base tray. The leak protection has closed the inlet. Turn off the tap, "
            "unplug the machine and call service.",
            "E18: not enough water. Check that the tap is open and the inlet hose is not bent.",
            "E24: water does not drain. Clean the filter, then check the drain hose for a blockage.",
            "E31: the water does not get hot. The heater needs to be replaced by a technician.",
        ],
    ),
    (
        "Warranty and service",
        [
            "The warranty covers parts and labour for 36 months from the date of purchase. The motor "
            "is covered for ten years.",
            "The warranty does not cover glass damage, limescale or commercial use.",
            "Spare parts are available for 12 years after the model is discontinued.",
        ],
    ),
]

LETTER = [
    "Lindenhof Property Management (fictional)",
    "",
    "14 March 2025",
    "",
    "Notice to all tenants, Lindenhof 8",
    "",
    "Dear tenants,",
    "",
    "The lift will be out of service from 7 April to 25 April",
    "while the control system is replaced.",
    "",
    "The boiler inspection takes place on 2 April between",
    "08:00 and 12:00. Please give the engineer access to",
    "your flat. If you cannot be there, leave a key with",
    "the caretaker, Mr Okafor, in room 0.03.",
    "",
    "From 1 May the monthly advance payment for heating",
    "rises from 85 euros to 97 euros.",
    "",
    "The bicycle cellar must be cleared by 30 April.",
    "Bicycles without a name tag will be donated.",
    "",
    "Kind regards",
    "Lindenhof Property Management",
]


def make_document(name: str, title: str, sections: list[tuple[str, list[str]]]) -> None:
    styles = getSampleStyleSheet()
    body = styles["BodyText"]
    body.fontSize, body.leading, body.spaceAfter = 12, 18, 10

    def footer(page, doc):
        page.setFont("Helvetica", 9)
        page.drawCentredString(A4[0] / 2, 1.2 * cm, f"{title}, page {doc.page}")

    story = []
    for heading, paragraphs in sections:
        if story:
            story.append(PageBreak())
        story += [Paragraph(heading, styles["Heading1"]), Spacer(1, 8)]
        story += [Paragraph(p.replace("&", "&amp;"), body) for p in paragraphs]
    doc = SimpleDocTemplate(str(OUT / name), pagesize=A4, title=title, invariant=1)
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


def make_scan(name: str) -> None:
    """A page that is only a picture: slightly rotated, grey and blurred, like a phone scan."""
    page = Image.new("L", (1240, 1754), 247)
    draw = ImageDraw.Draw(page)
    font = ImageFont.load_default(size=34)
    for n, line in enumerate(LETTER):
        draw.text((140, 160 + n * 54), line, font=font, fill=45)
    page = page.rotate(0.7, fillcolor=247, resample=Image.Resampling.BICUBIC)
    page = page.filter(ImageFilter.GaussianBlur(0.8))
    buffer = io.BytesIO()
    page.save(buffer, "JPEG", quality=70)
    buffer.seek(0)
    pdf = canvas.Canvas(str(OUT / name), pagesize=A4, invariant=1)
    pdf.drawImage(ImageReader(buffer), 0, 0, *A4)
    pdf.save()


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    make_document("employee-handbook.pdf", "Employee handbook", HANDBOOK)
    make_document("dishwasher-manual.pdf", "Tidewell D6 manual", MANUAL)
    make_scan("tenant-notice-scan.pdf")

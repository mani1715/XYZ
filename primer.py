"""One-page background handout for the AIML-A02 project."""

from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit

ink = "#172039"
muted = "#465874"
violet = "#5140ce"
teal = "#086c60"
c = Canvas("CTG-primer.pdf", pagesize=(595, 842))
c.setTitle("Fetal Health Risk Assessment | Reading CTG features")


def box(x, y, w, h, color):
    c.setFillColor(HexColor(color))
    c.roundRect(x, y, w, h, 10, fill=1, stroke=0)


def text(x, y, content, size=11, color=ink, bold=False, width=500):
    font = "Helvetica-Bold" if bold else "Helvetica"
    c.setFillColor(HexColor(color))
    c.setFont(font, size)
    for line in simpleSplit(content, font, size, width):
        c.drawString(x, y, line)
        y -= size * 1.42
    return y


box(0, 680, 595, 180, ink)
text(
    40,
    800,
    "FETAL HEALTH RISK ASSESSMENT     /     AIML-A02                  FOUNDATIONS     /     01",
    10,
    "#b4dcd9",
    True,
)
text(40, 755, "Reading CTG features", 29, "#ffffff", True)
text(
    40,
    723,
    "Cardiotocography records fetal heart rate and uterine activity over time. The model uses summary measurements from a segment of the trace.",
    12,
    "#e0e6f7",
)
text(40, 646, "01   What the numbers describe", 17, ink, True)
for i, (title, desc) in enumerate(
    [
        (
            "Baseline",
            "The underlying fetal heart rate, expressed in beats per minute. LB is the baseline value in this dataset.",
        ),
        (
            "Events",
            "AC counts accelerations. DL, DS and DP summarize types of decelerations. UC and FM describe contractions and movement. All six are rates per second.",
        ),
        (
            "Variability",
            "Short- and long-term measures summarize fluctuations. ASTV and ALTV record percentages of time flagged as abnormal by the source analysis.",
        ),
        (
            "Histogram",
            "Width, peaks and measures of center or spread describe the distribution of heart rate values. They cannot recover the order of events.",
        ),
    ]
):
    yy = 610 - i * 62
    text(40, yy, title, 12, violet, True)
    text(158, yy, desc, 11, muted, width=392)
box(38, 242, 519, 125, "#eef0fb")
text(54, 342, "02   What the labels mean", 15, violet, True)
text(
    54,
    318,
    "The UCI data contain expert labels for individual segments. NSP codes 1, 2 and 3 correspond to Normal, Suspect and Pathological. A prediction estimates this label. It cannot establish a diagnosis, a future outcome or a need for treatment.",
    11,
    ink,
    width=477,
)
text(40, 209, "03   Why the original trace matters", 17, ink, True)
text(
    40,
    183,
    "The FIGO intrapartum framework considers the trace over time, including baseline, variability and decelerations. Its categories are normal, suspicious and pathological. Similar names do not make a UCI prediction a FIGO classification. Timing, signal quality and clinical context require independent assessment.",
    11,
    muted,
    width=505,
)
text(
    40,
    101,
    "Use public examples or simulated values only. This prototype must not guide care.",
    11,
    teal,
    True,
)
for yy, line, url in [
    (
        66,
        "Campos and Bernardes  /  UCI Cardiotocography, 2000  /  doi.org/10.24432/C51S4N",
        "https://doi.org/10.24432/C51S4N",
    ),
    (
        46,
        "Ayres-de-Campos et al.  /  FIGO intrapartum CTG, 2015  /  doi.org/10.1016/j.ijgo.2015.06.020",
        "https://doi.org/10.1016/j.ijgo.2015.06.020",
    ),
]:
    text(40, yy, line, 9, muted)
    c.linkURL(url, (40, yy - 3, 545, yy + 10), relative=0)
c.save()

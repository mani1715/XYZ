"""Printable Fetal Health Risk Assessment research summaries. Inputs are validated by the API."""

from datetime import datetime, timezone
from io import BytesIO
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor

INK = "#172039"
GRAY = "#586680"
VIOLET = "#5646de"
BG = "#f5f6fb"
ROSE = "#bd3659"
TONES = ["#08745e", "#985602", ROSE]
COLORS = ["#13aa8a", "#e9a02d", "#e75d78"]


def render(r, names, keys, labels, case, patient):
    stream = BytesIO()
    c = Canvas(stream, pagesize=(595, 842))
    c.setTitle("Fetal Health Risk Assessment | CTG assessment | " + case)
    c.setAuthor("Fetal Health Risk Assessment")
    stack = "lime" in r
    model = "Stack v2" if stack else "CatBoost v1"
    generated = datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M UTC")

    def text(x, y, s, size=10, color=INK, bold=False, right=False):
        c.setFillColor(HexColor(color))
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        (c.drawRightString if right else c.drawString)(x, y, str(s))

    def rect(x, y, w, h, color, radius=0):
        c.setFillColor(HexColor(color))
        c.roundRect(x, y, w, h, radius, stroke=0, fill=1)

    def frame(page, title):
        rect(0, 835, 595, 7, VIOLET)
        rect(34, 778, 27, 27, VIOLET, 8)
        c.setStrokeColor(HexColor("#ffffff"))
        c.setLineWidth(1.7)
        c.setLineJoin(1)
        c.lines(
            [
                (36, 791, 42, 791),
                (42, 791, 45, 797),
                (45, 797, 50, 785),
                (50, 785, 53, 791),
                (53, 791, 59, 791),
            ]
        )
        text(69, 785, "Fetal Health Risk Assessment", 14, INK, True)
        text(561, 795, case + "   /   " + model, 10, VIOLET, True, True)
        text(561, 780, generated, 9, GRAY, right=True)
        text(34, 742, title, 21, INK, True)
        text(561, 743, patient or "Research workspace", 10, GRAY, right=True)
        rect(34, 61, 527, 1, "#dee3f0")
        text(34, 40, "Research use only. Not for diagnosis or patient care.", 9, GRAY, True)
        text(561, 40, f"AIML-A02     /     {page} of 2", 9, GRAY, right=True)

    frame(1, "CTG assessment")
    rect(34, 649, 527, 75, BG, 10)
    pred = r["prediction"]
    for x, title, value, color in [
        (49, "Predicted class", labels[pred], TONES[pred]),
        (227, "Confidence", f"{r['confidence']:.1%}", INK),
        (380, "Experimental index", f"{r['score']:.1f} / 100   ·   {r['band']}", INK),
    ]:
        text(x, 699, title, 9, GRAY)
        text(x, 672, value, 14, color, True)
    for i, (label, p) in enumerate(zip(labels, r["probabilities"])):
        x = 35 + 180 * i
        text(x, 622, label, 10, GRAY)
        text(x + 162, 622, f"{p:.1%}", 10, INK, True, True)
        rect(x, 607, 162, 5, "#eef0f6", 2)
        if p > 0:
            rect(x, 607, 162 * p, 5, COLORS[i], min(81 * p, 2))
    text(35, 588, r["review"], 10, ROSE if r["uncertain"] or r["pathologyReview"] else VIOLET, True)
    text(
        35,
        556,
        "Index = 50 × P(Suspect) + 100 × P(Pathological). The bands have no validated clinical meaning.",
        9,
        GRAY,
    )
    text(35, 572, r["recommendation"], 9, INK)
    text(560, 588, r["modelVersion"] + "   /   " + r["ruleVersion"], 8, GRAY, right=True)
    rect(34, 522, 527, 26, "#eeedfe", 4)
    for x, s in [(44, "Code"), (116, "CTG feature"), (399, "Input"), (550, f"SHAP / {labels[pred]} score")]:
        text(x, 531, s, 9, VIOLET, True, x > 300)
    for i, (name, key, v, e) in enumerate(zip(names, keys, r["values"], r["effects"])):
        y = 507 - i * 19.4
        if i % 2:
            rect(34, y - 6, 527, 19.4, BG)
        text(44, y, key, 9, GRAY, True)
        text(116, y, name, 9.5)
        text(399, y, f"{v:.10g}", 9.5, right=True)
        text(550, y, f"{e:+.4f}", 9.5, VIOLET if e >= 0 else ROSE, True, True)
    verdict = "flagged" if r["pathologyReview"] else "not flagged"
    if r.get("label") == 2 and not r["pathologyReview"]:
        verdict = "MISSED Pathological label"
    elif "label" in r and r["pathologyReview"] and r["label"] != 2:
        verdict = "false flag vs. dataset"
    elif r.get("label") == 2 and pred != 2:
        verdict = "caught by review only"
    text(34, 101, f"Pathological review: {verdict}  /  {r['pathologyModel']} score "
         f"{100*r['pathologyScore']:.2f} of 100  /  cutoff {100*r['pathologyCutoff']:.2f}. Not a clinical probability.",
         8.8, ROSE if r["pathologyReview"] or r.get("label") == 2 else GRAY, True)
    text(
        34,
        84,
        f"Base margin {r['base']:.4f}. SHAP values explain changes in the predicted class margin, not causality.",
        9,
        GRAY,
    )
    c.showPage()
    frame(2, "AI explanation")
    index = r["indexShap"]
    factors = index["factors"]
    chosen = index["highlights"]
    net = r["score"] - index["base"]
    relation = "above" if net > 0 else "below"
    gap = "close to" if abs(net) < 0.05 else f"{abs(net):.1f} points {relation}"
    text(34, 709, "Why the model gave this index", 14, INK, True)
    text(561, 709, "Grouped SHAP   /   " + r["band"], 10, VIOLET, True, True)
    text(34, 690, f"The index of {r['score']:.1f} is {gap} the model average of {index['base']:.1f} "
                  f"across {index['referenceCount']:,} development records.", 9.5)
    rect(34, 655, 527, 23, "#eeedfe", 4)
    for x, label in [(44, "Contributing factor"), (330, "Input"), (427, "Median"), (550, "Index points")]:
        text(x, 663, label, 9, VIOLET, True, x > 44)
    for j, idx in enumerate(chosen):
        f = factors[idx]
        y = 639 - j * 21
        if j % 2:
            rect(34, y - 6, 527, 21, BG)
        text(44, y, f["name"], 9)
        text(330, y, f["value"], 9, right=True)
        text(427, y, f["typical"], 9, GRAY, right=True)
        change = f["points"]
        direction = "Raised" if change > 0 else "Lowered"
        impact = f"{direction} by {abs(change):.1f}" if abs(change) >= 0.05 else "Under 0.05"
        text(550, y, impact, 9, ROSE if change > 0 else TONES[0], True, True)
    rest = sum(f["points"] for i, f in enumerate(factors) if i not in chosen)
    text(44, 576, "Remaining factors combined", 9, GRAY)
    text(550, 576, f"{rest:+.1f}", 9, INK, True, True)
    text(34, 554, "SHAP estimates how each input shifted this model's index. The medians provide context only.", 9, GRAY)
    text(34, 540, "Related features can share credit. These numbers do not identify medical causes or measure clinical risk.", 9, GRAY)
    text(34, 507, f"SHAP waterfall for the {labels[pred]} class", 13, INK, True)
    points = [r["base"]] + [step["end"] for step in r["steps"]]
    low = min(points)
    scale = 223 / max(max(points) - low, 1e-10)
    text(34, 488, "Indigo raises the raw class score. Rose lowers it.", 9, GRAY)
    text(561, 488, f"Base {points[0]:.3f}    /    Final {points[-1]:.3f}", 9, VIOLET, True, True)
    for i, step in enumerate(r["steps"]):
        y = 465 - i * 18
        a, b = step["start"], step["end"]
        text(34, y, step["name"], 9.5)
        rect(233, y - 2, 223, 10, BG, 2)
        color = VIOLET if b >= a else ROSE
        if a != b:
            rect(233 + (min(a, b) - low) * scale, y - 2, max(0.4, abs(a - b) * scale), 10, color)
        text(555, y, f"{b-a:+.3f}", 9.5, color, True, True)
    if not stack:
        text(34, 301, "Reading the two SHAP explanations", 13, INK, True)
        text(34, 279, "The top table estimates effects on the 0-100 index. Each development record provides a starting point.", 9.5, GRAY)
        text(34, 262, "The model replaces inputs in a random order and its reverse. Histogram width and endpoints move together.", 9.5, GRAY)
        text(34, 235, "The waterfall explains a different output. It shows the seven largest changes to the predicted class score", 9.5, GRAY)
        text(34, 218, "before temperature scaling, then combines the rest. All three scaled scores determine the probabilities.", 9.5, GRAY)
        rect(34, 103, 527, 89, "#efefff", 8)
        text(48, 168, "Independent review", 11, VIOLET, True)
        text(48, 145, r["recommendation"], 9.5, INK)
        text(48, 122, "UCI labels cannot establish a FIGO trace category. This model uses summary features only.", 9.5, GRAY)
    else:
        text(34, 301, "Local probability approximation (LIME)", 13, INK, True)
        text(34, 281, f"Weighted R-squared {r['fidelity']:.3f}. A low value means the approximation is less reliable.", 9.5, GRAY)
        for i, term in enumerate(r["lime"][:6]):
            y = 255 - i * 20
            idx, w = term["index"], term["weight"]
            if i % 2 == 0:
                rect(34, y - 6, 527, 20, BG)
            text(44, y, keys[idx], 9, GRAY, True)
            text(114, y, names[idx], 9.5)
            text(550, y, f"{w:+.4f}", 9.5, VIOLET if w >= 0 else ROSE, True, True)
        rect(34, 76, 527, 58, "#efefff", 8)
        text(48, 113, "Interpreting the three outputs", 10, VIOLET, True)
        text(48, 93, "Index points, raw class scores and local probability weights use different units. Their rankings may differ.", 9, GRAY)
    top = r["pathologyShap"]["factors"][0]
    text(34, 65, f"Separate review score  /  Largest SHAP effect: {top['name']} ({top['value']}) "
         f"{top['points']:+.2f} points.", 8.6, GRAY)
    c.save()
    stream.seek(0)
    return stream

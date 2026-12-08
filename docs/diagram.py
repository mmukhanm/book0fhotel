"""Builds the architecture diagram: architecture.drawio (editable) and architecture.png."""
from pathlib import Path
from xml.sax.saxutils import quoteattr

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).parent
# id, label, x, y, w, h, fill  (canvas 1200 x 800, y grows downwards)
ZONES = [
    ("vpc", "VPC hotel-prod-net", 20, 110, 850, 670, "#f4f7fb"),
    ("pub", "public-subnet 10.10.0.0/24 (zone a)", 50, 145, 790, 110, "#e3f0e3"),
    ("priv", "private subnets: a 10.10.1.0/24, d 10.10.2.0/24, e 10.10.3.0/24 (no public IPs)",
     50, 280, 790, 480, "#fdf1e0"),
    ("k8s", "Managed Kubernetes (nodes: sa-k8s-nodes, SG: from ALB only)", 75, 315, 740, 270,
     "#ffffff"),
]
BOXES = [
    ("user", "Users\nHTTPS 443", 360, 15, 150, 55, "#ffffff"),
    ("alb", "Application Load Balancer\nTLS: Certificate Manager\nSG: 80/443", 305, 170, 260, 75,
     "#cfe8cf"),
    ("nat", "NAT gateway", 650, 180, 150, 50, "#cfe8cf"),
    ("auth", "auth-service\n2-5 pods (HPA 60%)", 100, 365, 190, 70, "#d6e4ff"),
    ("core", "core-api-service\n2-5 pods (HPA 60%)", 345, 365, 200, 70, "#d6e4ff"),
    ("worker", "worker-service\n2 pods", 600, 365, 190, 70, "#d6e4ff"),
    ("fb", "Fluent Bit (DaemonSet)\nlogs to Monium", 345, 500, 200, 50, "#eeeeee"),
    ("pg", "Managed PostgreSQL (HA)\nmaster (a) + replica (d)\nSG: 6432 from K8s and Functions",
     240, 640, 300, 85, "#ffe2b8"),
    ("fn", "Cloud Function\ntranslate-review\nsa-functions", 920, 520, 220, 75, "#ecd9ff"),
    ("tr", "Translate API", 920, 660, 220, 55, "#ecd9ff"),
    ("raw", "Object Storage\nraw-uploads (private)", 920, 300, 220, 60, "#fff3b0"),
    ("proc", "Object Storage\nprocessed-data (private)", 920, 400, 220, 60, "#fff3b0"),
    ("obs", "Monitoring + Monium logs", 920, 190, 220, 55, "#eeeeee"),
    ("ci", "GitHub Actions (sa-ci)\nContainer Registry, Lockbox", 920, 90, 220, 60, "#eeeeee"),
]
EDGES = [("user", "alb"), ("alb", "auth"), ("alb", "core"), ("core", "auth"), ("core", "worker"),
         ("auth", "pg"), ("core", "pg"), ("worker", "pg"), ("core", "raw"), ("worker", "proc"),
         ("raw", "fn"), ("fn", "tr"), ("fn", "pg")]


def drawio() -> str:
    cells = ['<mxCell id="0"/><mxCell id="1" parent="0"/>']
    for kind, items in (("zone", ZONES), ("box", BOXES)):
        for i, label, x, y, w, h, fill in items:
            style = f"rounded=1;whiteSpace=wrap;html=1;fillColor={fill};strokeColor=#555555;"
            if kind == "zone":
                style += "verticalAlign=top;fontStyle=1;"
            value = quoteattr(label.replace("\n", "<br>"))
            cells.append(f'<mxCell id="{i}" value={value} style="{style}" vertex="1" parent="1">'
                         f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/>'
                         "</mxCell>")
    for n, (a, b) in enumerate(EDGES):
        cells.append(f'<mxCell id="e{n}" style="endArrow=classic;html=1;" edge="1" parent="1" '
                     f'source="{a}" target="{b}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    return ('<mxfile><diagram name="architecture"><mxGraphModel pageWidth="1200" pageHeight="800">'
            f'<root>{"".join(cells)}</root></mxGraphModel></diagram></mxfile>')


def png(target: Path) -> None:
    fig, ax = plt.subplots(figsize=(12, 8), dpi=170)
    ax.set_xlim(0, 1170)
    ax.set_ylim(800, 0)
    ax.axis("off")
    rects = {}
    for i, label, x, y, w, h, fill in ZONES + BOXES:
        zone = any(z[0] == i for z in ZONES)
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=8",
                                    facecolor=fill, edgecolor="#555555",
                                    zorder=1 if zone else 3))
        if zone:
            ax.text(x + 12, y + 17, label, fontsize=9, fontweight="bold", va="center", zorder=2)
        else:
            ax.text(x + w / 2, y + h / 2, label, fontsize=8.5, ha="center", va="center", zorder=4)
            rects[i] = (x + w / 2, y + h / 2, w / 2, h / 2)

    def border(a, b):  # point where the line from a to b leaves box a
        cx, cy, hw, hh = a
        dx, dy = b[0] - cx, b[1] - cy
        k = min(hw / abs(dx) if dx else 9e9, hh / abs(dy) if dy else 9e9)
        return cx + dx * k, cy + dy * k

    for a, b in EDGES:
        ax.annotate("", xy=border(rects[b], rects[a]), xytext=border(rects[a], rects[b]),
                    arrowprops=dict(arrowstyle="->", color="#444444", lw=0.9,
                                    connectionstyle="arc3,rad=0.22" if (a, b) == ("core", "raw") else "arc3"),
                    zorder=2.5)
    fig.savefig(target, bbox_inches="tight")


(HERE / "architecture.drawio").write_text(drawio(), encoding="utf-8")
png(HERE / "architecture.png")

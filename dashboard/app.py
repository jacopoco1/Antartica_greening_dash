"""Antarctic Greening - dashboard Streamlit.

Legge solo file statici in data/ (CSV esportati da Google Earth Engine e immagini
delle mappe): la dashboard non si collega a GEE.
Avvio:  streamlit run app.py
"""
from pathlib import Path
import json
import time

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from PIL import Image
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

# ---------------------------------------------------------------- impostazioni
DATA = Path(__file__).parent / "data"
MAPS = DATA / "maps"
SITES = ["Fildes", "Robert", "Ryder"]
RELIABLE_PCT = 30          # anni con almeno il 30% di roccia osservata = affidabili
EXPORT_DATE = "23 dicembre 2026"   # data dell'export dei CSV da GEE (da aggiornare)

INK, MUTED, BORDER = "#0F1E2A", "#4A5C68", "#DCE3E8"
GREY, GREEN, LIGHT, RED = "#9AA9B4", "#2E7D32", "#7CB342", "#C62828"
PALE = "#C9D3DA"
FONT = "Inter, system-ui, sans-serif"

st.set_page_config(page_title="Antarctic Greening", layout="wide")

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;700&display=swap');
    html, body, [class*="css"], .stMarkdown, .stMetric { font-family: Inter, system-ui, sans-serif; }
    h1, h2, h3 { font-family: 'Space Grotesk', sans-serif !important; color: #0F1E2A; }
    h1 { font-size: 2.6rem !important; margin-bottom: 0 !important; }
    .block-container { max-width: 1320px; padding-top: 3.5rem; }
    .eyebrow { font-size: 0.8rem; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: #4A5C68; }
    .lead { font-size: 1.05rem; color: #3B4D59; max-width: 680px; }
    .note { font-size: 0.82rem; color: #4A5C68; }
    [data-testid="stMetricValue"] { font-family: 'Space Grotesk', sans-serif; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------- dati
@st.cache_data
def load_data():
    change = pd.read_csv(DATA / "change_stats.csv")
    period = pd.read_csv(DATA / "period_stats.csv")
    annual = pd.read_csv(DATA / "annual_stats.csv")
    pos = json.loads((MAPS / "penisola_pos.json").read_text())
    return change, period, annual, pos


change, period, annual, POS = load_data()


def it(v, d=0):
    """Numero in formato italiano (1.234,5)."""
    s = f"{v:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def ha(v):
    return it(v, 1 if abs(v) < 20 else 0) + " ha"


# ---------------------------------------------------------------- intestazione
left, right = st.columns([3, 2], vertical_alignment="bottom")
with left:
    st.markdown('<div class="eyebrow">Penisola Antartica · Landsat 2005-2025</div>', unsafe_allow_html=True)
    st.title("Antarctic Greening")
    st.markdown(
        '<div class="lead">Area vegetata a Fildes, Robert e Ryder nei periodi 2005-2015 e 2016-2025, '
        "misurata sui pixel osservati in entrambi i periodi.</div>",
        unsafe_allow_html=True,
    )
with right:
    site = st.segmented_control("Sito", ["Tutti"] + SITES, default="Tutti", key="site") or "Tutti"

sel = change if site == "Tutti" else change[change.site == site]
p1 = sel.green_P1_common_ha.sum()
p2 = sel.green_P2_common_ha.sum()
new = sel.area_new_ha.sum()
lost = sel.area_lost_ha.sum()
common = sel.area_common_ha.sum()

# ---------------------------------------------------------------- indicatori
k1, k2, k3, k4 = st.columns(4)
with k1, st.container(border=True):
    st.metric("Verde 2005-2015", ha(p1), help="Sull'area osservata in entrambi i periodi")
with k2, st.container(border=True):
    if site == "Ryder":
        st.metric("Verde 2016-2025", ha(p2), help="Base di partenza troppo piccola per una percentuale")
    else:
        st.metric("Verde 2016-2025", ha(p2), delta=f"+{it((p2 - p1) / p1 * 100, 1)}% rispetto al 2005-2015")
with k3, st.container(border=True):
    st.metric("Verde nuovo", "+" + ha(new))
    st.markdown(f'<div class="note">verde perso: {ha(lost)}</div>', unsafe_allow_html=True)
with k4, st.container(border=True):
    st.metric("Variazione netta", "+" + ha(new - lost), help=f"Su {ha(common)} osservati in entrambi i periodi")


# ---------------------------------------------------------------- istogramma
def bar_chart(rows, mode, highlight):
    op1 = 1.0 if highlight in ("Entrambi", "2005-2015") else 0.2
    op2 = 1.0 if highlight in ("Entrambi", "2016-2025") else 0.2
    x = list(rows.site)
    fig = go.Figure()
    if mode == "Confronto":
        fig.add_bar(name="2005-2015", x=x, y=rows.green_P1_common_ha, marker_color=GREY, opacity=op1,
                    text=[ha(v) for v in rows.green_P1_common_ha], textposition="outside",
                    hovertemplate="%{x}, 2005-2015: %{y:.1f} ha<extra></extra>")
        fig.add_bar(name="2016-2025", x=x, y=rows.green_P2_common_ha, marker_color=GREEN, opacity=op2,
                    text=[ha(v) for v in rows.green_P2_common_ha], textposition="outside",
                    hovertemplate="%{x}, 2016-2025: %{y:.1f} ha<extra></extra>")
        fig.update_layout(barmode="group")
    else:
        fig.add_bar(name="Stabile", x=x, y=rows.area_stable_ha, offsetgroup="p1", marker_color=GREEN,
                    opacity=op1, legendgroup="stab", hovertemplate="%{x}, stabile: %{y:.1f} ha<extra></extra>")
        fig.add_bar(name="Perso (solo 2005-2015)", x=x, y=rows.area_lost_ha, base=rows.area_stable_ha,
                    offsetgroup="p1", marker_color=RED, opacity=op1,
                    text=[ha(v) for v in rows.green_P1_common_ha], textposition="outside",
                    hovertemplate="%{x}, perso: %{y:.1f} ha<extra></extra>")
        fig.add_bar(name="Stabile", x=x, y=rows.area_stable_ha, offsetgroup="p2", marker_color=GREEN,
                    opacity=op2, legendgroup="stab", showlegend=False,
                    hovertemplate="%{x}, stabile: %{y:.1f} ha<extra></extra>")
        fig.add_bar(name="Nuovo (solo 2016-2025)", x=x, y=rows.area_new_ha, base=rows.area_stable_ha,
                    offsetgroup="p2", marker_color=LIGHT, opacity=op2,
                    text=[ha(v) for v in rows.green_P2_common_ha], textposition="outside",
                    hovertemplate="%{x}, nuovo: %{y:.1f} ha<extra></extra>")
        fig.update_layout(barmode="group")
    top = max(rows.green_P1_common_ha.max(), rows.green_P2_common_ha.max())
    fig.update_layout(
        height=420, margin=dict(l=10, r=10, t=10, b=10), font=dict(family=FONT, color=INK, size=13),
        plot_bgcolor="white", paper_bgcolor="white", bargap=0.35 if len(x) > 1 else 0.6, bargroupgap=0.08,
        legend=dict(orientation="h", y=-0.12, x=0),
        yaxis=dict(title="ettari", gridcolor="#EEF2F5", range=[0, top * 1.18], zeroline=False),
        xaxis=dict(tickfont=dict(size=15, family="Space Grotesk, Inter, sans-serif")),
    )
    return fig


# ---------------------------------------------------------------- mappe animate
plt.rcParams["font.family"] = "DejaVu Sans"


def fig_to_image(fig):
    fig.canvas.draw()
    img = Image.frombuffer("RGBA", fig.canvas.get_width_height(), fig.canvas.buffer_rgba()).convert("RGB")
    plt.close(fig)
    return img


def counter_box(ax, x, y, tag, value, size):
    ax.text(x, y, f"{tag}\n", fontsize=size * 0.62, color=MUTED, fontweight="bold", va="top", ha="left",
            transform=ax.transAxes, zorder=6,
            bbox=dict(boxstyle="round,pad=0.55", fc="white", ec="none", alpha=0.93))
    ax.text(x, y - 0.045, f"Verde: {value}", fontsize=size, color=GREEN, fontweight="bold", va="top",
            ha="left", transform=ax.transAxes, zorder=7)


def tag_for(t):
    return "2005-2015" if t <= 0 else ("2016-2025" if t >= 1 else "Dal 2005-2015 al 2016-2025")


@st.cache_data(show_spinner=False)
def bubble_frame(step):
    t = step / 100
    bg = np.asarray(Image.open(MAPS / "penisola.png").convert("RGB"))
    fig = plt.figure(figsize=(6, 8), dpi=110)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(bg, extent=(0, 100, 100, 0))
    ax.set_xlim(0, 100); ax.set_ylim(100, 0); ax.set_axis_off(); ax.set_aspect("auto")
    boxes = {"Fildes": (54, 4), "Robert": (3, 40), "Ryder": (3, 72)}
    anchors = {"Fildes": (54, 12), "Robert": (20, 40), "Ryder": (47, 80)}
    total = 0
    for s in SITES:
        r = change[change.site == s].iloc[0]
        v = r.green_P1_common_ha + (r.green_P2_common_ha - r.green_P1_common_ha) * t
        total += v
        px, py = POS[s]["left"], POS[s]["top"]
        ax.plot([px, anchors[s][0]], [py, anchors[s][1]], color="#3B4D59", lw=1, zorder=2)
        ax.scatter([px], [py], s=55, color=INK, edgecolors="white", linewidths=1.5, zorder=3)
        bx, by = boxes[s]
        ax.add_patch(FancyBboxPatch((bx, by), 43, 12.5, boxstyle="round,pad=0,rounding_size=1.6",
                                    fc="white", ec=BORDER, lw=1, alpha=0.96, zorder=4))
        cx, cy = bx + 8, by + 6.25
        d0 = 5 + 1.9 * np.sqrt(r.green_P1_common_ha)
        d = 5 + 1.9 * np.sqrt(v)
        ax.scatter([cx], [cy], s=d ** 2, color=GREEN, alpha=0.75, zorder=5, linewidths=0)
        ax.scatter([cx], [cy], s=d0 ** 2, facecolors="none", edgecolors=MUTED, linestyle="--",
                   linewidths=1.2, zorder=6)
        ax.text(bx + 17, by + 4.6, s, fontsize=13, fontweight="bold", color=INK, va="center", zorder=6)
        ax.text(bx + 17, by + 8.4, ha(v), fontsize=13, fontweight="bold", color=GREEN, va="center", zorder=6)
    counter_box(ax, 0.03, 0.975, tag_for(t), ha(total), 17)
    return fig_to_image(fig)


@st.cache_data(show_spinner=False)
def site_layers(site_name):
    load = lambda k: np.asarray(Image.open(MAPS / f"{site_name}_{k}.png").convert("RGBA")).astype(float) / 255
    return {k: load(k) for k in ("base", "nuovo", "perso", "stabile")}


def over(dst, src, opacity):
    a = src[..., 3:4] * opacity
    out = dst.copy()
    out[..., :3] = src[..., :3] * a + dst[..., :3] * (1 - a)
    return out


@st.cache_data(show_spinner=False)
def site_frame(site_name, step):
    t = step / 100
    L = site_layers(site_name)
    img = L["base"].copy()
    img = over(img, L["nuovo"], t)
    img = over(img, L["perso"], 1 - t)
    img = over(img, L["stabile"], 1)
    r = change[change.site == site_name].iloc[0]
    v = r.green_P1_common_ha + (r.green_P2_common_ha - r.green_P1_common_ha) * t
    fig = plt.figure(figsize=(8, 6), dpi=110)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(img[..., :3])
    ax.set_axis_off()
    counter_box(ax, 0.025, 0.965, tag_for(t), ha(v), 20)
    return fig_to_image(fig)


def map_frame(site_name, step):
    return bubble_frame(step) if site_name == "Tutti" else site_frame(site_name, step)


# ---------------------------------------------------------------- riga: istogramma + mappa
c_bar, c_map = st.columns([5, 3], gap="medium")

with c_bar, st.container(border=True):
    st.subheader("Ettari di verde per periodo")
    st.markdown('<div class="note">Area osservata in entrambi i periodi; pixel verdi in almeno il 50% '
                "delle osservazioni.</div>", unsafe_allow_html=True)
    a, b = st.columns(2)
    mode = a.segmented_control("Vista", ["Confronto", "Stabile, nuovo, perso"], default="Confronto",
                               key="mode") or "Confronto"
    highlight = b.segmented_control("Periodo", ["Entrambi", "2005-2015", "2016-2025"], default="Entrambi",
                                    key="hl") or "Entrambi"
    st.plotly_chart(bar_chart(sel, mode, highlight), width="stretch", config={"displayModeBar": False})
    if site in ("Tutti", "Ryder"):
        st.markdown('<div class="note">Ryder ha valori molto piccoli (pochi ettari) e poche osservazioni '
                    "valide: va letto con cautela.</div>", unsafe_allow_html=True)

with c_map, st.container(border=True):
    st.subheader("Mappa del verde nel tempo")
    if site == "Tutti":
        st.markdown('<div class="note">Posizione dei tre siti sulla Penisola. L\'area di ogni cerchio è '
                    "proporzionale agli ettari verdi; il cerchio tratteggiato è il 2005-2015.</div>",
                    unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="note">{site}: in verde scuro il verde stabile, in verde chiaro quello '
                    "nuovo che compare; il verde perso scompare.</div>", unsafe_allow_html=True)
    frame = st.empty()
    pc, sc = st.columns([1, 3], vertical_alignment="bottom")
    play = pc.button("Riproduci", width="stretch")
    step = sc.slider("Periodo: 2005-2015 → 2016-2025", 0, 100, 0, step=5, key=f"t_{site}")
    if play:
        for s in range(0, 101, 5):
            frame.image(map_frame(site, s), width="stretch")
            time.sleep(0.07)
    else:
        frame.image(map_frame(site, step), width="stretch")
    st.markdown('<div class="note">I valori intermedi sono interpolati tra le due misure. Nei disegni dei siti '
                "i pixel verdi sono leggermente ingranditi per renderli visibili (a Ryder di più).</div>",
                unsafe_allow_html=True)


# ---------------------------------------------------------------- riga: serie annuale + copertura
c_ann, c_cov = st.columns([5, 3], gap="medium")

with c_ann, st.container(border=True):
    ann_site = "Fildes" if site == "Tutti" else site
    st.subheader(f"Serie annuale di contesto: {ann_site}")
    st.markdown(f'<div class="note">Ettari verdi per anno. In verde gli anni con almeno il {RELIABLE_PCT}% '
                "di roccia osservata; in grigio gli anni poco osservati, dove il valore riflette la copertura "
                "e non la vegetazione.</div>", unsafe_allow_html=True)
    a_rows = annual[annual.site == ann_site].sort_values("year")
    ok = (a_rows.pct_valid >= RELIABLE_PCT) & a_rows.area_green_ha.notna()
    hover = [f"{y}: nessun pixel valido" if pd.isna(g) else f"{y}: {ha(g)}, roccia osservata {it(p)}%"
             for y, g, p in zip(a_rows.year, a_rows.area_green_ha, a_rows.pct_valid)]
    fa = go.Figure(go.Bar(x=a_rows.year, y=a_rows.area_green_ha.fillna(0),
                          marker_color=[GREEN if o else PALE for o in ok],
                          hovertext=hover, hoverinfo="text"))
    fa.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), font=dict(family=FONT, color=INK),
                     plot_bgcolor="white", paper_bgcolor="white", showlegend=False,
                     yaxis=dict(title="ettari", gridcolor="#EEF2F5"), xaxis=dict(dtick=1, tickangle=0,
                     tickformat="d", tickfont=dict(size=11)))
    st.plotly_chart(fa, width="stretch", config={"displayModeBar": False})
    if site == "Tutti":
        st.markdown('<div class="note">Seleziona un sito per vederne la serie; ora è mostrato Fildes.</div>',
                    unsafe_allow_html=True)

with c_cov, st.container(border=True):
    st.subheader("Copertura delle osservazioni")
    st.markdown('<div class="note">Roccia con almeno 3 osservazioni valide per periodo.</div>',
                unsafe_allow_html=True)
    cov_sites = SITES if site == "Tutti" else [site]
    cov = period[period.site.isin(cov_sites)]
    fc = go.Figure()
    for per, label, col in (("P1", "2005-2015", GREY), ("P2", "2016-2025", GREEN)):
        rows = cov[cov.period == per].set_index("site").reindex(cov_sites)
        fc.add_bar(name=label, y=cov_sites, x=rows.pct_rock_obs3, orientation="h", marker_color=col,
                   text=[f"{it(v)}%" for v in rows.pct_rock_obs3], textposition="outside",
                   hovertemplate="%{y}, " + label + ": %{x:.1f}%<extra></extra>")
    fc.update_layout(barmode="group", height=300, margin=dict(l=10, r=30, t=10, b=10),
                     font=dict(family=FONT, color=INK), plot_bgcolor="white", paper_bgcolor="white",
                     legend=dict(orientation="h", y=-0.2, x=0),
                     xaxis=dict(range=[0, 100], ticksuffix="%", gridcolor="#EEF2F5"),
                     yaxis=dict(autorange="reversed"))
    st.plotly_chart(fc, width="stretch", config={"displayModeBar": False})

# ---------------------------------------------------------------- metodo e limiti
with st.container(border=True):
    st.subheader("Metodo e limiti")
    st.markdown(
        """
- Scene Landsat 5, 7, 8 e 9 di gennaio-marzo; verde = NDVI maggiore di 0,2 e TCG maggiore di 0, come in Roland et al. (2024).
- Maschere: nuvole, acqua, neve (anche sottile, con un limite sul blu), quota sotto i 300 m, affioramenti rocciosi ADD v7.11 con buffer di 300 m.
- Il confronto usa solo i pixel osservati almeno 3 volte in entrambi i periodi: circa il 30% della roccia di ogni sito.
- Sugli isolotti e ad Ardley Island parte del verde può dipendere da guano e alghe delle colonie di pinguini.
- Ryder ha pochissime osservazioni valide: i suoi valori sono indicativi.
        """
    )

st.markdown(f'<div class="note">Dati elaborati con Google Earth Engine, export del {EXPORT_DATE} · '
            "Affioramenti: SCAR Antarctic Digital Database, 2025.</div>", unsafe_allow_html=True)

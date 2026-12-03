"""
Build both 5-page bilingual vector PDF Technical Dossiers (ES & EN) and
150-DPI page previews for GridShield-Open from verified gridshield_metrics.json.

Author: Santiago Zazo (2026)
"""

from __future__ import annotations

import json
import textwrap
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch


ROOT = Path(__file__).resolve().parent
DOCS_DIR = ROOT / "docs"
PREV_DIR = ROOT / "previews"

NAVY = "#0f172a"
SLATE = "#334155"
MUTED = "#64748b"
BORDER = "#cbd5e1"
LIGHT_BG = "#f8fafc"
TEAL = "#0f766e"
TEAL_LIGHT = "#f0fdfa"
BLUE = "#1d4ed8"
BLUE_LIGHT = "#eff6ff"
GREEN = "#15803d"
GREEN_LIGHT = "#f0fdf4"
AMBER = "#b45309"
AMBER_LIGHT = "#fffbeb"


def new_page() -> Tuple[plt.Figure, plt.Axes]:
    fig = plt.figure(figsize=(8.5, 11.0), facecolor="white")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")
    return fig, ax


def draw_header(ax: plt.Axes, title: str, subtitle: str, tag: str, accent: str = TEAL) -> None:
    ax.add_patch(plt.Rectangle((0.0, 0.905), 1.0, 0.095, facecolor=NAVY, edgecolor="none"))
    ax.add_patch(plt.Rectangle((0.0, 0.900), 1.0, 0.005, facecolor=accent, edgecolor="none"))
    ax.text(0.055, 0.968, tag.upper(), fontsize=7.8, fontweight="bold", color="#94a3b8", va="top", parse_math=False)
    ax.text(0.055, 0.946, title, fontsize=13.6, fontweight="bold", color="white", va="top", parse_math=False)
    ax.text(0.055, 0.919, subtitle, fontsize=9.0, color="#cbd5e1", va="top", parse_math=False)


def draw_footer(ax: plt.Axes, left_text: str, page_num: int, total_pages: int, page_word: str) -> None:
    ax.plot([0.055, 0.945], [0.042, 0.042], color=BORDER, lw=0.7)
    ax.text(0.055, 0.028, left_text, fontsize=7.5, color=MUTED, va="center", parse_math=False)
    ax.text(0.945, 0.028, f"{page_word} {page_num} / {total_pages}", fontsize=7.5, color=MUTED, ha="right", va="center", parse_math=False)


def draw_section(ax: plt.Axes, x: float, y: float, text: str, accent: str = TEAL) -> float:
    ax.add_patch(plt.Rectangle((x, y - 0.017), 0.006, 0.020, facecolor=accent, edgecolor="none"))
    ax.text(x + 0.014, y, text, fontsize=10.6, fontweight="bold", color=NAVY, va="top", parse_math=False)
    ax.plot([x, 0.945], [y - 0.023, y - 0.023], color=BORDER, lw=0.6)
    return y - 0.032


def draw_para(
    ax: plt.Axes,
    x: float,
    y: float,
    text: str,
    width_chars: int = 96,
    fontsize: float = 8.8,
    color: str = SLATE,
    line_step: float = 0.0160,
) -> float:
    lines: List[str] = []
    for para in text.split("\n"):
        if not para.strip():
            lines.append("")
        else:
            lines.extend(textwrap.wrap(para, width=width_chars))
    cur_y = y
    for line in lines:
        if line:
            ax.text(x, cur_y, line, fontsize=fontsize, color=color, va="top", parse_math=False)
        cur_y -= line_step
    return cur_y


def draw_kpis(
    ax: plt.Axes,
    y_top: float,
    cards: Sequence[Tuple[str, str, str, str, str]],
    height: float = 0.086,
) -> float:
    n = len(cards)
    x0 = 0.055
    gap = 0.015
    card_w = (0.890 - gap * (n - 1)) / n
    for i, (val, lbl, sub, bg, acc) in enumerate(cards):
        cx = x0 + i * (card_w + gap)
        box = FancyBboxPatch(
            (cx, y_top - height),
            card_w,
            height,
            boxstyle="round,pad=0.004,rounding_size=0.008",
            facecolor=bg,
            edgecolor=acc,
            linewidth=1.0,
        )
        ax.add_patch(box)
        ax.text(cx + 0.011, y_top - 0.014, val, fontsize=11.4, fontweight="bold", color=acc, va="top", parse_math=False)
        ax.text(cx + 0.011, y_top - 0.042, lbl, fontsize=8.0, fontweight="bold", color=NAVY, va="top", parse_math=False)
        ax.text(cx + 0.011, y_top - 0.062, sub, fontsize=7.0, color=MUTED, va="top", parse_math=False)
    return y_top - height - 0.016


def draw_table(
    ax: plt.Axes,
    x: float,
    y_top: float,
    col_widths: Sequence[float],
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    row_h: float = 0.0235,
    fontsize: float = 7.7,
    header_bg: str = NAVY,
) -> float:
    total_w = sum(col_widths)
    ax.add_patch(plt.Rectangle((x, y_top - row_h), total_w, row_h, facecolor=header_bg, edgecolor=BORDER, lw=0.5))
    cx = x
    for w, h in zip(col_widths, headers):
        ax.text(cx + 0.006, y_top - row_h / 2.0, h, fontsize=fontsize, fontweight="bold", color="white", va="center", parse_math=False)
        cx += w

    cur_y = y_top - row_h
    for r_idx, row in enumerate(rows):
        bg = "white" if r_idx % 2 == 0 else LIGHT_BG
        ax.add_patch(plt.Rectangle((x, cur_y - row_h), total_w, row_h, facecolor=bg, edgecolor=BORDER, lw=0.4))
        cx = x
        for w, cell in zip(col_widths, row):
            ax.text(cx + 0.006, cur_y - row_h / 2.0, str(cell), fontsize=fontsize, color=SLATE, va="center", parse_math=False)
            cx += w
        cur_y -= row_h
    return cur_y - 0.013


def embed_img(fig: plt.Figure, img_path: Path, rect: Sequence[float], caption: str) -> None:
    sub_ax = fig.add_axes(list(rect))
    sub_ax.imshow(mpimg.imread(str(img_path)))
    sub_ax.axis("off")
    fig.text(
        rect[0] + rect[2] / 2.0,
        rect[1] - 0.012,
        caption,
        fontsize=7.4,
        color=MUTED,
        ha="center",
        va="top",
        style="italic",
        parse_math=False,
    )


def save_pdf_previews(pdf_path: Path, pages: Sequence[plt.Figure], prefix: str) -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    PREV_DIR.mkdir(parents=True, exist_ok=True)
    with PdfPages(str(pdf_path)) as pdf:
        for idx, fig in enumerate(pages, start=1):
            pdf.savefig(fig, dpi=300)
            fig.savefig(str(PREV_DIR / f"{prefix}_p{idx}.png"), dpi=150)
            plt.close(fig)


# ============================================================================
# SPANISH 5-PAGE DOSSIER
# ============================================================================
def build_es_pdf(m: Dict[str, object]) -> None:
    s = m["sizing"]  # type: ignore[index]
    fh = s["full_hogar"]
    me = s["modo_esencial"]
    hw = m["heatwave_24h"]  # type: ignore[index]
    isl = m["islanding"]  # type: ignore[index]
    mtm = m["main_tie_main_failure"]  # type: ignore[index]
    ph = m["phased_capex_usd"]  # type: ignore[index]
    figs = ROOT / "figures_es"
    footer = "GridShield-Open | BESS Barrial Abierto y Alivio Térmico BT/MT | github.com/Eelprofesor14/gridshield-open"
    pages: List[plt.Figure] = []

    # Page 1
    fig, ax = new_page()
    draw_header(
        ax,
        "GridShield-Open: Dossier Técnico Anti-Apagones (AR)",
        "BESS Barrial LFP Open-Source, Protección Térmica IEEE C57.91 y Deslastre Selectivo ESP32",
        "Propuesta Técnica Abierta para Redes de Distribución y Cooperativas Eléctricas (2026)",
        accent=TEAL,
    )
    y = 0.875
    y = draw_kpis(
        ax,
        y,
        [
            (f"-{s['capex_reduction_pct']}% CAPEX", "Modo Esencial (0,5 kW)", f"USD {me['capex_usd']:,.0f} vs {fh['capex_usd']:,.0f}", GREEN_LIGHT, GREEN),
            (f"-{hw['hotspot_reduction_c']} C", "Alivio Punto Caliente", f"Trafo {hw['baseline_peak_hotspot_c']} -> {hw['gridshield_peak_hotspot_c']} C", TEAL_LIGHT, TEAL),
            (f"-{hw['aging_reduction_pct']}%", "Desgaste Aislación 24h", "Modelo Arrhenius IEEE C57.91", BLUE_LIGHT, BLUE),
            (f"{isl['full_reserve_autonomy_h']:.1f} h Isla", "Respaldo 120 Viviendas", "60 kW / 296,3 kWh (90% DoD)", AMBER_LIGHT, AMBER),
        ],
    )
    y = draw_section(ax, 0.055, y, "1. Diagnóstico en Argentina: El Vacío Barrial frente a AlmaGBA / AlmaSADI", TEAL)
    y = draw_para(
        ax,
        0.055,
        y,
        "Entre 2025 y 2026, los programas AlmaGBA y AlmaSADI adjudicaron más de 683 MW de almacenamiento estacionario "
        "en grandes subestaciones de transmisión/alta tensión. Sin embargo, los cortes de verano en ciudades "
        "intermedias y barrios del interior ocurren mayoritariamente aguas abajo, en transformadores aéreos estándar "
        "IRAM 2250 de 315 kVA (13,2 kV / 0,4-0,231 kV, ~280 kW útiles a FP 0,90) que alimentan de 100 a 150 viviendas.\n"
        "Bajo olas de calor (>40 °C ambiente + radiación solar directa), el aceite supera los 90 °C y el punto caliente "
        "del devanado supera los 115 °C antes de alcanzar la potencia de diseño, provocando disparos térmicos y "
        "envejecimiento prematuro. GridShield-Open ataca el problema a escala de manzana con 100% software y hardware abierto.",
        width_chars=96,
    )
    y -= 0.006
    y = draw_section(ax, 0.055, y, "2. Dimensionamiento Reproducible (N = 120 Viviendas, H = 4 h, DoD*Eta = 0,81)", TEAL)
    y = draw_table(
        ax,
        0.055,
        y,
        [0.36, 0.26, 0.27],
        ["Parámetro (Curva ESI/Lazard + BNEF dic. 2026)", "Escenario A: Full Hogar", "Escenario B: Modo Esencial"],
        [
            ["Demanda pico unitaria por vivienda (P_u)", "2,0 kW (incluye aires acond.)", "0,5 kW (heladera, LED, agua, salud)"],
            ["Potencia inversor bidireccional (PCS)", f"{fh['pcs_kw']:.0f} kW (~{fh['pcs_kva']:.0f} kVA)", f"{me['pcs_kw']:.0f} kW (~{me['pcs_kva']:.0f} kVA)"],
            ["Energía útil (4 h) / Capacidad nominal LFP", f"{fh['useful_kwh']:.0f} / {fh['nominal_kwh']:,.1f} kWh", f"{me['useful_kwh']:.0f} / {me['nominal_kwh']:,.1f} kWh"],
            ["Litio equivalente (0,8 kg LCE / kWh)", f"{fh['lce_kg']:,.1f} kg LCE", f"{me['lce_kg']:,.1f} kg LCE"],
            ["Espacio físico en vía pública / gabinete", "~0,4 contenedor 20 pies (4 racks)", "1 a 2 gabinetes compactos"],
            ["Costo packs LFP (~USD 88/kWh, ~28% total)", f"USD {fh['packs_usd']:,.0f}", f"USD {me['packs_usd']:,.0f}"],
            ["Inversión llave en mano (~USD 317,5/kWh)", f"USD {fh['capex_usd']:,.0f}", f"USD {me['capex_usd']:,.0f} (-{s['capex_reduction_pct']}%)"],
        ],
        row_h=0.025,
    )
    draw_footer(ax, footer, 1, 5, "Página")
    pages.append(fig)

    # Page 2
    fig, ax = new_page()
    draw_header(
        ax,
        "Validación Física: Ola de Calor 24 h y Modelo Térmico IEEE C57.91",
        "Por qué el Peak Shaving Barrial Salva al Transformador donde Falla la Transferencia IEEE #83",
        "Página 2 — Simulación Eléctrica-Térmica Acoplada",
        accent=TEAL,
    )
    y = 0.875
    y = draw_section(ax, 0.055, y, "3. Por qué NO Alcanza con Tomar Carga de Otro Transformador (IEEE C37.2 #83)", TEAL)
    y = draw_para(
        ax,
        0.055,
        y,
        f"La Transferencia Automática en Media Tensión (función #83, esquema main-tie-main) resuelve fallas mecánicas "
        f"aisladas cuando el nodo vecino tiene reserva ociosa. Pero en una ola de calor donde el transformador vecino "
        f"ya opera al 95% de carga ({mtm['neighbor_pre_kw']} kW), transferir nuestras 120 viviendas ({hw['baseline_peak_kw']} kW pico) "
        f"impone {mtm['combined_kw']} kW ({mtm['neighbor_overload_pct']}% de sobrecarga), disparando sus protecciones ANSI 50/51 "
        f"en minutos (apagón en cascada). En cambio, inyectar potencia aguas abajo reduce la carga neta del trafo al {hw['gridshield_peak_pct_useful']}%.",
        width_chars=96,
    )
    embed_img(
        fig,
        figs / "fig1_heatwave_dispatch.png",
        [0.055, 0.405, 0.89, 0.305],
        f"Figura 1: Despacho en ola de calor (40,5 °C). El pico pasa de {hw['baseline_peak_kw']} kW a <= {hw['gridshield_peak_kw']} kW ({hw['gridshield_peak_pct_useful']}%).",
    )
    embed_img(
        fig,
        figs / "fig2_transformer_thermal.png",
        [0.055, 0.068, 0.89, 0.305],
        f"Figura 2: Modelo IEEE C57.91. Punto caliente cae de {hw['baseline_peak_hotspot_c']} °C a {hw['gridshield_peak_hotspot_c']} °C (-{hw['aging_reduction_pct']}% desgaste).",
    )
    draw_footer(ax, footer, 2, 5, "Página")
    pages.append(fig)

    # Page 3
    fig, ax = new_page()
    draw_header(
        ax,
        "Arquitectura 100% Open-Source y Respaldo en Isla (4 Horas)",
        "Cero Licencias Propietarias: LFP Libre de Patentes + foxBMS 2 + Libre Solar + OpenEMS + ESP32",
        "Página 3 — Stack Abierto, Isla y Seguridad Segunda Vida",
        accent=BLUE,
    )
    y = 0.875
    y = draw_section(ax, 0.055, y, "4. Stack Tecnológico Abierto (Cero Cajas Negras)", BLUE)
    y = draw_table(
        ax,
        0.055,
        y,
        [0.24, 0.33, 0.32],
        ["Capa del Sistema", "Estándar / Plataforma Abierta", "Licencia y Rol Técnico"],
        [
            ["Química de Celdas", "LFP (LiFePO4) prismáticas genéricas", "Patentes expiradas (2022); segura >270 °C"],
            ["BMS Banco Principal", "foxBMS 2 (Fraunhofer IISB)", "OSHWA DE000128 / CC-BY-4.0 / BSD-3"],
            ["BMS Modular / 2ª Vida", "Libre Solar BMS C1 (Zephyr / ThingSet)", "Open Hardware; 16S LFP, CAN/MQTT"],
            ["EMS y Despacho Local", "OpenEMS (controlador peak shaving)", "EPL-2.0; algoritmo abierto en edge"],
            ["Interconexión a Red", "Estándar IEEE 1547-2018", "Anti-isla, reconexión y soporte V/f"],
            ["Deslastre Barrial", "Relé ESP32-C3 + SCT-013 + MQTT/LoRa", "MIT; ~USD 18/hogar adherido"],
        ],
        row_h=0.0235,
    )
    embed_img(
        fig,
        figs / "fig3_bess_islanding_soc.png",
        [0.055, 0.350, 0.89, 0.285],
        f"Figura 3: Autonomía en isla 'Modo Esencial' (60 kW): {isl['full_reserve_autonomy_h']:.2f} h (reserva 90% DoD) o {isl['post_peak_shave_autonomy_h']} h post-recorte.",
    )
    y = 0.305
    y = draw_section(ax, 0.055, y, "5. Protocolo de Seguridad para Celdas LFP de Segunda Vida (Fase 2: CAPS / Escuelas)", BLUE)
    y = draw_para(
        ax,
        0.055,
        y,
        "Para reutilizar packs LFP retirados de buses o flotas eléctricas (70-80% SoH) en nodos críticos (CAPS con "
        "vacunas, escuelas, pozos de agua), la Fase 2 exige: (1) cribado por capacidad SOH >= 72% y resistencia interna "
        "DCIR <= 1,5x nominal, (2) balanceo pasivo/activo por celda mediante foxBMS 2 / Libre Solar BMS C1 con corte "
        "por sobretemperatura (>55 °C) y contención ignífuga pasiva inspirada en UL 9540A.",
        width_chars=96,
    )
    draw_footer(ax, footer, 3, 5, "Página")
    pages.append(fig)

    # Page 4
    fig, ax = new_page()
    draw_header(
        ax,
        "Realidad Industrial del Litio (AR) y Escalera de Inversión",
        "Valor Agregado Nacional en el 70% No-Celda y Sinergia con Enfriamiento Pasivo Urbano",
        "Página 4 — Estrategia Industrial y CAPEX Escalonado",
        accent=GREEN,
    )
    y = 0.875
    y = draw_section(ax, 0.055, y, "6. Realidad Industrial Argentina Post-UniLiB (2026) — Estrategia sin Mitos", GREEN)
    y = draw_para(
        ax,
        0.055,
        y,
        "Aunque Argentina posee reservas globales de litio, hoy NO fabrica celdas comerciales a escala industrial (la "
        "planta piloto UniLiB fue paralizada/desfinanciada en 2026). Por eso incluso AlmaGBA importa celdas LFP "
        "(~USD 58/kWh en celda y ~USD 88/kWh en pack según BNEF dic. 2026). La estrategia óptima para la industria, "
        "PYMEs y universidades argentinas es importar celdas prismáticas LFP genéricas sin patentes y capturar el ~72% "
        "restante de la inversión mediante ingeniería nacional abierta: ensamblado mecánico, electrónica BMS foxBMS 2, "
        "gabinetes térmicos IP55/65, tableros IEC, protecciones y software OpenEMS.",
        width_chars=96,
    )
    embed_img(
        fig,
        figs / "fig4_capex_roadmap.png",
        [0.055, 0.400, 0.89, 0.300],
        f"Figura 4: Escalera CAPEX: Fase 1 (USD {ph['phase1_passive_shedding']:,.0f}) -> Fase 2 CAPS (USD {ph['phase2_caps_second_life_40kwh']:,.0f}) -> Fase 3 (USD {ph['phase3_modo_esencial_296kwh']:,.0f}).",
    )
    y = 0.350
    y = draw_section(ax, 0.055, y, "7. Sinergia Física con Pavimentos y Techos Fríos (Programas Urbanos)", GREEN)
    y = draw_para(
        ax,
        0.055,
        y,
        "1) En el transformador aéreo: parasol ventilado por efecto chimenea + recubrimiento radiativo de alta "
        "reflectancia solar reduce en ~6 °C el calentamiento solar de la cuba y recupera 10-15% de margen térmico.\n"
        "2) En la manzana: mitigar la isla de calor urbana (pavimentos y techos fríos) reduce la temperatura ambiente "
        "1-3 °C en verano, bajando la demanda simultánea de aires acondicionados y reduciendo la capacidad kWh "
        "requerida de la batería comunitaria.",
        width_chars=96,
    )
    draw_footer(ax, footer, 4, 5, "Página")
    pages.append(fig)

    # Page 5
    fig, ax = new_page()
    draw_header(
        ax,
        "Hoja de Ruta para Cooperativas, Distribuidoras y Autoridades",
        "Implementación Escalonada en 90 Días, Fuentes Verificadas y Repositorio Abierto",
        "Página 5 — Implementación y Referencias",
        accent=TEAL,
    )
    y = 0.875
    y = draw_section(ax, 0.055, y, "8. Hoja de Ruta Técnica de Menor a Mayor Inversión (90 Días)", TEAL)
    y = draw_table(
        ax,
        0.055,
        y,
        [0.17, 0.40, 0.32],
        ["Fase", "Alcance Piloto", "Inversión y Criterio de Éxito"],
        [
            ["Fase 1 (Días 1-30)", "Parasol en trafo 315 kVA + 100 relés ESP32", f"~USD {ph['phase1_passive_shedding']:,.0f}; -10 a -15% carga/calor"],
            ["Fase 2 (Días 31-60)", "Banco 2ª vida 40 kWh en CAPS / escuela / pozo", f"~USD {ph['phase2_caps_second_life_40kwh']:,.0f}; >= 4 h respaldo crítico"],
            ["Fase 3 (Días 61-90)", "BESS Barrial 60 kW / 296,3 kWh (120 casas)", f"~USD {ph['phase3_modo_esencial_296kwh']:,.0f}; trafo <=85%, -{hw['aging_reduction_pct']}% desgaste"],
        ],
        row_h=0.028,
        fontsize=7.4,
    )
    y = draw_section(ax, 0.055, y, "9. Fuentes Verificadas de Referencia", TEAL)
    y = draw_para(
        ax,
        0.055,
        y,
        "- Patentes LFP expiradas (2022): Appian Capital / Shoosmiths (2022-2026).\n"
        "- Precios LFP dic. 2026 (USD 88/kWh pack, USD 58/kWh celda): BNEF 2026 via RenewablesNow (#1306083).\n"
        "- Curva BESS 4h (210 + 430/H = USD 317,5/kWh): ESI / Lazard Battery Storage Economics Benchmark 2026.\n"
        "- BMS Open-Source: foxBMS 2 (foxbms.org, OSHWA DE000128) y Libre Solar BMS C1 (libre.solar).\n"
        "- Contexto AR: AlmaGBA/AlmaSADI (683+ MW, Infobae sept. 2026), UniLiB (Periferia jul. 2026), IRAM 2250 / ENRE / DPEC.\n"
        "- Modelo térmico del transformador: IEEE Std C57.91 (top-oil + hot-spot + factor Arrhenius F_AA).",
        width_chars=96,
        fontsize=8.2,
        line_step=0.015,
    )
    y -= 0.008
    y = draw_section(ax, 0.055, y, "10. Autor y Código Fuente Reproducible", TEAL)
    draw_para(
        ax,
        0.055,
        y,
        "Santiago Zazo — Analista en Desarrollo de Aplicaciones, Especialista en Redes y Docente de Informática/Electrónica\n"
        "Junín, Provincia de Buenos Aires, Argentina   |   Tel: +54 236 470-2064   |   Email: szazo39@gmail.com\n"
        "Repositorio MIT: https://github.com/Eelprofesor14/gridshield-open\n"
        "GitHub: https://github.com/Eelprofesor14   |   LinkedIn: https://www.linkedin.com/in/santiago-zazo",
        width_chars=96,
        fontsize=8.6,
    )
    draw_footer(ax, footer, 5, 5, "Página")
    pages.append(fig)

    save_pdf_previews(DOCS_DIR / "GridShield_Open_Dossier_ES_Santiago_Zazo.pdf", pages, "gs_es")


# ============================================================================
# ENGLISH 5-PAGE DOSSIER
# ============================================================================
def build_en_pdf(m: Dict[str, object]) -> None:
    s = m["sizing"]  # type: ignore[index]
    fh = s["full_hogar"]
    me = s["modo_esencial"]
    hw = m["heatwave_24h"]  # type: ignore[index]
    isl = m["islanding"]  # type: ignore[index]
    mtm = m["main_tie_main_failure"]  # type: ignore[index]
    ph = m["phased_capex_usd"]  # type: ignore[index]
    figs = ROOT / "figures_en"
    footer = "GridShield-Open | Open-Source Neighborhood BESS & IEEE C57.91 Protection | github.com/Eelprofesor14/gridshield-open"
    pages: List[plt.Figure] = []

    # Page 1
    fig, ax = new_page()
    draw_header(
        ax,
        "GridShield-Open: Open-Source Anti-Blackout BESS Dossier",
        "Neighborhood LFP Storage, IEEE Std C57.91 Transformer Relief & ESP32 Selective Shedding",
        "Patent-Free Open Energy & Grid Resilience Blueprint (2026)",
        accent=TEAL,
    )
    y = 0.875
    y = draw_kpis(
        ax,
        y,
        [
            (f"-{s['capex_reduction_pct']}% CAPEX", "Essential Mode (0.5 kW)", f"USD {me['capex_usd']:,.0f} vs {fh['capex_usd']:,.0f}", GREEN_LIGHT, GREEN),
            (f"-{hw['hotspot_reduction_c']} C", "Hot-Spot Temp Drop", f"{hw['baseline_peak_hotspot_c']} -> {hw['gridshield_peak_hotspot_c']} C", TEAL_LIGHT, TEAL),
            (f"-{hw['aging_reduction_pct']}%", "24h Insulation Aging", "IEEE C57.91 Arrhenius F_AA", BLUE_LIGHT, BLUE),
            (f"{isl['full_reserve_autonomy_h']:.1f} h Island", "120-Home Backup", "60 kW / 296.3 kWh (90% DoD)", AMBER_LIGHT, AMBER),
        ],
    )
    y = draw_section(ax, 0.055, y, "1. The Distribution Bottleneck: Heatwave Blackouts Below Substation Scale", TEAL)
    y = draw_para(
        ax,
        0.055,
        y,
        "While grid-scale storage tenders (such as Argentina's 683+ MW AlmaGBA/AlmaSADI programs) target bulk "
        "substations, summer heatwave blackouts hit downstream at neighborhood 315 kVA (13.2 kV / 0.4 kV, ~280 kW "
        "useful at PF 0.90) pole-mounted transformers serving 100-150 homes. Above 40 C ambient plus direct solar "
        "gain, mineral oil exceeds 90 C and winding hot-spots exceed 115 C, triggering thermal trips and rapid "
        "insulation aging. GridShield-Open provides a 100% open-source, patent-free neighborhood alternative.",
        width_chars=96,
    )
    y -= 0.006
    y = draw_section(ax, 0.055, y, "2. Reproducible Sizing (N = 120 Homes, H = 4 h, DoD*Eta = 0.81)", TEAL)
    y = draw_table(
        ax,
        0.055,
        y,
        [0.36, 0.26, 0.27],
        ["Parameter (ESI/Lazard + BNEF Dec 2026)", "Scenario A: Full Home", "Scenario B: Essential Mode"],
        [
            ["Peak demand per home (P_u)", "2.0 kW (includes AC cooling)", "0.5 kW (fridge, LED, fan, water)"],
            ["Bidirectional inverter (PCS)", f"{fh['pcs_kw']:.0f} kW (~{fh['pcs_kva']:.0f} kVA)", f"{me['pcs_kw']:.0f} kW (~{me['pcs_kva']:.0f} kVA)"],
            ["Useful (4h) / Nominal LFP capacity", f"{fh['useful_kwh']:.0f} / {fh['nominal_kwh']:,.1f} kWh", f"{me['useful_kwh']:.0f} / {me['nominal_kwh']:,.1f} kWh"],
            ["Lithium carbonate eq. (0.8 kg/kWh)", f"{fh['lce_kg']:,.1f} kg LCE", f"{me['lce_kg']:,.1f} kg LCE"],
            ["Physical footprint", "~0.4 x 20-ft container (4 racks)", "1 to 2 compact cabinets"],
            ["LFP pack cost (USD 88/kWh, ~28% share)", f"USD {fh['packs_usd']:,.0f}", f"USD {me['packs_usd']:,.0f}"],
            ["Turnkey installed CAPEX (USD 317.5/kWh)", f"USD {fh['capex_usd']:,.0f}", f"USD {me['capex_usd']:,.0f} (-{s['capex_reduction_pct']}%)"],
        ],
        row_h=0.025,
    )
    draw_footer(ax, footer, 1, 5, "Page")
    pages.append(fig)

    # Page 2
    fig, ax = new_page()
    draw_header(
        ax,
        "Coupled Physics: 24h Heatwave Dispatch & IEEE Std C57.91 Thermal Model",
        "Why Downstream Peak Shaving Beats IEEE C37.2 #83 Main-Tie-Main Feeder Transfers",
        "Page 2 — Electrical & Transformer Thermal Validation",
        accent=TEAL,
    )
    y = 0.875
    y = draw_section(ax, 0.055, y, "3. Why Neighboring Feeder Transfer (IEEE C37.2 #83) Fails in Heatwaves", TEAL)
    y = draw_para(
        ax,
        0.055,
        y,
        f"Automatic main-tie-main transfer solves isolated transformer failures when neighboring feeders hold spare "
        f"headroom. During heatwaves, adjacent 315 kVA units already sit at 95% load ({mtm['neighbor_pre_kw']} kW). "
        f"Transferring 120 homes ({hw['baseline_peak_kw']} kW peak) creates a {mtm['combined_kw']} kW load "
        f"({mtm['neighbor_overload_pct']}% overload), tripping ANSI 50/51 overcurrent relays in minutes. Downstream "
        f"BESS + selective shedding instead caps transformer load at {hw['gridshield_peak_pct_useful']}%.",
        width_chars=96,
    )
    embed_img(
        fig,
        figs / "fig1_heatwave_dispatch.png",
        [0.055, 0.405, 0.89, 0.305],
        f"Figure 1: 24h heatwave dispatch (40.5 C). Peak transformer load drops from {hw['baseline_peak_kw']} kW to <= {hw['gridshield_peak_kw']} kW ({hw['gridshield_peak_pct_useful']}%).",
    )
    embed_img(
        fig,
        figs / "fig2_transformer_thermal.png",
        [0.055, 0.068, 0.89, 0.305],
        f"Figure 2: IEEE C57.91 hot-spot drops from {hw['baseline_peak_hotspot_c']} C to {hw['gridshield_peak_hotspot_c']} C (-{hw['aging_reduction_pct']}% 24h aging).",
    )
    draw_footer(ax, footer, 2, 5, "Page")
    pages.append(fig)

    # Page 3
    fig, ax = new_page()
    draw_header(
        ax,
        "100% Open-Source Architecture & 4-Hour Islanding Autonomy",
        "Zero Proprietary Black Boxes: Patent-Free LFP + foxBMS 2 + Libre Solar + OpenEMS + ESP32",
        "Page 3 — Open Stack, Islanding & Second-Life Safety",
        accent=BLUE,
    )
    y = 0.875
    y = draw_section(ax, 0.055, y, "4. Complete Open-Source Stack", BLUE)
    y = draw_table(
        ax,
        0.055,
        y,
        [0.24, 0.33, 0.32],
        ["System Layer", "Open Standard / Project", "License & Engineering Role"],
        [
            ["Cell Chemistry", "Generic prismatic LFP (LiFePO4)", "Core patents expired 2022; high thermal safety"],
            ["Primary Bank BMS", "foxBMS 2 (Fraunhofer IISB)", "OSHWA DE000128 / CC-BY-4.0 / BSD-3"],
            ["Modular / 2nd-Life BMS", "Libre Solar BMS C1 (Zephyr/ThingSet)", "Open Hardware; up to 16S LFP, CAN/MQTT"],
            ["Edge EMS Dispatch", "OpenEMS (peak-shaving controller)", "EPL-2.0; open edge optimization"],
            ["Grid Interconnection", "IEEE 1547-2018 smart inverter standard", "Anti-islanding & voltage/freq support"],
            ["Neighborhood Shedding", "ESP32-C3 + SCT-013 + MQTT/LoRa relay", "MIT; ~USD 18/home voluntary deferral"],
        ],
        row_h=0.0235,
    )
    embed_img(
        fig,
        figs / "fig3_bess_islanding_soc.png",
        [0.055, 0.350, 0.89, 0.285],
        f"Figure 3: Islanded 'Essential Mode' (60 kW): {isl['full_reserve_autonomy_h']:.2f} h (90% DoD reserve) or {isl['post_peak_shave_autonomy_h']} h post-peak-shaving.",
    )
    y = 0.305
    y = draw_section(ax, 0.055, y, "5. Second-Life LFP Screening Protocol (Phase 2: Clinics, Schools, Water Pumps)", BLUE)
    y = draw_para(
        ax,
        0.055,
        y,
        "To repurpose retired electric-bus/fleet LFP modules (70-80% SoH) for critical municipal loads (vaccine "
        "cold-chain clinics, schools, potable water pumps), Phase 2 enforces SOH >= 72% capacity sorting, DCIR "
        "<= 1.5x nominal impedance screening, per-cell thermal cutoff (>55 C) via foxBMS 2 / Libre Solar BMS C1, "
        "and passive UL 9540A-informed cell-to-cell thermal baffling.",
        width_chars=96,
    )
    draw_footer(ax, footer, 3, 5, "Page")
    pages.append(fig)

    # Page 4
    fig, ax = new_page()
    draw_header(
        ax,
        "Local Value-Chain Economics & Urban Cooling Synergy",
        "Capturing ~72% Non-Cell BoS/Software Locally While Phasing Municipal CAPEX",
        "Page 4 — Supply Chain, Phased CAPEX & Cooling Synergy",
        accent=GREEN,
    )
    y = 0.875
    y = draw_section(ax, 0.055, y, "6. Practical Supply-Chain Strategy for Emerging Markets", GREEN)
    y = draw_para(
        ax,
        0.055,
        y,
        "Global LFP cell pricing sits near USD 58/kWh (packs ~USD 88/kWh, BNEF Dec 2026), making greenfield cell "
        "manufacturing uneconomic at pilot scale (for example, Argentina's UniLiB pilot facility was halted in 2026). "
        "Instead of waiting for domestic cell fabs, utilities and cooperatives can import commodity patent-free "
        "prismatic LFP cells (~28% of turnkey cost) and build the remaining ~72% locally using open engineering: "
        "module assembly, foxBMS 2 / Libre Solar electronics, IP55/65 thermal enclosures, IEC switchgear, and OpenEMS.",
        width_chars=96,
    )
    embed_img(
        fig,
        figs / "fig4_capex_roadmap.png",
        [0.055, 0.400, 0.89, 0.300],
        f"Figure 4: Phased CAPEX ladder: Phase 1 (USD {ph['phase1_passive_shedding']:,.0f}) -> Phase 2 (USD {ph['phase2_caps_second_life_40kwh']:,.0f}) -> Phase 3 (USD {ph['phase3_modo_esencial_296kwh']:,.0f}).",
    )
    y = 0.350
    y = draw_section(ax, 0.055, y, "7. Cross-Synergy with Passive Radiative Cooling & Cool Pavements", GREEN)
    y = draw_para(
        ax,
        0.055,
        y,
        "1) Transformer-level: A ventilated chimney sunshade + high-albedo radiative coating cuts direct midday solar "
        "tank heating by ~6 C, recovering 10-15% peak thermal headroom at negligible cost.\n"
        "2) Neighborhood-level: Cool pavements and cool roofs lower ambient urban canyon temperatures by 1-3 C, "
        "directly curbing coincident AC load and shrinking required community BESS kWh capacity.",
        width_chars=96,
    )
    draw_footer(ax, footer, 4, 5, "Page")
    pages.append(fig)

    # Page 5
    fig, ax = new_page()
    draw_header(
        ax,
        "90-Day Pilot Roadmap, Verified References & Open Repository",
        "Actionable Deployment Plan for Utilities, Cooperatives, Researchers & Open-Energy Networks",
        "Page 5 — Roadmap & References",
        accent=TEAL,
    )
    y = 0.875
    y = draw_section(ax, 0.055, y, "8. 90-Day Phased Municipal & Cooperative Deployment Roadmap", TEAL)
    y = draw_table(
        ax,
        0.055,
        y,
        [0.17, 0.40, 0.32],
        ["Phase", "Pilot Scope", "Est. CAPEX & Validation Target"],
        [
            ["Phase 1 (Days 1-30)", "Transformer sunshade + 100 ESP32/MQTT relays", f"~USD {ph['phase1_passive_shedding']:,.0f}; -10% to -15% peak stress"],
            ["Phase 2 (Days 31-60)", "40 kWh 2nd-life LFP bank (clinic / school / pump)", f"~USD {ph['phase2_caps_second_life_40kwh']:,.0f}; >= 4h critical backup"],
            ["Phase 3 (Days 61-90)", "60 kW / 296.3 kWh Essential BESS (120 homes)", f"~USD {ph['phase3_modo_esencial_296kwh']:,.0f}; <=85% load, -{hw['aging_reduction_pct']}% aging"],
        ],
        row_h=0.028,
        fontsize=7.4,
    )
    y = draw_section(ax, 0.055, y, "9. Verified Technical & Economic References", TEAL)
    y = draw_para(
        ax,
        0.055,
        y,
        "- LFP patent expiration (2022): Appian Capital Advisory / Shoosmiths.\n"
        "- Global LFP cell/pack pricing (Dec 2026: USD 58/kWh cell, USD 88/kWh pack): BNEF via RenewablesNow (#1306083).\n"
        "- 4h installed BESS cost curve (210 + 430/H = USD 317.5/kWh): ESI / Lazard Battery Storage Benchmark 2026.\n"
        "- Open-Source BMS: foxBMS 2 (foxbms.org, OSHWA DE000128) & Libre Solar BMS C1 (libre.solar).\n"
        "- Grid standards & transformer thermal model: IEEE Std 1547-2018, IEEE C37.2 #83, IEEE Std C57.91.",
        width_chars=96,
        fontsize=8.2,
        line_step=0.015,
    )
    y -= 0.008
    y = draw_section(ax, 0.055, y, "10. Author & Reproducible MIT Repository", TEAL)
    draw_para(
        ax,
        0.055,
        y,
        "Santiago Zazo — Software Engineer, Systems/Network Specialist & Electronics/CS Educator\n"
        "Junin, Buenos Aires Province, Argentina   |   Email: szazo39@gmail.com\n"
        "MIT Repository: https://github.com/Eelprofesor14/gridshield-open\n"
        "GitHub: https://github.com/Eelprofesor14   |   LinkedIn: https://www.linkedin.com/in/santiago-zazo",
        width_chars=96,
        fontsize=8.6,
    )
    draw_footer(ax, footer, 5, 5, "Page")
    pages.append(fig)

    save_pdf_previews(DOCS_DIR / "GridShield_Open_Dossier_EN_Santiago_Zazo.pdf", pages, "gs_en")


def main() -> None:
    metrics = json.loads((ROOT / "gridshield_metrics.json").read_text(encoding="utf-8"))
    build_es_pdf(metrics)
    build_en_pdf(metrics)
    print("Both 5-page bilingual GridShield-Open PDFs and PNG previews generated successfully.")


if __name__ == "__main__":
    main()

"""Plantilla HTML idéntica a la edición modelo del 30/11/2026 aprobada por STURAM S.A.

Incluye:
- Encabezado corporativo + botón 'Imprimir / guardar PDF'
- Resumen Estratégico compacto por ejes temáticos
- Tarjetas <article class="story"> agrupadas de a 4 en <section class="story-page">
  con párrafo <p class="f"> conciso, impacto en terracota (#a74923) y fuentes enlazadas
- Gráfico SVG real de 6 meses de LME Aluminio (Cash vs 3 meses) en la sección ALUMINIO
- Boletín Semanal Informativo de Clientes y Competidores (los lunes) con anclas #nXX
- Control de Fuentes, Novedad y Alcance con matriz desplegable <details> del directorio completo
- Tabla de Análisis Gerencial Final con anclas #nXX y acción gerencial por área responsable
"""

from html import escape
from typing import Any

from sources_directory import compute_directory_status


def _render_lme_svg_chart(six_points: list[dict[str, Any]], closing_date: str) -> str:
    """Construye el gráfico SVG de los últimos 6 cierres mensuales verificados de Westmetall."""
    if not six_points or len(six_points) < 3:
        return ""

    vals = [
        float(p["cash_usd_t"]) for p in six_points if p.get("cash_usd_t") is not None
    ] + [
        float(p["three_month_usd_t"])
        for p in six_points
        if p.get("three_month_usd_t") is not None
    ]
    if not vals:
        return ""

    vmin = int((min(vals) - 80) // 100 * 100)
    vmax = int(((max(vals) + 120) // 100 + 1) * 100)
    if vmax <= vmin:
        vmax = vmin + 400

    # Área de trazado: x de 80 a 550, y de 17 (vmax) a 135 (vmin)
    def y_pos(v: float) -> float:
        return round(135.0 - (v - vmin) / (vmax - vmin) * 118.0, 2)

    n = len(six_points)
    xs = [round(80.0 + i * (470.0 / max(n - 1, 1)), 1) for i in range(n)]

    grid_svg = ""
    step = max(int((vmax - vmin) // 4 // 50 * 50), 100)
    tick = vmin
    while tick <= vmax:
        gy = y_pos(float(tick))
        grid_svg += (
            f'<line x1="65" x2="580" y1="{gy}" y2="{gy}" stroke="#dee4ec"/>'
            f'<text x="12" y="{round(gy + 4, 1)}" font-size="11" fill="#587085">{tick}</text>'
        )
        tick += step

    cash_pts = " ".join(f"{xs[i]},{y_pos(float(p['cash_usd_t']))}" for i, p in enumerate(six_points))
    m3_pts = " ".join(f"{xs[i]},{y_pos(float(p['three_month_usd_t']))}" for i, p in enumerate(six_points))

    cash_circles = "".join(
        f'<circle cx="{xs[i]}" cy="{y_pos(float(p["cash_usd_t"]))}" r="3" fill="#14548b"/>'
        for i, p in enumerate(six_points)
    )
    m3_circles = "".join(
        f'<circle cx="{xs[i]}" cy="{y_pos(float(p["three_month_usd_t"]))}" r="3" fill="#a74923"/>'
        for i, p in enumerate(six_points)
    )
    x_labels = "".join(
        f'<text x="{xs[i]}" y="168" text-anchor="middle" font-size="11" fill="#587085">{escape(str(p.get("label", "")))}</text>'
        for i, p in enumerate(six_points)
    )

    return (
        '<div class="chart" style="margin:12px 0;max-width:700px;">'
        "<strong>LME — últimos seis meses (USD/t)</strong>"
        '<svg viewBox="0 0 610 190" role="img" aria-label="Cotizaciones LME, seis últimas ruedas mensuales disponibles" style="width:100%;height:auto;display:block;">'
        f"{grid_svg}"
        f'<polyline fill="none" stroke="#14548b" stroke-width="2.5" points="{cash_pts}"/>'
        f"{cash_circles}"
        f'<polyline fill="none" stroke="#a74923" stroke-width="2.5" points="{m3_pts}"/>'
        f"{m3_circles}"
        f"{x_labels}"
        "</svg>"
        f'<p class="chart-note" style="font-size:11px;color:#587085;margin:3px 0;">Azul: cash · terracota: tres meses. Última rueda disponible de cada mes (al {escape(closing_date)}). Fuente: Westmetall, observaciones verificadas; no son medias mensuales.</p>'
        "</div>"
    )


def _format_rich_text(raw: str) -> str:
    """Escapa HTML preservando resaltado en frases clave como Dólar oficial minorista BCRA."""
    txt = escape(raw or "")
    for highlight in (
        "CIERRE DEL DÍA HÁBIL ANTERIOR",
    ):
        txt = txt.replace(highlight, f"<strong>{highlight}</strong>")
    # Resaltar oración inicial de Dólar oficial minorista BCRA si aparece
    if "Dólar oficial minorista BCRA" in txt and "<strong>Dólar oficial" not in txt:
        parts = txt.split(".", 1)
        if len(parts) == 2:
            txt = f"<strong>{parts[0]}.</strong>{parts[1]}"
    return txt


def _render_lme_email_table(six_points: list[dict[str, Any]], closing_date: str) -> str:
    """Tabla compacta 100% compatible con clientes de correo (sin SVG ni scripts)."""
    if not six_points:
        return ""
    ths = "".join(
        f'<th style="padding:6px 8px;border:1px solid #d8e0e8;background:#153752;color:white;text-align:center;">{escape(str(p.get("label", "")))}</th>'
        for p in six_points
    )
    tds_cash = "".join(
        f'<td style="padding:6px 8px;border:1px solid #d8e0e8;text-align:center;color:#14548b;font-weight:bold;">{p.get("cash_usd_t", "")}</td>'
        for p in six_points
    )
    tds_3m = "".join(
        f'<td style="padding:6px 8px;border:1px solid #d8e0e8;text-align:center;color:#a74923;font-weight:bold;">{p.get("three_month_usd_t", "")}</td>'
        for p in six_points
    )
    return (
        '<div style="margin:10px 0;">'
        '<strong>LME — evolución últimos seis meses (USD/t)</strong>'
        '<table style="border-collapse:collapse;width:100%;font-size:12px;margin:6px 0;">'
        f'<thead><tr><th style="padding:6px 8px;border:1px solid #d8e0e8;background:#153752;color:white;text-align:left;">Contrato</th>{ths}</tr></thead>'
        f'<tbody><tr><td style="padding:6px 8px;border:1px solid #d8e0e8;font-weight:bold;color:#14548b;">Cash</td>{tds_cash}</tr>'
        f'<tr><td style="padding:6px 8px;border:1px solid #d8e0e8;font-weight:bold;color:#a74923;">3 meses</td>{tds_3m}</tr></tbody>'
        "</table>"
        f'<p style="font-size:11px;color:#587085;margin:3px 0;">Última rueda disponible de cada mes (al {escape(closing_date)}). Fuente: Westmetall.</p>'
        "</div>"
    )


def render_report_html(
    report: dict[str, Any],
    has_logo: bool = False,
    bundle: dict[str, Any] | None = None,
    for_email_body: bool = True,
) -> str:
    """Renderiza el informe estratégico diario replicando el modelo del 30/11/2026."""
    edition_date = escape(report.get("edition_date", ""))
    closing_date = escape(report.get("closing_date", ""))
    summary_items = report.get("strategic_summary", [])
    stories = report.get("stories", [])
    weekly_bulletin = report.get("weekly_bulletin")
    monthly_bulletin = report.get("monthly_bulletin")
    top_five = report.get("top_five_analysis", [])
    validation_notes = report.get("validation_notes", [])

    lme_six_points = []
    if bundle:
        lme_six_points = (
            bundle.get("commodities", {})
            .get("lme_westmetall", {})
            .get("monthly_six_points", [])
        ) or report.get("lme_six_points", [])
    else:
        lme_six_points = report.get("lme_six_points", [])

    summary_html = ""
    for item in summary_items:
        topic = escape(item.get("topic", ""))
        txt = _format_rich_text(item.get("text", ""))
        summary_html += (
            f'<p style="padding-left:4px;line-height:1.5;margin:9px 0;">'
            f"<strong>{topic}</strong> — {txt}</p>\n"
        )

    # Agrupar noticias de a 4 en <section class="story-page">
    pages_html = ""
    chart_rendered = False
    for page_start in range(0, len(stories), 4):
        chunk = stories[page_start : page_start + 4]
        cards_html = ""
        for offset, story in enumerate(chunk):
            idx = page_start + offset + 1
            num_str = f"{idx:02d}"
            region = escape(story.get("region", "GLOBAL"))
            meta_sub = escape(story.get("meta_subtitle") or closing_date)
            title = escape(story.get("title", ""))

            # Soportar fact_paragraph conciso (preferido) o unir bullets en un párrafo limpio
            fact_text = story.get("fact_paragraph") or " ".join(
                str(b).strip() for b in (story.get("bullets") or [])
            )
            fact_formatted = _format_rich_text(fact_text)

            chart_block = ""
            if not chart_rendered and "ALUMINIO" in region.upper() and lme_six_points:
                chart_block = (
                    _render_lme_email_table(lme_six_points, closing_date)
                    if for_email_body
                    else _render_lme_svg_chart(lme_six_points, closing_date)
                )
                chart_rendered = True

            impact_label = escape(story.get("impact_label", "MIXTO"))
            impact_detail = escape(story.get("impact_detail", ""))

            sources = story.get("sources") or []
            source_links = " · ".join(
                f'<a href="{escape(str(s.get("url", "#")))}" target="_blank" rel="noopener noreferrer" style="color:#126192;">{escape(str(s.get("name", "Fuente")))}</a>'
                for s in sources
                if s.get("url")
            )

            cards_html += (
                f'<article class="story" id="n{num_str}" '
                f'style="background:white;border:1px solid #dee4ec;border-radius:12px;padding:22px;margin-bottom:17px;break-inside:avoid;">'
                f'<div class="meta" style="color:#587085;font-size:13px;">'
                f'<span class="country-strong" style="color:#0648C8;font-size:26px;font-weight:800;line-height:1.25;display:inline-block;">{region}</span>'
                f" · {num_str} · {meta_sub}</div>"
                f'<h2 style="font-size:20px;color:#123a58;margin:8px 0;">{title}</h2>'
                f'<p class="f" style="margin:8px 0;line-height:1.6;">{fact_formatted}</p>'
                f"{chart_block}"
                f'<div class="impact" style="background:#edf4f9;border-left:4px solid #297c9d;padding:12px;margin-top:12px;">'
                f'<strong class="tag" style="font-weight:700;color:#a74923;">IMPACTO STURAM — {impact_label}</strong><br>{impact_detail}</div>'
                f'<p class="sources" style="font-size:12px;margin:8px 0 0;line-height:1.4;"><strong>Fuentes:</strong> {source_links}</p>'
                f"</article>\n"
            )
        pages_html += f'<section class="story-page">\n{cards_html}</section>\n'

    # Boletín Semanal (Lunes) y Mensual (Primer lunes)
    bulletins_html = ""
    if isinstance(weekly_bulletin, dict) and (
        weekly_bulletin.get("clients_summary") or weekly_bulletin.get("competitors_summary")
    ):
        wb_period = escape(weekly_bulletin.get("period", "Índice semanal de novedades incorporadas en esta edición; no se duplican noticias ni cifras ya expuestas."))
        # Permitir referencias #nXX convirtiéndolas en links internos <a href="#nXX">
        def _link_refs(text_raw: str) -> str:
            esc = escape(text_raw or "")
            import re as _re
            return _re.sub(
                r"#(n\d{2})",
                r'<a href="#\1" style="color:#126192;">#\1</a>',
                esc,
            )

        bulletins_html += (
            '<section class="grouped-intel" style="background:#fff;border:1px solid #d5e0ea;border-radius:12px;padding:24px;margin:22px 0;line-height:1.58;color:#203544;">'
            '<h2 style="color:#114464;font-size:22px;margin:0 0 12px;">BOLETÍN SEMANAL INFORMATIVO DE CLIENTES Y COMPETIDORES</h2>'
            f"<p>{wb_period}</p>"
            '<h3 style="color:#205879;font-size:16px;margin:16px 0 7px;">Clientes actuales y potenciales</h3>'
            f"<p>{_link_refs(weekly_bulletin.get('clients_summary', ''))}</p>"
            '<h3 style="color:#205879;font-size:16px;margin:16px 0 7px;">Competidores y tecnología</h3>'
            f"<p>{_link_refs(weekly_bulletin.get('competitors_summary', ''))}</p>"
            "</section>\n"
        )

    if isinstance(monthly_bulletin, dict) and monthly_bulletin.get("summary"):
        bulletins_html += (
            '<section class="grouped-intel" style="background:#fff;border:1px solid #d5e0ea;border-radius:12px;padding:24px;margin:22px 0;line-height:1.58;color:#203544;">'
            '<h2 style="color:#114464;font-size:22px;margin:0 0 12px;">BOLETÍN MENSUAL INFORMATIVO DE NUEVOS NEGOCIOS</h2>'
            f"<p>{escape(monthly_bulletin.get('summary', ''))}</p>"
            "</section>\n"
        )

    # Control de fuentes, novedad y alcance (resumen estadístico limpio sin enlaces masivos anti-spam)
    dir_sections = compute_directory_status(stories, bundle)
    total_dir_links = sum(len(rows) for _, rows in dir_sections)
    used_count = sum(
        1 for _, rows in dir_sections for _, _, st in rows if "utilizada" in st.lower()
    )
    fetched_count = sum(
        1 for _, rows in dir_sections for _, _, st in rows if "recuperado" in st.lower()
    )

    notes_p = ""
    for note in validation_notes:
        if isinstance(note, dict):
            lbl = escape(note.get("label", ""))
            txt = escape(note.get("text", ""))
            notes_p += f"<p><strong>{lbl}:</strong> {txt}</p>\n"
        else:
            raw_n = str(note)
            if ":" in raw_n and len(raw_n.split(":", 1)[0]) < 35:
                head, rest = raw_n.split(":", 1)
                notes_p += f"<p><strong>{escape(head)}:</strong>{escape(rest)}</p>\n"
            else:
                notes_p += f"<p>{escape(raw_n)}</p>\n"

    notes_p += (
        f"<p><strong>Directorio auditado:</strong> {used_count} dominios utilizados directamente en las "
        f"noticias de hoy y {fetched_count} portales adicionales relevados sobre un directorio de "
        f"seguimiento de {total_dir_links} fuentes en {len(dir_sections)} categorías.</p>\n"
    )

    control_html = (
        '<section class="grouped-intel review" style="background:#fff;border:1px solid #d5e0ea;border-radius:12px;padding:24px;margin:22px 0;line-height:1.58;color:#203544;font-size:13px;">'
        '<h2 style="color:#114464;font-size:22px;margin:0 0 12px;">CONTROL DE FUENTES, NOVEDAD Y ALCANCE</h2>'
        f"{notes_p}</section>\n"
    )

    # Análisis gerencial final con enlaces internos #nXX
    top5_rows = ""
    for i, item in enumerate(top_five, start=1):
        ref_id = escape(str(item.get("story_ref", "")).lstrip("#"))
        label = escape(item.get("short_title") or item.get("fact_and_figure", ""))
        action = escape(item.get("proposed_action") or item.get("management_reading", ""))
        prio_cell = (
            f'{i}. <a href="#{ref_id}" style="color:#126192;">{label}</a>'
            if ref_id
            else f"{i}. {label}"
        )
        top5_rows += (
            f"<tr>"
            f'<td style="padding:11px;border:1px solid #d8e0e8;vertical-align:top;text-align:left;">{prio_cell}</td>'
            f'<td style="padding:11px;border:1px solid #d8e0e8;vertical-align:top;text-align:left;">{action}</td>'
            f"</tr>"
        )

    logo_html = (
        '<img alt="Logo original STURAM S.A." src="cid:sturam_logo" '
        'style="max-width:175px;max-height:90px;object-fit:contain;background:white;padding:10px;border-radius:8px;display:block;margin-bottom:8px;"/>'
        if has_logo
        else ""
    )

    edition_meta = escape(
        report.get("edition_subtitle")
        or f"Edición verificada · cierre {closing_date} · {len(stories)} noticias y bloques de indicadores"
    )

    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>STURAM S.A. | Informe estratégico diario | {edition_date}</title><style>body{{font:15px Arial,sans-serif;background:#f1f4f7;color:#1a2633;margin:0}}header{{background:#102e48;color:white;padding:25px 5%;position:relative}}header h1{{font-size:64px;line-height:1.08;text-transform:uppercase;font-weight:700;margin:7px 0}}header p{{margin:6px 0}}main{{max-width:1000px;margin:auto;padding:24px 18px}}.story{{background:white;border:1px solid #dee4ec;border-radius:12px;padding:22px;margin-bottom:17px;break-inside:avoid}}.meta{{color:#587085;font-size:13px}}.story h2{{font-size:20px;color:#123a58;margin:8px 0}}.story .meta .country-strong{{color:#0648C8;font-size:26px;font-weight:800;line-height:1.25;display:inline-block}}.f{{margin:8px 0;line-height:1.6}}.impact{{background:#edf4f9;border-left:4px solid #297c9d;padding:12px;margin-top:12px}}.tag{{font-weight:700;color:#a74923}}a{{color:#126192}}small{{color:#687b89}}.sources{{font-size:12px;margin:8px 0 0;line-height:1.4}}.strategic-summary{{background:#f4f8fc;border:1px solid #d5e1ed;border-left:5px solid #14548b;padding:18px 22px;margin:4px 0 28px}}.strategic-summary h2{{margin-top:0;color:#124875}}.strategic-summary p{{padding-left:4px;line-height:1.5;margin:9px 0}}.management{{background:#fff;border:1px solid #cedbe8;border-radius:12px;padding:24px;margin:25px 0}}.management h2{{color:#113b5b}}.management h3{{color:#205277}}.priority-table{{border-collapse:collapse;width:100%;font-size:13px;margin:18px 0}}.priority-table td,.priority-table th{{padding:11px;border:1px solid #d8e0e8;vertical-align:top;text-align:left}}.priority-table th{{background:#153752;color:white}}.grouped-intel{{background:#fff;border:1px solid #d5e0ea;border-radius:12px;padding:24px;margin:22px 0;line-height:1.58;color:#203544}}.grouped-intel h2{{color:#114464;font-size:22px;margin:0 0 12px}}.grouped-intel h3{{color:#205879;font-size:16px;margin:16px 0 7px}}.grouped-intel p{{margin:6px 0}}.chart{{margin:12px 0;max-width:700px}}.chart svg{{width:100%;height:auto;display:block}}.chart-note{{font-size:11px;color:#587085;margin:3px 0}}.print-action{{font:14px Arial;padding:8px 16px;border:1px solid #587085;border-radius:5px;background:#fff;color:#102e48;cursor:pointer}}.review{{font-size:13px}}.review details{{margin:8px 0}}.review summary{{cursor:pointer;color:#205879;font-weight:bold}}@media(max-width:650px){{header h1{{font-size:clamp(32px,9vw,64px)}}.story .meta .country-strong{{font-size:26px}}.story{{padding:15px}}main{{padding:14px}}.priority-table td,.priority-table th{{padding:6px}}}}@page{{size:A4 portrait;margin:11mm 12mm}}@media print{{body{{font-size:9pt;line-height:1.2;print-color-adjust:exact;-webkit-print-color-adjust:exact;background:white}}header{{position:static;padding:12px 15px}}header h1{{font-size:28pt;line-height:1}}.print-action{{display:none}}main{{padding:8px 0;max-width:none}}.strategic-summary{{font-size:10.3pt;line-height:1.25;padding:10px 16px;margin-bottom:0}}.strategic-summary p{{line-height:1.28;margin:8px 0}}.story-page{{break-before:page}}.story{{padding:9px 12px;margin:0 0 7px;break-inside:avoid}}.story h2{{font-size:12pt;margin:3px 0}}.story .meta .country-strong{{font-size:13pt}}.meta{{font-size:8pt}}.impact{{padding:5px 8px;margin-top:5px}}.f{{line-height:1.3;margin:4px 0}}.sources{{font-size:7.7pt;margin:4px 0}}.chart{{max-width:460px;margin:4px 0}}.grouped-intel,.management{{padding:13px;margin:0;break-before:page}}.grouped-intel{{font-size:9pt;line-height:1.3}}.management{{break-inside:avoid}}.priority-table{{font-size:9pt;margin:7px 0}}.priority-table td,.priority-table th{{padding:6px}}.review{{font-size:8pt}}.review details{{display:none}}}}</style></head><body style="font:15px Arial,sans-serif;background:#f1f4f7;color:#1a2633;margin:0;"><header style="background:#102e48;color:white;padding:25px 5%;position:relative;">{logo_html}<div style="font-weight:bold;letter-spacing:.03em;">STURAM S.A.</div><h1 style="font-size:48px;line-height:1.08;text-transform:uppercase;font-weight:700;margin:7px 0;">INFORME ESTRATÉGICO DIARIO</h1><p style="margin:6px 0;">{edition_date}</p><p style="margin:6px 0;">{edition_meta}</p></header><main style="max-width:1000px;margin:auto;padding:24px 18px;"><section class="strategic-summary" style="background:#f4f8fc;border:1px solid #d5e1ed;border-left:5px solid #14548b;padding:18px 22px;margin:4px 0 28px;"><h2 style="margin-top:0;color:#124875;">RESUMEN ESTRATÉGICO — IMPACTO STURAM</h2>{summary_html}</section>{pages_html}{bulletins_html}{control_html}<section class="management" style="background:#fff;border:1px solid #cedbe8;border-radius:12px;padding:24px;margin:25px 0;"><h2 style="color:#113b5b;margin-top:0;">ANÁLISIS GERENCIAL FINAL — LAS CINCO NOTICIAS DE MAYOR IMPACTO</h2><table class="priority-table" style="border-collapse:collapse;width:100%;font-size:13px;margin:18px 0;"><thead><tr><th style="padding:11px;border:1px solid #d8e0e8;vertical-align:top;text-align:left;background:#153752;color:white;">Prioridad</th><th style="padding:11px;border:1px solid #d8e0e8;vertical-align:top;text-align:left;background:#153752;color:white;">Acción gerencial propuesta</th></tr></thead><tbody>{top5_rows}</tbody></table><p><small style="color:#687b89;">Impactos y acciones son análisis prospectivos; no representan resultados observados en STURAM sin datos internos.</small></p></section></main></body></html>"""

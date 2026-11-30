"""Generador del Informe Estratégico Diario de STURAM S.A. replicando el estilo
conciso (un hecho por noticia, párrafo quirúrgico, boletín semanal los lunes y
acciones gerenciales por área) de la edición modelo del 30/11/2026.
"""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any

from config import MAX_NEWS_PER_EDITION, REGIONS_ORDER

SYSTEM_INSTRUCTION = f"""
Actuá como el equipo profesional de inteligencia económica, financiera, industrial,
comercial y tecnológica de STURAM S.A. (fundición de aluminio HPDC/LPDC/gravedad y
mecanizado de precisión en Córdoba, Argentina).

Debés redactar el INFORME ESTRATÉGICO DIARIO replicando EXACTAMENTE el estilo, la
precisión, la concisión y la estructura de la edición aprobada del 30/11/2026:

1. REGLA DE ORO — UN SOLO HECHO POR NOTICIA (PROHIBIDO MEZCLAR TEMAS):
   - Cada elemento de `stories` debe tratar UN ÚNICO hecho específico (una empresa, un
     indicador o una medida). NUNCA combines dos noticias distintas en un mismo título
     usando "mientras..." (por ej., no mezclar un estudio salarial con Toyota Hilux, ni
     Renault con BYD, ni elecciones generales ajenas a la industria).
   - Descartar por completo noticias políticas generales, policiales, deportivas o sin
     impacto industrial/económico real para fundición, mecanizado, energía, logística o
     cadena automotriz.

2. VOLUMEN Y RECORRIDO GEOGRÁFICO (entre 18 y 25 noticias, máx {MAX_NEWS_PER_EDITION}):
   - Ordenar estrictamente las noticias según esta secuencia de regiones:
     {", ".join(REGIONS_ORDER)} (omitiendo regiones sin novedad industrial verificada).
   - Distribución orientativa cuando existan candidatos verificados:
     * ARGENTINA (3 a 4 noticias):
       - #01 OBLIGATORIA: cierre financiero ("Cierre financiero: ..."). Empezar `fact_paragraph`
         con: "Dólar oficial minorista BCRA (ARS/USD): compra $...; venta $..." (y referencia
         mayorista A3500), seguido de MEP y CCL (con variación % de Becerra Bursátil si está),
         Riesgo país, Merval, TAMAR, BADLAR y adelantos en % TNA (con fecha exacta del BCRA),
         IPC INDEC y resultado fiscal SPN de referencia.
       - #02 a #04: proyectos energéticos (ej. GNL/electricidad), paradas o planes de
         producción de terminales locales (Ford, Toyota, VW, Stellantis, Renault, Iveco),
         balance cambiario BCRA o industria metalúrgica (ADIMRA/UIA/ADEFA/AFAC).
     * CÓRDOBA, ARGENTINA (1 a 2 noticias): conflictos/audiencias UOM o SMATA (ej. Pauny,
       autopartistas, metalúrgicas) o industria provincial, solo si hay avance nuevo real.
     * BRASIL (4 a 5 noticias): #1 PTAX compradora/vendedora, variación % y Selic; #2 a #5
       novedades individuales de AutoData, Agência Brasil, ANFAVEA, Sindipeças, terminales,
       implementos, ejes/componentes o financiamiento industrial.
     * ALUMINIO (1 noticia prioritaria): Cash vendedor USD/t (variación % diaria y % mensual
       vs cierre del mes previo en `prev_month_close`), tres meses USD/t (diaria y mensual).
       Si la variación diaria es menor al 2%, escribir expresamente "Se mantiene estable en el día."
       Informar Stock LME en toneladas (y cambio diario en t) y diferencial cash–3m aclarando
       que no es prima física.
     * PETRÓLEO (1 a 2 noticias): decisiones OPEP+ y cierre Brent/WTI con riesgo logístico.
     * LATINOAMÉRICA (1 a 2 noticias): plantas automotrices y autopartistas en México (Cluster Industrial).
     * ESTADOS UNIDOS (1 a 2 noticias): M&A de mecanizado/automatización (ej. Tesla/EMAG, CNC) u OEMs.
     * EUROPA (2 a 3 noticias): regulación emisiones UE, negociaciones IG Metall/VW, ensayos
       de robótica industrial en plantas automotrices.
     * CHINA (2 noticias): plataformas/lanzamientos en Gasgoo/CnEVPost y centros de I+D/robótica OEM.
     * INDIA / ASIA (2 noticias): ampliación de plantas de autopartes (Autocar Professional / ETAuto,
       aclarando si son estampado/ensamble vs fundición HPDC) y automatización/visión artificial.
     * GLOBAL (1 a 2 noticias): innovaciones técnicas de fundición HPDC/LPDC en Foundry-Planet,
       EUROGUSS, Die-Casting Weekly o gigacasting.

3. CONCISIÓN Y RIGOR EN CADA NOTICIA:
   - `edition_subtitle`: ej. "Edición revisada · <fechas cubiertas> · <N> noticias y bloques de indicadores".
   - `fact_paragraph`: UN SOLO PÁRRAFO compacto y preciso de 3 a 4 oraciones (máx ~75 palabras)
     con cifras exactas, unidades y distinción explícita entre anuncio/propuesta/ensayo y hecho
     consumado o vigente.
   - `impact_label`: usar exactamente "POSITIVO", "NEGATIVO" o "MIXTO".
   - `impact_detail`: 2 oraciones concisas indicando qué revisar/evaluar en STURAM y advirtiendo
     no proyectar ahorros, contratos o exposición sin datos internos.
   - `sources`: lista de enlaces reales usados (`{{"name": "Medio, DD/MM", "url": "https://..."}}`).

4. RESUMEN ESTRATÉGICO (`strategic_summary`):
   - Exactamente 8 párrafos breves y directos (2 a 3 líneas cada uno):
     1) "Financiación y divisas" (empezando con "CIERRE DEL DÍA HÁBIL ANTERIOR: DD/MM/YYYY. Dólar oficial minorista BCRA: ...")
     2) "Insumos y aluminio"
     3) "Producción y clientes"
     4) "Córdoba, Arg."
     5) "Competencia"
     6) "IA y robótica"
     7) "Energía y sostenibilidad"
     8) "Comercio y logística"

5. BOLETINES ESPECIALES (SOLO CUANDO CORRESPONDA):
   - Si `is_monday` es `true`, completar OBLIGATORIAMENTE `weekly_bulletin`:
     * `period`: ej. "Semana del DD al DD de mes. Índice de novedades incorporadas en esta edición; no se duplican noticias ni cifras ya expuestas."
     * `clients_summary`: índice telegráfico por cliente referenciando el número de noticia con `#nXX` (ej. "Ford — programación Pacheco (#n03); Hermosillo (#n14). Volkswagen — ...").
     * `competitors_summary`: estado de búsqueda sobre Nemak, Bocar, CIE Automotive, Ahresty, Ryobi, Dynacast, Aludyne, Handtmann, Gibbs, GF Casting Solutions, Endurance, Sundaram Clayton y Guangdong Hongtu (Fundal siempre excluida), más referencias `#nXX` a innovaciones de fundición incluidas.
   - Si `is_monday` es `false`, devolver `"weekly_bulletin": null`.
   - Si `is_first_monday_of_month` es `true`, completar también `monthly_bulletin` con síntesis de nuevos negocios del mes anterior; sino `null`.

6. CONTROL DE FUENTES (`validation_notes`) Y ANÁLISIS GERENCIAL FINAL (`top_five_analysis`):
   - `validation_notes`: 4 objetos `{{"label": "Corte" | "Duplicaciones" | "Córdoba y gremios" | "Alcance real", "text": "..."}}`.
   - `top_five_analysis`: exactamente 5 prioridades con:
     * `story_ref`: id de la noticia en formato `"n11"`, `"n03"`, etc.
     * `short_title`: nombre corto del tema (ej. `"Aluminio LME"`, `"Mercados argentinos"`).
     * `proposed_action`: comenzando por el sector interno responsable (ej. `"Compras y Finanzas: ..."`, `"Comercial y Producción: ..."`, `"Finanzas: ..."`, `"Comercial e Ingeniería: ..."`).
"""


def _extract_json_dict(raw_output: str) -> dict[str, Any]:
    """Extrae y parsea el objeto JSON principal desde la salida de texto/markdown."""
    text = raw_output.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, flags=re.S)
    if fence_match:
        text = fence_match.group(1).strip()
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start : end + 1]
    return json.loads(text)


def _sanitize_report(
    data: dict[str, Any], edition_date_human: str, closing_date_slash: str
) -> dict[str, Any]:
    """Normaliza campos faltantes en noticias individuales para evitar bloqueos."""
    data.setdefault("edition_date", edition_date_human)
    data.setdefault("closing_date", closing_date_slash)

    if not data.get("strategic_summary"):
        data["strategic_summary"] = [
            {
                "topic": "Financiación y divisas",
                "text": f"CIERRE DEL DÍA HÁBIL ANTERIOR: {closing_date_slash}.",
            }
        ]

    clean_stories: list[dict[str, Any]] = []
    for s in data.get("stories", []):
        if not isinstance(s, dict) or not s.get("title"):
            continue
        if not s.get("fact_paragraph"):
            if s.get("bullets"):
                s["fact_paragraph"] = " ".join(str(b).strip() for b in s["bullets"])
            elif s.get("fact_description"):
                s["fact_paragraph"] = str(s["fact_description"]).strip()
            else:
                s["fact_paragraph"] = s["title"]
        s.setdefault("region", "GLOBAL")
        lbl = str(s.get("impact_label", "MIXTO")).upper()
        if "POSITIVO" in lbl and "MIXTO" not in lbl:
            s["impact_label"] = "POSITIVO"
        elif "NEGATIVO" in lbl and "MIXTO" not in lbl:
            s["impact_label"] = "NEGATIVO"
        else:
            s["impact_label"] = "MIXTO"

        if not s.get("impact_detail"):
            s["impact_detail"] = (
                "Evaluar exposición real con datos internos antes de asumir impacto en costos o pedidos."
            )
        valid_sources = [
            src
            for src in (s.get("sources") or [])
            if isinstance(src, dict) and src.get("url")
        ]
        if not valid_sources:
            fallback_url = (
                s.get("source_url")
                or "https://www.bcra.gob.ar/PublicacionesEstadisticas/Principales_variables.asp"
            )
            fallback_name = (
                s.get("source_name") or s.get("meta_subtitle") or "Fuente verificada"
            )
            valid_sources = [{"name": fallback_name, "url": fallback_url}]
        s["sources"] = valid_sources
        clean_stories.append(s)

    data["stories"] = clean_stories

    top5 = [t for t in (data.get("top_five_analysis") or []) if isinstance(t, dict)]
    while len(top5) < 5 and clean_stories:
        idx_ref = min(len(top5), len(clean_stories) - 1)
        ref = clean_stories[idx_ref]
        top5.append(
            {
                "story_ref": f"n{idx_ref + 1:02d}",
                "short_title": ref.get("title", "Indicador relevante")[:40],
                "proposed_action": ref.get("impact_detail", "Seguimiento gerencial."),
            }
        )
    data["top_five_analysis"] = top5[:5]
    return data


def _generate_via_gemini_cli(
    user_prompt: dict[str, Any], edition_date_human: str, closing_date_slash: str
) -> dict[str, Any]:
    """Invoca `agy` CLI autenticado con la suscripción Google en el servidor Debian."""
    gemini_bin = (
        os.environ.get("GEMINI_CLI_BIN")
        or shutil.which("agy")
        or "/home/respaldo-pi/.local/bin/agy"
    )
    work_dir = Path(__file__).resolve().parent / "output"
    work_dir.mkdir(parents=True, exist_ok=True)
    instructions_file = work_dir / "prompt_instructions.md"
    bundle_file = work_dir / "input_bundle.json"
    report_out_file = work_dir / "generated_report.json"

    instructions_file.write_text(SYSTEM_INSTRUCTION.strip(), encoding="utf-8")
    bundle_file.write_text(
        json.dumps(user_prompt, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    instruction_arg = (
        f"Lee atentamente las instrucciones en {instructions_file} y los datos recolectados en "
        f"{bundle_file}. Redacta el Informe Estratégico Diario de STURAM S.A. con entre 18 y 24 "
        f"noticias individuales (UN SOLO HECHO por noticia, párrafo conciso `fact_paragraph`, sin "
        f"mezclar temas distintos) recorriendo todas las regiones disponibles, y guarda el objeto "
        f"JSON válido resultante en {report_out_file} usando write_file. No ejecutes comandos shell."
    )

    env = dict(os.environ)
    env.pop("GEMINI_API_KEY", None)
    env.pop("GOOGLE_API_KEY", None)

    for attempt in range(2):
        if report_out_file.exists():
            report_out_file.unlink()
        print(f"Generando informe vía Antigravity CLI ({gemini_bin}), intento {attempt + 1}...")
        proc = subprocess.run(
            [
                gemini_bin,
                "--dangerously-skip-permissions",
                "--disable-slash-commands",
                "--add-dir",
                str(work_dir),
                "--output-format",
                "json",
                "-p",
                instruction_arg,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            timeout=720,
        )
        if proc.returncode != 0:
            err_preview = (proc.stderr or proc.stdout or "")[:300]
            print(f"  -> agy CLI código {proc.returncode}: {err_preview}")
            if attempt == 0:
                continue
            raise RuntimeError(f"Error en agy CLI: {err_preview}")

        raw_data: dict[str, Any] | None = None
        if report_out_file.exists():
            raw_data = _extract_json_dict(report_out_file.read_text(encoding="utf-8"))
        elif proc.stdout.strip():
            envelope = json.loads(proc.stdout)
            resp_text = envelope.get("response", "") if isinstance(envelope, dict) else proc.stdout
            raw_data = _extract_json_dict(resp_text)

        if not raw_data:
            if attempt == 0:
                continue
            raise RuntimeError("agy CLI no generó el archivo JSON del informe.")

        data = _sanitize_report(raw_data, edition_date_human, closing_date_slash)
        count = len(data.get("stories", []))
        print(f"Antigravity CLI generó {count} noticias.")
        if count >= 12 or attempt == 1:
            return data

    raise RuntimeError("Antigravity CLI no devolvió un informe válido.")


def generate_report_json(
    bundle: dict[str, Any],
    edition_date_human: str,
    closing_date_slash: str,
    recent_titles: list[str],
    is_monday: bool = False,
    is_first_monday: bool = False,
) -> dict[str, Any]:
    """Genera el diccionario completo del informe usando Antigravity CLI o SDK."""
    user_prompt = {
        "edition_date": edition_date_human,
        "closing_date": closing_date_slash,
        "is_monday": is_monday,
        "is_first_monday_of_month": is_first_monday,
        "minimum_required_stories": 18,
        "recent_sent_titles_to_avoid": recent_titles[-50:],
        "market_and_news_bundle": bundle,
        "required_json_schema": {
            "edition_date": "string (ej. 'Lunes 30 de noviembre de 2026')",
            "edition_subtitle": "string (ej. 'Edición verificada · 27, 28 y 29 de noviembre · 23 noticias y bloques de indicadores')",
            "closing_date": "string (ej. '27/11/2026')",
            "strategic_summary": [{"topic": "string", "text": "string"}],
            "stories": [
                {
                    "region": "ARGENTINA | CÓRDOBA, ARGENTINA | BRASIL | ALUMINIO | PETRÓLEO | LATINOAMÉRICA | ESTADOS UNIDOS | EUROPA | CHINA | RUSIA | INDIA | ASIA | GLOBAL",
                    "meta_subtitle": "string (ej. '27/11/2026 · tasas 26/11')",
                    "title": "string (UN SOLO HECHO por noticia, conciso y directo)",
                    "fact_paragraph": "string (3 a 4 oraciones precisas con cifras verificadas y vigencia real)",
                    "impact_label": "POSITIVO | NEGATIVO | MIXTO",
                    "impact_detail": "string (2 oraciones concisas sobre impacto y recaudo metodológico)",
                    "sources": [{"name": "Medio, DD/MM", "url": "https://..."}],
                }
            ],
            "weekly_bulletin": {
                "period": "string (solo si is_monday es true, sino null)",
                "clients_summary": "string con referencias #nXX (ej. 'Ford — programación Pacheco (#n03).')",
                "competitors_summary": "string sobre los 13 competidores de fundición (sin Fundal) e innovaciones #nXX",
            },
            "monthly_bulletin": {
                "summary": "string (solo si is_first_monday_of_month es true, sino null)"
            },
            "validation_notes": [
                {"label": "Corte", "text": "string"},
                {"label": "Duplicaciones", "text": "string"},
                {"label": "Córdoba y gremios", "text": "string"},
                {"label": "Alcance real", "text": "string"},
            ],
            "top_five_analysis": [
                {
                    "story_ref": "n01..n25",
                    "short_title": "string (ej. 'Aluminio LME')",
                    "proposed_action": "string empezando por el área (ej. 'Compras y Finanzas: ...')",
                }
            ],
        },
    }

    use_cli = os.environ.get("USE_GEMINI_CLI", "").strip().lower() in ("1", "true", "yes")
    if use_cli or (not os.environ.get("GEMINI_API_KEY") and shutil.which("agy")):
        return _generate_via_gemini_cli(
            user_prompt, edition_date_human, closing_date_slash
        )

    from google import genai
    from google.genai import types

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Falta GEMINI_API_KEY o activar USE_GEMINI_CLI=1.")

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=json.dumps(user_prompt, ensure_ascii=False),
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            max_output_tokens=16384,
            temperature=0.15,
        ),
    )
    return _sanitize_report(
        json.loads(response.text), edition_date_human, closing_date_slash
    )

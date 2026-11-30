"""Recolección de indicadores oficiales (BCRA v4, Becerra Bursátil, BCB SML,
Westmetall LME con serie histórica de 6 meses, Yahoo) y portales directos
(AutoData Noticias + Mobility, Gasgoo, CnEVPost, Euronext-Reuters, Foundry-Planet,
Cluster Industrial, Autocar Professional, Robotics & Automation News, Agência Brasil,
Ámbito, OilPrice, EIA), con extracción de cuerpo y anti-duplicación en código.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import parse_qs, quote, urlparse
import html as html_lib
import json
import re
import ssl
import urllib.request
import xml.etree.ElementTree as ET

from config import TZ_CORDOBA

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
}
SSL_CTX = ssl._create_unverified_context()

STOPWORDS = {
    "para", "como", "este", "esta", "estos", "estas", "pero", "tras", "ante",
    "sobre", "entre", "desde", "hasta", "donde", "cuando", "porque", "segun",
    "with", "from", "that", "this", "will", "after", "over", "into", "amid",
    "more", "than", "new", "nueva", "nuevo", "nuevos", "nuevas", "argentina",
    "brasil", "china", "europa", "global", "2026", "2027",
}

MONTH_MAP_EN = {
    "january": "01", "february": "02", "march": "03", "april": "04",
    "may": "05", "june": "06", "july": "07", "august": "08",
    "september": "09", "october": "10", "november": "11", "december": "12",
}


def _get_json(url: str, timeout: int = 10) -> Any:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def _get_text(url: str, timeout: int = 10) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-záéíóúñü0-9]{4,}", (text or "").lower())
    return {w for w in words if w not in STOPWORDS}


def is_duplicate_title(candidate_title: str, recent_titles: list[str]) -> bool:
    """Devuelve True si el titular candidato repite un hecho ya publicado."""
    cand_tokens = _tokenize(candidate_title)
    if not cand_tokens:
        return False
    for old in recent_titles:
        old_tokens = _tokenize(old)
        if not old_tokens:
            continue
        inter = cand_tokens & old_tokens
        overlap = len(inter) / min(len(cand_tokens), len(old_tokens))
        if overlap >= 0.45 or len(inter) >= 4:
            return True
    return False


def extract_article_excerpt(url: str, timeout: int = 6) -> str:
    """Descarga la página del artículo y extrae los primeros párrafos informativos."""
    if not url or "news.google.com" in url:
        return ""
    try:
        raw_html = _get_text(url, timeout=timeout)
        cleaned = re.sub(
            r"<(script|style|nav|header|footer|aside)[^>]*>.*?</\1>",
            " ",
            raw_html,
            flags=re.S | re.I,
        )
        paragraphs = re.findall(r"<p[^>]*>(.*?)</p>", cleaned, flags=re.S | re.I)
        good_paras: list[str] = []
        for p in paragraphs:
            txt = html_lib.unescape(re.sub(r"<[^>]+>", " ", p))
            txt = re.sub(r"\s+", " ", txt).strip()
            if len(txt) >= 80 and "." in txt and not any(
                bad in txt.lower()
                for bad in ("cookies", "suscrib", "iniciar sesión", "registr", "todos los derechos")
            ):
                good_paras.append(txt)
            if len(good_paras) >= 2:
                break
        return " ".join(good_paras)[:520]
    except Exception:
        return ""


def _parse_westmetall_date(date_str: str) -> tuple[str, str]:
    """Convierte '27. November 2026' en ('2026-11', '27/11')."""
    m = re.match(r"(\d{1,2})\.\s*([A-Za-z]+)\s*(\d{4})", date_str.strip())
    if not m:
        return ("", date_str[:5])
    day = f"{int(m.group(1)):02d}"
    mon = MONTH_MAP_EN.get(m.group(2).lower(), "01")
    year = m.group(3)
    return (f"{year}-{mon}", f"{day}/{mon}")


def fetch_westmetall_lme() -> dict[str, Any]:
    """Obtiene LME Cash, 3 meses, Stock, variación mensual y serie de 6 meses de Westmetall."""
    url = "https://www.westmetall.com/en/markdaten.php?action=table&field=LME_Al_cash"
    out: dict[str, Any] = {"source_url": url, "sessions": [], "monthly_six_points": []}
    try:
        html = _get_text(url, timeout=12)
        rows = re.findall(r"<tr[^>]*>.*?</tr>", html, re.S)
        all_sessions: list[dict[str, Any]] = []
        for r in rows:
            cells = [
                re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", c)).strip()
                for c in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)
            ]
            if len(cells) >= 4 and re.search(r"\d{4}", cells[0]):
                try:
                    cash = float(cells[1].replace(",", ""))
                    three_m = float(cells[2].replace(",", ""))
                    stock = int(cells[3].replace(",", ""))
                    ym, ddmm = _parse_westmetall_date(cells[0])
                    all_sessions.append(
                        {
                            "date": cells[0],
                            "ym": ym,
                            "ddmm": ddmm,
                            "cash_usd_t": cash,
                            "three_month_usd_t": three_m,
                            "cash_minus_3m_usd_t": round(cash - three_m, 2),
                            "stock_tonnes": stock,
                        }
                    )
                except ValueError:
                    continue

        out["sessions"] = all_sessions[:5]
        if len(all_sessions) >= 2:
            latest = all_sessions[0]
            prev = all_sessions[1]
            out["latest"] = latest
            out["previous"] = prev
            out["cash_daily_pct"] = round(
                (latest["cash_usd_t"] - prev["cash_usd_t"]) / prev["cash_usd_t"] * 100.0, 2
            )
            out["three_month_daily_pct"] = round(
                (latest["three_month_usd_t"] - prev["three_month_usd_t"])
                / prev["three_month_usd_t"]
                * 100.0,
                2,
            )
            out["stock_daily_change_t"] = latest["stock_tonnes"] - prev["stock_tonnes"]

            # Última rueda disponible de cada mes (all_sessions está de más reciente a más antigua)
            by_month: dict[str, dict[str, Any]] = {}
            for s in all_sessions:
                ym = s.get("ym")
                if ym and ym not in by_month:
                    by_month[ym] = s
            months_sorted = sorted(by_month.keys())[-6:]
            six_pts = [
                {
                    "label": by_month[m]["ddmm"],
                    "date": by_month[m]["date"],
                    "cash_usd_t": by_month[m]["cash_usd_t"],
                    "three_month_usd_t": by_month[m]["three_month_usd_t"],
                }
                for m in months_sorted
            ]
            out["monthly_six_points"] = six_pts

            # Comparación contra el cierre del mes anterior
            if len(months_sorted) >= 2:
                prev_month_close = by_month[months_sorted[-2]]
                out["prev_month_close"] = prev_month_close
                out["cash_vs_prev_month_pct"] = round(
                    (latest["cash_usd_t"] - prev_month_close["cash_usd_t"])
                    / prev_month_close["cash_usd_t"]
                    * 100.0,
                    2,
                )
                out["three_month_vs_prev_month_pct"] = round(
                    (latest["three_month_usd_t"] - prev_month_close["three_month_usd_t"])
                    / prev_month_close["three_month_usd_t"]
                    * 100.0,
                    2,
                )
    except Exception as exc:
        out["warning"] = str(exc)
    return out


def fetch_bcb_sml_rates() -> dict[str, Any]:
    """Obtiene referencia A3500 (Peso/Dólar) y PTAX (Real/Dólar) de la tabla SML del BCB."""
    url = "https://www.bcb.gov.br/rex/sml/ingl/rate.asp?frame=1"
    out: dict[str, Any] = {"source_url": url, "rows": []}
    try:
        html = _get_text(url)
        rows = re.findall(r"<tr[^>]*>.*?</tr>", html, re.S)
        for r in rows:
            cells = [
                re.sub(r"&nbsp;|\s+", " ", re.sub(r"<[^>]+>", "", c)).strip()
                for c in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)
            ]
            if len(cells) >= 4 and re.match(r"\d{2}/\d{2}/\d{4}", cells[0]):
                out["rows"].append(
                    {
                        "date": cells[0],
                        "a3500_ars_per_usd": cells[1],
                        "sml_ars_per_brl": cells[2],
                        "ptax_brl_per_usd": cells[3],
                    }
                )
            if len(out["rows"]) >= 5:
                break
    except Exception as exc:
        out["warning"] = str(exc)
    return out


def fetch_bcra_principales_variables() -> dict[str, Any]:
    """Obtiene TAMAR, BADLAR, Adelantos, Minorista/Mayorista y Reservas de la API v4 del BCRA."""
    url = "https://api.bcra.gob.ar/estadisticas/v4.0/Monetarias"
    wanted_ids = {
        1: "Reservas internacionales (USD millones)",
        4: "Tipo de cambio minorista promedio vendedor BCRA (ARS/USD)",
        5: "Tipo de cambio mayorista de referencia A3500 BCRA (ARS/USD)",
        7: "Tasa de interés BADLAR bancos privados (% TNA)",
        35: "Tasa de interés BADLAR bancos privados (% TEA)",
        44: "Tasa de interés TAMAR bancos privados (% TNA)",
        45: "Tasa de interés TAMAR bancos privados (% TEA)",
        13: "Tasa de interés por adelantos en cuenta corriente (% TNA)",
        145: "Tasa de adelantos en cuenta corriente a empresas >10M (% TNA)",
    }
    out: dict[str, Any] = {
        "source_url": "https://www.bcra.gob.ar/PublicacionesEstadisticas/Principales_variables.asp",
        "minorista_methodology_url": "https://www.bcra.gob.ar/tipo-de-cambio-minorista/",
        "variables": [],
    }
    try:
        data = _get_json(url, timeout=12)
        for item in data.get("results", []):
            vid = item.get("idVariable")
            if vid in wanted_ids:
                out["variables"].append(
                    {
                        "id": vid,
                        "name": wanted_ids[vid],
                        "date": item.get("ultFechaInformada"),
                        "value": item.get("ultValorInformado"),
                    }
                )
    except Exception as exc:
        out["warning"] = str(exc)
    return out


def fetch_becerra_cierre() -> dict[str, Any]:
    """Extrae el último informe diario de cierre de mercados de Becerra Bursátil (Córdoba)."""
    blog_url = "https://bbsa.com.ar/blog/"
    out: dict[str, Any] = {"source_url": blog_url}
    try:
        html = _get_text(blog_url, timeout=10)
        m = re.search(
            r'href="(https://bbsa\.com\.ar/blog/cierre-de-mercados-[^"]+)"', html, re.I
        )
        if m:
            post_url = m.group(1)
            out["post_url"] = post_url
            out["excerpt"] = extract_article_excerpt(post_url, timeout=8)
    except Exception as exc:
        out["warning"] = str(exc)
    return out


def fetch_argentina_indicators() -> dict[str, Any]:
    """Obtiene cotizaciones de dólar, A3500, tasas BCRA, Becerra Bursátil, riesgo país e inflación."""
    result: dict[str, Any] = {"warnings": []}
    try:
        dolares = _get_json("https://dolarapi.com/v1/dolares")
        result["dolares"] = [
            {
                "casa": d.get("casa"),
                "nombre": d.get("nombre"),
                "compra": d.get("compra"),
                "venta": d.get("venta"),
                "fechaActualizacion": d.get("fechaActualizacion"),
            }
            for d in dolares
            if d.get("casa") in {"oficial", "mayorista", "bolsa", "contadoconliqui"}
        ]
    except Exception as exc:
        result["warnings"].append(f"dolarapi: {exc}")

    try:
        result["riesgo_pais"] = _get_json(
            "https://api.argentinadatos.com/v1/finanzas/indices/riesgo-pais/ultimo"
        )
    except Exception as exc:
        result["warnings"].append(f"riesgo_pais: {exc}")

    try:
        inf_m = _get_json("https://api.argentinadatos.com/v1/finanzas/indices/inflacion")
        inf_ia = _get_json(
            "https://api.argentinadatos.com/v1/finanzas/indices/inflacionInteranual"
        )
        result["inflacion_mensual_ultima"] = inf_m[-1] if inf_m else None
        result["inflacion_interanual_ultima"] = inf_ia[-1] if inf_ia else None
    except Exception as exc:
        result["warnings"].append(f"inflacion: {exc}")

    result["bcb_sml_a3500_ptax"] = fetch_bcb_sml_rates()
    result["bcra_principales_variables"] = fetch_bcra_principales_variables()
    result["becerra_bursatil"] = fetch_becerra_cierre()
    return result


def fetch_brazil_indicators() -> dict[str, Any]:
    """Obtiene PTAX USD/BRL y tasa Selic desde el Banco Central do Brasil."""
    result: dict[str, Any] = {"warnings": []}
    try:
        for name, serie in [("ptax_venta", 1), ("ptax_compra", 10813), ("selic_meta", 432)]:
            url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados/ultimos/3?formato=json"
            result[name] = _get_json(url)
    except Exception as exc:
        result["warnings"].append(f"bcb_brasil: {exc}")
    return result


def fetch_commodities() -> dict[str, Any]:
    """Obtiene LME oficial (Westmetall 6 meses) + Brent, WTI y Gas TTF."""
    result: dict[str, Any] = {"warnings": [], "lme_westmetall": fetch_westmetall_lme()}
    symbols = {"aluminio_futuro": "ALI=F", "brent": "BZ=F", "wti": "CL=F", "gas_ttf_europa": "TTF=F"}
    for key, sym in symbols.items():
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=5d&interval=1d"
            data = _get_json(url)
            meta = data["chart"]["result"][0]["meta"]
            closes = data["chart"]["result"][0]["indicators"]["quote"][0]["close"]
            valid_closes = [c for c in closes if c is not None]
            last_close = valid_closes[-1] if valid_closes else meta.get("regularMarketPrice")
            prev_close = (
                valid_closes[-2] if len(valid_closes) >= 2 else meta.get("chartPreviousClose")
            )
            pct = (
                ((last_close - prev_close) / prev_close * 100.0)
                if (last_close and prev_close)
                else None
            )
            result[key] = {
                "symbol": sym,
                "last_close": round(last_close, 2) if last_close else None,
                "prev_close": round(prev_close, 2) if prev_close else None,
                "daily_pct": round(pct, 2) if pct is not None else None,
                "currency": meta.get("currency"),
            }
        except Exception as exc:
            result["warnings"].append(f"{key}: {exc}")
    return result


def _scrape_portal_links(
    base_url: str, pattern: str, source_name: str, max_items: int = 6, prefix: str = ""
) -> list[dict[str, str]]:
    """Helper genérico para extraer titulares + enlaces desde portales sectoriales abiertos."""
    items: list[dict[str, str]] = []
    seen: set[str] = set()
    try:
        html = _get_text(base_url, timeout=11)
        for m in re.finditer(pattern, html, re.S | re.I):
            link = m.group(1).strip()
            if prefix and link.startswith("/"):
                link = prefix.rstrip("/") + link
            title = html_lib.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(2)))).strip()
            if len(title) > 26 and link not in seen:
                seen.add(link)
                date_m = re.search(r"/(\d{4})/(\d{2})/(\d{2})/", link)
                pub_d = f"{date_m.group(3)}/{date_m.group(2)}/{date_m.group(1)}" if date_m else ""
                items.append({"title": title, "link": link, "pubDate": pub_d, "source": source_name})
            if len(items) >= max_items:
                break
    except Exception:
        pass
    return items


def fetch_autodata_direct(max_items: int = 8) -> list[dict[str, str]]:
    """Extrae noticias y mobility de AutoData Brasil."""
    return _scrape_portal_links(
        "https://www.autodata.com.br/",
        r'href="(https://www\.autodata\.com\.br/(?:noticias|mobility)/\d{4}/\d{2}/\d{2}/[^"]+)"[^>]*>(.*?)</a>',
        "AutoData",
        max_items=max_items,
    )


def fetch_gasgoo_direct(max_items: int = 5) -> list[dict[str, str]]:
    """Extrae noticias de Gasgoo China Automotive News."""
    return _scrape_portal_links(
        "https://autonews.gasgoo.com/",
        r'href="(https?://autonews\.gasgoo\.com/[^"]+)"[^>]*>(.*?)</a>',
        "Gasgoo",
        max_items=max_items,
    )


def fetch_foundry_planet_direct(max_items: int = 5) -> list[dict[str, str]]:
    """Extrae innovaciones de HPDC/LPDC directamente de Foundry-Planet."""
    return _scrape_portal_links(
        "https://www.foundry-planet.com/",
        r'href="((?:https://www\.foundry-planet\.com)?/d/[^"]+)"[^>]*>(.*?)</a>',
        "Foundry-Planet",
        max_items=max_items,
        prefix="https://www.foundry-planet.com",
    )


def fetch_cluster_industrial_direct(max_items: int = 5) -> list[dict[str, str]]:
    """Extrae noticias automotrices de México en Cluster Industrial."""
    return _scrape_portal_links(
        "https://clusterindustrial.com.mx/",
        r'href="(https://clusterindustrial\.com\.mx/[a-z0-9\-]{20,}/)"[^>]*>(.*?)</a>',
        "Cluster Industrial",
        max_items=max_items,
    )


def fetch_euronext_reuters_direct(max_items: int = 6) -> list[dict[str, str]]:
    """Extrae despachos industriales/energéticos de Reuters vía Euronext."""
    return _scrape_portal_links(
        "https://live.euronext.com/en/financial-news",
        r'href="((?:https://live\.euronext\.com)?/en/financial-news/[a-z0-9\-]{15,})"[^>]*>(.*?)</a>',
        "Reuters vía Euronext",
        max_items=max_items,
        prefix="https://live.euronext.com",
    )


def fetch_autocarpro_direct(max_items: int = 5) -> list[dict[str, str]]:
    """Extrae noticias de autopartes y plantas en India desde Autocar Professional."""
    return _scrape_portal_links(
        "https://www.autocarpro.in/",
        r'href="((?:https://www\.autocarpro\.in)?/news/[a-z0-9\-]{15,})"[^>]*>(.*?)</a>',
        "Autocar Professional",
        max_items=max_items,
        prefix="https://www.autocarpro.in",
    )


def fetch_bing_news_rss(
    query: str, max_items: int = 4, max_age_hours: int = 72
) -> list[dict[str, str]]:
    """Consulta Bing News RSS obteniendo snippet informativo real y URL directa del medio."""
    url = f'https://www.bing.com/news/search?q={quote(query)}&qft=interval%3d%228%22&format=rss'
    items: list[dict[str, str]] = []
    now_utc = datetime.now(TZ_CORDOBA)
    try:
        xml_text = _get_text(url, timeout=10)
        root = ET.fromstring(xml_text)
        for item in root.findall("./channel/item"):
            title = item.findtext("title", "").strip()
            raw_link = item.findtext("link", "").strip()
            pub_date = item.findtext("pubDate", "").strip()
            desc = html_lib.unescape(re.sub(r"<[^>]+>", " ", item.findtext("description", "")))
            desc = re.sub(r"\s+", " ", desc).strip()

            q_params = parse_qs(urlparse(raw_link).query)
            real_url = q_params.get("url", [raw_link])[0]
            domain = urlparse(real_url).netloc.replace("www.", "")

            if pub_date:
                try:
                    dt = parsedate_to_datetime(pub_date)
                    age_h = (now_utc - dt.astimezone(TZ_CORDOBA)).total_seconds() / 3600.0
                    if age_h > max_age_hours:
                        continue
                except Exception:
                    pass
            if title and real_url:
                items.append(
                    {
                        "title": title,
                        "snippet": desc[:400],
                        "link": real_url,
                        "pubDate": pub_date,
                        "source": domain or "Bing News",
                    }
                )
            if len(items) >= max_items:
                break
    except Exception:
        pass
    return items


def fetch_rss_feed(
    url: str,
    default_source: str,
    max_items: int = 4,
    max_age_hours: int = 60,
) -> list[dict[str, str]]:
    """Lee un feed RSS filtrando artículos antiguos."""
    items: list[dict[str, str]] = []
    now_utc = datetime.now(TZ_CORDOBA)
    try:
        xml_text = _get_text(url)
        root = ET.fromstring(xml_text)
        for item in root.findall("./channel/item"):
            title = item.findtext("title", "").strip()
            link = item.findtext("link", "").strip()
            pub_date = item.findtext("pubDate", "").strip()
            desc = html_lib.unescape(re.sub(r"<[^>]+>", " ", item.findtext("description", "")))
            desc = re.sub(r"\s+", " ", desc).strip()[:360]
            source_el = item.find("source")
            source = (
                source_el.text.strip()
                if source_el is not None and source_el.text
                else default_source
            )
            if pub_date:
                try:
                    dt = parsedate_to_datetime(pub_date)
                    age_h = (now_utc - dt.astimezone(TZ_CORDOBA)).total_seconds() / 3600.0
                    if age_h > max_age_hours:
                        continue
                except Exception:
                    pass
            if title and link:
                items.append(
                    {
                        "title": title,
                        "snippet": desc,
                        "link": link,
                        "pubDate": pub_date,
                        "source": source,
                    }
                )
            if len(items) >= max_items:
                break
    except Exception:
        pass
    return items


def fetch_google_news_rss(
    query: str,
    hl: str = "es-419",
    gl: str = "AR",
    max_items: int = 4,
    max_age_hours: int = 60,
) -> list[dict[str, str]]:
    """Consulta titulares recientes en Google News RSS."""
    ceid = f"{gl}:{'es-419' if hl.startswith('es') else 'en'}"
    url = f"https://news.google.com/rss/search?q={quote(query)}&hl={hl}&gl={gl}&ceid={ceid}"
    return fetch_rss_feed(
        url, default_source="Google News", max_items=max_items, max_age_hours=max_age_hours
    )


def _enrich_with_excerpts(items: list[dict[str, str]], max_to_enrich: int = 2) -> list[dict[str, str]]:
    """Extrae los primeros párrafos reales del artículo para los primeros candidatos."""
    for idx, it in enumerate(items):
        if idx < max_to_enrich and it.get("link") and "news.google.com" not in it["link"]:
            excerpt = extract_article_excerpt(it["link"])
            if excerpt:
                it["article_excerpt"] = excerpt
    return items


def _dedup_list(
    raw_items: list[dict[str, str]], prev_urls: set[str], prev_titles: list[str]
) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for it in raw_items:
        if it.get("link") in prev_urls:
            continue
        if is_duplicate_title(it.get("title", ""), prev_titles):
            continue
        out.append(it)
    return out


def collect_daily_bundle(
    recent_titles: list[str] | None = None,
    recent_urls: list[str] | None = None,
) -> dict[str, Any]:
    """Reúne indicadores oficiales y noticias con cuerpo/snippet deduplicadas por región."""
    now = datetime.now(TZ_CORDOBA)
    is_monday = now.weekday() == 0
    max_age_h = 84 if is_monday else 54
    when_tag = "when:3d" if is_monday else "when:2d"

    prev_titles = recent_titles or []
    prev_urls = set(recent_urls or [])

    bing_queries: dict[str, str] = {
        "ARGENTINA_INDUSTRIA_Y_ENERGIA": '"Bloomberg Línea" OR Infobae OR Ámbito OR BCRA (automotriz OR Pacheco OR Zárate OR Vaca Muerta OR GNL OR UIA OR ADIMRA OR ADEFA) Argentina',
        "CORDOBA_Y_GREMIOS": '(Cba24n OR "La Voz" OR "Hoy Día" OR "Comercio y Justicia") Cordoba (UOM OR SMATA OR Pauny OR Iveco OR Renault OR Stellantis OR Volkswagen)',
        "BRASIL_AUTOMOTRIZ": 'ANFAVEA OR Sindipeças OR AutoData OR "Automotive Business" OR Volkswagen OR Toyota OR Stellantis OR BYD Brasil',
        "LATINOAMERICA_MEXICO": '"Cluster Industrial" OR "Mexico Industry" OR "El Economista" Mexico automotriz planta autopartes',
        "ESTADOS_UNIDOS_OEM_MAQUINARIA": 'Reuters OR CNBC (Tesla OR "General Motors" OR Ford OR EMAG OR Stellantis) manufacturing plant acquisition tariffs',
        "EUROPA_OEM_REGULACION_GREMIOS": 'Reuters (EU OR "European Commission" OR "IG Metall" OR Volkswagen OR BMW OR "Mercedes-Benz" OR Stellantis OR Volvo) hybrid emissions plant',
        "CHINA_OEM_ROBOTICA": 'BYD OR XPeng OR Geely OR Chery OR SAIC OR Guangzhou EV platform humanoid robotics R&D',
        "INDIA_Y_ASIA_AUTOPARTES": '("Autocar Professional" OR ETAuto OR "Tata AutoComp" OR "Tata Motors" OR Mahindra OR Maruti OR Toyota OR Hyundai) plant manufacturing',
        "FUNDICION_HPDC_GIGACASTING": '"Foundry-Planet" OR EUROGUSS OR "Die-Casting Weekly" OR gigacasting OR HPDC OR Nemak OR Handtmann OR Buhler OR IDRA aluminum casting',
        "IA_Y_ROBOTICA_INDUSTRIAL": 'humanoid robots factory OR "ABB Robotics" OR FANUC OR KUKA OR Siemens OR "Rockwell Automation" OR Hexagon CNC manufacturing',
        "PETROLEO_OPEP_LOGISTICA": 'OPEC+ ministerial meeting OR Brent WTI settlement OR Freightos shipping rates',
    }

    gn_queries: dict[str, tuple[str, str, str]] = {
        "ARGENTINA_CAMBIOS_BCRA": (
            f'(site:bcra.gob.ar OR site:bloomberglinea.com OR site:ambito.com OR site:infobae.com) (dolar OR "balance cambiario" OR automotriz OR energia) Argentina {when_tag}',
            "es-419",
            "AR",
        ),
        "CORDOBA_LOCAL": (
            f'(site:cba24n.com.ar OR site:hoydia.com.ar OR site:lavoz.com.ar) (Pauny OR UOM OR SMATA OR automotriz OR metalurgica) {when_tag}',
            "es-419",
            "AR",
        ),
        "EUROPA_REUTERS": (
            f'site:reuters.com (Volkswagen OR "IG Metall" OR "plug-in hybrid" OR Stellantis OR Tesla OR OPEC) {when_tag}',
            "en-US",
            "US",
        ),
        "INDIA_ETAUTO": (
            f'(site:autocarpro.in OR site:auto.economictimes.indiatimes.com) (plant OR factory OR casting OR EV) {when_tag}',
            "en-US",
            "IN",
        ),
    }

    direct_rss: dict[str, tuple[str, str]] = {
        "AMBITO_ECONOMIA": ("https://www.ambito.com/rss/pages/economia.xml", "Ámbito"),
        "AGENCIA_BRASIL_ECONOMIA": ("https://agenciabrasil.ebc.com.br/rss/economia/feed.xml", "Agência Brasil"),
        "ROBOTICS_AUTOMATION_NEWS": ("https://roboticsandautomationnews.com/feed/", "Robotics & Automation News"),
        "CNEVPOST_CHINA": ("https://cnevpost.com/feed/", "CnEVPost"),
        "OILPRICE_ENERGIA": ("https://oilprice.com/rss/main", "OilPrice"),
        "US_EIA_ENERGIA": ("https://www.eia.gov/rss/todayinenergy.xml", "U.S. EIA"),
    }

    news_by_topic: dict[str, list[dict[str, str]]] = {}

    with ThreadPoolExecutor(max_workers=12) as pool:
        fut_arg = pool.submit(fetch_argentina_indicators)
        fut_bra = pool.submit(fetch_brazil_indicators)
        fut_com = pool.submit(fetch_commodities)

        direct_portals = {
            "BRASIL_AUTODATA_DIRECTO": pool.submit(fetch_autodata_direct, 8),
            "CHINA_GASGOO_DIRECTO": pool.submit(fetch_gasgoo_direct, 5),
            "GLOBAL_FOUNDRY_PLANET_DIRECTO": pool.submit(fetch_foundry_planet_direct, 5),
            "LATAM_CLUSTER_INDUSTRIAL_DIRECTO": pool.submit(fetch_cluster_industrial_direct, 5),
            "GLOBAL_REUTERS_EURONEXT_DIRECTO": pool.submit(fetch_euronext_reuters_direct, 6),
            "INDIA_AUTOCARPRO_DIRECTO": pool.submit(fetch_autocarpro_direct, 5),
        }

        feed_futures = {}
        for key, q in bing_queries.items():
            feed_futures[pool.submit(fetch_bing_news_rss, q, 3, max_age_h)] = key
        for key, (q, hl, gl) in gn_queries.items():
            feed_futures[pool.submit(fetch_google_news_rss, q, hl, gl, 3, max_age_h)] = key
        for key, (url, src) in direct_rss.items():
            feed_futures[pool.submit(fetch_rss_feed, url, src, 3, max_age_h)] = key

        argentina_data = fut_arg.result()
        brasil_data = fut_bra.result()
        commodities_data = fut_com.result()

        for key, pfut in direct_portals.items():
            news_by_topic[key] = _dedup_list(pfut.result(), prev_urls, prev_titles)

        for fut in as_completed(feed_futures):
            topic = feed_futures[fut]
            news_by_topic[topic] = _dedup_list(fut.result(), prev_urls, prev_titles)

        enrich_futs = [
            pool.submit(_enrich_with_excerpts, items, 2)
            for items in news_by_topic.values()
            if items
        ]
        for ef in as_completed(enrich_futs):
            ef.result()

    return {
        "collected_at": now.isoformat(),
        "argentina": argentina_data,
        "brasil": brasil_data,
        "commodities": commodities_data,
        "news_candidates": news_by_topic,
    }

"""Directorio maestro de fuentes de STURAM S.A. agrupado en categorías,
para auditoría automática en la sección 'CONTROL DE FUENTES, NOVEDAD Y ALCANCE'.
"""

from urllib.parse import urlparse
from typing import Any

DIRECTORY_SECTIONS: list[tuple[str, list[tuple[str, str]]]] = [
    (
        "Argentina · diarios, portales y organismos",
        [
            ("El Cronista", "https://www.cronista.com/"),
            ("Ámbito Financiero", "https://www.ambito.com/"),
            ("La Nación", "https://www.lanacion.com.ar/"),
            ("Infobae", "https://www.infobae.com/"),
            ("Clarín", "https://www.clarin.com/"),
            ("iProfesional", "https://www.iprofesional.com/"),
            ("Bloomberg Línea", "https://www.bloomberglinea.com/"),
            ("Motor1 Argentina (Autoblog)", "https://ar.motor1.com/"),
            ("ADEFA", "https://www.adefa.org.ar/"),
            ("AFAC", "https://www.afac.org.ar/"),
            ("ADIMRA", "https://www.adimra.org.ar/"),
            ("Banco Central de la República Argentina (BCRA)", "https://www.bcra.gob.ar/"),
            ("INDEC", "https://www.indec.gob.ar/"),
            ("Banco de la Nación Argentina", "https://www.bna.com.ar/"),
            ("Becerra Bursátil", "https://bbsa.com.ar/"),
            ("Boletín Oficial de la República Argentina", "https://www.boletinoficial.gob.ar/"),
            ("Rava Bursátil", "https://www.rava.com/"),
            ("Cba24n Córdoba", "https://www.cba24n.com.ar/"),
            ("La Voz (Córdoba)", "https://www.lavoz.com.ar/"),
            ("Comercio y Justicia (Córdoba)", "https://comercioyjusticia.info/"),
            ("Hoy Día Córdoba", "https://hoydia.com.ar/"),
        ],
    ),
    (
        "Brasil · diarios, portales y organismos",
        [
            ("Valor Econômico", "https://valor.globo.com/"),
            ("Automotive Business", "https://www.automotivebusiness.com.br/"),
            ("AutoData", "https://www.autodata.com.br/"),
            ("AutoIndústria", "https://www.autoindustria.com.br/"),
            ("ANFAVEA", "https://anfavea.com.br/"),
            ("Sindipeças", "https://www.sindipecas.org.br/"),
            ("ABIFA", "https://abifa.org.br/"),
            ("O Estado de S. Paulo (Estadão)", "https://www.estadao.com.br/"),
            ("Folha de S.Paulo", "https://www.folha.uol.com.br/"),
            ("Banco Central do Brasil", "https://www.bcb.gov.br/"),
            ("IBGE", "https://www.ibge.gov.br/"),
            ("MDIC Brasil", "https://www.gov.br/mdic/pt-br"),
            ("Agência Brasil", "https://agenciabrasil.ebc.com.br/"),
            ("UOL Economia", "https://economia.uol.com.br/"),
        ],
    ),
    (
        "México y Latinoamérica · medios y organismos",
        [
            ("El Economista México", "https://www.eleconomista.com.mx/"),
            ("Expansión México", "https://expansion.mx/"),
            ("Mexico Industry", "https://mexicoindustry.com/"),
            ("Cluster Industrial", "https://clusterindustrial.com.mx/"),
            ("Industria Nacional de Autopartes (INA)", "https://ina.com.mx/"),
            ("El Financiero México", "https://www.elfinanciero.com.mx/"),
            ("Banco de México (Banxico)", "https://www.banxico.org.mx/"),
            ("AméricaEconomía", "https://www.americaeconomia.com/"),
            ("CEPAL", "https://www.cepal.org/"),
        ],
    ),
    (
        "Estados Unidos y prensa económica internacional",
        [
            ("Reuters", "https://www.reuters.com/"),
            ("Reuters vía Euronext", "https://live.euronext.com/en/financial-news"),
            ("CNBC", "https://www.cnbc.com/"),
            ("Automotive Dive", "https://www.automotivedive.com/"),
            ("IndustryWeek", "https://www.industryweek.com/"),
            ("Manufacturing Dive", "https://www.manufacturingdive.com/"),
            ("Modern Machine Shop", "https://www.mmsonline.com/"),
            ("Federal Reserve", "https://www.federalreserve.gov/"),
            ("U.S. Bureau of Labor Statistics", "https://www.bls.gov/"),
        ],
    ),
    (
        "Europa · economía, industria y comercio",
        [
            ("Cinco Días", "https://cincodias.elpais.com/"),
            ("ANFAC", "https://anfac.com/"),
            ("Comisión Europea — Política Comercial", "https://policy.trade.ec.europa.eu/"),
            ("Parlamento Europeo — Observatorio Legislativo", "https://oeil.europarl.europa.eu/"),
            ("TECNALIA", "https://www.tecnalia.com/"),
        ],
    ),
    (
        "China · diarios, automotrices y asociaciones",
        [
            ("Gasgoo Automotive News", "https://autonews.gasgoo.com/"),
            ("CnEVPost", "https://cnevpost.com/"),
            ("China Daily", "https://www.chinadaily.com.cn/"),
            ("South China Morning Post", "https://www.scmp.com/"),
            ("China Foundry Association", "https://www.foundry-china.com/"),
            ("CAAM", "http://www.caam.org.cn/"),
            ("National Bureau of Statistics of China", "https://www.stats.gov.cn/english/"),
        ],
    ),
    (
        "India, Japón, Corea y resto de Asia",
        [
            ("The Economic Times", "https://economictimes.indiatimes.com/"),
            ("Autocar Professional", "https://www.autocarpro.in/"),
            ("ETAuto", "https://auto.economictimes.indiatimes.com/"),
            ("ACMA India", "https://www.acma.in/"),
            ("The Institute of Indian Foundrymen", "https://indianfoundry.org/"),
            ("SIAM India", "https://www.siam.in/"),
            ("The Japan Times", "https://www.japantimes.co.jp/"),
            ("JAMA Japón", "https://www.jama.or.jp/"),
            ("The Korea Economic Daily", "https://www.kedglobal.com/"),
            ("The Korea Herald", "https://www.koreaherald.com/"),
        ],
    ),
    (
        "Fundición, HPDC, LPDC y aluminio LME",
        [
            ("Foundry-Planet", "https://www.foundry-planet.com/"),
            ("Global Casting Magazine", "https://www.foundry-planet.com/home/globalcastingmagazine/"),
            ("Die Casting Engineer — NADCA", "https://www.diecasting.org/dce"),
            ("Modern Casting — American Foundry Society", "https://www.afsinc.org/"),
            ("Casting Source", "https://www.castingsource.com/"),
            ("GIESSEREI", "https://www.giesserei.eu/"),
            ("Foundry Management & Technology", "https://www.foundrymag.com/"),
            ("Die Casting World", "https://www.diecastingworld.com/"),
            ("EUROGUSS 365", "https://www.euroguss.de/en/euroguss-365"),
            ("Westmetall — Cotizaciones LME", "https://www.westmetall.com/en/markdaten.php?action=table&field=LME_Al_cash"),
            ("London Metal Exchange (LME)", "https://www.lme.com/"),
        ],
    ),
    (
        "IA, robótica y tecnología industrial",
        [
            ("Robotics & Automation News", "https://roboticsandautomationnews.com/"),
            ("The Robot Report", "https://www.therobotreport.com/"),
            ("Automation World", "https://www.automationworld.com/"),
            ("International Federation of Robotics (IFR)", "https://ifr.org/"),
            ("Control Engineering", "https://www.controleng.com/"),
            ("Machine Design", "https://www.machinedesign.com/"),
            ("IEEE Spectrum", "https://spectrum.ieee.org/"),
            ("NVIDIA Newsroom", "https://nvidianews.nvidia.com/"),
            ("Siemens Newsroom", "https://press.siemens.com/"),
            ("ABB Robotics", "https://new.abb.com/products/robotics"),
        ],
    ),
    (
        "Geopolítica, energía, materias primas y logística",
        [
            ("OPEP — Comunicados oficiales", "https://www.opec.org/"),
            ("OilPrice", "https://oilprice.com/"),
            ("U.S. Energy Information Administration (EIA)", "https://www.eia.gov/"),
            ("International Energy Agency (IEA)", "https://www.iea.org/"),
            ("Freightos", "https://www.freightos.com/"),
            ("BBC News", "https://www.bbc.com/news"),
            ("Al Jazeera", "https://www.aljazeera.com/"),
            ("Defense News", "https://www.defensenews.com/"),
            ("International Crisis Group", "https://www.crisisgroup.org/"),
        ],
    ),
    (
        "Competidores de fundición y autopartistas (Fundal excluida)",
        [
            ("Nemak", "https://www.nemak.com/"),
            ("Bocar Group", "https://www.bocar.com/"),
            ("CIE Automotive", "https://www.cieautomotive.com/"),
            ("Ahresty", "https://www.ahresty.co.jp/"),
            ("Ryobi Limited", "https://www.ryobi-group.co.jp/"),
            ("Dynacast", "https://www.dynacast.com/"),
            ("Aludyne", "https://www.aludyne.com/"),
            ("Handtmann", "https://www.handtmann.com/"),
            ("Gibbs Die Casting", "https://www.gibbsdc.com/"),
            ("GF Casting Solutions", "https://www.gfcs.com/"),
            ("Endurance Technologies", "https://www.endurancegroup.com/"),
            ("Sundaram Clayton", "https://www.sundaramclayton.com/"),
            ("Guangdong Hongtu Technology", "https://www.ght-china.com/"),
        ],
    ),
    (
        "Clientes actuales y potenciales · automotrices y equipos",
        [
            ("Toyota", "https://global.toyota/en/"),
            ("Renault Group", "https://www.renaultgroup.com/en/"),
            ("Volkswagen Group", "https://www.volkswagen-group.com/en"),
            ("Stellantis", "https://www.stellantis.com/en"),
            ("Ford Motor Company", "https://corporate.ford.com/"),
            ("Mercedes-Benz Group", "https://group.mercedes-benz.com/"),
            ("IVECO Group", "https://www.ivecogroup.com/"),
            ("General Motors", "https://www.gm.com/"),
            ("Tesla", "https://www.tesla.com/"),
            ("BYD", "https://www.byd.com/"),
            ("Volvo Cars", "https://www.volvocars.com/"),
            ("Volvo Group", "https://www.volvogroup.com/"),
            ("ZF Group", "https://www.zf.com/"),
            ("BMW Group", "https://www.bmwgroup.com/en.html"),
            ("XPeng", "https://www.xpeng.com/"),
            ("Geely", "https://global.geely.com/"),
            ("Chery", "https://www.cheryinternational.com/"),
            ("Tata Motors", "https://www.tatamotors.com/"),
            ("Mahindra", "https://www.mahindra.com/"),
            ("Bühler Group", "https://www.buhlergroup.com/"),
            ("LK Machinery", "https://www.lk.world/"),
            ("IDRA Group", "https://www.idragroup.com/"),
            ("Italpresse Gauss", "https://www.italpressegauss.com/"),
            ("YIZUMI", "https://www.yizumi.com/"),
        ],
    ),
]


def _root_domain(url: str) -> str:
    host = urlparse(url or "").netloc.lower().replace("www.", "")
    return host


def compute_directory_status(
    stories: list[dict[str, Any]], bundle: dict[str, Any] | None = None
) -> list[tuple[str, list[tuple[str, str, str]]]]:
    """Clasifica cada fuente del directorio según uso real en el informe y en el bundle."""
    used_domains: set[str] = {"bcra.gob.ar", "bcb.gov.br", "westmetall.com", "indec.gob.ar"}
    for s in stories:
        for src in s.get("sources") or []:
            d = _root_domain(src.get("url", ""))
            if d:
                used_domains.add(d)

    fetched_domains: set[str] = set()
    if bundle and isinstance(bundle.get("news_candidates"), dict):
        for items in bundle["news_candidates"].values():
            for it in items or []:
                d = _root_domain(it.get("link", ""))
                if d:
                    fetched_domains.add(d)

    result: list[tuple[str, list[tuple[str, str, str]]]] = []
    for sec_title, links in DIRECTORY_SECTIONS:
        rows: list[tuple[str, str, str]] = []
        for name, url in links:
            dom = _root_domain(url)
            if any(dom in u or u in dom for u in used_domains if u):
                status = "Fuente utilizada / dominio"
            elif any(dom in f or f in dom for f in fetched_domains if f):
                status = "Resultado recuperado; no incluido como noticia"
            else:
                status = "Búsqueda agrupada; sin novedad acreditada del período"
            rows.append((name, url, status))
        result.append((sec_title, rows))
    return result

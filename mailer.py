"""Envío de correo HTML por Gmail (SMTP SSL con App Password) optimizado anti-spam.

Incluye cabeceras RFC completas (Date, Message-ID), cero JavaScript, cuerpo HTML
limpio con logo CID y archivo PDF A4 vertical adjunto (generado con WeasyPrint)
para compartir fácilmente sin penalización de filtros antispam.
"""

import base64
from email.mime.application import MIMEApplication
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formatdate, make_msgid
from pathlib import Path
import os
import shutil
import smtplib
import subprocess


def build_standalone_html(html_body: str, logo_path: Path | None) -> str:
    """Reemplaza cid:sturam_logo por un data URI Base64 para renderizado autónomo / PDF."""
    if not logo_path or not logo_path.exists():
        return html_body
    b64_logo = base64.b64encode(logo_path.read_bytes()).decode("ascii")
    data_uri = f"data:image/png;base64,{b64_logo}"
    return html_body.replace("cid:sturam_logo", data_uri)


def render_pdf_from_html(html_file: Path, pdf_file: Path) -> bool:
    """Convierte el archivo HTML autónomo en un PDF A4 vertical usando WeasyPrint."""
    weasy_bin = shutil.which("weasyprint")
    if not weasy_bin:
        return False
    try:
        subprocess.run(
            [weasy_bin, "--quiet", str(html_file), str(pdf_file)],
            check=True,
            timeout=60,
        )
        return pdf_file.exists() and pdf_file.stat().st_size > 1000
    except Exception as exc:
        print(f"Advertencia: no se pudo generar PDF con WeasyPrint: {exc}")
        return False


def send_html_email(
    subject: str,
    plain_text: str,
    html_body: str,
    to_addrs: list[str],
    cc_addrs: list[str] | None = None,
    logo_path: Path | None = None,
    pdf_attachment_path: Path | None = None,
) -> str:
    """Envía el correo HTML con logo CID y adjunta el PDF A4 vertical si está disponible."""
    sender = os.environ.get("GMAIL_SENDER", "innovacion.emsturam@gmail.com")
    app_password = (os.environ.get("GMAIL_APP_PASSWORD") or "").replace(" ", "")
    if not app_password:
        raise RuntimeError("Falta GMAIL_APP_PASSWORD en variables de entorno.")

    cc_list = cc_addrs or []

    alt_part = MIMEMultipart("alternative")
    alt_part.attach(MIMEText(plain_text, "plain", "utf-8"))
    alt_part.attach(MIMEText(html_body, "html", "utf-8"))

    if logo_path and logo_path.exists():
        related_part = MIMEMultipart("related")
        related_part.attach(alt_part)
        img = MIMEImage(logo_path.read_bytes())
        img.add_header("Content-ID", "<sturam_logo>")
        img.add_header("Content-Disposition", "inline", filename=logo_path.name)
        related_part.attach(img)
    else:
        related_part = alt_part

    if pdf_attachment_path and pdf_attachment_path.exists():
        msg = MIMEMultipart("mixed")
        msg.attach(related_part)
        pdf_part = MIMEApplication(pdf_attachment_path.read_bytes(), _subtype="pdf")
        pdf_part.add_header(
            "Content-Disposition", "attachment", filename=pdf_attachment_path.name
        )
        msg.attach(pdf_part)
    else:
        msg = related_part

    msg_id = make_msgid(domain="gmail.com")
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = msg_id
    msg["From"] = f"Informe Estratégico STURAM <{sender}>"
    msg["To"] = ", ".join(to_addrs)
    if cc_list:
        msg["Cc"] = ", ".join(cc_list)
    msg["Subject"] = subject

    all_recipients = list(dict.fromkeys(to_addrs + cc_list))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
        server.login(sender, app_password)
        server.sendmail(sender, all_recipients, msg.as_string())

    return msg_id

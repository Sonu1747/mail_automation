import logging
import os
import random
import socket
import smtplib
import time
from datetime import datetime
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Callable

import pandas as pd

import config


DEFAULT_SUBJECT_TEMPLATE = "Application for {role} Position at {company_name}"
DEFAULT_BODY_TEMPLATE = """
<p>Dear Hiring Team at <strong>{company_name}</strong>,</p>

<p>I hope you are doing well.</p>

<p>
My name is <strong>Sonu Pal</strong>, and I am writing to express my interest in the
<strong>{role}</strong> opportunity at <strong>{company_name}</strong>.
</p>

<p>
I am excited about the chance to contribute with strong problem-solving, adaptability,
and a genuine eagerness to learn and grow in a professional environment.
</p>

<p>
Please find my resume attached for your review. I would be grateful for the opportunity
to discuss how I can contribute to your team.
</p>

<p>Thank you for your time and consideration.</p>

<p>
Warm regards,<br>
<strong>Sonu Pal</strong><br>
{email_address}
</p>
"""

EMAIL_SHELL_TEMPLATE = """
<html>
<body style="font-family: 'Segoe UI', Arial, sans-serif; color: #e5eefb; line-height: 1.7; margin: 0; padding: 28px; background: #07111f;">
  <div style="max-width: 680px; margin: auto; padding: 32px; border-radius: 24px; background: linear-gradient(135deg, rgba(20, 32, 56, 0.92), rgba(14, 86, 110, 0.82)); border: 1px solid rgba(255,255,255,0.14); box-shadow: 0 24px 60px rgba(3, 10, 22, 0.35);">
    {body}
  </div>
</body>
</html>
"""

REQUIRED_COLUMNS = {"hr_email", "company_name", "role", "resume_path"}


class SafeFormatDict(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def _build_logger() -> logging.Logger:
    os.makedirs("logs", exist_ok=True)
    logger = logging.getLogger("email_automator")
    logger.setLevel(logging.INFO)

    if logger.handlers:
        return logger

    log_filename = f"logs/email_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    formatter = logging.Formatter("%(asctime)s  [%(levelname)s]  %(message)s")

    file_handler = logging.FileHandler(log_filename, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    logger.propagate = False
    return logger


logger = _build_logger()
EMAIL_ADDRESS = getattr(config, "EMAIL_ADDRESS", "")
APP_PASSWORD = getattr(config, "APP_PASSWORD", "")
SMTP_HOST = getattr(config, "SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(getattr(config, "SMTP_PORT", 587))


def validate_smtp_config() -> None:
    missing: list[str] = []
    if not EMAIL_ADDRESS:
        missing.append("EMAIL_ADDRESS")
    if not APP_PASSWORD:
        missing.append("APP_PASSWORD")
    if not SMTP_HOST:
        missing.append("SMTP_HOST")

    if missing:
        raise ValueError(
            "Missing SMTP configuration: "
            + ", ".join(missing)
            + ". Update config.py or set the corresponding environment variables."
        )


def _resolve_smtp_host(host: str) -> list[str]:
    try:
        return sorted({item[4][0] for item in socket.getaddrinfo(host, None)})
    except socket.gaierror as exc:
        raise ConnectionError(f"Could not resolve SMTP host '{host}': {exc}") from exc


def _connect_smtp() -> smtplib.SMTP:
    validate_smtp_config()
    resolved_ips = _resolve_smtp_host(SMTP_HOST)
    logger.info("SMTP host %s resolved to %s", SMTP_HOST, ", ".join(resolved_ips))

    connection_attempts: list[tuple[str, int]] = []
    primary_port = int(SMTP_PORT)
    fallback_port = 465 if primary_port != 465 else 587

    if primary_port == 465:
        connection_attempts.append(("ssl", 465))
        connection_attempts.append(("tls", 587))
    else:
        connection_attempts.append(("tls", primary_port))
        if fallback_port != primary_port:
            connection_attempts.append(("ssl", fallback_port))

    last_error: Exception | None = None

    for mode, port in connection_attempts:
        try:
            if mode == "tls":
                logger.info("Trying TLS (%s)...", port)
                smtp = smtplib.SMTP(SMTP_HOST, port, timeout=30)
                smtp.ehlo()
                smtp.starttls()
                smtp.ehlo()
                smtp.login(EMAIL_ADDRESS, APP_PASSWORD)
                logger.info("Connected using TLS (%s)", port)
                return smtp

            logger.info("Trying SSL (%s)...", port)
            smtp = smtplib.SMTP_SSL(SMTP_HOST, port, timeout=30)
            smtp.login(EMAIL_ADDRESS, APP_PASSWORD)
            logger.info("Connected using SSL (%s)", port)
            return smtp
        except smtplib.SMTPAuthenticationError:
            raise
        except Exception as exc:
            last_error = exc
            logger.warning("%s on port %s failed: %s", mode.upper(), port, exc)

    raise ConnectionError(
        f"Unable to reach SMTP server {SMTP_HOST} on ports "
        f"{', '.join(str(port) for _, port in connection_attempts)}. "
        "This usually means the network, firewall, antivirus, VPN, or ISP is blocking SMTP traffic."
    ) from last_error


def load_applications(csv_path: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    return normalize_dataframe(df)


def normalize_dataframe(dataframe: pd.DataFrame) -> pd.DataFrame:
    df = dataframe.copy()
    df.columns = df.columns.str.lower().str.strip()

    missing = REQUIRED_COLUMNS.difference(df.columns)
    if missing:
        raise ValueError(
            "CSV must contain columns: "
            + ", ".join(sorted(REQUIRED_COLUMNS))
            + f". Missing: {', '.join(sorted(missing))}"
        )

    for column in REQUIRED_COLUMNS.union({"job_id"}):
        if column in df.columns:
            df[column] = df[column].fillna("").astype(str).str.strip()

    return df


def _build_context(company_name: str, role: str, job_id: str = "", extra: dict | None = None) -> dict:
    context = {
        "company_name": company_name,
        "role": role,
        "job_id": job_id,
        "email_address": EMAIL_ADDRESS,
    }
    if extra:
        context.update(extra)
    return context


def build_email(
    company_name: str,
    role: str,
    job_id: str = "",
    subject_template: str | None = None,
    body_template: str | None = None,
    extra_context: dict | None = None,
) -> tuple[str, str]:
    context = _build_context(company_name, role, job_id, extra_context)
    safe_context = SafeFormatDict(context)

    subject = (subject_template or DEFAULT_SUBJECT_TEMPLATE).format_map(safe_context).strip()
    body_markup = (body_template or DEFAULT_BODY_TEMPLATE).format_map(safe_context).strip()
    html_body = EMAIL_SHELL_TEMPLATE.format(body=body_markup)
    return subject, html_body


def send_email(
    smtp_conn: smtplib.SMTP,
    to_email: str,
    company_name: str,
    role: str,
    resume_path: str,
    job_id: str = "",
    subject_template: str | None = None,
    body_template: str | None = None,
    extra_context: dict | None = None,
) -> bool:
    try:
        subject, html_body = build_email(
            company_name=company_name,
            role=role,
            job_id=job_id,
            subject_template=subject_template,
            body_template=body_template,
            extra_context=extra_context,
        )

        msg = MIMEMultipart("alternative")
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        if resume_path and os.path.isfile(resume_path):
            with open(resume_path, "rb") as file_handle:
                part = MIMEApplication(file_handle.read(), Name=os.path.basename(resume_path))
            part["Content-Disposition"] = f'attachment; filename="{os.path.basename(resume_path)}"'
            msg.attach(part)
        else:
            logger.warning("Resume not found for %s: %s. Sending without attachment.", to_email, resume_path)

        smtp_conn.sendmail(EMAIL_ADDRESS, to_email, msg.as_string())
        return True
    except Exception as exc:
        logger.error("Failed to send to %s: %s", to_email, exc)
        return False


def send_with_retry(
    smtp_conn: smtplib.SMTP,
    to_email: str,
    company_name: str,
    role: str,
    resume_path: str,
    job_id: str = "",
    max_retries: int = 3,
    retry_delay: int = 5,
    subject_template: str | None = None,
    body_template: str | None = None,
    extra_context: dict | None = None,
) -> bool:
    for attempt in range(1, max_retries + 1):
        success = send_email(
            smtp_conn=smtp_conn,
            to_email=to_email,
            company_name=company_name,
            role=role,
            resume_path=resume_path,
            job_id=job_id,
            subject_template=subject_template,
            body_template=body_template,
            extra_context=extra_context,
        )
        if success:
            return True

        if attempt < max_retries:
            logger.warning("Retry %s/%s for %s in %ss", attempt, max_retries, to_email, retry_delay)
            time.sleep(retry_delay)

    return False


def save_tracking_log(results: list[dict]) -> str:
    df = pd.DataFrame(results)
    os.makedirs("logs", exist_ok=True)
    path = f"logs/tracking_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    df.to_csv(path, index=False)
    logger.info("Tracking log saved to %s", path)
    return path


def run_automation(
    csv_path: str = "applications.csv",
    dataframe: pd.DataFrame | None = None,
    min_delay: float = 5.0,
    max_delay: float = 15.0,
    subject_template: str | None = None,
    body_template: str | None = None,
    extra_context: dict | None = None,
    progress_callback: Callable[[dict], None] | None = None,
) -> dict:
    logger.info("=" * 55)
    logger.info("BULK EMAIL AUTOMATION STARTED")
    logger.info("=" * 55)

    try:
        df = normalize_dataframe(dataframe) if dataframe is not None else load_applications(csv_path)
        logger.info("Loaded %s rows for processing", len(df))
    except FileNotFoundError:
        logger.critical("CSV file not found: %s", csv_path)
        raise
    except Exception as exc:
        logger.critical("Unable to load applications: %s", exc)
        raise

    results: list[dict] = []
    sent_count = 0
    failed_count = 0
    smtp: smtplib.SMTP | None = None

    try:
        logger.info("Connecting to SMTP server...")
        smtp = _connect_smtp()

        total = len(df)
        for idx, row in df.iterrows():
            to_email = row["hr_email"]
            company_name = row["company_name"]
            role = row["role"]
            resume_path = row["resume_path"]
            job_id = row["job_id"] if "job_id" in df.columns else ""

            logger.info("[%s/%s] Sending to %s | %s | %s", idx + 1, total, to_email, company_name, role)

            ok = send_with_retry(
                smtp_conn=smtp,
                to_email=to_email,
                company_name=company_name,
                role=role,
                resume_path=resume_path,
                job_id=job_id,
                subject_template=subject_template,
                body_template=body_template,
                extra_context=extra_context,
            )

            status = "SENT" if ok else "FAILED"
            sent_count += int(ok)
            failed_count += int(not ok)

            entry = {
                "timestamp": datetime.now().isoformat(),
                "hr_email": to_email,
                "company_name": company_name,
                "role": role,
                "resume_path": resume_path,
                "status": status,
            }
            if job_id:
                entry["job_id"] = job_id
            results.append(entry)

            if progress_callback:
                progress_callback(
                    {
                        "current": idx + 1,
                        "total": total,
                        "status": status,
                        "row": entry,
                    }
                )

            if idx < total - 1:
                delay = random.uniform(min_delay, max_delay)
                logger.info("Waiting %.1fs before next email", delay)
                time.sleep(delay)
    except smtplib.SMTPAuthenticationError as exc:
        logger.critical("SMTP Authentication failed. Check EMAIL_ADDRESS and APP_PASSWORD in config.py")
        raise exc
    except Exception as exc:
        logger.critical("Unexpected SMTP error: %s", exc)
        raise
    finally:
        if smtp is not None:
            try:
                smtp.quit()
            except Exception:
                pass

    tracking_path = save_tracking_log(results)

    logger.info("=" * 55)
    logger.info("DONE | Sent: %s | Failed: %s | Total: %s", sent_count, failed_count, len(df))
    logger.info("=" * 55)

    return {
        "total": len(df),
        "sent": sent_count,
        "failed": failed_count,
        "tracking_path": tracking_path,
        "results": results,
    }


if __name__ == "__main__":
    run_automation(csv_path="applications.csv", min_delay=5, max_delay=15)

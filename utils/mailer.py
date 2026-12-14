import smtplib
from datetime import date
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from config import SMTP_SERVER, SENDER_EMAIL, SENDER_PASSWORD, JOB_MAILER_URL, JOB_MAILER_PORT
from models.job_response import JobList
from utils.logger import create_logger


log = create_logger("mailer.py")

FRENCH_DAYS = ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")
FRENCH_MONTHS = ("Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet",
                 "Août", "Septembre", "Octobre", "Novembre", "Décembre")

def format_french_date(day: date) -> str:
    return f"{FRENCH_DAYS[day.weekday()]} {day.day:02d} {FRENCH_MONTHS[day.month - 1]}"


def send_mail(new_jobs: JobList, already_saved_jobs: JobList, deleted_jobs: JobList, growth: float):
    try:
        subject = f"Offres d'emplois du {format_french_date(date.today())}"
        email_body = format_email_body(subject, new_jobs, already_saved_jobs, deleted_jobs, growth)

        message = MIMEMultipart("alternative")
        message["Subject"] = subject
        message["From"] = SENDER_EMAIL
        message["To"] = SENDER_EMAIL
        message.attach(MIMEText(email_body, "html"))

        with smtplib.SMTP_SSL(SMTP_SERVER, 465) as server:
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.sendmail(SENDER_EMAIL, SENDER_EMAIL, message.as_string())

        log.info("Email send")
    except Exception as e:
        log.error(f"Cannot send email: {e}")


def format_email_body(subject: str, new_jobs: JobList, already_saved_jobs: JobList, deleted_jobs: JobList, growth: float):
    def modals(jobs: JobList):
        lines = "".join(
            f'''
            <div style="background:#ffffff;border:1px solid #e5e7eb;border-radius:12px;padding:20px;width:300px;display:inline-block;vertical-align:top;margin:8px;font-family:Arial,sans-serif;">
                <div style="display: flex; gap: 12px;">
                    <div style="width:48px;height:48px;border-radius:8px;display:flex;align-items:center;justify-content:center;margin-bottom:12px;">
                        <img src="{job.company_logo}" style="width:48px;height:48px;">
                    </div>
                    <div>
                        <a href="{f"{JOB_MAILER_URL}:{JOB_MAILER_PORT}/redirect/{job.id}" if JOB_MAILER_URL != "" else job.source_url}">
                            <p style="margin:0;font-size:15px;font-weight:600;color:#111827;">{job.title}</p>
                        </a>
                        { f'<a href="{job.company_url}">' if job.company_url != "" else "" }
                        <p style="margin:4px 0 12px;font-size:13px;color:#6b7280;">{job.company}</p>
                        { f'</a>' if job.company_url != "" else "" }
                    </div>
                </div>
                <div style="padding-left:6px;padding-top:6px;margin-bottom:12px;font-size:13px;color:#6b7280;border-top:1px solid;">
                    <p stype="margin:0;">
                    { f'<a href="https://www.google.fr/maps/search/{job.lat},{job.lon}" target="_blank" rel="noopener">{job.address.title()}</a>'
                        if job.lat and job.lon else job.address.title()
                    }
                    </p>
                </div>
                <div style="display: flex; gap: 6px; flex-wrap: wrap; margin-top: 6px;">
                    { f'<span style="background:rgba(139,143,154,0.12);color:#8b8f9a;font-size:11px;font-weight:600;padding:3px 9px;border-radius:10px;">{job.contract_type.value}</span>' if job.contract_type else "" }
                    { f'<span style="background:rgba(139,143,154,0.12);color:#8b8f9a;font-size:11px;font-weight:600;padding:3px 9px;border-radius:10px;">{job.remote_type.value}</span>' if job.remote_type else "" }
                    { f'<span style="background:rgba(139,143,154,0.12);color:#8b8f9a;font-size:11px;font-weight:600;padding:3px 9px;border-radius:10px;">{job.experience.value}</span>' if job.experience else "" }
                </div>
                <div style="display: flex; gap: 6px; flex-wrap: wrap; margin-top: 6px;">
                    {
                        ''.join([
                        f'<span style="background:rgba(139,143,154,0.12);color:#8b8f9a;font-size:11px;font-weight:600;padding:3px 9px;border-radius:10px;">{skill.capitalize()}</span>'
                        for skill in job.skills])
                    }
                </div>
            </div>
            '''
            # <p style="margin:0;font-size:13px;color:#6b7280;line-height:1.6;display:-webkit-box;-webkit-line-clamp: 3;-webkit-box-orient: vertical;overflow: hidden;">{job.description}...</p>
            for job in jobs
        )
        return f"""<div>{lines}</div>"""
        # job.description[:123]

    if growth < 0:
        growth_color = "#ff0000"
    elif growth > 0:
        growth_color = "#00ff00"
    else:
        growth_color = "#ffffff"
    title_new_jobs = f"<h3 style=\"color:#00aa00;\">Nouvelles offres ({len(new_jobs)})</h3>{modals(new_jobs[:12])}" if len(new_jobs) > 0 else ""
    title_interesting_jobs = f"<h3 style=\"color:#aaaa00\">Offres intéressantes</h3>{modals(already_saved_jobs[:12])}" if len(already_saved_jobs) > 0 else ""
    title_deleted_jobs = f"<h3 style=\"color:#aa0000\">Offres expirées ({len(deleted_jobs)})</h3>{modals(deleted_jobs[:12])}" if len(deleted_jobs) > 0 else ""
    return f"""
        <html><body>
        <h2>{subject}</h2>
        <p>Total des offres : {len(new_jobs) + len(already_saved_jobs)}</p>
        <p style="color:{growth_color};">Croissance : {"+" if growth > 0 else ""}{growth:.2f}%</p>
        {title_new_jobs}
        {title_interesting_jobs}
        {title_deleted_jobs}
        </body></html>
        """

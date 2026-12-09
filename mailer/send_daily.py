import os
import smtplib
import sys
import time
from email.message import EmailMessage

import psycopg2


SUBJECT = "Daily check-in"
BODY = "hi how are you doing? Are you practicing linux?"


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "db"),
        database=os.getenv("DB_NAME", "signup_login"),
        user=os.getenv("DB_USER", "appuser"),
        password=os.getenv("DB_PASSWORD"),
        port=5432,
    )


def fetch_recipients():
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT username, email FROM users ORDER BY id;")
        rows = cur.fetchall()
        cur.close()
        return rows
    finally:
        conn.close()


def open_smtp():
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")

    if not host:
        raise RuntimeError("SMTP_HOST is not set")

    if port == 465:
        server = smtplib.SMTP_SSL(host, port, timeout=30)
    else:
        server = smtplib.SMTP(host, port, timeout=30)
        server.starttls()

    if user and password:
        server.login(user, password)

    return server


def build_message(recipient_email, username, sender):
    msg = EmailMessage()
    msg["Subject"] = SUBJECT
    msg["From"] = sender
    msg["To"] = recipient_email
    msg.set_content(f"Hi {username},\n\n{BODY}\n")
    return msg


def main():
    sender = os.getenv("MAIL_FROM") or os.getenv("SMTP_USER")
    if not sender:
        print("MAIL_FROM or SMTP_USER must be set", file=sys.stderr)
        return 1

    try:
        recipients = fetch_recipients()
    except Exception as exc:
        print(f"Failed to load recipients: {exc}", file=sys.stderr)
        return 1

    if not recipients:
        print("No users to email.")
        return 0

    sent = 0
    failed = 0

    try:
        server = open_smtp()
    except Exception as exc:
        print(f"Failed to connect to SMTP server: {exc}", file=sys.stderr)
        return 1

    try:
        for username, email in recipients:
            try:
                server.send_message(build_message(email, username, sender))
                sent += 1
                print(f"Sent to {email}")
            except Exception as exc:
                failed += 1
                print(f"Failed to send to {email}: {exc}", file=sys.stderr)
            time.sleep(0.2)
    finally:
        try:
            server.quit()
        except Exception:
            pass

    print(f"Done. sent={sent} failed={failed} total={len(recipients)}")
    return 1 if sent == 0 else 0


if __name__ == "__main__":
    sys.exit(main())

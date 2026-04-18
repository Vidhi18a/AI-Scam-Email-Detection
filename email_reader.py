import imaplib
import email
import os
import re

from ocr_utils import extract_text_from_image

# ✅ NEW IMPORTS (BERT + RISK ENGINE)
from services.bert_service import get_bert_score
from services.risk_engine import calculate_risk_score
from services.url_intelligence import get_url_score
from services.domain_age import get_domain_age_score
from services.html_parser import get_html_score


# -----------------------------
# CLEAN TEXT
# -----------------------------
def clean_text(text):
    text = text.lower()
    text = re.sub(r"http\S+", " url ", text)
    text = re.sub(r"\d+", " ", text)
    text = re.sub(r"[^a-z\s<>]", " ", text)  # keep html symbols
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# -----------------------------
# GET EMAIL CREDENTIALS
# -----------------------------
USERNAME = os.getenv("EMAIL_USER")
PASSWORD = os.getenv("EMAIL_PASS")

if not USERNAME or not PASSWORD:
    print("❌ Email credentials not set.")
    exit()


# -----------------------------
# CONNECT TO GMAIL
# -----------------------------
mail = imaplib.IMAP4_SSL("imap.gmail.com")
mail.login(USERNAME, PASSWORD)

folders_to_check = ["INBOX", '"[Gmail]/Spam"']

for folder in folders_to_check:
    print(f"\n📂 Checking folder: {folder}")
    mail.select(folder)

    status, messages = mail.search(None, "ALL")
    mail_ids = messages[0].split()

    print("Reading last 5 emails...\n")

    for mail_id in mail_ids[-5:]:
        status, msg_data = mail.fetch(mail_id, "(RFC822)")

        for response_part in msg_data:
            if isinstance(response_part, tuple):
                msg = email.message_from_bytes(response_part[1])

                subject = msg["subject"]
                print("📧 Subject:", subject)

                body = ""
                attachment_text = ""

                # -----------------------------
                # EXTRACT BODY + ATTACHMENTS
                # -----------------------------
                if msg.is_multipart():
                    for part in msg.walk():
                        content_type = part.get_content_type()
                        content_disposition = str(part.get("Content-Disposition"))

                        # Body
                        if content_type == "text/plain" and "attachment" not in content_disposition:
                            body = part.get_payload(decode=True).decode(errors="ignore")

                        # Attachments (OCR)
                        if "attachment" in content_disposition:
                            filename = part.get_filename()

                            if filename and filename.lower().endswith((".png", ".jpg", ".jpeg")):
                                os.makedirs("temp_attachments", exist_ok=True)
                                filepath = os.path.join("temp_attachments", filename)

                                with open(filepath, "wb") as f:
                                    f.write(part.get_payload(decode=True))

                                # ✅ OCR HERE
                                attachment_text += extract_text_from_image(filepath)

                else:
                    body = msg.get_payload(decode=True).decode(errors="ignore")

                # -----------------------------
                # COMBINE TEXT
                # -----------------------------
                full_text = body + " " + attachment_text

                print("\n🧾 BODY + OCR PREVIEW:\n", full_text[:300])
                print("------------------------------------------")

                full_text = clean_text(full_text)

                # -----------------------------
                # 🧠 BERT SCORE
                # -----------------------------
                bert_score = get_bert_score(full_text)

                # -----------------------------
                # 🌐 OTHER SIGNALS
                # -----------------------------
                url_score = get_url_score(full_text)
                domain_score = get_domain_age_score("example.xyz")
                html_score = get_html_score(full_text)

                # -----------------------------
                # 🔥 FINAL RISK SCORE
                # -----------------------------
                final_score = calculate_risk_score(
                    bert_score,
                    url_score,
                    domain_score,
                    html_score
                )

                print("\n📊 SCORES:")
                print("BERT:", round(bert_score, 3))
                print("URL:", round(url_score, 3))
                print("Domain:", round(domain_score, 3))
                print("HTML:", round(html_score, 3))
                print("➡️ FINAL RISK SCORE:", final_score)

                # -----------------------------
                # 🚨 DECISION
                # -----------------------------
                if final_score > 0.7:
                    print("🚨 HIGH RISK EMAIL\n")
                elif final_score > 0.4:
                    print("⚠️ MEDIUM RISK EMAIL\n")
                else:
                    print("✅ SAFE EMAIL\n")

# -----------------------------
# LOGOUT
# -----------------------------
mail.logout()
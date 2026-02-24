import imaplib
import email
import os
import pickle
import re
from ocr_utils import extract_text_from_image


# -----------------------------
# CLEAN TEXT (same as training)
# -----------------------------
def clean_text(text):
    text = text.lower()
    text = re.sub(r"http\S+", " url ", text)
    text = re.sub(r"\d+", " ", text)
    text = re.sub(r"[^a-z\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# -----------------------------
# LOAD MODEL
# -----------------------------
model = pickle.load(open("models/phishing_model.pkl", "rb"))
vectorizer = pickle.load(open("models/vectorizer.pkl", "rb"))


# -----------------------------
# HYBRID PREDICTION
# -----------------------------
def predict_email(text, threshold=0.40):

    vector = vectorizer.transform([text])
    probs = model.predict_proba(vector)[0]

    phishing_index = list(model.classes_).index("phishing email")
    phishing_prob = probs[phishing_index]

    # Rule-based boost
    suspicious_keywords = [
        "verify your identity",
        "account suspended",
        "click the link",
        "immediate action required",
        "login credentials",
        "confirm your account",
        "security alert"
    ]

    boost = 0
    for keyword in suspicious_keywords:
        if keyword in text:
            boost += 0.20

    phishing_prob += boost

    print("Base ML Probability:", round(probs[phishing_index], 4))
    print("Boost Added:", boost)
    print("Final Adjusted Probability:", round(phishing_prob, 4))

    if phishing_prob >= threshold:
        return "phishing email"
    else:
        return "safe email"


# -----------------------------
# GET EMAIL CREDENTIALS SAFELY
# -----------------------------
USERNAME = os.getenv("EMAIL_USER")
PASSWORD = os.getenv("EMAIL_PASS")

if not USERNAME or not PASSWORD:
    print("❌ Email credentials not set.")
    print("Set them using environment variables before running.")
    exit()


# -----------------------------
# CONNECT TO GMAIL
# -----------------------------
mail = imaplib.IMAP4_SSL("imap.gmail.com")
mail.login(USERNAME, PASSWORD)

folders_to_check = ["INBOX", '"[Gmail]/Spam"']

for folder in folders_to_check:
    print(f"\nChecking folder: {folder}")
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
                print("Subject:", subject)

                body = ""
                attachment_text = ""

                if msg.is_multipart():
                    for part in msg.walk():
                        content_type = part.get_content_type()
                        content_disposition = str(part.get("Content-Disposition"))

                        # Extract text body
                        if content_type == "text/plain" and "attachment" not in content_disposition:
                            body = part.get_payload(decode=True).decode(errors="ignore")

                        # Extract image attachment
                        if "attachment" in content_disposition:
                            filename = part.get_filename()
                            if filename and filename.lower().endswith((".png", ".jpg", ".jpeg")):

                                os.makedirs("temp_attachments", exist_ok=True)
                                filepath = os.path.join("temp_attachments", filename)

                                with open(filepath, "wb") as f:
                                    f.write(part.get_payload(decode=True))

                                attachment_text += extract_text_from_image(filepath)

                else:
                    body = msg.get_payload(decode=True).decode(errors="ignore")

                full_text = body + " " + attachment_text

                print("BODY + OCR PREVIEW:\n", full_text[:300])
                print("------------------------------------------")

                full_text = clean_text(full_text)

                result = predict_email(full_text, threshold=0.40)

                print("Final Prediction:", result)

                if result == "phishing email":
                    print("🚨 Scam Email Detected\n")
                else:
                    print("✅ Safe Email\n")

mail.logout()
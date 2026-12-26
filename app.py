import os
import requests
from flask import Flask, request, Response, jsonify

app = Flask(__name__)

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "Adam-0599-tell")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID", "1461605020380147")
GRAPH_API_VERSION = os.getenv("GRAPH_API_VERSION", "v22.0")


def send_whatsapp_message(to_number: str, text: str) -> None:
    if not WHATSAPP_TOKEN or not PHONE_NUMBER_ID:
        return
    url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "text",
        "text": {"body": text},
    }
    requests.post(url, headers=headers, json=payload, timeout=15)


def build_faq_reply(message_text: str) -> str:
    msg = (message_text or "").strip().lower()
    if any(k in msg for k in ["مرحبا", "اهلا", "السلام", "hi", "hello"]):
        return "أهلاً بك في مساعد جامعة بوليتكنيك فلسطين (PPU FAQ Bot). اكتب سؤالك وسأساعدك."
    if any(k in msg for k in ["تسجيل", "ساعات", "registration"]):
        return "لمواعيد التسجيل والساعات المعتمدة، راجع بوابة الطالب أو دائرة القبول والتسجيل في الجامعة."
    if any(k in msg for k in ["امتحان", "جدول", "exam"]):
        return "جداول الامتحانات تُنشر عبر الحساب الرسمي للجامعة وبوابة الطالب."
    return "تم استلام سؤالك. يرجى توضيح القسم أو الموضوع لنتمكن من إفادتك بشكل أدق."


@app.get("/")
def health():
    return jsonify({"status": "ok", "service": "HW_16"}), 200


@app.route("/whatsappwebhook", methods=["GET", "POST"])
def whatsapp_webhook():
    if request.method == "GET":
        mode = request.args.get("hub.mode")
        token = request.args.get("hub.verify_token")
        challenge = request.args.get("hub.challenge")

        if mode == "subscribe" and token == VERIFY_TOKEN and challenge is not None:
            return Response(challenge, status=200, mimetype="text/plain")
        return Response("Forbidden", status=403, mimetype="text/plain")

    data = request.get_json(silent=True) or {}
    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for message in value.get("messages", []):
                if message.get("type") == "text":
                    sender = message.get("from")
                    body = message.get("text", {}).get("body", "")
                    reply = build_faq_reply(body)
                    send_whatsapp_message(sender, reply)

    return Response("EVENT_RECEIVED", status=200, mimetype="text/plain")


if __name__ == "__main__":
    port = int(os.getenv("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)

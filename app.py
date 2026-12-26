import os
import requests
from fastapi import FastAPI, Request, Response
from fastapi.responses import PlainTextResponse

app = FastAPI()

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "Adam-0599-tell")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID", "1461605020380147")
GRAPH_API_VERSION = os.getenv("GRAPH_API_VERSION", "v22.0")


def send_whatsapp_message(to_number: str, text: str) -> None:
    if not WHATSAPP_TOKEN or not PHONE_NUMBER_ID or not to_number:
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
    try:
        requests.post(url, headers=headers, json=payload, timeout=15)
    except requests.RequestException:
        pass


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
    return {"status": "ok", "service": "HW_16"}


@app.get("/whatsappwebhook")
def verify_webhook(request: Request):
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN and challenge is not None:
        return PlainTextResponse(content=challenge, status_code=200)
    return PlainTextResponse(content="Forbidden", status_code=403)


@app.post("/whatsappwebhook")
async def receive_webhook(request: Request):
    try:
        data = await request.json()
    except Exception:
        data = {}

    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for message in value.get("messages", []):
                if message.get("type") == "text":
                    sender = message.get("from")
                    body = message.get("text", {}).get("body", "")
                    send_whatsapp_message(sender, build_faq_reply(body))
    return Response(content="EVENT_RECEIVED", status_code=200, media_type="text/plain")

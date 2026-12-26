import os
import requests
from fastapi import FastAPI, Query, Request
from fastapi.responses import PlainTextResponse

app = FastAPI(title="PPU WhatsApp FAQ Bot")

PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID", "1461605020380147")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "Adam-0599-tell")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
GRAPH_API_VERSION = os.getenv("GRAPH_API_VERSION", "v25.0")


def build_faq_reply(text: str) -> str:
    msg = (text or "").strip().lower()
    if any(k in msg for k in ["مرحبا", "اهلا", "أهلا", "سلام", "hi", "hello"]):
        return (
            "أهلاً بك في مساعد جامعة بوليتكنيك فلسطين (PPU).\n"
            "اكتب كلمة مثل: تسجيل، رسوم، دوام، امتحانات، أو تواصل."
        )
    if any(k in msg for k in ["تسجيل", "قبول", "مواد"]):
        return "مواعيد التسجيل وإضافة/حذف المواد تُعلن عبر بوابة الطالب والعمادة المختصة."
    if any(k in msg for k in ["رسوم", "اقساط", "أقساط", "مالية"]):
        return "للاستفسار عن الرسوم والأقساط يُرجى مراجعة دائرة الشؤون المالية أو البوابة الإلكترونية."
    if any(k in msg for k in ["دوام", "ساعات", "مواعيد"]):
        return "الدوام الرسمي غالباً من الأحد إلى الخميس، وتُحدّد أوقات المختبرات حسب الجدول الفصلي."
    if any(k in msg for k in ["امتحان", "امتحانات", "فاينل", "ميد"]):
        return "جداول الامتحانات النصفية والنهائية تُنشر على صفحة الجامعة وبوابة الطالب."
    return (
        "تم استلام رسالتك. جرّب إرسال: تسجيل، رسوم، دوام، أو امتحانات، "
        "أو راجع عمادة القبول والتسجيل في جامعة بوليتكنيك فلسطين."
    )


def send_whatsapp_message(to_number: str, text: str) -> None:
    print("WA_TRY:", to_number, bool(WHATSAPP_TOKEN), PHONE_NUMBER_ID, GRAPH_API_VERSION)
    if not WHATSAPP_TOKEN or not PHONE_NUMBER_ID or not to_number:
        print("WA_SKIP: missing token, phone_number_id, or recipient")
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
        resp = requests.post(url, headers=headers, json=payload, timeout=15)
        print("WA_SEND:", resp.status_code, resp.text)
    except requests.RequestException as exc:
        print("WA_ERR:", repr(exc))


@app.get("/")
def health_check():
    return {"status": "ok", "service": "HW_16"}


@app.get("/whatsappwebhook")
def verify_webhook(
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
):
    if hub_mode == "subscribe" and hub_verify_token == VERIFY_TOKEN:
        return PlainTextResponse(content=hub_challenge or "", status_code=200)
    return PlainTextResponse(content="Verification failed", status_code=403)


@app.post("/whatsappwebhook")
async def whatsapp_webhook(request: Request):
    try:
        body = await request.json()
    except Exception as exc:
        print("WA_JSON_ERR:", repr(exc))
        return {"status": "ignored"}

    print("WA_INCOMING:", body)

    for entry in body.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for message in value.get("messages", []):
                msg_type = message.get("type")
                from_number = message.get("from")
                if msg_type == "text" and from_number:
                    text_body = message.get("text", {}).get("body", "")
                    reply = build_faq_reply(text_body)
                    send_whatsapp_message(from_number, reply)

    return {"status": "ok"}

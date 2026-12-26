import logging
import os
import sqlite3
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Form, Response
from twilio.twiml.messaging_response import MessagingResponse
from whoosh.fields import ID, Schema, TEXT
from whoosh.index import create_in, exists_in, open_dir
from whoosh.qparser import MultifieldParser, OrGroup

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ppu_whatsapp_bot")

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("FAQ_DB_PATH", BASE_DIR / "faq.db"))
INDEX_DIR = Path(os.getenv("WHOOSH_INDEX_DIR", BASE_DIR / "whoosh_index"))

FAQ_SEED = [
    ("أين تقع جامعة بوليتكنيك فلسطين؟", "تقع جامعة بوليتكنيك فلسطين في مدينة الخليل، وادي الهرية، وتضم عدة مبانٍ ومختبرات من بينها المبنى C."),
    ("ما هي ساعات الدوام في الجامعة؟", "يبدأ الدوام الأكاديمي والإداري عادة من الساعة 8:00 صباحاً وحتى المساء حسب جدول المحاضرات والمختبرات، مع إغلاق رسمي يوم الجمعة."),
    ("كيف أتواصل مع شؤون الطلبة أو التسجيل؟", "يمكن مراجعة عمادة القبول والتسجيل وشؤون الطلبة خلال ساعات الدوام الرسمي أو عبر البوابة الإلكترونية للجامعة."),
    ("ما هي التخصصات المتاحة في تكنولوجيا المعلومات وهندسة الحاسوب؟", "تطرح كلية تكنولوجيا المعلومات وهندسة الحاسوب مساقات وبرامج تشمل البرمجة، قواعد البيانات، الشبكات، نظم التشغيل، هندسة البرمجيات، ومعالجة الصور."),
    ("أين تُعقد مختبرات الحاسوب والشبكات؟", "تُعقد معظم المختبرات العملية في مباني الكلية المخصصة ومنها المبنى C، ويُرجى التأكد من رقم المختبر على بوابة الطالب."),
    ("كيف أستعلم عن الجدول الدراسي والامتحانات؟", "يمكن متابعة الجداول الفصلية ومواعيد الامتحانات النهائية والنصفية عبر نظام التسجيل الإلكتروني والإعلانات الرسمية للكلية."),
    ("ما هي آلية تقديم الأعذار أو مراجعة العلامات؟", "تُقدّم طلبات المراجعة أو الأعذار ضمن المواعيد المحددة في التقويم الأكاديمي عبر القسم المختص وموافقة المدرس والعمادة."),
    ("هل تتوفر خدمة الإنترنت والمكتبة داخل الحرم الجامعي؟", "نعم، تتوفر المكتبة الجامعية وقاعات الدراسة وشبكة الإنترنت للطلبة المسجلين باستخدام بيانات الحساب الجامعي."),
    ("كيف أفعّل أو أستعيد حسابي الجامعي؟", "يمكن مراجعة مركز الحاسوب أو قسم الدعم الفني في الجامعة مع إثبات الهوية أو الرقم الجامعي لتفعيل الحساب أو إعادة تعيين كلمة المرور."),
    ("ما هي شروط التسجيل والسحب والإضافة؟", "تتم عمليات التسجيل والسحب والإضافة إلكترونياً ضمن الفترات المعلنة في التقويم الأكاديميمي مع مراعاة العبء الدراسي والمتطلبات السابقة."),
    ("أين أجد النماذج الرسمية والأنظمة الأكاديمية؟", "تُتاح التعليمات واللوائح والنماذج الرسمية عبر موقع الجامعة الإلكتروني ولوحات الإعلانات في الكليات.")
]

SCHEMA = Schema(
    id=ID(stored=True, unique=True),
    question=TEXT(stored=True),
    answer=TEXT(stored=True),
)

app = FastAPI(title="PPU WhatsApp FAQ Bot")


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS faq (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL
            )
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM faq").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO faq (question, answer) VALUES (?, ?)",
                FAQ_SEED,
            )
        conn.commit()


def build_whoosh_index() -> None:
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    if exists_in(str(INDEX_DIR)):
        ix = open_dir(str(INDEX_DIR))
    else:
        ix = create_in(str(INDEX_DIR), SCHEMA)

    writer = ix.writer()
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute("SELECT id, question, answer FROM faq").fetchall()

    for row_id, question, answer in rows:
        writer.update_document(
            id=str(row_id),
            question=question,
            answer=answer,
        )
    writer.commit()


def search_faq(query: str) -> str:
    cleaned = (query or "").strip()
    if not cleaned:
        return "أهلاً بك في مساعد جامعة بوليتكنيك فلسطين. اكتب سؤالك وسأبحث لك في الأسئلة الشائعة."

    ix = open_dir(str(INDEX_DIR))
    parser = MultifieldParser(["question", "answer"], schema=ix.schema, group=OrGroup)
    parsed_query = parser.parse(cleaned)

    with ix.searcher() as searcher:
        results = searcher.search(parsed_query, limit=1)
        if results:
            hit = results[0]
            return f"{hit['answer']}"

    return "عذراً، لم أجد إجابة مطابقة لسؤالك. جرّب صياغة أخرى مثل: الدوام، التسجيل، المختبرات، أو الامتحانات."


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    build_whoosh_index()


@app.get("/")
def health() -> dict:
    return {"status": "ok", "service": "PPU WhatsApp FAQ Bot"}


@app.post("/whatsappwebhook")
async def whatsapp_webhook(
    Body: Optional[str] = Form(default=""),
    From: Optional[str] = Form(default=""),
    To: Optional[str] = Form(default=""),
) -> Response:
    reply_text = search_faq(Body or "")
    logger.info("Incoming WhatsApp | From=%s | To=%s | Body=%s", From, To, Body)
    logger.info("Outgoing TwiML Reply | %s", reply_text)
    resp = MessagingResponse()
    resp.message(reply_text)
    return Response(content=str(resp), media_type="application/xml")
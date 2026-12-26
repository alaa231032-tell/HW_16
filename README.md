# PPU WhatsApp FAQ Bot (Assignment #16)

بوت أسئلة شائعة لجامعة بوليتكنيك فلسطين يعمل عبر WhatsApp باستخدام:
- **SQLite** لتخزين 11 سؤالاً وجواباً.
- **Whoosh** للبحث واسترجاع أفضل تطابق.
- **FastAPI** عبر المسار `POST /whatsappwebhook` لقراءة `Body` و`From` و`To`.
- **Twilio MessagingResponse** لإرجاع رد بصيغة TwiML صالحة.

## تفاصيل الربط والتواصل الفعلي
- **الوسيط والرقم الافتراضي (Twilio Sandbox):** `whatsapp:+14155238886` (أو الرقم المعروض في حسابك)
- **كود الانضمام المرسل من الهاتف:** `join <sandbox-code>`
- **رابط الخدمة على Render:** `https://<your-service>.onrender.com/`
- **مسار Webhook المسجّل في Twilio:** `https://<your-service>.onrender.com/whatsappwebhook` (`POST`)
- **مثال تواصل فعلي:**
  - `From`: `whatsapp:+970XXXXXXXXX`
  - `To`: `whatsapp:+14155238886`
  - `Body`: `أين تقع جامعة بوليتكنيك فلسطين؟`
  - الرد المستلم: `تقع جامعة بوليتكنيك فلسطين في مدينة الخليل، وادي الهرية...`
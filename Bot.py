import os
from flask import Flask
from threading import Thread

app = Flask('')

@app.route('/')
def home():
    return "Bot Aktif!"

def run():
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))

def keep_alive():
    t = Thread(target=run)
    t.start()

keep_alive()
import re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ChatPermissions
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# BOT TOKEN
TOKEN = "8866871135:AAGQPEO-9bbaZgsBatLalhBYbJhtcUue_qs"

# İZİNLİ TELEGRAM USER ID'LERİ (Sadece bunlar medya atabilir)
IZINLI_KULLANICILAR = [8525000628, 8227432156]

# Medya Kilidi Durumu (Varsayılan: Kapalı)
medya_kilitli = False

# Link ve +90 Numara Regex Desenleri
LINK_REGEX = r"(https?://[^\s]+|www\.[^\s]+|t\.me/[^\s]+)"
PHONE_REGEX = r"(\+?90[\s\-\.]?[0-9]{3}[\s\-\.]?[0-9]{3}[\s\-\.]?[0-9]{2}[\s\-\.]?[0-9]{2}|0?5[0-9]{2}[\s\-\.]?[0-9]{3}[\s\-\.]?[0-9]{3}[\s\-\.]?[0-9]{2})"

# Yönetici Kontrolü
async def is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    member = await context.bot.get_chat_member(chat_id, user_id)
    return member.status in ['administrator', 'creator']

# /start Komutu
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_first_name = update.effective_user.first_name
    caption_text = (
        f"🤖 *GuardBot | Grup Koruma Sistemine Hoş Geldin {user_first_name}!*\n\n"
        "Botu grubunuza ekleyip *Yönetici (Admin)* yetkisi vererek "
        "spam, reklam ve zararlı içerikleri anında engelleyebilirsiniz.\n\n"
        "🟢 *Sistem Durumu:* Aktif\n"
        "🛡️ *Filtreler:* Link ve +90 Numaralar Otomatik Engellenir"
    )
    keyboard = [
        [
            InlineKeyboardButton("➕ Gruba Ekle", url=f"https://t.me/{context.bot.username}?startgroup=true"),
            InlineKeyboardButton("⚙️ Ayarlar", callback_data="settings")
        ],
        [
            InlineKeyboardButton("🛡️ Koruma Modülleri", callback_data="modules"),
            InlineKeyboardButton("❓ Yardım", callback_data="help")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(text=caption_text, parse_mode="Markdown", reply_markup=reply_markup)

# /Am veya /am Komutu (Gruba Medya Kapat)
async def lock_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global medya_kilitli
    if not await is_admin(update, context):
        await update.message.reply_text("⚠️ Bu komutu sadece grup yöneticileri kullanabilir!")
        return

    medya_kilitli = True
    
    # Telegram grup izinlerini de kapat
    permissions = ChatPermissions(
        can_send_messages=True,
        can_send_photos=False,
        can_send_videos=False,
        can_send_documents=False,
        can_send_audios=False,
        can_send_voice_notes=False,
        can_send_video_notes=False,
        can_send_other_messages=False
    )
    try:
        await context.bot.set_chat_permissions(chat_id=update.effective_chat.id, permissions=permissions)
    except Exception as e:
        print(f"İzin Değiştirme Hatası: {e}")

    await update.message.reply_text("🔒 *Medya gönderimi kilitlendi! Sadece yetkili 2 özel ID medya atabilir, diğer medyalar anında silinecektir.*", parse_mode="Markdown")

# /Sex veya /sex Komutu (Medya Kilitlerini Herkese Aç)
async def unlock_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global medya_kilitli
    if not await is_admin(update, context):
        await update.message.reply_text("⚠️ Bu komutu sadece grup yöneticileri kullanabilir!")
        return

    medya_kilitli = False
    
    permissions = ChatPermissions(
        can_send_messages=True,
        can_send_photos=True,
        can_send_videos=True,
        can_send_documents=True,
        can_send_audios=True,
        can_send_voice_notes=True,
        can_send_video_notes=True,
        can_send_other_messages=True
    )
    try:
        await context.bot.set_chat_permissions(chat_id=update.effective_chat.id, permissions=permissions)
    except Exception as e:
        print(f"İzin Değiştirme Hatası: {e}")

    await update.message.reply_text("🔓 *Medya kilidi kaldırıldı, herkese paylaşım serbest!*", parse_mode="Markdown")

# Otomatik Medya Silme Filtresi
async def medya_kontrol(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global medya_kilitli
    if not update.message:
        return

    user_id = update.effective_user.id

    # Eğer medya kilidi aktifse ve atan kişi izinli 2 kişiden biri değilse sil
    if medya_kilitli and user_id not in IZINLI_KULLANICILAR:
        try:
            await update.message.delete()
        except Exception as e:
            print(f"Medya Silme Hatası: {e}")

# Link ve Numara Filtresi
async def otomasyon_filtresi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return
        
    if await is_admin(update, context):
        return

    mesaj = update.message.text
    if re.search(LINK_REGEX, mesaj) or re.search(PHONE_REGEX, mesaj):
        try:
            await update.message.delete()
            kullanici = update.effective_user.first_name
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=f"⚠️ *{kullanici}*, grupta link veya +90 telefon numarası paylaşımı yasaktır!",
                parse_mode="Markdown"
            )
        except Exception as e:
            print(f"Hata: {e}")

if __name__ == '__main__':
    app = ApplicationBuilder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler(["Am", "am"], lock_media))
    app.add_handler(CommandHandler(["Sex", "sex"], unlock_media))
    
    # Medya yakalama filtresi (Düzeltildi)
    medya_filtresi = (
        filters.PHOTO | filters.VIDEO | filters.Document.ALL | 
        filters.VOICE | filters.VIDEO_NOTE | filters.AUDIO | filters.Sticker.ALL
    )
    app.add_handler(MessageHandler(medya_filtresi, medya_kontrol))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, otomasyon_filtresi))
    
    print("Bot çalışıyor...")
    app.run_polling()


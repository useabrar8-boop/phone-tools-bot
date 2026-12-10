"""Phone Tools Bot — রুট / বুটলোডার / কার্নেল টুল (Telegram)

ব্যবহারকারী ফোনের মডেল লিখলে বট জানায়:
- বুটলোডার খোলা যায় কিনা + কীভাবে
- রুট করার উপায় (Magisk / KernelSU)
- কার্নেল সোর্স কোথায় পাওয়া যাবে
- Fastboot কমান্ড + TWRP / কাস্টম রম তথ্য

সত্যি কথা: বট নিজে ফোন রুট করতে বা বুটলোডার খুলতে পারে না।
ওই কাজ ফোনে/কম্পিউটারে নিজে করতে হয় — বট শুধু ঠিক পথ দেখায়।

টোকেন শুধু environment থেকে আসে (BOT_TOKEN)। কোডে কোনো টোকেন নেই।
"""

import logging
import os
import re

import requests
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")

MAGISK_URL = "https://github.com/topjohnwu/Magisk/releases"
KERNELSU_URL = "https://github.com/tiann/KernelSU/releases"
TWRP_URL = "https://twrp.me/Devices/"

# ---------- ফোনের তথ্য (যেগুলো যাচাই করা) ----------

PHONES = {
    "realme 2": {
        "name": "Realme 2 (RMX1805)",
        "chip": "Snapdragon 450",
        "kernel": "4.9.112",
        "unlock": (
            "অফিসিয়ালি খোলা যায় — Deep Testing অ্যাপ দিয়ে আবেদন করে, "
            "তারপর fastboot flashing unlock। সব ডাটা মুছে যাবে।"
        ),
        "root": (
            "Magisk দিয়ে: স্টক boot.img নিয়ে Magisk অ্যাপে প্যাচ করে "
            "fastboot দিয়ে ফ্ল্যাশ করতে হয়।"
        ),
        "kernel_source": "https://github.com/realme-kernel-opensource/realme_2_C1-AndroidP-kernel-source",
        "rom": "TWRP আছে; কাস্টম রম: CherishOS / HavocOS (Android 11)।",
    },
    "rmx1805": "realme 2",
    "samsung m33": {
        "name": "Samsung Galaxy M33 5G (SM-M336BU)",
        "chip": "Exynos 1280",
        "kernel": "—",
        "unlock": (
            "Developer options-এ OEM unlocking চালু করে Download Mode-এ গিয়ে "
            "Volume Up চেপে আনলক। সব ডাটা মুছবে, Knox ট্রিপ হবে (ওয়ারেন্টি যাবে)।"
        ),
        "root": (
            "Magisk দিয়ে AP ফাইল প্যাচ করে Odin দিয়ে ফ্ল্যাশ — "
            "Samsung ফোনে এটাই নিয়ম (boot.img পদ্ধতি চলে না)।"
        ),
        "kernel_source": "https://opensource.samsung.com",
        "rom": "TWRP আছে; Magisk রুট করা যায়।",
    },
    "sm-m336bu": "samsung m33",
    "galaxy m33": "samsung m33",
    "m33": "samsung m33",
    "redmi 9": {
        "name": "Redmi 9 (lancelot)",
        "chip": "MediaTek Helio G80 (MT6769)",
        "kernel": "4.14",
        "unlock": (
            "Mi Unlock টুল দিয়ে (Windows) — Mi অ্যাকাউন্ট লাগবে, "
            "আবেদনের পর প্রায় ৭ দিন অপেক্ষা করতে হয়, তারপর আনলক। "
            "সব ডাটা মুছে যাবে।"
        ),
        "root": (
            "Magisk দিয়ে: স্টক boot.img নিয়ে Magisk অ্যাপে প্যাচ করে "
            "fastboot দিয়ে ফ্ল্যাশ করতে হয়।"
        ),
        "kernel_source": "https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/lancelot-q-oss",
        "rom": "TWRP আছে; কাস্টম রম: PixelOS / LineageOS / ArrowOS (আনঅফিসিয়াল)।",
    },
    "lancelot": "redmi 9",
    "galahad": "redmi 9",
    "m2004j19": "redmi 9",
}


def norm(text: str) -> str:
    """মডেলের নাম ছোট হাতের + ফাঁকা কমিয়ে এক রকম করা।"""
    t = text.lower().strip()
    t = re.sub(r"\s+", " ", t)
    return t


def find_phone(text: str):
    key = norm(text)
    for k, v in PHONES.items():
        if k in key or key in k:
            if isinstance(v, str):
                return PHONES[v]
            return v
    return None


def phone_card(p: dict) -> str:
    return (
        f"📱 <b>{p['name']}</b>\n"
        f"🔧 চিপ: {p['chip']}\n"
        f"🧠 কার্নেল: {p['kernel']}\n\n"
        f"🔓 <b>বুটলোডার:</b> {p['unlock']}\n\n"
        f"🌱 <b>রুট:</b> {p['root']}\n\n"
        f"🧠 <b>কার্নেল সোর্স:</b> {p['kernel_source']}\n\n"
        f"📦 <b>রম/TWRP:</b> {p['rom']}\n\n"
        f"⚠️ বুটলোডার খুললেই ফোনের সব ডাটা মুছে যাবে — আগে ব্যাকআপ নিও।"
    )


# ---------- সব ফোনের তথ্য: Wikipedia + ব্র্যান্ডের নিয়ম ----------
# জানা তালিকায় (PHONES) নেই এমন মডেলের জন্য:
# ১) Wikipedia থেকে ফোনের তথ্য (চিপ, ডিসপ্লে, RAM) আনা হয়
# ২) ব্র্যান্ড দেখে ওই ব্র্যান্ডের আনলক/রুট/কার্নেলের নিয়ম দেওয়া হয়
# এতে দুনিয়ার প্রায় সব ফোনেরই কিছু না কিছু তথ্য দেওয়া যায়।

WIKI_HEADERS = {"User-Agent": "PhoneToolsBot/1.0 (Telegram bot)"}
_wiki_cache: dict = {}

# (কীওয়ার্ড, আনলক নিয়ম, কার্নেল সোর্স)
BRANDS = [
    (
        ("xiaomi", "redmi", "poco"),
        "Mi Unlock টুল দিয়ে (Windows) — Mi অ্যাকাউন্ট লাগবে, আবেদনের পর "
        "প্রায় ৭ দিন অপেক্ষা করতে হয়। সব ডাটা মুছে যাবে।",
        "https://github.com/MiCode/Xiaomi_Kernel_OpenSource",
    ),
    (
        ("samsung", "galaxy"),
        "Developer options-এ OEM unlocking চালু করে Download Mode-এ গিয়ে "
        "Volume Up চেপে আনলক। সব ডাটা মুছবে, Knox ট্রিপ হবে (ওয়ারেন্টি যাবে)।",
        "https://opensource.samsung.com",
    ),
    (
        ("realme",),
        "Deep Testing অ্যাপ দিয়ে আবেদন করে, তারপর fastboot flashing unlock। "
        "সব ডাটা মুছে যাবে।",
        "https://github.com/realme-kernel-opensource",
    ),
    (
        ("oneplus",),
        "fastboot flashing unlock — OnePlus-এ সরাসরি খোলা যায়। "
        "সব ডাটা মুছে যাবে।",
        "https://github.com/OnePlusOSS",
    ),
    (
        ("pixel", "google"),
        "fastboot flashing unlock — Pixel-এ সরাসরি খোলা যায়। "
        "সব ডাটা মুছে যাবে।",
        "https://source.android.com",
    ),
    (
        ("motorola", "moto"),
        "Motorola-র অফিসিয়াল আনলক সাইট থেকে কোড নিয়ে fastboot দিয়ে আনলক। "
        "সব ডাটা মুছে যাবে।",
        "https://github.com/MotorolaMobilityLLC",
    ),
    (
        ("sony", "xperia"),
        "Sony-র অফিসিয়াল আনলক সাইট থেকে কোড নিয়ে fastboot দিয়ে আনলক। "
        "সব ডাটা মুছে যাবে।",
        "https://github.com/sonyxperiadev",
    ),
    (
        ("nothing",),
        "fastboot flashing unlock — সরাসরি খোলা যায়। সব ডাটা মুছে যাবে।",
        "https://github.com/NothingOSS",
    ),
    (
        ("infinix", "tecno", "itel"),
        "কিছু মডেলে fastboot flashing unlock চলে; অনেক মডেলে SP Flash Tool "
        "লাগে। সব ডাটা মুছে যাবে।",
        "GitHub-এ মডেলের নাম + kernel source লিখে খুঁজতে হবে।",
    ),
    (
        ("vivo", "iqoo"),
        "Vivo/iQOO-র বেশিরভাগ মডেলে অফিসিয়াল আনলক নেই — বুটলোডার খোলা যায় না।",
        "GitHub-এ মডেলের নাম + kernel source লিখে খুঁজতে হবে।",
    ),
    (
        ("huawei", "honor"),
        "Huawei/Honor-এ ২০১৮-র পর থেকে অফিসিয়াল আনলক বন্ধ — বুটলোডার খোলা যায় না।",
        "https://github.com/Huawei",
    ),
    (
        ("nokia",),
        "Nokia-র বেশিরভাগ মডেলে অফিসিয়াল আনলক নেই।",
        "https://github.com/nokia",
    ),
    (
        ("oppo",),
        "কিছু মডেলে Deep Testing অ্যাপ দিয়ে আবেদন করা যায়; অনেক মডেলে আনলক নেই।",
        "GitHub-এ মডেলের নাম + kernel source লিখে খুঁজতে হবে।",
    ),
]


def detect_brand(text: str):
    low = text.lower()
    for keys, unlock, kernel in BRANDS:
        if any(k in low for k in keys):
            return unlock, kernel
    return None


def wiki_lookup(model: str):
    """Wikipedia থেকে ফোনের তথ্য আনা। না পেলে None।"""
    key = norm(model)
    if key in _wiki_cache:
        return _wiki_cache[key]
    result = None
    try:
        s = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": model,
                "srlimit": 3,
                "format": "json",
            },
            headers=WIKI_HEADERS,
            timeout=10,
        ).json()
        hits = s.get("query", {}).get("search", [])
        # মডেলের নামের সব শব্দ (নম্বরসহ) মেলে এমন প্রথম পাতাটা নাও —
        # নইলে ভুল মডেল (যেমন Note 30-এর জায়গায় Note 60) চলে আসে
        words = [w for w in re.split(r"\s+", key) if len(w) > 1]
        title = None
        for h in hits:
            t = h["title"].lower()
            if all(w in t for w in words):
                title = h["title"]
                break
        if title:
            p = requests.get(
                "https://en.wikipedia.org/api/rest_v1/page/summary/" + title,
                headers=WIKI_HEADERS,
                timeout=10,
            ).json()
            extract = (p.get("extract") or "").strip()
            if extract:
                result = (p.get("title", title), extract[:500])
    except Exception as e:
        logger.warning("wiki lookup failed for %s: %s", model, e)
    _wiki_cache[key] = result
    return result


def generic_reply(msg: str) -> str:
    gh = "https://github.com/search?q=" + "+".join(msg.split()) + "+kernel+source&type=repositories"
    brand = detect_brand(msg)
    unlock_line = (
        f"🔓 <b>বুটলোডার:</b> {brand[0]}\n\n" if brand else
        "🔓 <b>বুটলোডার:</b> OEM unlocking চালু করে <code>fastboot flashing unlock</code>\n\n"
    )
    kernel_line = (
        f"🧠 <b>কার্নেল সোর্স:</b> {brand[1]}\n\n" if brand else ""
    )
    return (
        "🔍 <b>" + msg + "</b> — এই মডেলের পুরো তথ্য Wikipedia-তেও পেলাম না।\n\n"
        + unlock_line
        + "🌱 <b>রুট:</b> Magisk দিয়ে boot.img প্যাচ — " + MAGISK_URL + "\n\n"
        + kernel_line
        + "🔎 কার্নেল সোর্স খুঁজতে: " + gh + "\n\n"
        "মডেলের ঠিক নামটা লিখে পাঠাও (যেমন Redmi 9, Samsung M33)।"
    )


def live_phone_reply(msg: str) -> str:
    """জানা তালিকায় নেই — Wikipedia + ব্র্যান্ড নিয়ম দিয়ে উত্তর বানানো।"""
    found = wiki_lookup(msg)
    gh = "https://github.com/search?q=" + "+".join(msg.split()) + "+kernel+source&type=repositories"
    brand = detect_brand(msg)
    if not found:
        return generic_reply(msg)
    title, extract = found
    unlock_line = (
        f"🔓 <b>বুটলোডার:</b> {brand[0]}\n\n" if brand else
        "🔓 <b>বুটলোডার:</b> OEM unlocking চালু করে <code>fastboot flashing unlock</code>\n\n"
    )
    kernel_line = (
        f"🧠 <b>কার্নেল সোর্স:</b> {brand[1]} — না পেলে খুঁজো: {gh}\n\n"
        if brand else f"🧠 <b>কার্নেল সোর্স খুঁজতে:</b> {gh}\n\n"
    )
    return (
        f"📱 <b>{title}</b>\n\n"
        f"ℹ️ {extract}\n\n"
        + unlock_line
        + "🌱 <b>রুট:</b> Magisk দিয়ে boot.img প্যাচ — " + MAGISK_URL + "\n\n"
        + kernel_line
        + "📦 <b>TWRP:</b> " + TWRP_URL + " — এখানে মডেল লিখে খুঁজলেই পাবে।\n\n"
        "⚠️ বুটলোডার খুললেই ফোনের সব ডাটা মুছে যাবে — আগে ব্যাকআপ নিও।"
    )


# ---------- মেনু ----------

def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🔓 বুটলোডার খোলা", callback_data="unlock")],
            [InlineKeyboardButton("🌱 রুট করা", callback_data="root")],
            [InlineKeyboardButton("🧠 কার্নেল সোর্স", callback_data="kernel")],
            [InlineKeyboardButton("⌨️ Fastboot কমান্ড", callback_data="fastboot")],
            [InlineKeyboardButton("📦 TWRP / কাস্টম রম", callback_data="twrp")],
            [InlineKeyboardButton("⚠️ সতর্কতা", callback_data="warn")],
        ]
    )


UNLOCK_TEXT = (
    "🔓 <b>বুটলোডার খোলা — সাধারণ নিয়ম</b>\n\n"
    "১. ফোনের সব ডাটার ব্যাকআপ নাও — খুললেই সব মুছে যাবে।\n"
    "২. Settings → Developer options → <b>OEM unlocking</b> চালু করো।\n"
    "৩. ফোন বন্ধ করে Fastboot/Download Mode-এ যাও।\n"
    "৪. কম্পিউটারে লিখো:\n"
    "<code>fastboot flashing unlock</code>\n"
    "৫. ফোনে Volume Up চেপে Yes করো।\n\n"
    "⚠️ ব্র্যান্ডভেদে নিয়ম আলাদা: Xiaomi-তে Mi Unlock টুল + ৭ দিন অপেক্ষা, "
    "Realme/OnePlus-এ Deep Testing বা সরাসরি fastboot, Samsung-এ Download Mode।\n\n"
    "ফোনের মডেল লিখে পাঠাও — যেমন <b>Realme 2</b> — আমি ওই ফোনের ঠিক নিয়মটা বলে দেবো।"
)

ROOT_TEXT = (
    "🌱 <b>রুট করা — সাধারণ নিয়ম (Magisk)</b>\n\n"
    "১. আগে বুটলোডার খোলা থাকতে হবে।\n"
    "২. ফোনের স্টক ফার্মওয়্যার থেকে <b>boot.img</b> (Samsung হলে AP ফাইল) নাও।\n"
    "৩. Magisk অ্যাপে boot.img প্যাচ করো।\n"
    "৪. প্যাচ করা ফাইল fastboot দিয়ে ফ্ল্যাশ করো:\n"
    "<code>fastboot flash boot magisk_patched.img</code>\n"
    "৫. ফোন চালু করে Magisk অ্যাপে চেক করো।\n\n"
    "📥 Magisk: " + MAGISK_URL + "\n"
    "📥 KernelSU (কার্নেল দিয়ে রুট): " + KERNELSU_URL + "\n\n"
    "⚠️ রুট করলে ব্যাংক অ্যাপ/UPI অনেক সময় চলে না, আর ভুল ফাইল ফ্ল্যাশ করলে ফোন ব্রিক হতে পারে।"
)

KERNEL_TEXT = (
    "🧠 <b>কার্নেল সোর্স কোথায় পাবে</b>\n\n"
    "কার্নেল সোর্স মানে ফোনের কার্নেলের আসল কোড — কাস্টম কার্নেল বানাতে এটাই লাগে।\n\n"
    "• Samsung: https://opensource.samsung.com\n"
    "• Xiaomi/Redmi/POCO: https://github.com/MiCode\n"
    "• Realme: https://github.com/realme-kernel-opensource\n"
    "• OnePlus: https://github.com/OnePlusOSS\n"
    "• Google Pixel: https://source.android.com\n\n"
    "ফোনের মডেল লিখে পাঠালে আমি ওই ফোনের সোর্স লিংকটা সরাসরি দেবো (যদি জানা থাকে)।"
)

FASTBOOT_TEXT = (
    "⌨️ <b>Fastboot কমান্ড (মুখস্থ রাখার মতো)</b>\n\n"
    "<code>fastboot devices</code> — ফোন যুক্ত আছে কিনা\n"
    "<code>fastboot flashing unlock</code> — বুটলোডার খোলা\n"
    "<code>fastboot flash boot boot.img</code> — boot ফ্ল্যাশ\n"
    "<code>fastboot flash recovery twrp.img</code> — TWRP ফ্ল্যাশ\n"
    "<code>fastboot boot twrp.img</code> — TWRP একবার চালানো (ফ্ল্যাশ না করে)\n"
    "<code>fastboot reboot</code> — ফোন রিস্টার্ট\n"
    "<code>fastboot erase userdata</code> — ডাটা মোছা\n\n"
    "⚠️ ফ্ল্যাশের আগে ফাইলের নাম আর ফোনের মডেল মিলিয়ে নিও — ভুল ফাইলে ফোন বন্ধ হয়ে যেতে পারে।"
)

TWRP_TEXT = (
    "📦 <b>TWRP / কাস্টম রম</b>\n\n"
    "TWRP মানে ফোনের রিকভারি বদলে একটা শক্তিশালী রিকভারি বসানো — "
    "সেটা দিয়ে কাস্টম রম, রুট, ব্যাকআপ সব করা যায়।\n\n"
    "🔍 নিজের ফোনের TWRP খুঁজতে: " + TWRP_URL + "\n"
    "সেখানে ফোনের মডেল লিখে খুঁজলেই পাবে — না থাকলে ওই ফোনে অফিসিয়াল TWRP নেই।\n\n"
    "ফোনের মডেল লিখে পাঠাও — থাকলে আমি জানিয়ে দেবো।"
)

WARN_TEXT = (
    "⚠️ <b>আগে এগুলো জেনে নাও</b>\n\n"
    "• বুটলোডার খুললে ফোনের <b>সব ডাটা মুছে যাবে</b>।\n"
    "• ওয়ারেন্টি যেতে পারে (Samsung-এ Knox ট্রিপ হয়)।\n"
    "• রুট করলে ব্যাংক অ্যাপ, বিকাশ/নগদ, UPI অনেক সময় চলে না।\n"
    "• ভুল ফাইল ফ্ল্যাশ করলে ফোন চালু না-ও হতে পারে (ব্রিক)।\n"
    "• কার্নেল/রম শুধু নিজের ফোনের মডেলেরটাই ব্যবহার করবে — অন্য মডেলেরটা নয়।\n\n"
    "এই বট শুধু তথ্য আর গাইড দেয় — ফোনে কাজটা তোমাকেই করতে হবে।"
)

SECTIONS = {
    "unlock": UNLOCK_TEXT,
    "root": ROOT_TEXT,
    "kernel": KERNEL_TEXT,
    "fastboot": FASTBOOT_TEXT,
    "twrp": TWRP_TEXT,
    "warn": WARN_TEXT,
}


# ---------- হ্যান্ডলার ----------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "🔧 <b>ফোন টুল বট — রুট / বুটলোডার / কার্নেল</b>\n\n"
        "ফোনের মডেল লিখে পাঠাও — যেমন <b>Realme 2</b> বা <b>Samsung M33</b>।\n"
        "আমি বলে দেবো ওই ফোনে বুটলোডার খোলা যায় কিনা, রুট কীভাবে করবে, "
        "কার্নেল সোর্স কোথায়।\n\n"
        "নিচের বোতাম থেকেও বিষয় বেছে নিতে পারো।"
    )
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=main_menu())


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    text = SECTIONS.get(q.data, "বেছে নাও।")
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=main_menu())


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = (update.message.text or "").strip()
    if not msg:
        return
    p = find_phone(msg)
    if p:
        await update.message.reply_text(
            phone_card(p), parse_mode="HTML", reply_markup=main_menu()
        )
        return
    # জানা তালিকায় নেই — Wikipedia + ব্র্যান্ড নিয়ম দিয়ে খুঁজে উত্তর দাও
    await update.message.reply_text(
        live_phone_reply(msg), parse_mode="HTML", reply_markup=main_menu()
    )


def main():
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN environment variable নেই — Railway-তে বসাতে হবে।")
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(on_button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    logger.info("🤖 ফোন টুল বট চালু হয়েছে!")
    app.run_polling()


if __name__ == "__main__":
    main()

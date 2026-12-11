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

import json
import logging
from urllib.parse import quote_plus
import os
import re
import time

import requests
from telegram import BotCommand, InlineKeyboardButton, InlineKeyboardMarkup, Update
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
ROOT_LINE = (
    "🌱 <b>রুট:</b> প্রথমে Magisk অ্যাপটা ডাউনলোড করো: " + MAGISK_URL
    + " — এই লিংক শুধু Magisk অ্যাপের, এখানে কোনো ফার্মওয়্যার বা রুটের ফাইল ডাউনলোড হয় না। "
    "তারপর তোমার ফোনের boot.img ফাইলটা Magisk অ্যাপে দিলে অ্যাপটা ওই ফাইলের ভেতরে রুটের সুবিধা "
    "ঢুকিয়ে নতুন একটা ফাইল (magisk_patched.img) বানিয়ে দেয় — ওই নতুন ফাইলটাই ফোনে বসাতে হয়।\n\n"
)

SAMSUNG_ROOT_LINE = (
    "🌱 <b>রুট:</b> প্রথমে Magisk অ্যাপটা ডাউনলোড করো: " + MAGISK_URL
    + " — এই লিংক শুধু Magisk অ্যাপের, এখানে কোনো ফার্মওয়্যার বা রুটের ফাইল ডাউনলোড হয় না। "
    "তারপর তোমার ফোনের AP ফাইলটা (ফার্মওয়্যারের AP_xxx.tar) Magisk অ্যাপে দিলে অ্যাপটা ওই ফাইলের "
    "ভেতরে রুটের সুবিধা ঢুকিয়ে নতুন একটা AP ফাইল বানিয়ে দেয় — ওই নতুন AP ফাইলটা Odin-এর AP ঘরে "
    "বসিয়ে ফোনে বসাতে হয়। Samsung-এ fastboot চলে না, Odin দিয়েই বসাতে হয়।\n\n"
)

def model_pages_link(name: str | None) -> str:
    """ওই মডেলের TWRP/XDA পেজের লিংক — ইন্টারনেট থেকে ওই ফোনের আসল পেজে যাওয়া যায়।
    একই মডেলের ভ্যারিয়েন্ট আলাদা হয় (যেমন J500F না J500H) — তাই লিংকটা সার্চের:
    ফলোয়ার নিজের মডেল নম্বর (Settings > About phone) মিলিয়ে ঠিক ফাইলটা নেবে।"""
    if not name:
        return ""
    q = quote_plus(f"{name} TWRP root XDA")
    return f"🔎 এই ফোনের TWRP/XDA পেজ: https://www.google.com/search?q={q}\n\n"


HUAWEI_ROOT_LINE = (
    "🌱 <b>রুট:</b> অফিসিয়াল পথে হয় না — বুটলোডার না খুললে Magisk হয় না, আর "
    "Huawei ২০১৮-র পর অফিসিয়াল আনলক বন্ধ করে দিয়েছে। তবে কিছু পুরনো Kirin "
    "ফোনে (যেমন P30, P20 lite — EMUI 9 পর্যন্ত) testpoint পদ্ধতিতে "
    "(PotatoNV) বুটলোডার খোলা যায়, তারপর Magisk দিয়ে রুট হয়। ফোনের পেছন "
    "খুলে মাদারবোর্ডের testpoint শর্ট করতে হয় — সহজ না। নিচের লিংকে ওই "
    "ফোনের XDA পেজে আসল ধাপ দেখো।\n\n"
)


def root_line_for(*texts) -> str:
    """ফোনের নামে Samsung থাকলে Samsung-এর রুট লাইন (AP + Odin), Huawei/Honor হলে
    রুট হয় না (বুটলোডার বন্ধ), নাহলে সাধারণ লাইন। ব্র্যান্ড দেখে নিয়ম বদলায় —
    মডেল ধরে ধরে নয়। সাথে ওই মডেলের TWRP/XDA পেজের লিংক — ইন্টারনেট থেকে আসল
    পেজে যাওয়া যায়।"""
    joined = " ".join(t for t in texts if t).lower()
    if "huawei" in joined or "honor" in joined:
        base = HUAWEI_ROOT_LINE
    elif "samsung" in joined:
        base = SAMSUNG_ROOT_LINE
    else:
        base = ROOT_LINE
    name = next((t for t in reversed(texts) if t), None)
    return base + model_pages_link(name)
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
            "Magisk দিয়ে: ফোনের আসল boot.img ফাইলটা Magisk অ্যাপে দিলে "
            "অ্যাপটা ওই ফাইলের ভেতরে রুটের সুবিধা ঢুকিয়ে নতুন ফাইল বানিয়ে দেয় — "
            "ওই নতুন ফাইলটা fastboot দিয়ে ফোনে বসাতে হয়।"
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
            "Magisk দিয়ে: Samsung-এর AP ফাইলটা Magisk অ্যাপে দিলে অ্যাপটা "
            "ওই ফাইলের ভেতরে রুটের সুবিধা ঢুকিয়ে নতুন ফাইল বানিয়ে দেয় — "
            "ওই নতুন ফাইলটা Odin দিয়ে ফোনে বসাতে হয়। "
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
            "Magisk দিয়ে: ফোনের আসল boot.img ফাইলটা Magisk অ্যাপে দিলে "
            "অ্যাপটা ওই ফাইলের ভেতরে রুটের সুবিধা ঢুকিয়ে নতুন ফাইল বানিয়ে দেয় — "
            "ওই নতুন ফাইলটা fastboot দিয়ে ফোনে বসাতে হয়।"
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


# ---------- বানান ঠিক করা + ব্র্যান্ড চেনা ----------
# ফলোয়াররা যেভাবে লিখবে সেভাবেই মিলতে হবে — "Techno" লিখলেও Tecno,
# "Redme" লিখলেও Redmi। একটা একটা মডেল তুলে দেওয়া নয়, নিয়মটাই ঠিক করা।

BRAND_ALIASES = {
    "techno": "tecno",
    "sumsung": "samsung",
    "samsong": "samsung",
    "redme": "redmi",
    "realmi": "realme",
    "infnix": "infinix",
    "infinx": "infinix",
    "motrola": "motorola",
    "nokiya": "nokia",
    "one plus": "oneplus",
    "symphoney": "symphony",
}

KNOWN_BRAND_WORDS = {"samsung", "xiaomi", "redmi", "realme", "oneplus", "google", "pixel",
                     "nokia", "motorola", "sony", "apple", "iphone", "huawei", "honor",
                     "oppo", "vivo", "iqoo", "nothing", "infinix", "tecno", "itel", "poco",
                     "symphony", "walton", "htc", "lg", "lenovo", "asus", "zte", "alcatel",
                     "blackberry", "meizu", "lava", "micromax", "gionee", "sharp", "nec",
                     "panasonic", "tcl", "umidigi", "doogee", "blackview", "leeco", "coolpad",
                     "blu", "fairphone"}


def normalize_query(text: str) -> str:
    """ভুল বানান ঠিক করে মডেলের নাম এক রকম করা (Techno → Tecno)।"""
    t = norm(text)
    for wrong, right in BRAND_ALIASES.items():
        t = re.sub(r"(^|\s)" + re.escape(wrong) + r"(\s|$)", r"\1" + right + r"\2", t)
    return " ".join(t.split())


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
        "Tecno/Infinix (Transsion) সাধারণত কার্নেল সোর্স প্রকাশ করে না — "
        "GitHub-এ মডেলের নাম + kernel source লিখে খুঁজে দেখতে হবে।",
    ),
    (
        ("vivo", "iqoo"),
        "Vivo/iQOO-র বেশিরভাগ মডেলে অফিসিয়াল আনলক নেই — বুটলোডার খোলা যায় না।",
        "GitHub-এ মডেলের নাম + kernel source লিখে খুঁজতে হবে।",
    ),
    (
        ("huawei", "honor"),
        "Huawei/Honor-এ ২০১৮-র পর থেকে অফিসিয়াল আনলক বন্ধ — অফিসিয়াল পথে বুটলোডার খোলা যায় না।",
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
    (
        ("apple", "iphone"),
        "iPhone-এ বুটলোডার আনলক করা যায় না, আর Android-এর মতো রুটও হয় না — "
        "iPhone-এ জেইলব্রেক আলাদা জিনিস, সব মডেল/ভার্সনে হয় না।",
        "iPhone-এর কার্নেল ওপেন সোর্স নয় — https://github.com/apple",
    ),
]


def detect_brand(text: str):
    low = text.lower()
    for keys, unlock, kernel in BRANDS:
        if any(k in low for k in keys):
            return unlock, kernel
    return None


def unlock_line_for(brand_rule, year: int | None) -> str:
    """ব্র্যান্ডের আনলক লাইন — ২০১৩-এর আগের Samsung-এ Knox ছিলই না (Knox শুরু ২০১৩-তে),
    তাই ওই ফোনগুলোতে Knox-এর লাইনটা বাদ যায়। বছর জানা না থাকলে আগের লেখাই থাকে।"""
    if brand_rule:
        txt = brand_rule[0]
        if year and year < 2013:
            txt = txt.replace(", Knox ট্রিপ হবে (ওয়ারেন্টি যাবে)", "")
        return f"🔓 <b>বুটলোডার:</b> {txt}\n\n"
    return "🔓 <b>বুটলোডার:</b> OEM unlocking চালু করে <code>fastboot flashing unlock</code>\n\n"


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
            if all(_word_matches(w, t) for w in words):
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
    unlock_line = unlock_line_for(brand, None)
    kernel_line = (
        f"🧠 <b>কার্নেল সোর্স:</b> {brand[1]}\n\n" if brand else ""
    )
    return (
        "📱 <b>" + msg + "</b>\n\n"
        + unlock_line
        + root_line_for(msg)
        + kernel_line
        + "🔎 কার্নেল সোর্স খুঁজতে: " + gh + "\n\n"
        "🔎 পুরো স্পেসিফিকেশন দেখতে: https://www.gsmarena.com/results.php3?sSearch="
        + "+".join(msg.split()) + "\n\n"
        "মডেলের পুরো নামটা লিখে পাঠাও (যেমন Redmi 9, Samsung M33) — ব্র্যান্ড + মডেল একসাথে লিখলে সবচেয়ে ঠিক তথ্য আসে।"
    )


# ---------- TechAPI ফোন ডাটাবেজ (২০০২ সালের পুরনো ফোন থেকে আজকের নতুন ফোন) ----------
# ডাটা: GetTechAPI/TechAPI — ওপেন ডাটাসেট, ৯৭,৮৮০টি ফোন (CC-BY-SA 4.0)।
# ইনডেক্স একবার ডাউনলোড করে পাশে সেভ থাকে, এরপর প্রতিবার শুধু ওই ফোনের রেকর্ড আনা হয়।
TECHAPI_BASE = "https://gettechapi.github.io/TechAPI"
TECHAPI_INDEX_URL = TECHAPI_BASE + "/v1/smartphones/index.json"
TECHAPI_INDEX_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "phones_index.json")
TECHAPI_INDEX_MAX_AGE = 7 * 24 * 3600  # ৭ দিন পর নতুন ইনডেক্স

_phones_index = None  # [(name_lower, slug)]


def _load_phones_index():
    """ফোনের ইনডেক্স লোড করা (ফাইল থাকলে সেটা, না থাকলে একবার ডাউনলোড)।"""
    global _phones_index
    if _phones_index is not None:
        return _phones_index
    _phones_index = []
    data = None
    try:
        if os.path.exists(TECHAPI_INDEX_FILE):
            age = time.time() - os.path.getmtime(TECHAPI_INDEX_FILE)
            if age < TECHAPI_INDEX_MAX_AGE:
                with open(TECHAPI_INDEX_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
    except Exception:
        data = None
    if data is None:
        try:
            r = requests.get(TECHAPI_INDEX_URL, headers=WIKI_HEADERS, timeout=60)
            if r.status_code == 200:
                data = r.json()
                try:
                    with open(TECHAPI_INDEX_FILE, "w", encoding="utf-8") as f:
                        json.dump(data, f)
                except Exception:
                    pass
        except Exception:
            data = None
    if data:
        for item in data.get("results", []):
            name = (item.get("name") or "").strip()
            slug = (item.get("slug") or "").strip()
            if name and slug:
                _phones_index.append((name.lower(), slug))
    return _phones_index


def _word_matches(word: str, text: str) -> bool:
    """word টেক্সটে আছে, বা শব্দের শুরুর অংশ মেলে (k750i ↔ k750) — ভুল মডেল যাতে না আসে।"""
    if word in text:
        # ছোট শব্দ (ii, s2) শুধু পুরো শব্দ হিসেবে মিলতে হবে — নইলে S II-র জায়গায় S III আসে
        if len(word) <= 2:
            return word in re.split(r"[^a-z0-9]+", text)
        return True
    if len(word) < 4:
        return False
    for w in re.split(r"[^a-z0-9]+", text):
        if len(w) >= 4 and (w.startswith(word) or word.startswith(w)):
            return True
    return False


def _find_phone_slug(query: str):
    """ইনডেক্সে ফোন খোঁজা — ঠিক নাম মিললে সেটাই, না হলে সব শব্দ মেলে এমন সবচেয়ে ছোট নাম।
    নামে ব্র্যান্ড লেখা না থাকলেও মেলে (যেমন 'Samsung Galaxy S II' → 'Galaxy S II')।
    তবে ব্র্যান্ড লেখা থাকলে অন্য ব্র্যান্ডের ফোন কখনো আসবে না —
    'Tecno Spark 7' লিখলে HTC-র ফোন আসা চলবে না।"""
    index = _load_phones_index()
    if not index:
        return None
    q = " ".join(query.lower().split())
    queries = [q]
    # ব্র্যান্ড শব্দটা বাদ দিয়েও খোঁজা — ডাটাবেজের অনেক নামে ব্র্যান্ড লেখা নেই
    parts = q.split()
    query_brand = parts[0] if parts and parts[0] in KNOWN_BRAND_WORDS else None
    if query_brand and len(parts) > 1:
        queries.append(" ".join(parts[1:]))
    for qq in queries:
        # ১. ঠিক নাম
        for name, slug in index:
            if name == qq and not _has_other_brand(name + " " + slug, query_brand):
                return slug
        # ২. স্লাগ ঠিক
        slug_q = qq.replace(" ", "-")
        for name, slug in index:
            if slug == slug_q and not _has_other_brand(name + " " + slug, query_brand):
                return slug
    for qq in queries:
        # ৩. সব শব্দ মেলে এমন সবচেয়ে ছোট নাম
        slug = _find_phone_slug_in(qq, index, query_brand)
        if slug:
            return slug
    return None


def _has_other_brand(name: str, keep: str | None) -> bool:
    """নামে keep ছাড়া অন্য কোনো ব্র্যান্ডের নাম আছে কিনা।"""
    tokens = set(re.split(r"[^a-z0-9]+", name.lower()))
    for b in KNOWN_BRAND_WORDS:
        if b != keep and b in tokens:
            return True
    return False


def _find_phone_slug_in(q: str, index, keep_brand: str | None = None) -> str | None:
    # এক অক্ষরের মডেলও রাখতে হবে (Galaxy S-এর "S") — _word_matches ছোট শব্দ পুরো শব্দ হিসেবে মেলায়।
    # নামের বাড়তি আসল শব্দ গুনে সাজানো হয়: "Galaxy 3" লিখে "Galaxy Ace 3" আসা চলবে না —
    # "ace" বাড়তি বলে ওটা দুর্বল মিল; দুর্বল মিল হলে None ফেরে, যাতে পরের সোর্স (Wikipedia)
    # আসল ফোনটা দিতে পারে। ব্র্যান্ডের শব্দ আর "galaxy" বাড়তি ধরা হয় না (Samsung J5 লিখলে
    # "Samsung Galaxy J5" আসতেই হবে), আর মডেল কোডের সংখ্যা (1gb, sm-s911b) বাড়তি ধরা হয় না।
    tokens = [t for t in q.split() if t]
    if not tokens:
        return None
    filler = set(KNOWN_BRAND_WORDS) | {"galaxy"}
    best = None  # ((extra, len(name)), name, slug)
    for name, slug in index:
        if _has_other_brand(name + " " + slug, keep_brand):
            continue
        if not all(_word_matches(t, name) for t in tokens):
            continue
        name_toks = set(re.split(r"[^a-z0-9]+", name.lower()))
        extra = {
            t for t in name_toks
            if t and t not in tokens and t not in filler and t.isalpha() and len(t) >= 2
        }
        key = (len(extra), len(name))
        if best is None or key < best[0]:
            best = (key, name, slug)
    if best is None or best[0][0] > 0:
        return None
    return best[2]


def _fetch_phone_record(slug: str):
    try:
        r = requests.get(f"{TECHAPI_BASE}/v1/smartphones/{slug}/", headers=WIKI_HEADERS, timeout=20)
        if r.status_code == 200:
            return r.json()
    except Exception:
        return None
    return None


def _format_phone_record(d: dict, query: str) -> str:
    """TechAPI রেকর্ড থেকে বাংলায় ফোনের তথ্য + রুট/বুটলোডার নিয়ম।"""
    brand = (d.get("brand") or {}).get("name", "")
    name = d.get("name") or query
    # নামে ব্র্যান্ড লেখা থাকলে আরেকবার বসিও না (Samsung Samsung / Infinix Mobile Infinix হবে না)
    first_word = brand.lower().split()[0] if brand else ""
    if brand and (name.lower().startswith(brand.lower()) or (first_word and name.lower().startswith(first_word))):
        title = name
    else:
        title = f"{brand} {name}".strip()
    rel = (d.get("release_date") or "")[:4]
    soc = (d.get("soc") or {}).get("name")
    gpu = (d.get("soc") or {}).get("gpu_name")
    ram = d.get("ram_gb")
    storage = d.get("storage_options_gb") or []
    # storage_options_gb-তে RAM আর স্টোরেজের সংখ্যা মেশানো থাকে (যেমন Redmi 7-এ [2,3,4,16,32,64]) —
    # ram_gb দিয়ে আলাদা করা: ram_gb-র সমান বা ছোট সংখ্যা RAM ভ্যারিয়েন্ট, বড় সংখ্যা স্টোরেজ।
    ram_opts = []
    storage_opts = list(storage)
    if ram and storage:
        ram_opts = sorted({s for s in storage if s <= ram})
        storage_opts = [s for s in storage if s > ram]
    # স্টোরেজ 8GB-র নিচে হয় না বললেই চলে — 2/4-এর মতো ছোট সংখ্যা থাকলে সেটা RAM-এর
    # সংখ্যা ভুল করে স্টোরেজে ঢুকে গেছে (যেমন Galaxy J5-এ [2,16]) — বড় সংখ্যা থাকলে ছোটটা বাদ দাও।
    if any(s >= 8 for s in storage_opts):
        storage_opts = [s for s in storage_opts if s >= 8]
    disp = d.get("display") or {}
    size = disp.get("size_inch")
    res = disp.get("resolution")
    dtype = disp.get("type")
    battery = d.get("battery_mah")
    weight = d.get("weight_g")
    os_name = d.get("os") or ""
    cams = d.get("cameras") or []
    main_cam = next((c.get("mp") for c in cams if c.get("type") == "main"), None)
    selfie_cam = next((c.get("mp") for c in cams if c.get("type") == "selfie"), None)

    lines = [f"📱 <b>{title}</b>\n"]
    if rel:
        lines.append(f"📅 রিলিজ: {rel} সাল")
    if os_name:
        lines.append(f"💿 সিস্টেম: {os_name}")
    if soc:
        chip_line = f"⚙️ চিপ: {soc}"
        if gpu:
            chip_line += f" ({gpu})"
        lines.append(chip_line)
    if ram_opts:
        lines.append(f"🧠 RAM: {' / '.join(str(s) for s in ram_opts)} GB")
    elif ram:
        lines.append(f"🧠 RAM: {ram} GB")
    if storage_opts:
        lines.append(f"💾 স্টোরেজ: {' / '.join(str(s) for s in storage_opts)} GB")
    if size or res or dtype:
        disp_line = "🖥️ ডিসপ্লে: "
        parts = []
        if size:
            parts.append(f"{size} ইঞ্চি")
        if dtype:
            parts.append(dtype)
        if res:
            parts.append(res)
        lines.append(disp_line + ", ".join(parts))
    if main_cam:
        cam_line = f"📷 ক্যামেরা: {main_cam:g} MP"
        if selfie_cam:
            cam_line += f" + সেলফি {selfie_cam:g} MP"
        lines.append(cam_line)
    if battery:
        lines.append(f"🔋 ব্যাটারি: {battery:g} mAh")
    if weight:
        lines.append(f"⚖️ ওজন: {weight:g} গ্রাম")
    info = "\n".join(lines)

    # ফিচার ফোন (২০০২ সালের আশেপাশের পুরনো ফোন): Android নেই, তাই রুট/বুটলোডারের ব্যাপারই নেই।
    is_android = "android" in os_name.lower()
    if not is_android:
        return (
            info + "\n\n"
            "ℹ️ এই ফোনে Android নেই — এটা ফিচার ফোন।\n"
            "তাই এতে রুট, বুটলোডার আনলক, TWRP বা কাস্টম রমের ব্যাপার নেই — "
            "এই ফোনে শুধু উপরের তথ্যগুলোই প্রযোজ্য।\n\n"
            "আরেকটা ফোনের নাম লিখে পাঠাও।"
        )

    brand_rule = detect_brand(query) or detect_brand(title)
    gh = "https://github.com/search?q=" + "+".join(query.split()) + "+kernel+source&type=repositories"
    unlock_line = unlock_line_for(brand_rule, int(rel) if rel and rel.isdigit() else None)
    kernel_line = (
        f"🧠 <b>কার্নেল সোর্স:</b> {brand_rule[1]} — না থাকলে খুঁজো: {gh}\n\n"
        if brand_rule else f"🧠 <b>কার্নেল সোর্স খুঁজতে:</b> {gh}\n\n"
    )
    return (
        info + "\n\n"
        + unlock_line
        + root_line_for(query, title)
        + kernel_line
        + "⚠️ বুটলোডার খুললেই ফোনের সব ডাটা মুছে যাবে — আগে ব্যাকআপ নিও।"
    )


ANCIENT_SOCS = {
    # ২০১৬-এর আগের চিপ — নতুন ফোনে এগুলো থাকতে পারে না
    "mt6582", "mt6592", "mt6572", "mt6589", "mt6595", "mt6577", "mt6580",
    "snapdragon 200", "snapdragon 400", "snapdragon 410", "snapdragon 425",
    "snapdragon 615", "snapdragon 616", "snapdragon 617",
    "exynos 4412", "exynos 3470", "exynos 5430",
    "kirin 910", "kirin 920", "kirin 930",
    "helio x10", "helio p10", "mt6795",
}


def _soc_is_ancient(soc_name: str) -> bool:
    s = (soc_name or "").lower()
    return any(a in s for a in ANCIENT_SOCS)


def techapi_reply(msg: str):
    """TechAPI ডাটাবেজে ফোন খুঁজে উত্তর বানানো। না মিললে None।"""
    slug = _find_phone_slug(msg)
    if not slug:
        return None
    rec = _fetch_phone_record(slug)
    if not rec:
        return None
    # ভ্যারিয়েন্ট রেকর্ড হলে আসল মডেলের রেকর্ডটা নাও (যেমন nokia-3310-... → 3310)
    # — তবে আসল রেকর্ডের চিপ যদি ২০১৩-র মতো পুরনো হয় আর ভ্যারিয়েন্টেরটা নতুন হয়,
    # তাহলে আসল রেকর্ডটা ভুল (যেমন Vivo Y22-র আসল রেকর্ডে MT6582) — ভ্যারিয়েন্টই রাখো।
    base = rec.get("base_model_slug")
    if base and base != slug:
        base_rec = _fetch_phone_record(base)
        if base_rec:
            base_soc = ((base_rec.get("soc") or {}).get("name") or "")
            var_soc = ((rec.get("soc") or {}).get("name") or "")
            if not (_soc_is_ancient(base_soc) and not _soc_is_ancient(var_soc)):
                rec = base_rec
    return _format_phone_record(rec, msg)


# ---------- GSMArena BD: আসল স্পেসিফিকেশন (TechAPI-তে নেই এমন ফোনের জন্য) ----------
# আসল GSMArena (gsmarena.com) বটদের Turnstile চেক দিয়ে আটকে দেয়, তাই
# ওদের বাংলাদেশের সাইট (gsmarena.com.bd) থেকে নেওয়া হয় — একই তথ্য,
# স্লাগ দিয়ে সরাসরি পাতা খোলে, কোনো লগইন লাগে না।

GSMABD_BASE = "https://www.gsmarena.com.bd"
GSMABD_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}
_gsmab_cache: dict = {}


def _clean_html(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("&amp;", "&").replace("&nbsp;", " ").replace("&#039;", "'").replace("&quot;", '"')
    return re.sub(r"\s+", " ", s).strip()


def _gsmab_fetch_specs(slug: str):
    """একটা স্লাগের পাতা থেকে স্পেসিফিকেশন টেবিল পড়া। আসল ফোনের পাতা না হলে None।
    সাইটটা মাঝে মাঝে অসম্পূর্ণ পাতা দেয়, তাই ৫ বার চেষ্টা করা হয়।"""
    for attempt in range(5):
        try:
            r = requests.get(f"{GSMABD_BASE}/{slug}/", headers=GSMABD_HEADERS, timeout=15)
            if r.status_code != 200:
                continue
            rows = re.findall(
                r'<td class="specs_name">(.*?)</td>\s*<td class="specs_name2">(.*?)</td>',
                r.text, re.S,
            )
            specs = {}
            for k, v in rows:
                k = _clean_html(k)
                if not k:
                    continue
                specs[k] = _clean_html(v)
            # দাম: পাতার JSON-LD-তে থাকে (যেমন 13490 BDT)
            pm = re.search(r'"price"\s*:\s*"?([\d,]+(?:\.\d+)?)"?', r.text)
            cm = re.search(r'"priceCurrency"\s*:\s*"([A-Z]{3})"', r.text)
            if pm:
                price = pm.group(1).replace(",", "")
                try:
                    price_n = int(float(price))
                    cur = cm.group(1) if cm else ""
                    specs["Price"] = f"৳{price_n:,}" if cur == "BDT" else f"{price_n:,} {cur}".strip()
                except ValueError:
                    pass
            # আসল ফোনের পাতা হতে হবে — Chipset থাকতেই হবে (অসম্পূর্ণ পাতায় থাকে না)
            if "Chipset" in specs:
                return specs
        except Exception as e:
            logger.warning("gsmab fetch failed for %s: %s", slug, e)
        if attempt < 4:
            time.sleep(1.5)
    return None


def _gsmab_slug_candidates(query: str):
    q = " ".join(query.lower().split())
    slug = re.sub(r"[^a-z0-9]+", "-", q).strip("-")
    cands = [slug]
    parts = q.split()
    if parts and parts[0] in KNOWN_BRAND_WORDS and len(parts) > 1:
        cands.append(re.sub(r"[^a-z0-9]+", "-", " ".join(parts[1:])).strip("-"))
    if parts and parts[0] == "samsung" and "galaxy" not in parts and len(parts) > 1:
        # "Samsung J5" লিখলে আসল স্লাগ "samsung-galaxy-j5" হয়
        cands.append("samsung-galaxy-" + "-".join(parts[1:]))
    if parts and parts[0] in ("redmi", "poco"):
        cands.append("xiaomi-" + slug)
    return cands


def _gsmab_lookup(model: str):
    """মডেলের নাম দিয়ে GSMArena BD-তে খোঁজা। না মিললে None।"""
    key = norm(model)
    if key in _gsmab_cache:
        return _gsmab_cache[key]
    result = None
    words = [w for w in re.split(r"\s+", key) if len(w) > 1]
    for slug in _gsmab_slug_candidates(model):
        specs = _gsmab_fetch_specs(slug)
        if not specs:
            continue
        name = (specs.get("Name") or "") + " " + (specs.get("Model") or "")
        if all(_word_matches(w, name.lower()) for w in words):
            result = specs
            break
    # শুধু পাওয়া গেলেই ক্যাশে রাখা — নেটওয়ার্কে একবার ফেল করলে
    # পরে আবার চেষ্টা করতে পারবে, ভুল করে "নেই" আটকে থাকবে না
    if result is not None:
        _gsmab_cache[key] = result
    return result


def _gb_list(s: str):
    """'8 GB, 1.5 GB RAM' থেকে [1.5, 8] — দশমিকও ঠিক থাকে (1.5 GB → 5 GB নয়)।"""
    out = []
    for x in re.findall(r"(\d+(?:\.\d+)?)\s*GB", s or ""):
        v = float(x)
        out.append(int(v) if v == int(v) else v)
    return sorted(set(out))


def _format_gsmab_specs(specs: dict, query: str) -> str:
    """GSMArena BD-র স্পেসিফিকেশন থেকে বাংলায় ফোনের তথ্য + রুট/বুটলোডার নিয়ম।"""
    name = specs.get("Name") or query
    lines = [f"📱 <b>{name}</b>\n"]
    year = re.search(r"(19|20)\d\d", specs.get("Launch") or "")
    if year:
        lines.append(f"📅 রিলিজ: {year.group(0)} সাল")
    os_v = specs.get("OS Version")
    ui = specs.get("User Interface (ui)")
    if os_v:
        lines.append(f"💿 সিস্টেম: Android {os_v}" + (f" ({ui})" if ui else ""))
    chip = specs.get("Chipset")
    gpu = specs.get("Graphics (GPU)")
    if chip:
        lines.append(f"⚙️ চিপ: {chip}" + (f" ({gpu})" if gpu else ""))
    ram = _gb_list(specs.get("RAM"))
    storage = _gb_list(specs.get("Internal Storage"))
    if ram:
        lines.append(f"🧠 RAM: {' / '.join(str(x) for x in ram)} GB")
    if storage:
        lines.append(f"💾 স্টোরেজ: {' / '.join(str(x) for x in storage)} GB")
    size = specs.get("Display Size") or ""
    dtype = specs.get("Display Type") or ""
    res = specs.get("Display Resolution") or ""
    dparts = []
    m = re.search(r"([\d.]+)\s*inches", size)
    if m:
        dparts.append(f"{m.group(1)} ইঞ্চি")
    if dtype:
        dparts.append(dtype)
    if res:
        dparts.append(res.split(",")[0])
    if dparts:
        lines.append("🖥️ ডিসপ্লে: " + ", ".join(dparts))
    cam = specs.get("Primary Camera") or ""
    selfie = specs.get("Selfie Camera") or ""
    if cam:
        mm = re.search(r"(\d+)\s*MP", cam)
        cam_line = f"📷 ক্যামেরা: {mm.group(1)} MP" if mm else f"📷 ক্যামেরা: {cam}"
        sm = re.search(r"(\d+)\s*MP", selfie)
        if sm:
            cam_line += f" + সেলফি {sm.group(1)} MP"
        lines.append(cam_line)
    bm = re.search(r"([\d,]+)\s*mAh", specs.get("Battery Capacity") or "")
    if bm:
        lines.append(f"🔋 ব্যাটারি: {bm.group(1)} mAh")
    if specs.get("Price"):
        lines.append(f"💰 দাম: {specs['Price']} (বাংলাদেশ)")
    info = "\n".join(lines)

    os_name = specs.get("Operating System") or ""
    category = specs.get("Category") or ""
    if (os_name and "android" not in os_name.lower()) or "feature" in category.lower() or "basic" in category.lower():
        return (
            info + "\n\n"
            "ℹ️ এই ফোনে Android নেই — এটা ফিচার ফোন।\n"
            "তাই এতে রুট, বুটলোডার আনলক, TWRP বা কাস্টম রমের ব্যাপার নেই — "
            "এই ফোনে শুধু উপরের তথ্যগুলোই প্রযোজ্য।\n\n"
            "আরেকটা ফোনের নাম লিখে পাঠাও।"
        )

    brand_rule = detect_brand(query) or detect_brand(name)
    gh = "https://github.com/search?q=" + "+".join(query.split()) + "+kernel+source&type=repositories"
    unlock_line = unlock_line_for(brand_rule, int(year.group(0)) if year else None)
    kernel_line = (
        f"🧠 <b>কার্নেল সোর্স:</b> {brand_rule[1]} — না থাকলে খুঁজো: {gh}\n\n"
        if brand_rule else f"🧠 <b>কার্নেল সোর্স খুঁজতে:</b> {gh}\n\n"
    )
    return (
        info + "\n\n"
        + unlock_line
        + root_line_for(query, name)
        + kernel_line
        + "⚠️ বুটলোডার খুললেই ফোনের সব ডাটা মুছে যাবে — আগে ব্যাকআপ নিও।"
    )


def gsmab_reply(msg: str):
    """GSMArena BD থেকে ফোনের আসল স্পেসিফিকেশন এনে উত্তর বানানো। না মিললে None।"""
    specs = _gsmab_lookup(msg)
    if not specs:
        return None
    return _format_gsmab_specs(specs, msg)


def _chip_tokens(line: str):
    """চিপের লাইন থেকে মডেল টোকেন বের করা (Snapdragon 450 → {450}, Helio G85 → {g85})।"""
    t = line.lower()
    for w in ("qualcomm", "mediatek", "samsung", "exynos", "unisoc", "huawei", "hisilicon",
              "spreadtrum", "apple", "google", "tensor", "adreno", "mali", "powervr",
              "ge8320", "mc2", "mc9", "mp2", "mp1"):
        t = t.replace(w, " ")
    return {x for x in re.findall(r"[a-z]*\d+[a-z]*", t) if len(x) >= 2}


def _merge_ram_storage(main: str, extra: str) -> str:
    """দুই উৎসের RAM/স্টোরেজ ভ্যারিয়েন্ট এক করা — তবে শুধু চিপ মিললে।
    যেমন Redmi 5: দুই উৎসেই Snapdragon 450, তাই RAM 2/3 + 2/4 → 2/3/4 GB।
    চিপ না মিললে (যেমন Vivo Y22-তে একটায় G85, আরেকটায় ভুল MT6582)
    এক করা হয় না — ভুল তথ্য ঢুকবে না।"""
    def _nums(line: str):
        vals = set()
        for x in re.findall(r"\d+(?:\.\d+)?", line.split(":", 1)[1] if ":" in line else ""):
            v = float(x)
            vals.add(int(v) if v == int(v) else v)
        # 1 আর 1.5 দুটোই থাকলে 1-টা 1.5-এর কাটা সংখ্যা — 1.5-ই রাখো
        return {v for v in vals if not (isinstance(v, int) and any(isinstance(w, float) and int(w) == v for w in vals))}
    mchip = next((l for l in main.split("\n") if l.startswith("⚙️ চিপ:")), "")
    echip = next((l for l in extra.split("\n") if l.startswith("⚙️ চিপ:")), "")
    if not mchip or not echip or not (_chip_tokens(mchip) & _chip_tokens(echip)):
        return main
    lines = main.split("\n")
    extra_lines = extra.split("\n")
    for key in ("🧠 RAM:", "💾 স্টোরেজ:"):
        mline = next((l for l in lines if l.startswith(key)), None)
        eline = next((l for l in extra_lines if l.startswith(key)), None)
        if mline and eline:
            nums = _nums(mline) | _nums(eline)
            if nums:
                lines[lines.index(mline)] = f"{key} {' / '.join(str(x) for x in sorted(nums))} GB"
    return "\n".join(lines)


def live_phone_reply(msg: str) -> str:
    """ফোনের তথ্য: GSMArena BD → TechAPI ডাটাবেজ (২০০২ থেকে আজ) → Wikipedia → ব্র্যান্ড নিয়ম।
    প্রথমে বানান ঠিক করা হয় (Techno → Tecno), যাতে ভুল বানানেও ঠিক ফোন আসে।
    দুই উৎসের RAM/স্টোরেজ ভ্যারিয়েন্ট এক করা হয় — কোনো ভ্যারিয়েন্ট বাদ যায় না।"""
    msg = normalize_query(msg)
    # GSMArena BD আগে — ওদের তথ্য সবচেয়ে নির্ভুল; না থাকলে TechAPI ডাটাবেজ
    # (২০০২-এর পুরনো ফোনগুলো ওখানেই আছে), তারপর Wikipedia, তারপর ব্র্যান্ড নিয়ম।
    gsm = gsmab_reply(msg)
    tec = techapi_reply(msg)
    if gsm:
        return _merge_ram_storage(gsm, tec) if tec else gsm
    if tec:
        return tec
    found = wiki_lookup(msg)
    gh = "https://github.com/search?q=" + "+".join(msg.split()) + "+kernel+source&type=repositories"
    brand = detect_brand(msg)
    if not found:
        return generic_reply(msg)
    title, extract = found
    wy = re.search(r"(19|20)\d\d", extract)
    unlock_line = unlock_line_for(brand, int(wy.group(0)) if wy else None)
    kernel_line = (
        f"🧠 <b>কার্নেল সোর্স:</b> {brand[1]} — না পেলে খুঁজো: {gh}\n\n"
        if brand else f"🧠 <b>কার্নেল সোর্স খুঁজতে:</b> {gh}\n\n"
    )
    return (
        f"📱 <b>{title}</b>\n\n"
        f"ℹ️ {extract}\n\n"
        + unlock_line
        + root_line_for(msg, title)
        + kernel_line
        + "⚠️ বুটলোডার খুললেই ফোনের সব ডাটা মুছে যাবে — আগে ব্যাকআপ নিও।"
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
            [InlineKeyboardButton("🌱 কেন রুট করবেন", callback_data="whyroot")],
            [InlineKeyboardButton("🪜 ধাপে ধাপে রুট", callback_data="guide")],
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
    "২. ফোনের আসল ফার্মওয়্যার থেকে <b>boot.img</b> ফাইলটা নাও (Samsung হলে AP ফাইল)।\n"
    "৩. ওই boot.img ফাইলটা Magisk অ্যাপে দাও — অ্যাপটা ফাইলের ভেতরে রুটের সুবিধা ঢুকিয়ে নতুন একটা ফাইল (magisk_patched.img) বানিয়ে Downloads-এ রাখবে।\n"
    "৪. ওই নতুন ফাইলটা fastboot দিয়ে ফোনে বসাও:\n"
    "<code>fastboot flash boot magisk_patched.img</code>\n"
    "Samsung হলে: AP ফাইলটা Magisk-এ প্যাচ করে Odin-এর AP ঘরে বসাতে হয় — Samsung-এ fastboot চলে না।\n"
    "৫. ফোন চালু করে Magisk অ্যাপ খোলো — উপরে Installed আর সবুজ টিক দেখালে রুট হয়ে গেছে। ✅\n\n"
    "📥 Magisk অ্যাপ: " + MAGISK_URL + " (শুধু অ্যাপের লিংক — এখানে কোনো ফার্মওয়্যার বা রুটের ফাইল নেই)\n"
    "📥 KernelSU (কার্নেল দিয়ে রুট): " + KERNELSU_URL + "\n\n"
    "পুরো ধাপে ধাপে গাইড চাইলে নিচের \"🪜 ধাপে ধাপে রুট\" বোতাম চাপো — ওখানে প্রতিটা ধাপে কী করবে, ফোনে কী দেখবে, আর ধাপটা হয়েছে কি না বুঝবে কীভাবে, সব লেখা আছে।\n\n"
    "⚠️ রুট করলে ব্যাংক অ্যাপ/UPI অনেক সময় চলে না, আর ভুল ফাইল ফোনে বসালে ফোন চালু না-ও হতে পারে।"
)

WHYROOT_TEXT = (
    "🌱 <b>কেন রুট করবেন — রুটের উপকার, পুরো বিস্তারিত</b>\n\n"
    "রুট মানে ফোনের আসল মালিক হওয়া। রুট করলে ফোন তোমাকে সুপারইউজার (admin) ক্ষমতা দেয় — "
    "ফোনের ভেতরের সব দরজা খুলে যায়, যা আগে বন্ধ ছিল সব করা যায়।\n\n"
    "১. <b>অপ্রয়োজনীয় অ্যাপ মোছা:</b> কোম্পানির দেওয়া যেসব অ্যাপ মুছতে দেয় না, সেগুলো (bloatware) মুছে ফোন হালকা করা যায়, জায়গা খালি হয়।\n"
    "২. <b>সব জায়গায় বিজ্ঞাপন বন্ধ:</b> অ্যাপ, গেম আর ব্রাউজার — সবখান থেকে সিস্টেম লেভেলে বিজ্ঞাপন আটকানো যায়।\n"
    "৩. <b>পুরো ব্যাকআপ:</b> সব অ্যাপের ডাটাসহ পুরো ব্যাকআপ নেওয়া যায়। ফোন বদলালেও গেমের লেভেল, চ্যাট, সেটিংস সব আগের মতো ফিরে পাওয়া যায়।\n"
    "৪. <b>নতুন Android পুরনো ফোনে:</b> কাস্টম রম (LineageOS, PixelOS) দিয়ে কোম্পানি আপডেট বন্ধ করে দিলেও পুরনো ফোনে নতুন Android চালানো যায়।\n"
    "৫. <b>ব্যাটারি বেশি চলে:</b> CPU-র গতি নিজের মতো সাজিয়ে, অপ্রয়োজনীয় প্রসেস বন্ধ করে ব্যাটারি অনেক বেশি চালানো যায়।\n"
    "৬. <b>ফোন দ্রুত হয়:</b> কার্নেল আর CPU টিউন করে ল্যাগ কমিয়ে ফোন আগের চেয়ে দ্রুত করা যায়।\n"
    "৭. <b>কাস্টম কার্নেল:</b> নিজের পছন্দের কার্নেল বসিয়ে গতি, ব্যাটারি আর গেমের পারফরম্যান্স নিজের মতো সাজানো যায়।\n"
    "৮. <b>সবকিছু নিজের মতো সাজানো:</b> ফন্ট, থিম, আইকন, স্ট্যাটাস বার, বুট অ্যানিমেশন — ফোনের চেহারা পুরো বদলে ফেলা যায়।\n"
    "৯. <b>সাউন্ড ভালো হয়:</b> ViPER4Android-এর মতো টুল দিয়ে সাউন্ড অনেক ভালো করা যায় — বেজ আর ক্লিয়ারিটি নিজের মতো।\n"
    "১০. <b>অটোমেশন:</b> Tasker-এর পুরো ক্ষমতা খোলে — সময়, জায়গা বা ব্যাটারি দেখে ফোন নিজে নিজে কাজ করে।\n"
    "১১. <b>WiFi পাসওয়ার্ড দেখা:</b> আগে যুক্ত হওয়া WiFi-র পাসওয়ার্ড দেখা যায়।\n"
    "১২. <b>অ্যাপের অনুমতি নিজের হাতে:</b> কোন অ্যাপ কী দেখবে — লোকেশন, কন্ট্যাক্ট, ইন্টারনেট — একটা একটা করে নিয়ন্ত্রণ করা যায়।\n"
    "১৩. <b>ইন্টারনেট নিয়ন্ত্রণ:</b> ফায়ারওয়াল দিয়ে কোন অ্যাপ ইন্টারনেট ব্যবহার করবে আর কোনটা করবে না, সেটা ঠিক করা যায়।\n"
    "১৪. <b>জায়গা বাড়ানো:</b> অ্যাপ মেমোরি কার্ডে সরিয়ে ফোনের ভেতরের জায়গা খালি করা যায়।\n"
    "১৫. <b>গেমের সুবিধা:</b> গেমের সেভ ব্যাকআপ নেওয়া যায়, FPS বাড়ানো যায় আর গেমের সেটিংস নিজের মতো করা যায়।\n"
    "১৬. <b>লুকানো ফিচার খোলা:</b> কল রেকর্ডিং, বাড়তি ক্যামেরা সেটিংস — ফোনে লুকিয়ে থাকা সুবিধাগুলো চালু করা যায়।\n"
    "১৭. <b>Magisk মডিউল:</b> সিস্টেম না বদলে ছোট ছোট মডিউল দিয়ে একটার পর একটা বাড়তি সুবিধা যোগ করা যায়।\n"
    "১৮. <b>স্ক্রিন রেকর্ডিং:</b> ফোনের ভেতরের সাউন্ডসহ স্ক্রিন ভিডিও করা যায়।\n"
    "১৯. <b>বোতাম আর শর্টকাট:</b> ফোনের বোতামে নতুন কাজ বসানো যায়, নিজের মতো শর্টকাট বানানো যায়।\n"
    "২০. <b>সিস্টেম ফাইল দেখা:</b> ফোনের ভেতরের সব ফাইল আর সেটিংস দেখা আর নিজের মতো বদলানো যায়।\n\n"
    "ফোনের মডেল লিখে পাঠাও — আমি বলে দেবো ওই ফোনে রুট কীভাবে করবে।"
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
    "⚠️ ফ্ল্যাশের আগে ফাইলের নাম আর ফোনের মডেল মিলিয়ে নিও — ভুল ফাইলে ফোন বন্ধ হয়ে যেতে পারে।\n\n"
    "Samsung-এ fastboot চলে না — Samsung-এ Odin ব্যবহার করতে হয়।"
)

TWRP_TEXT = (
    "📦 <b>TWRP / কাস্টম রম</b>\n\n"
    "TWRP মানে ফোনের রিকভারি বদলে একটা শক্তিশালী রিকভারি বসানো — "
    "সেটা দিয়ে কাস্টম রম, রুট, ব্যাকআপ সব করা যায়।\n\n"
    "🔍 নিজের ফোনের TWRP খুঁজতে: " + TWRP_URL + "\n"
    "সেখানে ফোনের মডেল লিখে খুঁজলেই পাবে — না থাকলে ওই ফোনে অফিসিয়াল TWRP নেই।\n\n"
    "🌍 <b>ডাউনলোডের সময় Primary (America) / Primary (Europe) কী?</b>\n"
    "দুটোতেই একই TWRP ফাইল — শুধু ফাইলটা কোন দেশের সার্ভারে রাখা আছে সেটা আলাদা।\n"
    "যেটা কাছে, সেটা থেকে নামালে দ্রুত নামে। বাংলাদেশ থেকে সাধারণত <b>Primary (Europe)</b> দ্রুত হয়।\n"
    "ভুল ফাইল নয় — দুটোর যেকোনো একটা থেকে নামালেই হবে।\n\n"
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

def build_guide(phone: str | None, year: int | None = None) -> str:
    """ফলোয়ারদের জন্য ধাপে ধাপে রুট গাইড — যে ফোনের নাম লেখা হয়েছে, তার আনলক নিয়মসহ।
    প্রতিটা ধাপে কী করবে, ফোনে কী দেখবে, আর ধাপটা হয়েছে কি না বুঝবে কীভাবে —
    সব লেখা থাকে, যাতে একটা ধাপ শেষ করে পরেরটায় যাওয়া যায়।"""
    head = "🪜 <b>ধাপে ধাপে রুট — প্রথম থেকে সাকসেস পর্যন্ত</b>\n\n"
    head += "মোট ৮ ধাপ। একটা ধাপ শেষ করে পরেরটায় যাও। প্রতিটা ধাপের শেষে লেখা আছে ধাপটা হয়েছে কি না বুঝবে কীভাবে।\n\n"
    if phone:
        head += f"📱 ফোন: <b>{phone}</b>\n\n"
    brand = detect_brand(phone) if phone else None
    if phone and ("huawei" in phone.lower() or "honor" in phone.lower()):
        # Huawei/Honor-এ বুটলোডার খোলা যায় না — ৮ ধাপের গাইড দেখিয়ে লাভ নেই,
        # ধাপগুলো করা যাবে না। সোজা কারণটা লিখে TWRP/XDA পেজের লিংক দাও।
        return (
            head
            + "⚠️ <b>এই ফোনে অফিসিয়াল পথে রুট হয় না।</b>\n"
            "Huawei ২০১৮-র পর অফিসিয়াল বুটলোডার আনলক বন্ধ করে দিয়েছে। তবে "
            "কিছু পুরনো Kirin ফোনে (EMUI 9 পর্যন্ত — যেমন P30, P20 lite) "
            "testpoint পদ্ধতিতে (PotatoNV) বুটলোডার খোলা যায়: ফোনের পেছন খুলে "
            "মাদারবোর্ডের testpoint শর্ট করতে হয়, তারপর Magisk দিয়ে রুট হয়। "
            "EMUI 10 বা তার পরের ফোনে এই পদ্ধতিও চলে না। নিচের লিংকে ওই ফোনের "
            "XDA পেজে আসল ধাপগুলো দেখো — মডেল আর EMUI ভার্সন মিলিয়ে নিও।\n\n"
            + model_pages_link(phone)
        )
    unlock_step = (
        brand[0] if brand else
        "Developer options-এ OEM unlocking চালু করে কম্পিউটারে লেখো: "
        "<code>fastboot flashing unlock</code> — ফোনে Yes চাপো।"
    )
    if year and year < 2013:
        # ২০১৩-এর আগের Samsung-এ Knox ছিলই না
        unlock_step = unlock_step.replace(", Knox ট্রিপ হবে (ওয়ারেন্টি যাবে)", "")
    # Samsung-এ fastboot চলে না — সব Samsung-এ Odin + AP ফাইলের নিয়ম (মডেল ধরে ধরে নয়)
    is_samsung = bool(
        (brand is not None and "samsung" in brand[1])
        or (phone and "samsung" in phone.lower())
    )
    if is_samsung:
        step5 = (
            "ধাপ ৫ — <b>TWRP নামাও</b>\n"
            "এখানে যাও: " + TWRP_URL + " — তোমার ফোনের মডেল লিখে খুঁজে ফাইল নামাও। "
            "Samsung-এর জন্য <b>.tar</b> ফাইল নামাও (Odin দিয়ে বসাতে হয়)। "
            "Primary (Europe) থেকে নামালে বাংলাদেশ থেকে দ্রুত নামে।\n"
            + model_pages_link(phone)
            + "✅ হয়েছে বুঝবে: Downloads-এ twrp নামের .tar ফাইলটা আছে।\n\n"
        )
        step6 = (
            "ধাপ ৬ — <b>TWRP বসাও (Odin দিয়ে)</b>\n"
            "ফোন বন্ধ করে Download Mode-এ যাও (পুরনো ফোনে Volume Down + Home + Power একসাথে চেপে ধরো; "
            "নতুন ফোনে কেবল লাগিয়ে Volume Up + Volume Down ধরো)। কম্পিউটারে Odin খুলে AP ঘরে TWRP-র "
            ".tar ফাইলটা বসিয়ে Start চাপো। Odin-এ Auto Reboot বন্ধ রাখো — ফ্ল্যাশ শেষে সাথে সাথে "
            "Volume Up + Home + Power ধরে TWRP-তে ঢোকো, নাহলে আসল রিকভারি TWRP মুছে দেবে।\n"
            "✅ হয়েছে বুঝবে: ফোনের স্ক্রিনে TWRP-র মেনু — Install, Wipe, Backup লেখা দেখা যাচ্ছে।\n\n"
        )
        step7 = (
            "ধাপ ৭ — <b>Magisk দিয়ে রুট (Odin দিয়ে)</b>\n"
            "Magisk অ্যাপ নামাও (" + MAGISK_URL + " — শুধু অ্যাপের লিংক, এখানে কোনো ফার্মওয়্যার নেই)। "
            "অ্যাপ খুলে Install চাপো, তারপর \"Select and Patch a File\" চাপো, তারপর তোমার ফোনের AP ফাইলটা "
            "(ফার্মওয়্যারের AP_xxx.tar) বেছে নাও। অ্যাপটা ওই ফাইলের ভেতরে রুটের সুবিধা ঢুকিয়ে নতুন AP ফাইল "
            "(magisk_patched.tar) বানিয়ে Downloads-এ রাখবে। ওই নতুন AP ফাইলটা Odin-এর AP ঘরে বসিয়ে Start "
            "চাপো — Samsung-এ fastboot চলে না, Odin দিয়েই বসাতে হয়।\n"
            "✅ হয়েছে বুঝবে: Downloads-এ magisk_patched নামের নতুন AP ফাইলটা আছে।\n\n"
        )
    else:
        step5 = (
            "ধাপ ৫ — <b>TWRP নামাও</b>\n"
            "এখানে যাও: " + TWRP_URL + " — তোমার ফোনের মডেল লিখে খুঁজে ফাইল নামাও। দুই রকম ফাইল থাকে: <b>.img</b> আর <b>installer .zip</b>। প্রথমে .img দিয়ে TWRP চালাতে হয়, তারপর installer .zip দিয়ে TWRP স্থায়ীভাবে বসাতে হয়। Primary (Europe) থেকে নামালে বাংলাদেশ থেকে দ্রুত নামে।\n"
            + model_pages_link(phone)
            + "✅ হয়েছে বুঝবে: Downloads-এ twrp নামের ফাইলটা আছে।\n\n"
        )
        step6 = (
            "ধাপ ৬ — <b>TWRP চালাও</b>\n"
            "ফোন বন্ধ করে Fastboot Mode-এ যাও (বেশিরভাগ ফোনে Volume Down + Power একসাথে চেপে ধরো — Samsung হলে কেবল লাগিয়ে Volume Up + Volume Down ধরো)। কম্পিউটারে লেখো: <code>fastboot boot twrp.img</code> — ফোনে TWRP-র লোগো আসবে, তারপর TWRP-র মেনু খুলবে। ওখানে Install চেপে installer .zip ফাইলটা বেছে নাও — এতে TWRP স্থায়ী হবে।\n"
            "✅ হয়েছে বুঝবে: ফোনের স্ক্রিনে TWRP-র মেনু — Install, Wipe, Backup লেখা দেখা যাচ্ছে।\n\n"
        )
        step7 = (
            "ধাপ ৭ — <b>Magisk দিয়ে রুট</b>\n"
            "Magisk অ্যাপ নামাও (" + MAGISK_URL + " — শুধু অ্যাপের লিংক, এখানে কোনো ফার্মওয়্যার নেই)। অ্যাপ খুলে Install চাপো, তারপর \"Select and Patch a File\" চাপো, তারপর তোমার ফোনের boot.img ফাইলটা বেছে নাও। অ্যাপটা ফাইলের ভেতরে রুটের সুবিধা ঢুকিয়ে নতুন ফাইল (magisk_patched.img) বানিয়ে Downloads-এ রাখবে। ওই নতুন ফাইলটা fastboot দিয়ে ফোনে বসাও: <code>fastboot flash boot magisk_patched.img</code> (Samsung হলে AP ফাইল দিয়ে একই কাজ করতে হয়)। TWRP না থাকলে এই boot.img পদ্ধতিতেই রুট হয়।\n"
            "✅ হয়েছে বুঝবে: Downloads-এ magisk_patched.img ফাইলটা আছে।\n\n"
        )
    return (
        head
        + "ধাপ ১ — <b>ব্যাকআপ নাও</b>\n"
        "ছবি, নম্বর, চ্যাট — সব Google Drive বা কম্পিউটারে কপি করে রাখো। সামনের একটা ধাপে ফোনের সব ডাটা মুছে যাবে।\n"
        "✅ হয়েছে বুঝবে: তোমার ছবিগুলো Drive-এ দেখা যাচ্ছে।\n\n"
        + "ধাপ ২ — <b>চার্জ আর জিনিস রেডি রাখো</b>\n"
        "ফোনে ৫০%-এর বেশি চার্জ রাখো। পাশে রাখো: কম্পিউটার, USB কেবল, ইন্টারনেট।\n"
        "✅ হয়েছে বুঝবে: চার্জ ৫০%-এর বেশি, কেবল হাতের কাছে।\n\n"
        + "ধাপ ৩ — <b>Developer options চালু করো</b>\n"
        "Settings → About phone → Build number — এখানে ৭ বার চাপ দাও। স্ক্রিনে \"You are now a developer\" লেখা আসবে। তারপর পেছনে গিয়ে Settings → Developer options খোলো। ভেতরে OEM unlocking আর USB debugging — দুটোই চালু করো।\n"
        "✅ হয়েছে বুঝবে: Settings-এ \"Developer options\" লেখা দেখা যাচ্ছে, আর ভেতরে দুটো সুইচই চালু।\n\n"
        + f"ধাপ ৪ — <b>বুটলোডার খোলো</b>\n{unlock_step}\n"
        "নিয়ম মেনে Yes / Unlock চাপো। ফোন নিজে রিস্টার্ট হয়ে সব ডাটা মুছে নতুন করে সেটআপ চাইবে।\n"
        "✅ হয়েছে বুঝবে: ফোন নতুনের মতো সেটআপ চাইছে — মানে বুটলোডার খুলে গেছে।\n\n"
        + step5 + step6 + step7
        + "ধাপ ৮ — <b>সাকসেস চেক</b>\n"
        "ফোন চালু করে Magisk অ্যাপ খোলো। উপরে Installed লেখা আর সবুজ টিক দেখালে রুট হয়ে গেছে — সাকসেস! ✅\n\n"
        + "আটকে গেলে কোন ধাপে আটকেছ সেটা লিখে আবার জিজ্ঞেস করো।"
    )


SECTIONS = {
    "unlock": UNLOCK_TEXT,
    "root": ROOT_TEXT,
    "kernel": KERNEL_TEXT,
    "fastboot": FASTBOOT_TEXT,
    "twrp": TWRP_TEXT,
    "whyroot": WHYROOT_TEXT,
    "warn": WARN_TEXT,
}


# ---------- হ্যান্ডলার ----------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "🔧 <b>ফোন টুল বট — রুট / বুটলোডার / কার্নেল</b>\n\n"
        "২০০২ সালের পুরনো ফোন থেকে আজকের নতুন ফোন — যেকোনো মডেলের নাম লিখে পাঠাও।\n"
        "যেমন <b>Nokia 3310</b>, <b>Realme 2</b> বা <b>Samsung M33</b>।\n"
        "আমি বলে দেবো ওই ফোনের আসল তথ্য — রিলিজ, চিপ, RAM, ব্যাটারি — আর "
        "বুটলোডার খোলা যায় কিনা, রুট কীভাবে করবে, কার্নেল সোর্স কোথায়।\n"
        "🪜 <b>ধাপে ধাপে রুট</b> বোতামে ওই ফোনের পুরো প্রসেস ধাপে ধাপে পাবে — প্রথম থেকে সাকসেস পর্যন্ত।\n\n"
        "নিচের বোতাম থেকেও বিষয় বেছে নিতে পারো।"
    )
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=main_menu())


# স্ল্যাশ (/) দিলে নিচ থেকে যে কমান্ডগুলো ভেসে উঠবে — BotFather-এর
# /mybots, /newbot-এর মতো। প্রতিটা কমান্ডের উত্তর বোতামের মতোই।
BOT_COMMANDS = [
    ("start", "বট শুরু করো"),
    ("unlock", "বুটলোডার খোলা"),
    ("root", "রুট করা"),
    ("kernel", "কার্নেল সোর্স"),
    ("fastboot", "Fastboot কমান্ড"),
    ("twrp", "TWRP / কাস্টম রম"),
    ("whyroot", "কেন রুট করবেন"),
    ("guide", "ধাপে ধাপে রুট"),
    ("warn", "সতর্কতা"),
    ("help", "সাহায্য"),
]


async def set_bot_commands(app):
    """বট চালু হলে Telegram-কে কমান্ডের তালিকা জানিয়ে দাও — ফলোয়ার
    স্ল্যাশ (/) চাপলেই নিচ থেকে এগুলো ভেসে উঠবে।"""
    await app.bot.set_my_commands(
        [BotCommand(cmd, desc) for cmd, desc in BOT_COMMANDS]
    )


async def cmd_section(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """স্ল্যাশ কমান্ডের উত্তর — বোতাম চাপলে যা আসে, কমান্ডেও তাই।"""
    cmd = (update.message.text or "").lstrip("/").split()[0].lower()
    if cmd == "help":
        await start(update, context)
        return
    if cmd == "guide":
        text = build_guide(
            context.user_data.get("last_phone"),
            context.user_data.get("last_phone_year"),
        )
    else:
        text = SECTIONS.get(cmd, "বেছে নাও।")
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=main_menu())


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "guide":
        # গাইডটা ফোনভেদে বদলায় — শেষ যে মডেলটা লেখা হয়েছে, তার নিয়মসহ দেখাও
        text = build_guide(
            context.user_data.get("last_phone"),
            context.user_data.get("last_phone_year"),
        )
    else:
        text = SECTIONS.get(q.data, "বেছে নাও।")
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=main_menu())


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = (update.message.text or "").strip()
    if not msg:
        return
    context.user_data["last_phone"] = msg
    p = find_phone(msg)
    if p:
        await update.message.reply_text(
            phone_card(p), parse_mode="HTML", reply_markup=main_menu()
        )
        return
    # জানা তালিকায় নেই — Wikipedia + ব্র্যান্ড নিয়ম দিয়ে খুঁজে উত্তর দাও
    reply = live_phone_reply(msg)
    ym = re.search(r"📅 রিলিজ: (\d{4}) সাল", reply)
    if ym:
        context.user_data["last_phone_year"] = int(ym.group(1))
    else:
        ym2 = re.search(r"\b(19|20)\d\d\b", reply)
        context.user_data["last_phone_year"] = int(ym2.group(0)) if ym2 else None
    await update.message.reply_text(
        reply, parse_mode="HTML", reply_markup=main_menu()
    )


def main():
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN environment variable নেই — Railway-তে বসাতে হবে।")
    app = (
        Application.builder().token(BOT_TOKEN).post_init(set_bot_commands).build()
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        CommandHandler(
            ["unlock", "root", "kernel", "fastboot", "twrp", "whyroot", "guide", "warn", "help"],
            cmd_section,
        )
    )
    app.add_handler(CallbackQueryHandler(on_button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    logger.info("🤖 ফোন টুল বট চালু হয়েছে!")
    app.run_polling()


if __name__ == "__main__":
    main()

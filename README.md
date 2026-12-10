# Phone Tools Bot — রুট / বুটলোডার / কার্নেল টুল

Telegram বট: ফোনের মডেল লিখলে বলে দেয় বুটলোডার খোলা যায় কিনা,
রুট কীভাবে করবে, কার্নেল সোর্স কোথায়, Fastboot কমান্ড আর TWRP/কাস্টম রম তথ্য।

## চালানো

- Python 3.11+
- `pip install -r requirements.txt`
- `BOT_TOKEN` environment variable-এ বটের টোকেন বসাও (BotFather থেকে নেওয়া)
- `python bot.py`

## হোস্টিং

Railway Free-তে চলে (আগের ডাউনলোডার বটের মতোই)।
GitHub থেকে auto-deploy; `BOT_TOKEN` Railway-র Variables-এ বসাতে হয়।

## সত্যি কথা

বট নিজে ফোন রুট করতে বা বুটলোডার খুলতে পারে না — শুধু ঠিক পথ, কমান্ড আর লিংক দেয়।
বুটলোডার খুললে ফোনের সব ডাটা মুছে যায়, ওয়ারেন্টি যেতে পারে — বট প্রতিবার সেটা মনে করিয়ে দেয়।

## জানা ফোনের তালিকা

- Realme 2 (RMX1805) — Snapdragon 450, kernel 4.9.112, Deep Testing দিয়ে আনলক, TWRP + CherishOS/HavocOS
- Samsung Galaxy M33 5G (SM-M336BU) — Exynos 1280, Download Mode দিয়ে আনলক, Magisk AP প্যাচ পদ্ধতি

অজানা মডেল লিখলে সাধারণ নিয়ম + GitHub সার্চ লিংক দেয়।

import os
import json
import time
import requests
import schedule

STEAM_ID = os.getenv("STEAM_ID")
DISCORD_WEBHOOK = os.getenv("DISCORD_WEBHOOK")

DATA_FILE = "cache.json"

def send_discord(message):
    requests.post(
        DISCORD_WEBHOOK,
        json={"content": message}
    )

def load_cache():
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_cache(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)

def get_wishlist():
    url = f"https://store.steampowered.com/wishlist/profiles/{STEAM_ID}/wishlistdata/"
    r = requests.get(url, timeout=30)

    if r.status_code != 200:
        return {}

    return r.json()

def check_wishlist():
    cache = load_cache()

    try:
        wishlist = get_wishlist()

        for appid, game in wishlist.items():

            title = game.get("name", "Jeu inconnu")

            current_price = game.get("subs", [{}])[0].get("price", 0)

            previous_price = cache.get(appid, {}).get("price")

            if previous_price is not None and current_price < previous_price:
                send_discord(
                    f"🔥 Promotion détectée : **{title}**"
                )

            release = game.get("release_string", "")

            if (
                "released" not in cache.get(appid, {})
                and release
            ):
                send_discord(
                    f"🚀 Sortie détectée : **{title}** ({release})"
                )

            cache[appid] = {
                "price": current_price,
                "released": True
            }

        save_cache(cache)

    except Exception as e:
        print(e)

def get_news(appid):

    url = (
        f"https://api.steampowered.com/"
        f"ISteamNews/GetNewsForApp/v2/"
        f"?appid={appid}&count=3&maxlength=300"
    )

    try:
        r = requests.get(url, timeout=30).json()

        return r["appnews"]["newsitems"]

    except:
        return []

def check_news():

    cache = load_cache()

    wishlist = get_wishlist()

    for appid in wishlist.keys():

        news = get_news(appid)

        for item in news:

            gid = item["gid"]

            news_key = f"news_{gid}"

            if news_key not in cache:

                send_discord(
                    f"📢 **{item['title']}**\n"
                    f"https://store.steampowered.com/news/app/{appid}"
                )

                cache[news_key] = True

    save_cache(cache)

schedule.every(6).hours.do(check_wishlist)
schedule.every(6).hours.do(check_news)

check_wishlist()
check_news()

while True:
    schedule.run_pending()
    time.sleep(60)

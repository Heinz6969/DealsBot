import discord
import asyncio
import requests
from bs4 import BeautifulSoup
import time
import os

DISCORD_TOKEN = os.environ.get("DISCORD_TOKEN")
CHANNEL_ID = int(os.environ.get("CHANNEL_ID"))

KEYWORDS = [
    "nintendo 3ds",
    "nintendo 3ds xl",
    "nintendo 2ds",
    "pokemon heartgold",
    "pokemon soulsilver",
    "pokemon platino",
]

PREZZO_MAX = 80
INTERVALLO = 300

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)
offerte_viste = set()

def cerca_vinted(keyword):
    risultati = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "it-IT,it;q=0.9",
    }
    url = f"https://www.vinted.it/catalog?search_text={keyword.replace(' ', '+')}&price_to={PREZZO_MAX}&order=newest_first"
    try:
        r = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        items = soup.select("[data-testid='regular-item-box']")
        for item in items[:5]:
            try:
                titolo = item.select_one("[data-testid='description-title']").text.strip()
                prezzo_text = item.select_one("[data-testid='price-text']").text.strip()
                prezzo = float(prezzo_text.replace("€","").replace(",",".").strip())
                link_tag = item.select_one("a")
                link = "https://www.vinted.it" + link_tag["href"]
                item_id = "vinted_" + link
                if item_id not in offerte_viste and prezzo <= PREZZO_MAX:
                    risultati.append({"titolo": titolo, "prezzo": prezzo, "link": link, "id": item_id, "fonte": "Vinted"})
            except:
                continue
    except Exception as e:
        print(f"Errore Vinted: {e}")
    return risultati

async def monitor_offerte():
    await client.wait_until_ready()
    canale = client.get_channel(CHANNEL_ID)
    print(f"✅ Bot avviato! Canale: {canale}")

    # Messaggio di test immediato
    await canale.send("🤖 **DealsBot attivo!** Inizia il monitoraggio offerte...")

    while not client.is_closed():
        tutte_offerte = []
        for keyword in KEYWORDS:
            tutte_offerte += cerca_vinted(keyword)
            await asyncio.sleep(2)

        nuove = 0
        for offerta in tutte_offerte:
            if offerta["id"] not in offerte_viste:
                offerte_viste.add(offerta["id"])
                nuove += 1
                messaggio = (
                    f"🎮 **NUOVA OFFERTA - {offerta['fonte']}**\n"
                    f"**{offerta['titolo']}**\n"
                    f"💶 Prezzo: **{offerta['prezzo']:.2f}€**\n"
                    f"🔗 {offerta['link']}"
                )
                await canale.send(messaggio)

        print(f"[{time.strftime('%H:%M:%S')}] Trovate {nuove} nuove offerte. Prossimo controllo tra {INTERVALLO//60} minuti.")
        await asyncio.sleep(INTERVALLO)

@client.event
async def on_ready():
    print(f"Bot connesso come {client.user}")
    print(f"Canali disponibili:")
    for guild in client.guilds:
        print(f"Server: {guild.name}")
        for channel in guild.channels:
            print(f"  - {channel.name}: {channel.id}")
    client.loop.create_task(monitor_offerte())

client.run(DISCORD_TOKEN)

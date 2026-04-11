import discord
import asyncio
import requests
import time
import os

DISCORD_TOKEN = os.environ.get("DISCORD_TOKEN", "")
CHANNEL_ID = 1492178227060281595
EBAY_APP_ID = os.environ.get("EBAY_APP_ID", "")

KEYWORDS = [
    "nintendo 3ds", "nintendo 3ds xl", "nintendo 2ds",
    "new nintendo 3ds", "nintendo ds lite", "nintendo dsi",
    "pokemon heartgold", "pokemon soulsilver", "pokemon platino",
    "pokemon diamante", "pokemon perla",
]

PREZZO_MAX = 100
INTERVALLO = 180

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)
offerte_viste = set()

def cerca_ebay(keyword):
    risultati = []
    if not EBAY_APP_ID:
        return risultati
    url = (
        "https://svcs.ebay.com/services/search/FindingService/v1"
        "?OPERATION-NAME=findItemsByKeywords"
        "&SERVICE-VERSION=1.0.0"
        "&SECURITY-APPNAME=" + EBAY_APP_ID +
        "&RESPONSE-DATA-FORMAT=JSON"
        "&keywords=" + keyword.replace(" ", "+") +
        "&paginationInput.entriesPerPage=10"
        "&itemFilter(0).name=MaxPrice&itemFilter(0).value=" + str(PREZZO_MAX) +
        "&itemFilter(1).name=Currency&itemFilter(1).value=EUR"
        "&sortOrder=StartTimeNewest"
    )
    try:
        r = requests.get(url, timeout=15)
        data = r.json()
        items = (
            data.get("findItemsByKeywordsResponse", [{}])[0]
            .get("searchResult", [{}])[0]
            .get("item", [])
        )
        for item in items:
            try:
                titolo = item["title"][0]
                prezzo = float(item["sellingStatus"][0]["currentPrice"][0]["__value__"])
                link = item["viewItemURL"][0]
                item_id = "ebay_" + item["itemId"][0]
                immagine = item.get("galleryURL", [None])[0]
                condizione_raw = item.get("condition", [{}])
                condizione = condizione_raw[0].get("conditionDisplayName", ["Non specificata"])[0] if condizione_raw else "Non specificata"
                if item_id not in offerte_viste and prezzo <= PREZZO_MAX:
                    risultati.append({
                        "titolo": titolo,
                        "prezzo": prezzo,
                        "link": link,
                        "id": item_id,
                        "immagine": immagine,
                        "condizione": condizione,
                    })
            except:
                continue
    except Exception as e:
        print(f"Errore eBay: {e}")
    return risultati

async def manda_notifica(canale, offerta):
    embed = discord.Embed(
        title=offerta["titolo"][:200],
        url=offerta["link"],
        color=0xe53238
    )
    embed.add_field(name="Prezzo", value=f"{offerta['prezzo']:.2f}€", inline=True)
    embed.add_field(name="Condizione", value=offerta["condizione"], inline=True)
    embed.add_field(name="Link", value=offerta["link"], inline=False)
    if offerta["immagine"]:
        embed.set_image(url=offerta["immagine"])
    embed.set_footer(text=f"DealsBot - {time.strftime('%d/%m/%Y %H:%M')}")
    await canale.send(embed=embed)

async def monitor():
    await client.wait_until_ready()
    canale = client.get_channel(CHANNEL_ID)
    await canale.send("✅ Bot attivo! Cerco Nintendo e Pokemon sotto 100 euro...")
    test = cerca_ebay("nintendo 3ds")
    await canale.send(f"Test eBay: trovati {len(test)} risultati")
    while not client.is_closed():
        tutte = []
        for keyword in KEYWORDS:
            tutte += cerca_ebay(keyword)
            await asyncio.sleep(1)
        nuove = 0
        for offerta in tutte:
            if offerta["id"] not in offerte_viste:
                offerte_viste.add(offerta["id"])
                nuove += 1
                await manda_notifica(canale, offerta)
                await asyncio.sleep(1)
        print(f"[{time.strftime('%H:%M:%S')}] {nuove} nuove offerte trovate.")
        await asyncio.sleep(INTERVALLO)

@client.event
async def on_ready():
    print(f"Connesso come {client.user}")
    client.loop.create_task(monitor())

client.run(DISCORD_TOKEN)

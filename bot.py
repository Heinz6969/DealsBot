import discord
import asyncio
import requests
from bs4 import BeautifulSoup
import time
import os

DISCORD_TOKEN = os.environ.get("DISCORD_TOKEN", "")
CHANNEL_ID = int(os.environ.get("CHANNEL_ID", "0"))
EBAY_APP_ID = os.environ.get("EBAY_APP_ID", "")

KEYWORDS = [
    "nintendo 3ds xl",
    "nintendo 3ds",
    "nintendo 2ds xl",
    "nintendo 2ds",
    "new nintendo 3ds",
    "new nintendo 3ds xl",
    "nintendo ds lite",
    "nintendo dsi",
    "nintendo dsi xl",
    "nintendo switch lite",
    "pokemon heartgold",
    "pokemon soulsilver",
    "pokemon platino",
    "pokemon diamante",
    "pokemon perla",
    "pokemon nero",
    "pokemon bianco",
    "pokemon x",
    "pokemon y",
    "pokemon sole",
    "pokemon luna",
    "pokemon rubino omega",
    "pokemon zaffiro alpha",
]

PAROLE_VALIDE = [
    "nintendo", "3ds", "2ds", "dsi", "ds lite",
    "pokemon", "pokémon", "switch lite"
]

SOLO_ACCESSORIO = [
    "solo custodia", "solo cover", "solo cavo", "solo caricatore",
    "solo pellicola", "solo scatola", "scatola vuota", "solo manuale"
]

PREZZO_MAX = 100
INTERVALLO = 180

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)
offerte_viste = set()

def e_offerta_valida(titolo):
    titolo_lower = titolo.lower()
    for parola in SOLO_ACCESSORIO:
        if parola in titolo_lower:
            return False
    for parola in PAROLE_VALIDE:
        if parola in titolo_lower:
            return True
    return False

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
        for item in items[:8]:
            try:
                titolo = item.select_one("[data-testid='description-title']").text.strip()
                if not e_offerta_valida(titolo):
                    continue
                prezzo_text = item.select_one("[data-testid='price-text']").text.strip()
                prezzo = float(prezzo_text.replace("€","").replace(",",".").strip())
                link_tag = item.select_one("a")
                link = "https://www.vinted.it" + link_tag["href"]
                img_tag = item.select_one("img")
                immagine = img_tag["src"] if img_tag and "src" in img_tag.attrs else None
                condizione_tag = item.select_one("[data-testid='item-condition']")
                condizione = condizione_tag.text.strip() if condizione_tag else "Non specificata"
                item_id = "vinted_" + link
                if item_id not in offerte_viste and prezzo <= PREZZO_MAX:
                    risultati.append({
                        "titolo": titolo,
                        "prezzo": prezzo,
                        "link": link,
                        "id": item_id,
                        "fonte": "Vinted",
                        "colore": 0x00b140,
                        "immagine": immagine,
                        "condizione": condizione,
                        "descrizione": ""
                    })
            except:
                continue
    except Exception as e:
        print(f"Errore Vinted: {e}")
    return risultati

def cerca_subito(keyword):
    risultati = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    }
    url = f"https://www.subito.it/annunci-italia/vendita/videogiochi/?q={keyword.replace(' ', '+')}&shp=true"
    try:
        r = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        items = soup.select("div[class*='item-card']")
        for item in items[:8]:
            try:
                titolo_tag = item.select_one("h2")
                if not titolo_tag:
                    continue
                titolo = titolo_tag.text.strip()
                if not e_offerta_valida(titolo):
                    continue
                prezzo_tag = item.select_one("[class*='price']")
                if not prezzo_tag:
                    continue
                prezzo_text = prezzo_tag.text.strip().replace("€","").replace(".","").replace(",",".").strip()
                prezzo = float(''.join(filter(lambda x: x.isdigit() or x == '.', prezzo_text)))
                link_tag = item.select_one("a")
                link = link_tag["href"] if link_tag else ""
                if not link.startswith("http"):
                    link = "https://www.subito.it" + link
                img_tag = item.select_one("img")
                immagine = img_tag["src"] if img_tag and "src" in img_tag.attrs else None
                descrizione_tag = item.select_one("[class*='description']")
                descrizione = descrizione_tag.text.strip()[:200] if descrizione_tag else ""
                condizione_tag = item.select_one("[class*='condition']")
                condizione = condizione_tag.text.strip() if condizione_tag else "Non specificata"
                item_id = "subito_" + link
                if item_id not in offerte_viste and prezzo <= PREZZO_MAX and prezzo > 0:
                    risultati.append({
                        "titolo": titolo,
                        "prezzo": prezzo,
                        "link": link,
                        "id": item_id,
                        "fonte": "Subito.it",
                        "colore": 0xff6600,
                        "immagine": immagine,
                        "condizione": condizione,
                        "descrizione": descrizione
                    })
            except:
                continue
    except Exception as e:
        print(f"Errore Subito: {e}")
    return risultati

def cerca_ebay(keyword):
    risultati = []
    if not EBAY_APP_ID:
        return risultati
    url = (
        f"https://svcs.ebay.com/services/search/FindingService/v1"
        f"?OPERATION-NAME=findItemsByKeywords"
        f"&SERVICE-VERSION=1.0.0"
        f"&SECURITY-APPNAME={EBAY_APP_ID}"
        f"&RESPONSE-DATA-FORMAT=JSON"
        f"&keywords={keyword.replace(' ', '+')}"
        f"&paginationInput.entriesPerPage=10"
        f"&itemFilter(0).name=MaxPrice&itemFilter(0).value={PREZZO_MAX}"
        f"&itemFilter(1).name=Currency&itemFilter(1).value=EUR"
        f"&itemFilter(2).name=ListingCountry&itemFilter(2).value=IT"
        f"&sortOrder=StartTimeNewest"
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
                if not e_offerta_valida(titolo):
                    continue
                prezzo = float(item["sellingStatus"][0]["currentPrice"][0]["__value__"])
                link = item["viewItemURL"][0]
                item_id = "ebay_" + item["itemId"][0]
                condizione_list = item.get("condition", [{}])
                condizione = condizione_list[0].get("conditionDisplayName", ["Non specificata"])[0] if condizione_list else "Non specificata"
                immagine = item.get("galleryURL", [None])[0]
                if item_id not in offerte_viste and prezzo <= PREZZO_MAX:
                    risultati.append({
                        "titolo": titolo,
                        "prezzo": prezzo,
                        "link": link,
                        "id": item_id,
                        "fonte": "eBay",
                        "colore": 0xe53238,
                        "immagine": immagine,
                        "condizione": condizione,
                        "descrizione": ""
                    })
            except:
                continue
    except Exception as e:
        print(f"Errore eBay: {e}")
    return risultati

async def manda_notifica(canale, offerta):
    embed = discord.Embed(
        title=f"🎮 {offerta['titolo'][:200]}",
        url=offerta["link"],
        color=offerta["colore"]
    )
    embed.add_field(name="💶 Prezzo", value=f"**{offerta['prezzo']:.2f}€**", inline=True)
    embed.add_field(name="🛒 Sito", value=f"**{offerta['fonte']}**", inline=True)
    embed.add_field(name="📦 Condizione", value=offerta["condizione"], inline=True)
    if offerta["descrizione"]:
        embed.add_field(name="📝 Descrizione", value=offerta["descrizione"][:1024], inline=False)
    embed.add_field(name="🔗 Link diretto", value=offerta["link"], inline=False)
    if offerta.get("immagine"):
        embed.set_image(url=offerta["immagine"])
    embed.set_footer(text=f"DealsBot • {time.strftime('%d/%m/%Y %H:%M')}")
    await canale.send(embed=embed)

async def monitor():
    await client.wait_until_ready()
    canale = client.get_channel(CHANNEL_ID)
    await canale.send("Bot avviato! Faccio test eBay...")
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

    while not client.is_closed():
        tutte_offerte = []
        for keyword in KEYWORDS:
            tutte_offerte += cerca_vinted(keyword)
            tutte_offerte += cerca_subito(keyword)
            tutte_offerte += cerca_ebay(keyword)
            await asyncio.sleep(2)

        nuove = 0
        for offerta in tutte_offerte:
            if offerta["id"] not in offerte_viste:
                offerte_viste.add(offerta["id"])
                nuove += 1
                await manda_notifica(canale, offerta)
                await asyncio.sleep(1)

        print(f"[{time.strftime('%H:%M:%S')}] {nuove} nuove offerte. Prossimo tra {INTERVALLO//60} min.")
        await asyncio.sleep(INTERVALLO)

@client.event
async def on_ready():
    print(f"Bot connesso come {client.user}")
    client.loop.create_task(monitor_offerte())

client.run(DISCORD_TOKEN)

"""Pure, offline bargain alert scoring for synthetic demo listings."""
from datetime import datetime
from zoneinfo import ZoneInfo

UK = ZoneInfo('Europe/London')
SAMPLES = [
    {'id':'DEMO-001','name':'Sample Charizard ex','listing_price':18.0,'postage':3.0,'fees':2.0,'market_gbp':60.0,'url':'','confidence':'high'},
    {'id':'DEMO-002','name':'Sample Pikachu card','listing_price':12.0,'postage':3.0,'fees':2.0,'market_gbp':30.0,'url':'','confidence':'high'},
    {'id':'DEMO-003','name':'Sample Umbreon card','listing_price':36.0,'postage':3.0,'fees':2.0,'market_gbp':65.0,'url':'','confidence':'high'},
    {'id':'DEMO-004','name':'Sample unidentified bundle','listing_price':10.0,'postage':3.0,'fees':2.0,'market_gbp':80.0,'url':'','confidence':'low'},
    {'id':'DEMO-005','name':'Sample Eevee card','listing_price':16.0,'postage':3.0,'fees':2.0,'market_gbp':22.0,'url':'','confidence':'high'},
]

def evaluate(item):
    cost = round(float(item['listing_price']) + float(item['postage']) + float(item['fees']), 2)
    market = float(item['market_gbp'])
    if market <= 0 or cost < 0: raise ValueError('Invalid price')
    discount = round(100 * (market - cost) / market, 1)
    confidence = item.get('confidence','low')
    # Uncertain identifications must not trigger bargain notifications.
    tier = ('review' if confidence != 'high' else 'instant' if discount >= 50 else 'daily' if discount >= 35 else 'dashboard')
    return {**item,'total':cost,'saving':round(market-cost,2),'discount':discount,'tier':tier}

def classify(items=SAMPLES):
    return [evaluate(x) for x in items]

def instant_candidates(items, sent_ids):
    return [x for x in classify(items) if x['tier']=='instant' and x['id'] not in sent_ids]

def daily_candidates(items, sent_ids):
    return [x for x in classify(items) if x['tier']=='daily' and x['id'] not in sent_ids]

def instant_message(item):
    return (f"🔥 DEMO ONLY: Exceptional Pokémon bargain\n{item['name']}\n"
            f"Asking £{item['listing_price']:.2f} · All-in £{item['total']:.2f}\n"
            f"Illustrative market £{item['market_gbp']:.2f} · {item['discount']:.1f}% below guide\n"
            "SYNTHETIC LISTING. No real Vinted item. Do not purchase based on this message.")

def daily_message(items, now=None):
    now = now or datetime.now(UK)
    lines = [f"💚 DEMO ONLY: Pokémon daily roundup · {now.astimezone(UK):%d %b %Y}",
             'All entries below are synthetic, not real Vinted listings.']
    for x in sorted(items,key=lambda x:-x['discount']):
        lines.append(f"• {x['name']}: £{x['total']:.2f} all-in vs £{x['market_gbp']:.2f} guide ({x['discount']:.1f}% off)")
    if not items: lines.append('No qualifying sample listings.')
    return '\n'.join(lines)

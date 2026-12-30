
import csv, io, re, hmac
from PIL import Image, ImageOps
import pytesseract
from alert_engine import SAMPLES, classify, instant_candidates, daily_candidates, instant_message, daily_message
from urllib.parse import urlparse
import requests
import streamlit as st

st.set_page_config(page_title="Nicki's Pokémon Bargain Hunter", page_icon="🎴")
st.markdown('<div style="background:#263b88;color:white;border-radius:18px;padding:22px"><h1 style="color:white">🎴 Pokémon Bargain Hunter ⚡</h1><p>Nicki’s collecting companion · Version 5.1 (sample alert engine)</p></div>',unsafe_allow_html=True)
st.info('NEW: Upload screenshots, inspect OCR clues and confirm card matches. Bundle estimates are provisional. No automatic Vinted monitoring.')
if 'watchlist' not in st.session_state: st.session_state.watchlist=[]
if 'selected' not in st.session_state: st.session_state.selected=None
if 'bundle' not in st.session_state: st.session_state.bundle=[]
@st.cache_data(ttl=3600)
def search_cards(q):
    r=requests.get('https://api.tcgdex.net/v2/en/cards',params={'name':q},timeout=12);r.raise_for_status()
    data=r.json()
    if not isinstance(data,list): raise ValueError('Unexpected response')
    return [c for c in data if isinstance(c,dict) and c.get('id')]
@st.cache_data(ttl=3600)
def get_card(cid):
    r=requests.get('https://api.tcgdex.net/v2/en/cards/'+cid,timeout=12);r.raise_for_status()
    return r.json()
st.subheader('📸 Photo Checker & 💎 Hidden Gem Investigator')
st.caption('Upload a clear photo of one card, or several screenshots from a bundle. OCR reads visible text; it does not authenticate cards or reliably identify every card in a group photo.')
photos=st.file_uploader('Upload card photos or Vinted screenshots',type=['png','jpg','jpeg','webp'],accept_multiple_files=True,help='Best results: one card per image, front-facing and sharp. For bundles, crop individual cards before uploading.')
if photos:
    if len(photos)>10: st.warning('Only the first 10 images are processed at once.')
    for i,photo in enumerate(photos[:10]):
        with st.expander(f'📷 Image {i+1}: {photo.name}',expanded=(i==0)):
            try:
                img=Image.open(photo).convert('RGB')
                img.thumbnail((1200,1200))
                st.image(img,use_container_width=True)
                grey=ImageOps.autocontrast(ImageOps.grayscale(img))
                raw=pytesseract.image_to_string(grey,config='--psm 11')
                lines=[x.strip() for x in raw.splitlines() if x.strip()]
                st.caption('Text clues detected by OCR (may contain mistakes):')
                st.code('\n'.join(lines[:14]) if lines else 'No readable text detected')
                nums=re.findall(r'(?<!\d)([A-Za-z]{0,3}\d{1,3})\s*/\s*([A-Za-z]{0,3}\d{1,3})(?!\d)',raw)
                if nums: st.write('Possible collector number:',', '.join(a+'/'+b for a,b in nums[:5]))
                suggested=next((line for line in lines if re.fullmatch(r'[A-Za-z][A-Za-z .\-]{2,35}',line) and line.lower() not in ('pokemon','trainer','basic','stage','energy')), '')
                name_hint=st.text_input('Card name to investigate (edit OCR suggestion)',value=suggested,key=f'hint_{i}')
                if st.button('🔍 Find possible matches',key=f'ocr_search_{i}'):
                    st.session_state.pop(f'photo_selected_{i}',None)
                    if len(name_hint.strip())<2: st.warning('Enter a card name of at least two characters.')
                    else:
                        try: st.session_state[f'photo_matches_{i}']=search_cards(name_hint.strip())
                        except (requests.RequestException,ValueError): st.error('Catalogue unavailable; try again later.')
                choices=st.session_state.get(f'photo_matches_{i}',[])
                if choices:
                    st.caption(f'{len(choices)} catalogue matches found. Narrow by card number or set, or browse in pages.')
                    number_filter=st.text_input('Card number (optional, e.g. 223)',key=f'number_{i}')
                    set_filter=st.text_input('Catalogue set ID (optional, e.g. sv03)',key=f'set_{i}',placeholder='e.g. sv03')
                    filtered=choices
                    if number_filter.strip():
                        filtered=[c for c in filtered if number_filter.strip().lower() in str(c.get('localId','')).lower()]
                    if set_filter.strip():
                        sf=set_filter.strip().lower()
                        filtered=[c for c in filtered if sf in c.get('id','').lower().split('-')[0]]
                    if filtered:
                        page_count=(len(filtered)+11)//12
                        page=st.number_input('Gallery page',min_value=1,max_value=page_count,value=1,step=1,key=f'page_{i}')
                        page_cards=filtered[(page-1)*12:page*12]
                        st.caption('Tap **Select this card** below the matching picture. You do not need to use a dropdown.')
                        for offset in range(0,len(page_cards),3):
                            columns=st.columns(3)
                            for col,c in zip(columns,page_cards[offset:offset+3]):
                                with col:
                                    image=c.get('image')
                                    if image and image.startswith('https://'):
                                        st.image(image+'/low.webp',use_container_width=True)
                                    else: st.caption('Image unavailable')
                                    st.caption(f"{c.get('name','Unknown')} · #{c.get('localId','?')} · {c['id']}")
                                    if st.button('Select this card',key=f'gallery_{i}_{c["id"]}',use_container_width=True):
                                        st.session_state[f'photo_selected_{i}']=c['id']
                        picked_id=st.session_state.get(f'photo_selected_{i}')
                        if picked_id:
                            try:
                                preview=get_card(picked_id)
                                st.success(f"Selected: {preview.get('name','Card')} · {(preview.get('set') or {}).get('name','Unknown set')} · #{preview.get('localId','?')}")
                                st.markdown('#### ⚡ Instant bargain check')
                                cm_live=(preview.get('pricing') or {}).get('cardmarket') or {}
                                variant_live=st.selectbox('Price variant',['Standard / non-holo','Holo'],key=f'instant_variant_{i}')
                                suffix_live='-holo' if variant_live=='Holo' else ''
                                options_live=[(label,float(cm_live[key])) for label,key in [('30-day average','avg30'+suffix_live),('Trend','trend'+suffix_live),('7-day average','avg7'+suffix_live)] if isinstance(cm_live.get(key),(int,float)) and cm_live[key]>0]
                                if options_live:
                                    choice_live=st.selectbox('Market reference',list(range(len(options_live))),format_func=lambda j:f'{options_live[j][0]}: €{options_live[j][1]:.2f}',key=f'instant_ref_{i}')
                                    fx_live=st.number_input('EUR to GBP (check current rate)',min_value=0.01,max_value=2.0,value=0.85,step=0.01,key=f'instant_fx_{i}')
                                    asking_live=st.number_input('Vinted asking price (£)',min_value=0.,value=10.,step=.5,key=f'instant_ask_{i}')
                                    shipping_live=st.number_input('Postage and buyer fees (£)',min_value=0.,value=5.,step=.5,key=f'instant_fees_{i}')
                                    guide_live=round(options_live[choice_live][1]*fx_live,2)
                                    cost_live=round(asking_live+shipping_live,2)
                                    discount_live=100*(guide_live-cost_live)/guide_live if guide_live>0 else 0
                                    rating_live='🔥 Exceptional' if discount_live>=50 else '💚 Great bargain' if discount_live>=35 else '👍 Worth considering' if discount_live>=20 else '🟡 Small saving' if discount_live>=10 else '🔴 Not a bargain'
                                    st.metric('Indicative market value',f'£{guide_live:.2f}')
                                    st.metric('All-in Vinted cost',f'£{cost_live:.2f}')
                                    st.success(f'{rating_live} · {discount_live:.1f}% below guide') if discount_live>=20 else st.info(f'{rating_live} · {discount_live:.1f}% below guide')
                                    st.caption(f'Cardmarket updated: {cm_live.get("updated","unknown")}. GBP rate is manual, default illustrative. Check condition, variant, authenticity and UK sold prices.')
                                else:
                                    st.warning('No price guide for this variant. Use the manual bargain checker below.')
                                if st.button('✅ Confirm and add to bundle',key=f'add_bundle_{i}'):
                                    cm=(preview.get('pricing') or {}).get('cardmarket') or {}
                                    eur=next((float(cm[k]) for k in ('avg30','trend','avg7','avg') if isinstance(cm.get(k),(int,float)) and cm[k]>0),None)
                                    st.session_state.bundle.append({'name':preview.get('name','Unknown'),'id':preview.get('id',''),'set':(preview.get('set') or {}).get('name',''),'eur':eur})
                                    st.success('Added to bundle estimate.')
                            except (requests.RequestException,ValueError): st.error('Could not load card details.')
                    else: st.warning('No cards match those filters. Clear or adjust them.')
            except Exception as e:
                st.error('Could not read this image. Try a clear JPG or PNG, ideally cropped to one card.')
st.subheader('💎 Bundle estimate')
if st.session_state.bundle:
    bundle_fx=st.number_input('EUR to GBP rate for bundle',min_value=0.01,max_value=2.0,value=0.85,step=0.01,key='bundle_fx',help='Illustrative default, not live FX. Enter a current rate.')
    bundle_cost=st.number_input('Bundle total purchase cost (£), including fees and postage',min_value=0.,value=20.,step=1.)
    subtotal=0.;missing=0
    for j,item in enumerate(st.session_state.bundle):
        if item['eur'] is None:
            st.write(f"{j+1}. {item['name']} ({item['set']}) · price unavailable")
            missing+=1
        else:
            val=round(item['eur']*bundle_fx,2);subtotal+=val
            st.write(f"{j+1}. {item['name']} ({item['set']}) · indicative £{val:.2f}")
    st.metric('Known-card guide subtotal',f'£{subtotal:.2f}')
    if missing: st.warning(f'{missing} card(s) have no suitable Cardmarket guide. This is a partial estimate, not a full bundle valuation.')
    else:
        st.metric('Guide subtotal less bundle cost',f'£{subtotal-bundle_cost:.2f}')
    st.caption('Uses standard Cardmarket reference values only; holo, condition and language may differ. Do not buy on this estimate alone.')
    if st.button('🗑️ Clear bundle'): st.session_state.bundle=[];st.rerun()
else: st.caption('Confirm and add cards from your uploaded photos to build a provisional bundle estimate.')
st.divider()
st.subheader('🔎 Find a Pokémon card')
q=st.text_input('Pokémon or card name',placeholder='Charizard, Pikachu, Umbreon...')
if st.button('🔍 Search cards',use_container_width=True):
    st.session_state.matches=[];st.session_state.selected=None
    if len(q.strip())<2: st.warning('Enter at least two characters.')
    else:
        try: st.session_state.matches=search_cards(q.strip())
        except (requests.RequestException,ValueError): st.error('Catalogue unavailable. You can still use the calculator below.')
matches=st.session_state.get('matches',[])
if matches:
    labels={f"{c.get('name','?')} · #{c.get('localId','?')} · {c['id']}":c['id'] for c in matches}
    st.caption(f'{len(labels)} matches. Use the search field inside the dropdown to narrow results.')
    choice=st.selectbox('Choose the exact card printing',list(labels),index=None)
    if choice and st.button('🎴 Show card',use_container_width=True):
        try: st.session_state.selected=get_card(labels[choice])
        except (requests.RequestException,ValueError): st.error('Card details unavailable. Try again.')
card=st.session_state.selected
if card:
    st.subheader(card.get('name','Selected card'))
    a,b=st.columns([1,2])
    with a:
        image=card.get('image')
        if image and image.startswith('https://'): st.image(image+'/low.webp',caption='Reference image',use_container_width=True)
        else: st.caption('No image available')
    with b:
        st.write('**Set:**',(card.get('set') or {}).get('name','Unknown'))
        st.write('**Card number:**',card.get('localId','Unknown'))
        st.write('**Rarity:**',card.get('rarity') or 'Unknown')
        st.write('**Catalogue ID:**',card.get('id','Unknown'))
    st.caption('Compare exact variant, language and condition with the Vinted photographs.')
st.divider()
st.subheader('📈 Market price guide')
price_gbp = None
price_note = ''
if card:
    cm=((card.get('pricing') or {}).get('cardmarket') or {})
    if cm:
        variant=st.selectbox('Cardmarket price variant',['Standard / non-holo','Holo'],help='Choose the variant that matches the Vinted listing. Reverse holos and special printings may not have a suitable separate price.')
        suffix='-holo' if variant=='Holo' else ''
        candidates=[('30-day average','avg30'+suffix),('Trend','trend'+suffix),('7-day average','avg7'+suffix),('Average','avg'+suffix)]
        available=[(label,key,float(cm[key])) for label,key in candidates if isinstance(cm.get(key),(int,float)) and cm[key]>0]
        if available:
            labels={f'{label}: €{value:.2f}':(label,value) for label,key,value in available}
            chosen_price=st.selectbox('Reference price (EUR)',list(labels))
            label,eur=labels[chosen_price]
            fx=st.number_input('EUR to GBP rate (enter a recent rate)',min_value=0.01,max_value=2.0,value=0.85,step=0.01,help='Illustrative default only, NOT a live exchange rate. Check a current EUR/GBP rate before relying on the comparison.')
            price_gbp=round(eur*fx,2)
            price_note=f'Cardmarket {label}, {variant}; €{eur:.2f} × {fx:.4f} GBP/EUR. Updated: {cm.get("updated","date unavailable")}'
            st.metric('Indicative GBP market value',f'£{price_gbp:.2f}')
            st.caption(price_note)
            st.warning('Indicative guide only: not a verified UK sold price. Condition, language, variant and delivery can change real value. Exchange rate is manually supplied.')
        else: st.warning('No suitable Cardmarket price for this variant. Enter a market value manually below.')
    else: st.warning('No Cardmarket pricing returned for this card. Enter a market value manually below.')
else: st.caption('Select a catalogue card above to load available market pricing.')
st.divider()
st.subheader('💰 Bargain checker')
with st.form('check'):
    name=st.text_input('Card or bundle name *',value=card.get('name','') if card else '')
    setname=st.text_input('Set and number',value=((card.get('set') or {}).get('name','')+' · '+str(card.get('localId',''))) if card else '')
    link=st.text_input('Vinted listing URL (optional)')
    condition=st.selectbox('Condition',['Unknown','Near Mint','Lightly Played','Moderately Played','Heavily Played','Damaged','Graded'])
    a,b=st.columns(2)
    with a:
        price=st.number_input('Listing price (£)',min_value=0.,value=10.,step=.5)
        postage=st.number_input('Postage (£)',min_value=0.,value=3.,step=.5)
    with b:
        fees=st.number_input('Buyer fees (£)',min_value=0.,value=2.,step=.5)
        market=st.number_input('Market value used for comparison (£)',min_value=0.,value=float(price_gbp) if price_gbp is not None else 20.,step=1.,help='Pre-filled from Cardmarket when available. You may override it with a verified UK price.')
    source=st.text_input('Market price source / notes',value=price_note if price_gbp is not None else '')
    go=st.form_submit_button('✨ Check bargain',use_container_width=True)
if go:
    u=urlparse(link.strip());host=(u.hostname or '').lower()
    domains=['vinted.co.uk','vinted.com','vinted.fr','vinted.de','vinted.es','vinted.it','vinted.nl','vinted.pl','vinted.be']
    valid=any(host==d or host.endswith('.'+d) for d in domains)
    if not name.strip(): st.error('Enter a card name.')
    elif link.strip() and (u.scheme!='https' or not valid): st.error('Use an HTTPS Vinted link, or leave blank.')
    elif market<=0: st.error('Enter a market value above £0.')
    else:
        total=round(price+postage+fees,2);saving=round(market-total,2);discount=round(saving/market*100,1)
        rating='🔥 Exceptional' if discount>=50 else '💚 Great bargain' if discount>=35 else '👍 Worth considering' if discount>=20 else '🟡 Small saving' if discount>=10 else '🔴 Not a bargain'
        st.session_state.latest=dict(name=name.strip(),set=setname.strip(),link=link.strip(),condition=condition,total=total,market=market,saving=saving,discount=discount,rating=rating,source=source.strip(),catalogue_id=card.get('id','') if card else '')
if 'latest' in st.session_state:
    item=st.session_state.latest
    st.subheader(item['rating'])
    a,b,c=st.columns(3)
    a.metric('Total cost',f"£{item['total']:.2f}")
    b.metric('Market value',f"£{item['market']:.2f}")
    c.metric('Potential saving',f"£{item['saving']:.2f}",f"{item['discount']}%")
    st.caption('Market reference is indicative, not a guaranteed sale value. Verify card variant, condition, source date and FX rate.')
    if st.button('❤️ Save find',use_container_width=True):
        st.session_state.watchlist.append(item.copy());st.success('Saved for this session. Download your CSV before leaving.')
st.divider();st.subheader('❤️ Watchlist')
if st.session_state.watchlist:
    for i,item in enumerate(st.session_state.watchlist):
        with st.expander(f"{item['name']} · {item['rating']} · £{item['total']:.2f}"):
            st.write(item['set'],item['condition'])
            if item['link']: st.link_button('Open Vinted listing',item['link'])
            if st.button('Remove',key=f'remove{i}'):
                st.session_state.watchlist.pop(i);st.rerun()
    out=io.StringIO();writer=csv.DictWriter(out,fieldnames=list(st.session_state.watchlist[0]));writer.writeheader();writer.writerows(st.session_state.watchlist)
    st.download_button('⬇️ Download watchlist',out.getvalue().encode('utf-8-sig'),'pokemon_watchlist.csv','text/csv')
else: st.caption('No saved cards yet. Watchlist is temporary.')
st.divider()
st.subheader('🔔 Telegram alerts: secure connection test')
st.caption('This section sends test messages only. No scheduled monitoring or automatic alerts are running yet.')
try:
    token=str(st.secrets.get('TELEGRAM_BOT_TOKEN','')).strip()
    admin_pin=str(st.secrets.get('ADMIN_PIN','')).strip()
    chat_id=str(st.secrets.get('TELEGRAM_CHAT_ID','')).strip()
except Exception:
    token=admin_pin=chat_id=''
if not token or not admin_pin:
    st.info('To enable Telegram testing, add TELEGRAM_BOT_TOKEN and ADMIN_PIN in Streamlit Cloud → App settings → Secrets. Never put them in GitHub.')
else:
    entered=st.text_input('Private admin PIN',type='password',key='admin_pin_input')
    if entered and hmac.compare_digest(entered,admin_pin):
        st.success('Admin access granted for this session.')
        if st.button('🔎 Find my Telegram chat ID'):
            try:
                response=requests.get(f'https://api.telegram.org/bot{token}/getUpdates',params={'limit':20,'timeout':0},timeout=12)
                response.raise_for_status();payload=response.json()
                updates=payload.get('result',[]) if payload.get('ok') else []
                private_ids=sorted({str(m['chat']['id']) for u in updates for m in [u.get('message') or {}] if m.get('chat',{}).get('type')=='private' and m.get('chat',{}).get('id') is not None})
                if private_ids: st.write('Private chat ID(s) found:',', '.join(private_ids));st.caption('Use your own ID in Streamlit Secrets as TELEGRAM_CHAT_ID. Do not post it publicly.')
                else: st.warning('No private messages found. Open your bot in Telegram, tap Start, send a new message, then try again. getUpdates may not work if a webhook is configured.')
            except (requests.RequestException,ValueError): st.error('Telegram could not be reached. Check your token and try again.')
        if not chat_id: st.info('After finding your chat ID, add TELEGRAM_CHAT_ID to Streamlit Secrets, save and reload the app.')
        else:
            if st.button('📨 Send test bargain alert',use_container_width=True):
                text='🎴 Pokémon Bargain Hunter\n✅ Telegram connection successful!\nThis is a test, not a real Vinted listing.\n🔥 Future exceptional bargains: instant alerts.\n💚 Other good finds: planned daily 8 pm UK roundup.'
                try:
                    response=requests.post(f'https://api.telegram.org/bot{token}/sendMessage',json={'chat_id':chat_id,'text':text},timeout=12)
                    response.raise_for_status();result=response.json()
                    if result.get('ok'): st.success('Test alert sent! Check Telegram on your iPhone.')
                    else: st.error('Telegram rejected the message. Check the chat ID and that you started the bot.')
                except (requests.RequestException,ValueError): st.error('Message could not be sent. Check the chat ID, token and bot conversation.')
    elif entered: st.error('Incorrect admin PIN.')
st.divider()
st.subheader('🧪 Sample listing alert engine')
st.warning('DEMO MODE: All listings and market values below are fictional. This does not access Vinted or run automatically.')
if 'demo_instant_sent' not in st.session_state: st.session_state.demo_instant_sent=set()
if 'demo_daily_sent' not in st.session_state: st.session_state.demo_daily_sent=set()
rows=classify(SAMPLES)
for x in rows:
    st.write(f"**{x['name']}** · £{x['total']:.2f} total · £{x['market_gbp']:.2f} guide · {x['discount']:.1f}% off · {x['tier'].upper()}")
st.caption('High-confidence samples at 50%+ qualify for instant alerts; 35–49.9% for the daily roundup. Low-confidence identifications require review.')
if token and admin_pin and chat_id and entered and hmac.compare_digest(entered,admin_pin):
    def demo_send(text):
        try:
            resp=requests.post(f'https://api.telegram.org/bot{token}/sendMessage',json={'chat_id':chat_id,'text':text},timeout=12)
            resp.raise_for_status()
            return bool(resp.json().get('ok'))
        except (requests.RequestException,ValueError): return False
    if st.button('🔥 Send sample instant alerts',use_container_width=True):
        pending=instant_candidates(SAMPLES,st.session_state.demo_instant_sent)
        if not pending: st.info('All sample instant alerts have already been sent this session.')
        for x in pending:
            if demo_send(instant_message(x)):
                st.session_state.demo_instant_sent.add(x['id'])
                st.success(f"Demo alert sent: {x['name']}")
            else: st.error('Telegram send failed; this listing remains unsent.')
    if st.button('💚 Send sample daily roundup',use_container_width=True):
        pending=daily_candidates(SAMPLES,st.session_state.demo_daily_sent)
        if not pending: st.info('No new daily sample listings this session.')
        elif demo_send(daily_message(pending)):
            st.session_state.demo_daily_sent.update(x['id'] for x in pending)
            st.success('Demo daily roundup sent to Telegram.')
        else: st.error('Telegram send failed; roundup remains unsent.')
    if st.button('↺ Reset sample alert history'):
        st.session_state.demo_instant_sent=set();st.session_state.demo_daily_sent=set();st.rerun()
else:
    st.info('To send sample alerts, configure Telegram Secrets and enter your admin PIN in the Telegram section above.')
st.caption('Unofficial fan-made tool. Not affiliated with Pokémon, TCGdex or Vinted.')

import csv, io
from urllib.parse import urlparse
import requests
import streamlit as st

st.set_page_config(page_title="Nicki's Pokémon Bargain Hunter", page_icon="🎴")
st.markdown('<div style="background:#263b88;color:white;border-radius:18px;padding:22px"><h1 style="color:white">🎴 Pokémon Bargain Hunter ⚡</h1><p>Nicki’s collecting companion · Version 2</p></div>',unsafe_allow_html=True)
st.info('NEW: Search cards and see images. Market values are still entered manually. No Vinted monitoring or alerts yet.')
if 'watchlist' not in st.session_state: st.session_state.watchlist=[]
if 'selected' not in st.session_state: st.session_state.selected=None
@st.cache_data(ttl=3600)
def search_cards(q):
    r=requests.get('https://api.tcgdex.net/v2/en/cards',params={'name':q},timeout=12);r.raise_for_status()
    data=r.json()
    if not isinstance(data,list): raise ValueError('Unexpected response')
    return [c for c in data if isinstance(c,dict) and c.get('id')][:80]
@st.cache_data(ttl=3600)
def get_card(cid):
    r=requests.get('https://api.tcgdex.net/v2/en/cards/'+cid,timeout=12);r.raise_for_status()
    return r.json()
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
        market=st.number_input('Your market estimate (£)',min_value=0.,value=20.,step=1.)
    source=st.text_input('Market price source (optional)')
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
    st.caption('Market value is your estimate, not a live price. Verify authenticity and condition.')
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
st.caption('Unofficial fan-made tool. Not affiliated with Pokémon, TCGdex or Vinted.')

import csv
import io
from datetime import datetime
from urllib.parse import urlparse
import streamlit as st

st.set_page_config(page_title="Nicki's Pokémon Bargain Hunter", page_icon="🎴", layout="centered")
st.markdown('''<style>
.stApp {background:linear-gradient(145deg,#eaf3ff,#fff7df);color:#18264a}
[data-testid="stHeader"] {background:transparent}
.hero {background:#243b83;color:white;padding:1.4rem;border-radius:18px;margin-bottom:1rem}
.hero h1 {color:white;font-size:2rem;margin:0}
.hero p {color:#e5eeff;margin:.5rem 0 0}
[data-testid="stMetric"] {background:white;border-radius:12px;padding:12px}
@media(prefers-color-scheme:dark){.stApp{background:#172441;color:#f3f5ff}}
</style>''', unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>🎴 Pokémon Bargain Hunter ⚡</h1><p>Nicki’s collecting companion · Find the cards you love for less</p></div>', unsafe_allow_html=True)
st.info("Version 1: manual card details and market values. No live Vinted search, card recognition or automatic alerts yet.")

if 'watchlist' not in st.session_state:
    st.session_state.watchlist = []

with st.form('checker'):
    st.subheader('🔎 Check a card or bundle')
    name = st.text_input('Card or bundle name *', placeholder='e.g. Charizard ex')
    set_name = st.text_input('Set / card number (optional)', placeholder='e.g. Obsidian Flames 223/197')
    link = st.text_input('Vinted listing link (optional)', placeholder='https://www.vinted.co.uk/...')
    condition = st.selectbox('Condition', ['Unknown', 'Near Mint', 'Lightly Played', 'Moderately Played', 'Heavily Played', 'Damaged', 'Graded'])
    col1, col2 = st.columns(2)
    with col1:
        price = st.number_input('Listing price (£)', min_value=0.0, max_value=100000.0, value=10.0, step=0.5)
        postage = st.number_input('Postage (£)', min_value=0.0, max_value=10000.0, value=3.0, step=0.5)
    with col2:
        fees = st.number_input('Buyer fees (£)', min_value=0.0, max_value=10000.0, value=2.0, step=0.5)
        market = st.number_input('Verified market value (£)', min_value=0.0, max_value=1000000.0, value=20.0, step=1.0, help='Enter your own estimate for the exact card, variant and condition. This app does not fetch live prices.')
    source = st.text_input('Where did you check the market value? (optional)', placeholder='e.g. Cardmarket, eBay sold')
    submitted = st.form_submit_button('✨ Check bargain', use_container_width=True)

if submitted:
    if not name.strip():
        st.error('Please enter a card or bundle name.')
    elif link.strip() and (urlparse(link.strip()).scheme not in ('http','https') or not (urlparse(link.strip()).hostname or '').lower().endswith(('vinted.co.uk','vinted.com','vinted.fr','vinted.de','vinted.es','vinted.it','vinted.nl','vinted.pl','vinted.be'))):
        st.error('Please enter a valid Vinted listing URL, or leave the link blank.')
    elif market <= 0:
        st.error('Please enter a market value greater than £0.')
    else:
        total = round(price + postage + fees, 2)
        saving = round(market - total, 2)
        discount = (saving / market) * 100
        if discount >= 50: rating = '🔥 Exceptional bargain'
        elif discount >= 35: rating = '💚 Great bargain'
        elif discount >= 20: rating = '👍 Worth considering'
        elif discount >= 10: rating = '🟡 Small saving'
        else: rating = '🔴 Not a strong bargain'
        st.session_state.latest = dict(name=name.strip(), set=set_name.strip(), link=link.strip(), condition=condition,
            listing_price=price, postage=postage, fees=fees, total=total, market_value=market,
            saving=saving, discount=round(discount, 1), rating=rating, price_source=source.strip(),
            checked_at=datetime.now().strftime('%Y-%m-%d %H:%M'))

if 'latest' in st.session_state:
    item = st.session_state.latest
    st.subheader(item['rating'])
    a,b,c = st.columns(3)
    a.metric('Total cost', f"£{item['total']:.2f}")
    b.metric('Market estimate', f"£{item['market_value']:.2f}")
    c.metric('Potential saving', f"£{item['saving']:.2f}", f"{item['discount']:.1f}%")
    st.caption('Estimates only. Verify authenticity, condition, exact card variant and current market value before buying.')
    if st.button('❤️ Add to watchlist', use_container_width=True):
        st.session_state.watchlist.append(item.copy())
        st.success('Saved for this session. Download your watchlist below before closing the page.')

st.divider()
st.subheader('❤️ My watchlist')
if st.session_state.watchlist:
    for i, item in enumerate(st.session_state.watchlist):
        with st.expander(f"{item['name']} · {item['rating']} · £{item['total']:.2f}"):
            st.write(f"Set/number: {item['set'] or 'Not entered'}")
            st.write(f"Condition: {item['condition']}")
            st.write(f"Market estimate: £{item['market_value']:.2f} · Saving: £{item['saving']:.2f}")
            st.write(f"Source: {item['price_source'] or 'Not recorded'}")
            if item['link']:
                st.link_button('Open Vinted listing', item['link'])
            if st.button('Remove', key=f'remove_{i}'):
                st.session_state.watchlist.pop(i)
                st.rerun()
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(st.session_state.watchlist[0].keys()))
    writer.writeheader()
    writer.writerows(st.session_state.watchlist)
    st.download_button('⬇️ Download watchlist CSV', output.getvalue().encode('utf-8-sig'), 'pokemon_watchlist.csv', 'text/csv', use_container_width=True)
else:
    st.caption('Your saved finds will appear here. The watchlist is temporary until downloaded.')
st.divider()
st.caption('Unofficial fan-made personal tool. Not affiliated with Pokémon or Vinted. No purchases or automated monitoring.')

import re
from urllib.parse import urlparse
import requests
import streamlit as st
from ebay_import import parse_csv

st.title('🎴 eBay Bargain Checker')
st.info('Version 5.4: Paste an eBay link and check the price. The app does not fetch eBay listing details automatically; enter them from the listing.')

def ebay_link_ok(link):
    p=urlparse(link.strip())
    host=(p.hostname or '').lower()
    return p.scheme=='https' and (host in ('ebay.co.uk','ebay.com') or host.endswith('.ebay.co.uk') or host.endswith('.ebay.com'))

@st.cache_data(ttl=3600,show_spinner=False)
def lookup_card(cid):
    if not re.fullmatch(r'[a-zA-Z0-9.\-]{3,60}',cid): raise ValueError('Invalid card ID')
    response=requests.get('https://api.tcgdex.net/v2/en/cards/'+cid,timeout=12)
    response.raise_for_status()
    data=response.json()
    if not isinstance(data,dict) or not data.get('id'): raise ValueError('Card not found')
    return data

st.subheader('🔗 Check one eBay listing')
link=st.text_input('Paste the eBay listing link',placeholder='https://www.ebay.co.uk/itm/...')
if link.strip() and not ebay_link_ok(link): st.error('Please enter an HTTPS link from eBay.')

with st.expander('🎴 Optional: look up a Pokémon card by TCGdex ID'):
    st.caption('If you know the exact catalogue ID from the card search, enter it here, e.g. sv03-223. Check the card image and variant before using its price.')
    cid=st.text_input('TCGdex card ID',key='ebay_card_id')
    if st.button('Look up card',key='lookup_ebay_card'):
        try: st.session_state.ebay_lookup=lookup_card(cid.strip())
        except (requests.RequestException,ValueError): st.warning('Card details unavailable. You can enter a market estimate manually below.')
    card=st.session_state.get('ebay_lookup')
    if card:
        st.write('**',card.get('name','Unknown'),'** · ',(card.get('set') or {}).get('name','Unknown set'))
        image=card.get('image')
        if image and image.startswith('https://'): st.image(image+'/low.webp',width=190)
        cm=((card.get('pricing') or {}).get('cardmarket') or {})
        variant=st.selectbox('Cardmarket variant',['Standard / non-holo','Holo'],key='ebay_variant')
        suffix='-holo' if variant=='Holo' else ''
        options=[(label,float(cm[key])) for label,key in [('30-day average','avg30'+suffix),('Trend','trend'+suffix),('7-day average','avg7'+suffix)] if isinstance(cm.get(key),(int,float)) and cm[key]>0]
        if options:
            ix=st.selectbox('Price reference',list(range(len(options))),format_func=lambda i:f'{options[i][0]}: €{options[i][1]:.2f}',key='ebay_ref')
            fx=st.number_input('EUR to GBP (enter current rate)',min_value=0.01,max_value=2.0,value=0.85,step=0.01,key='ebay_fx',help='Default is illustrative, not a live rate.')
            estimate=round(options[ix][1]*fx,2)
            st.metric('Indicative GBP reference',f'£{estimate:.2f}')
            st.caption(f"Cardmarket update: {cm.get('updated','not provided')}. Not a verified UK sold price.")
        else:
            st.warning('No Cardmarket guide for this variant. Enter a market estimate manually.')

with st.form('ebay_single_check'):
    title=st.text_input('Listing title or card name *')
    a,b=st.columns(2)
    with a:
        asking=st.number_input('eBay asking price (£)',min_value=0.,value=10.,step=.5)
        postage=st.number_input('Postage (£)',min_value=0.,value=3.,step=.5)
    with b:
        fees=st.number_input('Other buyer charges (£)',min_value=0.,value=0.,step=.5)
        market=st.number_input('Market value used for comparison (£)',min_value=0.,value=20.,step=1.,help='Enter the market value for the exact card, condition and variant. You may use the reference above as a guide.')
    confident=st.checkbox('I have confirmed the exact card and variant',value=False)
    submitted=st.form_submit_button('🔥 Check this bargain',use_container_width=True)
if submitted:
    if not ebay_link_ok(link): st.error('Paste a valid eBay link first.')
    elif not title.strip(): st.error('Enter the listing title or card name.')
    elif market<=0: st.error('Enter a market value above £0.')
    else:
        total=round(asking+postage+fees,2)
        saving=round(market-total,2)
        off=round(saving/market*100,1)
        tier='🔎 Needs verification' if not confident else '🔥 Exceptional' if off>=50 else '💚 Great bargain' if off>=35 else '👍 Worth considering' if off>=20 else '🟡 Small saving' if off>=10 else '🔴 Not a bargain'
        st.session_state.ebay_result=dict(title=title.strip(),link=link.strip(),total=total,market=market,saving=saving,discount=off,tier=tier)
if 'ebay_result' in st.session_state:
    result=st.session_state.ebay_result
    st.subheader(result['tier'])
    x,y,z=st.columns(3)
    x.metric('All-in cost',f"£{result['total']:.2f}")
    y.metric('Market estimate',f"£{result['market']:.2f}")
    z.metric('Difference',f"£{result['saving']:.2f}",f"{result['discount']:.1f}%")
    st.link_button('Open listing on eBay',result['link'])
    st.caption('Check authenticity, condition, seller history, shipping and comparable sold prices before buying. This is not a live price guarantee.')

st.divider()
st.subheader('📋 Check several listings with CSV')
upload=st.file_uploader('Upload eBay listings CSV',type=['csv'])
if upload:
    try:
        rows,errors=parse_csv(upload.getvalue())
        st.write(f'{len(rows)} valid unique listing(s)')
        if errors: st.warning('; '.join(errors[:8]))
        for row in sorted(rows,key=lambda r:-r['discount']):
            with st.expander(f"{row['title']} · {row['discount']:.1f}% · {row['tier']}"):
                st.write(f"All-in £{row['total']:.2f}; market £{row['market']:.2f}; difference £{row['saving']:.2f}")
                st.link_button('Open eBay listing',row['url'])
    except ValueError as exc: st.error(str(exc))
st.caption('No automatic eBay monitoring or Telegram alerts from this page yet. CSV uploads and results are temporary.')

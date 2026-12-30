import streamlit as st
from ebay_import import parse_csv
st.title('🎴 eBay Bargain Imports')
st.info('Version 5.3: Import listings you collected yourself. This does not read saved searches automatically or send Telegram alerts.')
st.caption('Check market values against the exact card printing and condition. Set confidence LOW if uncertain.')
upload=st.file_uploader('Upload eBay CSV',type=['csv'])
if upload:
    try:
        rows,errors=parse_csv(upload.getvalue())
        st.write(f'{len(rows)} valid unique listing(s)')
        if errors: st.warning('; '.join(errors[:8]))
        for x in sorted(rows,key=lambda r:-r['discount']):
            with st.expander(f"{x['title']} · {x['discount']:.1f}% · {x['tier']}"):
                st.write(f"Total £{x['total']:.2f}; market guide £{x['market']:.2f}; difference £{x['saving']:.2f}")
                st.link_button('Open eBay listing',x['url'])
                if x['tier']=='REVIEW': st.warning('Confirm the card before treating this as a bargain.')
    except ValueError as exc: st.error(str(exc))
st.caption('Your imported CSV is not saved permanently. Do not upload private data.')

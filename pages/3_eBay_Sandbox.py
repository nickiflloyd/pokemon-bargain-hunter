import hmac
import streamlit as st
from ebay_sandbox import get_app_token,search_sandbox

st.title('🧪 eBay Sandbox Connection')
st.info('Version 5.5 tests eBay Sandbox authentication and a test search. It does NOT access live eBay listings or your shopping account.')
try:
    client_id=str(st.secrets.get('EBAY_SANDBOX_CLIENT_ID','')).strip()
    client_secret=str(st.secrets.get('EBAY_SANDBOX_CLIENT_SECRET','')).strip()
    admin_pin=str(st.secrets.get('ADMIN_PIN','')).strip()
except Exception:
    client_id=client_secret=admin_pin=''
if not client_id or not client_secret or not admin_pin:
    st.warning('Add EBAY_SANDBOX_CLIENT_ID and EBAY_SANDBOX_CLIENT_SECRET to Streamlit Cloud Secrets. Keep your existing ADMIN_PIN. Never upload credentials to GitHub.')
else:
    pin=st.text_input('Your existing private admin passphrase',type='password',key='sandbox_admin')
    if pin and hmac.compare_digest(pin,admin_pin):
        st.success('Admin check passed.')
        if st.button('🔑 Test Sandbox authentication',use_container_width=True):
            try:
                token,error=get_app_token(client_id,client_secret)
                if error: st.error(error)
                else:
                    st.session_state.ebay_sandbox_token=token
                    st.success('Sandbox OAuth authentication succeeded! The token is kept in server session state and is not displayed.')
            except Exception:
                st.error('Could not contact eBay Sandbox. Check network availability and try again.')
        if st.session_state.get('ebay_sandbox_token'):
            st.subheader('🔎 Test a Sandbox listing search')
            st.caption('Sandbox contains test data, not real Pokémon bargains. Zero results is possible even if authentication works.')
            q=st.text_input('Test search keywords',value='pokemon cards')
            if st.button('Search Sandbox',use_container_width=True):
                try:
                    results,error=search_sandbox(st.session_state.ebay_sandbox_token,q.strip()[:80] or 'pokemon cards')
                    if error: st.error(error)
                    elif not results: st.info('The request succeeded but returned no matching Sandbox listings. That is not a failure of authentication.')
                    else:
                        for row in results: st.write(f"{row['title']} · {row['price']} {row['currency']}")
                except Exception:
                    st.error('Sandbox search failed. The access token may have expired; try authentication again.')
    elif pin: st.error('Incorrect admin passphrase.')
st.caption('This page uses only api.sandbox.ebay.com. Production Browse API access requires separate approval.')

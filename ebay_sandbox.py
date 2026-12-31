"""eBay Sandbox-only OAuth and Browse API diagnostics. Never uses production."""
import requests

BASE='https://api.sandbox.ebay.com'
SCOPE='https://api.ebay.com/oauth/api_scope'

def get_app_token(client_id,client_secret):
    if not client_id or not client_secret: raise ValueError('Sandbox Client ID and Client Secret are required')
    response=requests.post(BASE+'/identity/v1/oauth2/token',auth=(client_id,client_secret),headers={'Content-Type':'application/x-www-form-urlencoded'},data={'grant_type':'client_credentials','scope':SCOPE},timeout=15)
    if response.status_code!=200: return None, f'OAuth HTTP {response.status_code}. Check Sandbox credentials and application scopes.'
    try: payload=response.json()
    except ValueError: return None,'OAuth returned an unreadable response.'
    token=payload.get('access_token')
    if not token: return None,'No access token was returned.'
    return token,None

def search_sandbox(token,query='pokemon cards'):
    response=requests.get(BASE+'/buy/browse/v1/item_summary/search',headers={'Authorization':'Bearer '+token,'X-EBAY-C-MARKETPLACE-ID':'EBAY_GB'},params={'q':query,'limit':'5'},timeout=15)
    if response.status_code!=200: return [],f'Browse HTTP {response.status_code}. Sandbox may have no suitable test listings or the API may not be available to this keyset.'
    try: payload=response.json()
    except ValueError: return [],'Browse returned an unreadable response.'
    rows=payload.get('itemSummaries') or []
    if not isinstance(rows,list): return [],'Unexpected Browse response.'
    return [{'title':str(x.get('title','Unknown'))[:120],'price':str((x.get('price') or {}).get('value','?')),'currency':str((x.get('price') or {}).get('currency',''))} for x in rows[:5] if isinstance(x,dict)],None

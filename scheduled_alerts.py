"""GitHub Actions runner for synthetic alerts. Does not access Vinted."""
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib import request
from alert_engine import SAMPLES, instant_candidates, daily_candidates, instant_message, daily_message

STATE = Path(__file__).with_name('demo_alert_state.json')
UK = ZoneInfo('Europe/London')

def load_state():
    if not STATE.exists(): return {'instant_sent': [], 'daily_sent': [], 'last_roundup_date': ''}
    data = json.loads(STATE.read_text(encoding='utf-8'))
    return {'instant_sent':list(data.get('instant_sent',[])), 'daily_sent':list(data.get('daily_sent',[])), 'last_roundup_date':str(data.get('last_roundup_date',''))}

def send_message(token, chat_id, text):
    body = json.dumps({'chat_id': chat_id, 'text': text}).encode('utf-8')
    req = request.Request(f'https://api.telegram.org/bot{token}/sendMessage', data=body, headers={'Content-Type':'application/json'}, method='POST')
    with request.urlopen(req, timeout=20) as response:
        payload = json.load(response)
    if not payload.get('ok'): raise RuntimeError('Telegram did not accept the message')

def process(now=None, enabled=False, sender=None):
    now = (now or datetime.now(UK)).astimezone(UK)
    state = load_state()
    if not enabled:
        print('DRY RUN: scheduled sample messages disabled. Set ENABLE_DEMO_ALERTS=true in GitHub Actions secrets to opt in.')
        print('Instant candidates:', [x['id'] for x in instant_candidates(SAMPLES,set(state['instant_sent']))])
        print('Daily candidates:', [x['id'] for x in daily_candidates(SAMPLES,set(state['daily_sent']))])
        return False
    if sender is None: raise ValueError('Sender is required when alerts are enabled')
    changed = False
    for item in instant_candidates(SAMPLES, set(state['instant_sent'])):
        sender(instant_message(item))
        state['instant_sent'].append(item['id'])
        changed = True
        STATE.write_text(json.dumps(state,indent=2)+'\n',encoding='utf-8')
    today = now.date().isoformat()
    if now.hour == 20 and state['last_roundup_date'] != today:
        pending = daily_candidates(SAMPLES,set(state['daily_sent']))
        if pending:
            sender(daily_message(pending,now))
            state['daily_sent'].extend(x['id'] for x in pending)
        state['last_roundup_date'] = today
        changed = True
        STATE.write_text(json.dumps(state,indent=2)+'\n',encoding='utf-8')
    print('Processed at',now.isoformat(),'state changed:',changed)
    return changed

def main():
    enabled=os.getenv('ENABLE_DEMO_ALERTS','').strip().lower()=='true'
    if not enabled:
        process(enabled=False)
        return
    token=os.environ.get('TELEGRAM_BOT_TOKEN','')
    chat_id=os.environ.get('TELEGRAM_CHAT_ID','')
    if not token or not chat_id: raise RuntimeError('GitHub Actions Telegram secrets missing')
    process(enabled=True,sender=lambda msg:send_message(token,chat_id,msg))

if __name__=='__main__': main()

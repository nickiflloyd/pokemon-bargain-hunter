import csv
import io
from urllib.parse import urlparse

REQUIRED=['listing_id','title','url','asking_gbp','postage_gbp','fees_gbp','market_gbp','confidence']
def parse_csv(data):
    if len(data)>250000: raise ValueError('Maximum file size is 250 KB')
    try: text=data.decode('utf-8-sig')
    except UnicodeDecodeError: raise ValueError('Please use a UTF-8 CSV')
    reader=csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or any(c not in reader.fieldnames for c in REQUIRED): raise ValueError('Missing required CSV columns')
    rows=[];errors=[];seen=set()
    for n,row in enumerate(reader,2):
        if n>101: errors.append('Maximum 100 listings per upload');break
        try:
            lid=(row['listing_id'] or '').strip();title=(row['title'] or '').strip()
            url=(row['url'] or '').strip();parsed=urlparse(url);host=(parsed.hostname or '').lower()
            if not lid or not title or parsed.scheme!='https' or not (host in ('ebay.co.uk','ebay.com') or host.endswith('.ebay.co.uk') or host.endswith('.ebay.com')):
                raise ValueError('Missing ID/title or invalid eBay URL')
            if lid in seen: continue
            vals=[float(row[k]) for k in ('asking_gbp','postage_gbp','fees_gbp','market_gbp')]
            if any(v<0 or v>100000 for v in vals) or vals[3]<=0: raise ValueError('Invalid prices')
            conf=(row['confidence'] or '').strip().lower()
            if conf not in ('high','low'): raise ValueError('Confidence must be high or low')
            total=round(sum(vals[:3]),2);discount=round((1-total/vals[3])*100,1)
            tier='REVIEW' if conf=='low' else 'INSTANT' if discount>=50 else 'DAILY' if discount>=35 else 'DASHBOARD'
            rows.append(dict(id=lid,title=title[:120],url=url,total=total,market=vals[3],saving=round(vals[3]-total,2),discount=discount,tier=tier))
            seen.add(lid)
        except (ValueError,TypeError,KeyError) as exc: errors.append(f'Row {n}: {exc}')
    return rows,errors

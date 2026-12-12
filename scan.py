"""Scan public RSS announcements. No login, claims or survey automation."""
import datetime as dt, email.utils, json, os, re, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
NOW=dt.datetime.now(dt.timezone.utc)
ROOT=Path(__file__).resolve().parent
FEEDS={'Kraken Blog':'https://blog.kraken.com/feed/','CoinDesk':'https://www.coindesk.com/arc/outboundfeeds/rss/'}
KEY=re.compile(r'\b(airdrops?|learn.to.earn|faucets?|free tokens?|token rewards?|crypto rewards?|reward campaigns?|giveaways?)\b',re.I)
def date(s):
    try: d=email.utils.parsedate_to_datetime(s)
    except (ValueError,TypeError):
        try: d=dt.datetime.fromisoformat(s.replace('Z','+00:00'))
        except (ValueError,AttributeError): return None
    return d.replace(tzinfo=dt.timezone.utc) if d.tzinfo is None else d.astimezone(dt.timezone.utc)
def parse(raw,source,now=NOW):
    rows=[]
    for item in ET.fromstring(raw).findall('.//item'):
        title=(item.findtext('title') or '').strip()
        link=(item.findtext('link') or '').strip()
        published=date(item.findtext('pubDate') or '')
        if not title or not KEY.search(title) or not published or not 0 <= (now-published).total_seconds() <= 7*86400: continue
        u=urllib.parse.urlparse(link)
        allowed={'Kraken Blog':('blog.kraken.com',),'CoinDesk':('www.coindesk.com','coindesk.com')}.get(source,())
        if u.scheme!='https' or u.hostname not in allowed: continue
        rows.append(dict(source=source,title=title[:250],url=link,published=published.isoformat()))
    return rows
def scan():
    rows=[]; states=[]
    for name,url in FEEDS.items():
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'AutoEarn personal RSS reader/1.0'})
            with urllib.request.urlopen(req,timeout=18) as r: raw=r.read(3_000_001)
            if len(raw)>3_000_000: raise ValueError('feed too large')
            found=parse(raw,name); rows.extend(found); states.append(dict(source=name,ok=True,count=len(found)))
        except Exception as e:
            print(name,type(e).__name__); states.append(dict(source=name,ok=False,count=0))
    return dict(scanned=NOW.isoformat(),sources=states,items=sorted({r['url']:r for r in rows}.values(),key=lambda x:x['published'],reverse=True)[:40])
def render(data):
    payload=json.dumps(data,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    (ROOT/'site').mkdir(exist_ok=True)
    (ROOT/'site'/'index.html').write_text((ROOT/'dashboard.html').read_text(encoding='utf-8').replace('/*__DATA__*/null',payload),encoding='utf-8')
def telegram(data):
    token=os.environ.get('TELEGRAM_BOT_TOKEN',''); chat=os.environ.get('TELEGRAM_CHAT_ID','')
    recent=[r for r in data['items'] if (NOW-date(r['published'])).total_seconds()<=86400]
    if not token or not chat or not recent: return
    message='AutoEarn • ανακοινώσεις προς έλεγχο\n\n'+'\n\n'.join(r['title']+'\n'+r['url'] for r in recent[:8])
    body=json.dumps(dict(chat_id=chat,text=message[:3900],link_preview_options={'is_disabled':True})).encode()
    try:
        req=urllib.request.Request(f'https://api.telegram.org/bot{token}/sendMessage',data=body,headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=20) as r:
            if not json.load(r).get('ok'): print('Telegram delivery failed')
    except Exception: print('Telegram delivery failed; check secrets')
if __name__=='__main__':
    import sys
    data=dict(scanned=None,sources=[],items=[]) if '--preview' in sys.argv else scan()
    render(data)
    if '--notify' in sys.argv: telegram(data)
    print('Candidates:',len(data['items']),'Healthy feeds:',sum(s['ok'] for s in data['sources']))

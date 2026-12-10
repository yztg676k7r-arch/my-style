import json, urllib.request, urllib.parse, pathlib, re
from html.parser import HTMLParser
class Metadata(HTMLParser):
    def __init__(self):
        super().__init__(); self.images=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=='meta' and (a.get('property') or a.get('name')) in ('og:image','og:image:secure_url','twitter:image'):
            self.images.append(a.get('content',''))
def fetch(url, limit=2000000):
    if urllib.parse.urlsplit(url).scheme!='https': raise ValueError('HTTPS required')
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; MY STYLE metadata reader)'})
    with urllib.request.urlopen(req,timeout=12) as r:
        return r.read(limit),r.headers.get_content_type(),r.url
def resolve(url):
    body,typ,final=fetch(url)
    if typ!='text/html': return ''
    p=Metadata();p.feed(body.decode('utf-8','replace'))
    for raw in p.images:
        candidate=urllib.parse.urljoin(final,raw)
        try:
            if re.search(r'logo|placeholder|default[-_]image',candidate,re.I): continue
            _,typ,_=fetch(candidate,65536)
            if typ.startswith('image/'): return candidate
        except Exception: pass
    return ''
for name,keys in [('offers.json',['offers']),('editorial.json',['items','radar'])]:
    path=pathlib.Path(name); data=json.loads(path.read_text()); changed=False
    for key in keys:
        for item in data.get(key,[])[:30]:
            if item.get('imageUrl') or not item.get('url'): continue
            try:
                image=resolve(item['url'])
                if image:
                    item['imageUrl']=image; changed=True
                    print('Image found:',item.get('name',item.get('title')))
            except Exception as e: print('Skipped:',item.get('url'),str(e))
    if changed: path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

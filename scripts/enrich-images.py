import json, urllib.request, urllib.parse, pathlib, re
from html.parser import HTMLParser
class Metadata(HTMLParser):
    def __init__(self):
        super().__init__(); self.images=[]; self.blocks=[]; self.capture=False; self.buffer=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=='script' and a.get('type')=='application/ld+json':
            self.capture=True; self.buffer=[]
        if tag=='meta' and (a.get('property') or a.get('name')) in ('og:image','og:image:secure_url','twitter:image'):
            self.images.append(a.get('content',''))
    def handle_data(self, data):
        if self.capture: self.buffer.append(data)
    def handle_endtag(self, tag):
        if tag=='script' and self.capture:
            self.blocks.append(''.join(self.buffer)); self.capture=False
def product_images(node):
    if isinstance(node,list):
        for x in node: yield from product_images(x)
    elif isinstance(node,dict):
        types=node.get('@type',[])
        if isinstance(types,str): types=[types]
        if 'Product' in types:
            images=node.get('image',[])
            if not isinstance(images,list): images=[images]
            for x in images:
                if isinstance(x,str): yield x
                elif isinstance(x,dict): yield x.get('contentUrl') or x.get('url') or ''
        for key in ('@graph','mainEntity','hasVariant'):
            if key in node: yield from product_images(node[key])
def product_variants(node):
    if isinstance(node,list):
        for x in node: yield from product_variants(x)
    elif isinstance(node,dict):
        types=node.get('@type',[])
        if isinstance(types,str): types=[types]
        if 'Product' in types:
            size=node.get('size')
            if isinstance(size,dict): size=size.get('name') or size.get('value')
            offers=node.get('offers',[])
            if not isinstance(offers,list): offers=[offers]
            for offer in offers:
                if isinstance(offer,dict) and size:
                    yield {'size':str(size),'availability':str(offer.get('availability','')).split('/')[-1],'price':offer.get('price'),'currency':offer.get('priceCurrency'),'url':offer.get('url') or node.get('url')}
        for key in ('@graph','mainEntity','hasVariant'):
            if key in node: yield from product_variants(node[key])
def fetch(url, limit=2000000):
    if urllib.parse.urlsplit(url).scheme!='https': raise ValueError('HTTPS required')
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; MY STYLE metadata reader)'})
    with urllib.request.urlopen(req,timeout=12) as r:
        return r.read(limit),r.headers.get_content_type(),r.url
def resolve(url, product=False):
    body,typ,final=fetch(url)
    if typ!='text/html': return ''
    p=Metadata();p.feed(body.decode('utf-8','replace'))
    structured=[]
    for block in p.blocks:
        try: structured.extend(product_images(json.loads(block)))
        except (ValueError,TypeError): pass
    if product:
        for block in p.blocks:
            try:
                for variant in product_variants(json.loads(block)):
                    print('Structured variant:',json.dumps(variant,ensure_ascii=False))
            except (ValueError,TypeError): pass
    for raw in (structured if product else structured+p.images):
        if not raw: continue
        candidate=urllib.parse.urljoin(final,raw)
        try:
            if re.search(r'logo|placeholder|default[-_]image',candidate,re.I): continue
            _,typ,_=fetch(candidate,65536)
            if typ.startswith('image/'): return candidate
        except Exception: pass
    return ''
blocked=set()
for name,keys in [('offers.json',['offers']),('editorial.json',['items','radar'])]:
    path=pathlib.Path(name); data=json.loads(path.read_text()); changed=False
    for key in keys:
        for item in data.get(key,[])[:30]:
            if item.get('imageUrl') or not item.get('url'): continue
            host=urllib.parse.urlsplit(item['url']).hostname
            if host in blocked: continue
            try:
                image=resolve(item['url'], product=(key=='offers'))
                if image:
                    item['imageUrl']=image; changed=True
                    print('Image found:',item.get('name',item.get('title')))
            except Exception as e:
                print('Skipped:',item.get('url'),str(e))
                if getattr(e,'code',None) in (403,429): blocked.add(host)
    if changed: path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

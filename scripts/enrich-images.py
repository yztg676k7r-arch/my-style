import json, urllib.request, urllib.parse, pathlib, re, datetime, math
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
    if typ!='text/html': return '', []
    p=Metadata();p.feed(body.decode('utf-8','replace'))
    structured=[]
    for block in p.blocks:
        try: structured.extend(product_images(json.loads(block)))
        except (ValueError,TypeError): pass
    variants=[]
    if product:
        for block in p.blocks:
            try:
                for variant in product_variants(json.loads(block)):
                    variants.append(variant)
            except (ValueError,TypeError): pass
    for raw in (structured if product else structured+p.images):
        if not raw: continue
        candidate=urllib.parse.urljoin(final,raw)
        try:
            if re.search(r'logo|placeholder|default[-_]image',candidate,re.I): continue
            _,typ,_=fetch(candidate,65536)
            if typ.startswith('image/'): return candidate, variants
        except Exception: pass
    return '', variants
def main():
    blocked=set()
    for name,keys in [('offers.json',['offers']),('editorial.json',['items','radar'])]:
        path=pathlib.Path(name); data=json.loads(path.read_text()); changed=False
        for key in keys:
            for item in data.get(key,[])[:30]:
                # Validate already supplied images separately from the shop page.
                for field in ('imageUrl','referenceImageUrl'):
                    candidate=item.get(field)
                    if not candidate: continue
                    try:
                        _,image_type,_=fetch(candidate,65536)
                        if not image_type.startswith('image/'):
                            print('Non-image response:',field,item.get('name',item.get('title')))
                            item[field]=''; changed=True
                        else:
                            print('Image reachable:',field,item.get('name',item.get('title')))
                    except Exception as err:
                        print('Image check inconclusive:',field,item.get('name',item.get('title')),str(err))
                        if getattr(err,'code',None) in (404,410):
                            item[field]=''; changed=True
                if not item.get('url') or (key!='offers' and item.get('imageUrl')): continue
                if key=='offers' and str(item.get('availability','')).startswith('Seite entfernt'): continue
                host=urllib.parse.urlsplit(item['url']).hostname
                if host in blocked: continue
                try:
                    image, variants=resolve(item['url'], product=(key=='offers'))
                    if image and image!=item.get('imageUrl'):
                        item['imageUrl']=image; changed=True
                        print('Image found:',item.get('name',item.get('title')))
                    if key=='offers':
                        # Only explicit size-specific EUR offers; never infer stock from aggregate offers.
                        wanted=set(re.findall(r'(?<!\d)(?:39|40|42|44)(?!\d)',str(item.get('size',''))))
                        valid=[]
                        for v in variants:
                            if v['size'].strip() not in wanted or v['currency']!='EUR' or v['availability']!='InStock': continue
                            try: price=float(v['price'])
                            except (ValueError,TypeError): continue
                            if math.isfinite(price) and price>0: valid.append((v['size'].strip(),price))
                        # Shipping is not established by generic structured metadata.
                        # Preserve confirmed status only when the independent research has verified it.
                        if valid and image:
                            print('Stock evidence:',item.get('name'),valid)
                            item['stockEvidence']={'sizes':sorted(set(v[0] for v in valid)),'prices':sorted(set(v[1] for v in valid)),'checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()}
                            changed=True
                except Exception as e:
                    print('Skipped:',item.get('url'),str(e))
                    if getattr(e,'code',None) in (403,429): blocked.add(host)
                    if key=='offers' and getattr(e,'code',None)==410:
                        item['availability']='Seite entfernt (HTTP 410)'; changed=True
        if changed: path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__': main()

"""Verify the new GMT-019 listing, exact artwork, and product metadata before publishing."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
import hashlib, json, re, sys
import xml.etree.ElementTree as ET

root=Path(sys.argv[1] if len(sys.argv)>1 else '_site')
rel='mtb/gmt-019.html'
markup=(root/rel).read_text(encoding='utf8')
category=(root/'fullfinger.html').read_text(encoding='utf8')
asset='assets/mtb-gmt-019-pacelite.webp'
assert hashlib.sha256((root/asset).read_bytes()).hexdigest()=='63859422eb07196eb94851e457d5000c6a5e60a00696238bfd6b5c5307232ce0', 'Supplied product image changed'
url='https://griporagloves.com/'+rel
assert '<h1>GRIPORA PaceLite</h1>' in markup and markup.count('<h1>')==1
assert 'Product reference image' in markup and 'subject to sample approval' in markup
assert 'GMT-018' not in markup and 'ThermalGrip' not in markup
assert 'GRIPORA%20GMT-019%20GRIPORA%20PaceLite' in markup
assert 'rel="canonical" href="'+url+'"' in markup
class Tags(HTMLParser):
    def __init__(self):
        super().__init__();self.images=[];self.refs=[]
    def handle_starttag(self, t, attrs):
        a=dict(attrs)
        if t=='img':self.images.append(a);self.refs.append(a.get('src',''))
        if t=='a':self.refs.append(a.get('href',''))
        if t=='link' and a.get('rel')=='stylesheet':self.refs.append(a.get('href',''))
tags=Tags(); tags.feed(markup)
assert len(tags.images)==1 and tags.images[0]['src']=='/'+asset
assert tags.images[0]['width']==tags.images[0]['height']=='2048'
for ref in tags.refs:
    p=urlsplit(ref)
    if p.scheme or p.netloc or not p.path: continue
    dest=root/p.path.lstrip('/') if p.path.startswith('/') else (root/rel).parent/p.path
    assert dest.exists(), 'Broken local reference: '+ref

def schemas(s):
    return [json.loads(x) for x in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',s,re.S)]
products=[x for g in schemas(markup) for x in g.get('@graph',[g]) if x.get('@type')=='Product']
assert len(products)==1
p=products[0]
assert (p['sku'],p['name'],p['url'],p['color'],p['category'])==('GMT-019','GRIPORA PaceLite',url,'Black','Short-Finger Cycling Gloves')
assert p['image']==['https://griporagloves.com/'+asset]
assert 'offers' not in p and 'aggregateRating' not in p
short=category.split('id="shortfinger"',1)[1].split('</section>',1)[0]
full=category.split('id="fullfinger"',1)[1].split('</section>',1)[0]
assert short.count('href="/'+rel+'"')==3 and rel not in full
assert short.count('<article class="model reveal">')==5 and full.count('<article class="model reveal">')==14
assert 'SHORT-FINGER / 05 STYLES' in category and 'SHORT-FINGER ROAD · 05' in category and '19 MODELS' in category
listing=[x for x in schemas(category) if x.get('@type')=='ItemList']
assert len(listing)==1 and listing[0]['numberOfItems']==19
assert len({i['url'] for i in listing[0]['itemListElement']})==19
assert listing[0]['itemListElement'][-1]['url']==url
ns='{http://www.sitemaps.org/schemas/sitemap/0.9}'
urls=[x.text for x in ET.parse(root/'sitemap.xml').findall('.//'+ns+'loc')]
assert len(urls)==len(set(urls))==72 and urls.count(url)==1
print('PACELITE_PASS: original 2048px WebP, 5 short-finger styles, model and category schema, links and sitemap verified')

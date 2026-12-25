"""Check photo provenance records and responsive hero delivery."""
import json, re
from PIL import Image
from playwright.sync_api import sync_playwright
from test_support import ROOT,active_paths,site_server
assets=json.loads((ROOT/'data/photo_assets.json').read_text(encoding='utf8'))
credits=json.loads((ROOT/'data/credits.json').read_text(encoding='utf8'))
for key,row in assets.items():
 assert row['license_url'].startswith('https://creativecommons.org/')
 assert credits[key]['artist']==row['author']
 assert credits[key]['license_url']==row['license_url']
 for size in ('l','m'):
  with Image.open(ROOT/f'assets/img/{key}-{size}.webp') as im:
   assert im.width<=row['downloaded_width'] and im.height<=row['downloaded_height']
# published pages use only VOYZ's own photos, never the licensed archive ones
own={r['key'] for r in json.loads((ROOT/'data/owned_media.json').read_text(encoding='utf8'))}
for page in [ROOT/l/x/'index.html' for l in ('','en') for x in active_paths()]:
 for name in re.findall(r'assets/img/([\w-]+)\.webp',page.read_text(encoding='utf8')):
  key=re.sub(r'-(l|m|mobile|\d+)$','',name)
  assert key in own and key not in assets,f'{page}: {name} is not an own photo'
with site_server() as u,sync_playwright() as p:
 b=p.chromium.launch()
 for lang in ('','en/'):
  for width,dpr in ((390,2),(1920,2)):
   c=b.new_context(viewport={'width':width,'height':920},device_scale_factor=dpr,reduced_motion='reduce');q=c.new_page();q.goto(u+'/'+lang,wait_until='networkidle')
   assert q.locator('.hero video').count()==0
   hero=q.locator('.hero .bg img');assert hero.evaluate('(e)=>e.complete&&e.naturalWidth>=1080')
   assert ('mobile' if width==390 else '3024') in hero.evaluate('(e)=>e.currentSrc')
   q.screenshot(path=str(ROOT/f'shots/own-hero-{width}-{lang.replace("/","") or "ru"}.png'))
   assert q.locator('a[href*="credits/"]').count()==0
   assert q.request.get(u+'/'+lang+'credits/').status==404
   c.close()
 b.close()
print('PASS: photo files, no upscaling, own photos only, source records and RU/EN responsive hero')

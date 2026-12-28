import warnings; warnings.filterwarnings('ignore')
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge'); g = b.new_page(viewport={'width': 1500, 'height': 900}, device_scale_factor=1.25, locale='ko-KR')
    g.goto('http://localhost:18088/', wait_until='load'); g.wait_for_timeout(2500); g.evaluate('() => { location.hash = "#/flows" }'); g.wait_for_timeout(4000)
    g.locator('button:visible, a:visible').filter(has_text='출장비 정산').first.click(); g.wait_for_timeout(2500); g.screenshot(path='시험/f1.jpg', type='jpeg', quality=88)
    g.get_by_text('전체 흐름', exact=True).locator('visible=true').first.click(); g.wait_for_timeout(2500); g.screenshot(path='시험/f2.jpg', type='jpeg', quality=88); b.close(); print('찍음')

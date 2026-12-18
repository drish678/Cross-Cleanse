"""Take a real screenshot of the "Your routine" page for the home page showcase.

Runs the app locally, answers the quiz with a sample profile, and saves
static/img/showcase-routine.webp. Re-run this whenever the results page changes:
    pip install playwright && playwright install chromium
    python scripts/make_showcase.py
"""
import os, subprocess, sys, time
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = '5199'
env = {k: v for k, v in os.environ.items() if k != 'DATABASE_URL'}   # never log events to the real database
env.update(PORT=PORT, EVENTS_PATH=os.path.join('/tmp', 'showcase-events.jsonl'))
srv = subprocess.Popen([sys.executable, 'app.py'], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(3)
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 1280, 'height': 800}, device_scale_factor=2, reduced_motion='reduce')
        pg.goto(f'http://127.0.0.1:{PORT}/')
        pg.wait_for_timeout(800)
        pg.evaluate("showSection('quiz')")
        for sel in ['[data-value=dry]', '#step-1 .step-next', '[data-value=dryness]', '[data-value=dullness]',
                    '[data-value=aging]', '#step-2 .step-next', '[data-value=mid]', '#step-3 .step-next',
                    '[data-value=fragrance_free]', '#step-4 .step-next', '[data-value=beginner]', '#step-5 .step-next',
                    '[data-value=retinol]', '#step-6 .step-next']:
            pg.click(sel)
            pg.wait_for_timeout(100)
        pg.wait_for_selector('#section-results.active')
        pg.mouse.move(0, 0)
        pg.wait_for_timeout(1200)
        out = os.path.join(ROOT, 'static', 'img', 'showcase-routine.png')
        pg.screenshot(path=out)
        b.close()
finally:
    srv.terminate()

import cv2
im = cv2.imread(out)
cv2.imwrite(out.replace('.png', '.webp'), im, [cv2.IMWRITE_WEBP_QUALITY, 88])
small = cv2.resize(im, (im.shape[1] // 2, im.shape[0] // 2), interpolation=cv2.INTER_AREA)
cv2.imwrite(out.replace('.png', '-800.webp'), cv2.resize(im, (800, 500), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 88])
os.remove(out)
print('saved', out.replace('.png', '.webp'), im.shape)

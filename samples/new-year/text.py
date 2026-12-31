#!/usr/bin/env python3
"""The text layers of the animated New Year greeting, each a tight transparent PNG in the house font."""
import os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'templates'))
import quickmark as QM
INK, AZURE, BODY = (244, 243, 255), (40, 182, 246), (201, 200, 230)
L = {'main': ('كل عام وأنتم بخير', 'Bold', 136, INK), 'second': ('عام جديد سعيد من ديجيتال لاونج', 'Bold', 64, AZURE),
     'third': ('معكم في 2027 بكل أخبار الألعاب', 'Medium', 52, BODY), 'load': ('جارٍ تحميل عام 2027', 'Bold', 64, INK),
     'second_a': ('عام 2027 سعيد من ديجيتال لاونج', 'Bold', 64, AZURE), 'third_a': ('نلتقي في عام جديد من أخبار الألعاب', 'Medium', 52, BODY),
     'name': (QM.NAME, 'Bold', 54, INK), 'handle': (QM.HANDLE, 'Medium', 38, BODY)}
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for k, (t, w, z, c) in L.items():
    im = Image.new('RGBA', (1400, 400), c + (0,)); d = ImageDraw.Draw(im)
    d.text((700, 200), t, font=QM.font(w, z), fill=c + (255,), anchor='mm', **({} if k == 'handle' else QM.AR))
    im = im.crop(im.getchannel('A').getbbox()); im.save(f'{out}/{k}.png'); print(k, im.size)
m, k = QM.round_mark(132); m.putalpha(k); m.save(f'{out}/mark.png')

"""sheet.py out.png in.png...  contact sheet, 4 per row"""
import sys
from PIL import Image
ims = [Image.open(p).convert('RGB') for p in sys.argv[2:]]
w, h = max(i.width for i in ims), max(i.height for i in ims)
n = min(4, len(ims)); out = Image.new('RGB', (n*(w+4), -(-len(ims)//n)*(h+4)), (255, 0, 255))
for k, i in enumerate(ims): out.paste(i, (k % n*(w+4), k//n*(h+4)))
out.save(sys.argv[1])

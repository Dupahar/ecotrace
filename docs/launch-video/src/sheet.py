import sys
from PIL import Image
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ims = [Image.open(p).convert("RGB") for p in sys.argv[4:]]
ims = [im.resize((w, int(im.height * w / im.width))) for im in ims]
h = max(im.height for im in ims); rows = (len(ims) + cols - 1) // cols
S = Image.new("RGB", (cols * (w + 8), rows * (h + 8)), "white")
for i, im in enumerate(ims):
    S.paste(im, ((i % cols) * (w + 8), (i // cols) * (h + 8)))
S.save(out)

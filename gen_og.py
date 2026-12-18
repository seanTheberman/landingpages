"""Generate branded 1200x630 Open Graph images for every page. Run once; output is committed."""
import json
import pathlib

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).parent
BANDS = ["#1e88e5", "#00843d", "#4caf48", "#b5d334", "#fdd20a", "#f7941d", "#ef4a23", "#b3191f"]
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def make(slug, name, out):
    img = Image.new("RGB", (1200, 630), "#062e1f")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 560, 1200, 630], fill="#041f15")
    x = 0
    for col in BANDS:
        d.rectangle([x, 560, x + 150, 630], fill=col)
        x += 150
    f_brand = ImageFont.truetype(FONT_B, 54)
    f_title = ImageFont.truetype(FONT_B, 92)
    f_sub = ImageFont.truetype(FONT_R, 40)
    d.rounded_rectangle([72, 66, 190, 128], 12, fill="#0b8a4a")
    d.text((96, 80), "BER", font=f_brand, fill="white")
    d.text((210, 82), name, font=f_brand, fill="#9be7c4")
    title = f"BER Cert {name}"
    while f_title.getlength(title) > 1050 and f_title.size > 50:
        f_title = ImageFont.truetype(FONT_B, f_title.size - 6)
    d.text((72, 220), title, font=f_title, fill="white")
    d.text((72, 360), "SEAI-registered BER assessors", font=f_sub, fill="#e6f4ec")
    d.text((72, 420), "Certs in est. 48 hours  ·  From est. €150  ·  Open Monday to Sunday", font=ImageFont.truetype(FONT_R, 34), fill="#9be7c4")
    img.save(out, "JPEG", quality=84)


def main():
    domains = json.loads((ROOT / "domains.json").read_text())["counties"]
    (ROOT / "og").mkdir(exist_ok=True)
    import re
    for slug in domains:
        for p in (ROOT / slug).glob("index.html"):
            title = re.search(r"<title>BER Cert (.*?) \|", p.read_text())
            if title:
                make(slug, title.group(1), ROOT / "og" / f"{slug}.jpg")
                print("og/" + slug + ".jpg")


if __name__ == "__main__":
    main()

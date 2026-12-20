"""One-off: build og-image.jpg (1200x630), icon-192.png and icon-512.png from the brand logo (WT-08).

Run with the project venv (Pillow is already pinned in backend/pyproject.toml):
    python scripts/make_share_assets.py
Output goes to frontend/public and is committed. This is the logo-based fallback; a real brand
image is owner item OA-WT5. No network, no new dependency.
"""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "frontend" / "public"
LOGO = PUBLIC / "brand" / "usam-logo.png"
TEAL = (13, 51, 61)  # #0d333d, same as theme-color
WHITE = (255, 255, 255)


def load_logo():
    img = Image.open(LOGO)
    if img.mode in ("LA", "RGBA", "P"):
        rgba = img.convert("RGBA")
        flat = Image.new("RGB", rgba.size, WHITE)
        flat.paste(rgba, mask=rgba.split()[3])
        return flat
    return img.convert("RGB")


def place(canvas, logo, box_w, box_h, top):
    scale = min(box_w / logo.width, box_h / logo.height)
    size = (round(logo.width * scale), round(logo.height * scale))
    resized = logo.resize(size, Image.LANCZOS)
    canvas.paste(resized, ((canvas.width - size[0]) // 2, top + (box_h - size[1]) // 2))


def main():
    logo = load_logo()

    og = Image.new("RGB", (1200, 630), WHITE)
    place(og, logo, 800, 400, 80)
    og.paste(TEAL, (0, 560, 1200, 630))
    og.save(PUBLIC / "og-image.jpg", "JPEG", quality=85, optimize=True)

    for px in (192, 512):
        icon = Image.new("RGB", (px, px), WHITE)
        pad = round(px * 0.12)
        place(icon, logo, px - 2 * pad, px - 2 * pad, pad)
        icon.save(PUBLIC / f"icon-{px}.png", "PNG", optimize=True)


if __name__ == "__main__":
    main()

"""Gera assets/icon.ico (icone do app e do instalador) sem dependencia externa alem do Pillow."""
from pathlib import Path

from PIL import Image, ImageDraw

OUT_DIR = Path(__file__).resolve().parent.parent / "assets"
SIZE = 256


def draw_icon() -> Image.Image:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Fundo arredondado escuro
    d.rounded_rectangle((8, 8, 248, 248), radius=56, fill=(22, 27, 36, 255))
    # Corpo da camera
    d.rounded_rectangle((36, 78, 220, 196), radius=24, fill=(0, 208, 156, 255))
    d.rounded_rectangle((92, 56, 164, 92), radius=10, fill=(0, 208, 156, 255))
    # Lente
    d.ellipse((86, 82, 170, 166), fill=(22, 27, 36, 255))
    d.ellipse((98, 94, 158, 154), fill=(190, 245, 230, 255))
    d.ellipse((114, 110, 142, 138), fill=(22, 27, 36, 255))
    # LED
    d.ellipse((190, 96, 206, 112), fill=(255, 90, 90, 255))
    return img


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    icon = draw_icon()
    icon.save(OUT_DIR / "icon.png")
    icon.save(
        OUT_DIR / "icon.ico",
        sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
    )
    print(f"Icone gerado em {OUT_DIR}")


if __name__ == "__main__":
    main()

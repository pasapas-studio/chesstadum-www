#!/usr/bin/env python3
"""Renders the brand images in static/ from the app's artwork, with Google Chrome (macOS).

    python3 scripts/brand/render.py

- app-icon.html: the app icon (AppIcon.icon's moss gradient and Knight layer, without the system's
  glass effect) at 1024 px, then static/apple-touch-icon.png (180), static/img/icon-192.png,
  static/img/icon-512.png and static/img/app-icon-256.webp.
- og.html: the Open Graph image for each language, static/img/og/og-<lang>.png (1200 x 630).
- static/favicon.ico from the favicon SVG.

knight.png is Chesstadum/Resources/AppIcon.icon/Assets/knight.png from the iOS repo. Needs
Google Chrome, plus cwebp and ImageMagick (brew install webp imagemagick).
"""
import json
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
STATIC = ROOT / "static"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def shoot(html, out, width, height):
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--default-background-color=00000000", f"--window-size={width},{height}",
                    f"--screenshot={out}", html.as_uri()], check=True, capture_output=True)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        icon = tmp / "app-icon.png"
        shoot(HERE / "app-icon.html", icon, 1024, 1024)
        for size, target in [(180, STATIC / "apple-touch-icon.png"), (192, STATIC / "img" / "icon-192.png"), (512, STATIC / "img" / "icon-512.png")]:
            subprocess.run(["magick", icon, "-resize", f"{size}x{size}", "-strip", target], check=True)
        subprocess.run(["cwebp", "-quiet", "-q", "85", "-resize", "256", "256", icon, "-o", STATIC / "img" / "app-icon-256.webp"], check=True)

        config = json.loads((ROOT / "config.json").read_text())
        template = (HERE / "og.html").read_text()
        (STATIC / "img" / "og").mkdir(parents=True, exist_ok=True)
        for lang in config["languages"]:
            strings = json.loads((ROOT / "content" / lang / "site.json").read_text())
            own = STATIC / "img" / "screens" / lang / "01-today-1000.webp"
            screen = own if own.exists() else STATIC / "img" / "screens" / "en" / "01-today-1000.webp"
            page = tmp / f"og-{lang}.html"
            page.write_text(template.replace("{{lang}}", lang).replace("{{tagline}}", strings["tagline"])
                            .replace("{{line}}", strings["line"]).replace("{{screen}}", screen.as_uri())
                            .replace("app-icon.png", icon.as_uri()))
            shoot(page, STATIC / "img" / "og" / f"og-{lang}.png", 1200, 630)
            subprocess.run(["magick", STATIC / "img" / "og" / f"og-{lang}.png", "-strip", "-quality", "92",
                            STATIC / "img" / "og" / f"og-{lang}.png"], check=True)

        subprocess.run(["magick", "-background", "none", "-density", "384", STATIC / "favicon.svg",
                        "-define", "icon:auto-resize=48,32,16", STATIC / "favicon.ico"], check=True)
    print("Rendered the icons, Open Graph images and favicon into static/")


if __name__ == "__main__":
    main()

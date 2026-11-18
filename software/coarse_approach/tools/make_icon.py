"""Render coarse_approach/assets/icon.svg to icon.ico (and a PNG preview at each size).

Run from the app folder:  .venv\\Scripts\\python tools\\make_icon.py
"""

import io
import os
from pathlib import Path
import re
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer


SIZES = (16, 24, 32, 48, 64, 128, 256)
PLAIN_UP_TO = 24        # the face turns to a smudge below this, so the smallest sizes go without it
ASSETS = Path(__file__).resolve().parents[1] / "coarse_approach" / "assets"


def render(renderer, size):
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return Image.open(io.BytesIO(bytes(data))).convert("RGBA")


def main(preview_dir=None):
    app = QGuiApplication.instance() or QGuiApplication([])
    source = (ASSETS / "icon.svg").read_text(encoding="utf-8")
    plain = re.sub(r"<!-- face -->.*?(?=<!-- sparkle)", "", source, flags=re.DOTALL)
    detailed, simple = (QSvgRenderer(QByteArray(text.encode("utf-8"))) for text in (source, plain))
    if not detailed.isValid() or not simple.isValid() or plain == source:
        raise SystemExit("icon.svg could not be read.")
    images = {size: render(simple if size <= PLAIN_UP_TO else detailed, size) for size in SIZES}
    images[256].save(ASSETS / "icon.ico", format="ICO", sizes=[(size, size) for size in SIZES],
                     append_images=[images[size] for size in SIZES if size != 256])
    if preview_dir:
        for size, image in images.items():
            image.save(Path(preview_dir) / f"icon_{size}.png")
    print(f"Wrote {ASSETS / 'icon.ico'}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)

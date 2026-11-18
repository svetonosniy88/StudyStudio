"""Package the app mark as a multi-resolution Windows icon."""
import struct
from pathlib import Path
from PySide6.QtCore import QByteArray, QBuffer, QIODevice, Qt
from PySide6.QtGui import QImage


def main():
    assets = Path(__file__).resolve().parent.parent / "studyqueues"
    mark = QImage(str(assets / "app.png"))
    if mark.isNull() or not mark.hasAlphaChannel() or mark.width() != mark.height():
        raise ValueError("app.png must be a square PNG with transparency")
    sizes = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)
    images = []
    for size in sizes:
        image = mark.scaled(size, size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        data = QByteArray()
        buffer = QBuffer(data)
        buffer.open(QIODevice.WriteOnly)
        image.save(buffer, "PNG")
        images.append(bytes(data))
    offset = 6 + len(images) * 16
    directory = bytearray(struct.pack("<HHH", 0, 1, len(images)))
    for size, data in zip(sizes, images):
        directory.extend(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset))
        offset += len(data)
    (assets / "app.ico").write_bytes(bytes(directory) + b"".join(images))


if __name__ == "__main__":
    main()

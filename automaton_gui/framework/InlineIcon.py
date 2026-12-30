from PySide6.QtCore import QBuffer, Qt
from PySide6.QtGui import QImage


def InlineIconUri(path: str, heightPx: int, pixelRatio: float) -> str:
    """The picture as tall as the text it stands in, for an <img> in rich text, which scales a bigger one badly.
    "" without a picture."""
    icon = QImage(path)
    if icon.isNull():
        return ""
    buffer = QBuffer()
    icon.scaledToHeight(round(heightPx * pixelRatio), Qt.TransformationMode.SmoothTransformation).save(buffer, "PNG")
    return f"data:image/png;base64,{buffer.data().toBase64().toStdString()}"


def InlineIconTag(uri: str, heightPx: int) -> str:
    return f'<img src="{uri}" height="{heightPx}" style="vertical-align: middle">'

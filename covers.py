"""Inspect publisher thumbnails once, retaining URLs and dimensions, never image bytes."""
import io
import re
import subprocess
from urllib.parse import urlparse, urlunparse

HOSTS = {
    "beforesandafters.com", "www.stashmedia.tv", "www.fxguide.com",
    "motionographer.com", "www.shortoftheweek.com", "media.shortverse.com",
    "directorsnotes.com", "i0.wp.com", "i1.wp.com", "i2.wp.com", "i.ytimg.com",
}


def dimensions(url):
    from PIL import Image
    parts = urlparse(url)
    if parts.scheme != "https" or parts.netloc not in HOSTS:
        return 0, 0
    try:
        raw = subprocess.check_output(
            ["curl", "--proto", "=https", "--max-time", "12", "--max-filesize", "9000000",
             "--connect-timeout", "5", "-fs", "--", url],
            stderr=subprocess.DEVNULL)
        with Image.open(io.BytesIO(raw)) as picture:
            return picture.size
    except (subprocess.CalledProcessError, OSError, ValueError, Image.DecompressionBombError):
        return 0, 0


def variants(url):
    parts = urlparse(url)
    if parts.hostname == "i.ytimg.com":
        if re.fullmatch(r"/vi/[\w-]{11}/hqdefault.jpg", parts.path):
            yield url.replace("/hqdefault.jpg", "/maxresdefault.jpg")
            yield url.replace("/hqdefault.jpg", "/sddefault.jpg")
    elif parts.hostname in {"i0.wp.com", "i1.wp.com", "i2.wp.com"}:
        origin, _, path = parts.path.lstrip("/").partition("/")
        if origin in HOSTS and path.startswith("wp-content/uploads/"):
            yield "https://" + origin + "/" + path
        yield urlunparse(parts._replace(query=""))
    elif "/wp-content/uploads/" in parts.path:
        full = re.sub(r"-\d{2,5}x\d{2,5}(?=\.(?:jpe?g|png|webp)$)", "", parts.path, flags=re.I)
        if full != parts.path:
            yield urlunparse(parts._replace(path=full))


def measure(row):
    metadata = row[8] if len(row) > 8 else {}
    if not row[5] or (len(row) > 8 and not metadata.get("check")):
        return row
    base = row[5]
    best, width, height = base, 0, 0
    for url in dict.fromkeys([*variants(base), base]):
        w, h = dimensions(url)
        if w >= 300 and min(w, h * 2) > min(width, height * 2):
            best, width, height = url, w, h
        if width >= 1280 and height >= 640:
            break
    if width:
        metadata.update(w=width, h=height, src=best if best != base else "")
        metadata.pop("check", None)
        if len(row) == 8:
            row.append(metadata)
    return row

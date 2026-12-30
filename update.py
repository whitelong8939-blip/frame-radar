"""Build FRAME, keeping one entry per URL. Run from the project directory."""
import concurrent.futures as cf
import hashlib
import html
import json
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from selection import keep
from covers import measure
import re
import subprocess
import sys
import tempfile
from urllib.parse import urlparse
from zipfile import ZipFile
import xml.etree.ElementTree as ET


FEEDS = {
    "Stash": "https://www.stashmedia.tv/feed/",
    "Directors Notes": "https://directorsnotes.com/feed/",
    "befores & afters": "https://beforesandafters.com/feed/",
    "Short of the Week": "https://www.shortoftheweek.com/feed/",
    "Motionographer": "https://motionographer.com/feed/",
    "fxguide": "https://www.fxguide.com/feed/",
}
CHANNELS = {
    "BBC Earth": "UCwmZiChSryoWQCZMIQezgTg",
    "何同学": "UCwffSP9kO8pMZVr1Ugqvbzw",
    "Kurzgesagt": "UCsXVk37bltHxD1rDPwtNM8Q",
    "Corridor Crew": "UCSpFnDQr88xCZ80N-X7t0nQ",
    "Apple": "UCE_M8A5yxnLfW0KghEeajjw",
}
SOURCES = {**FEEDS, **{k: "https://www.youtube.com/feeds/videos.xml?channel_id=" + v
                       for k, v in CHANNELS.items()}}
DATA = Path("data.json")
CST = timezone(timedelta(hours=8))
MODEL = "translate-en_zh-1_9"
CHECKSUM = "433e7c4f034d87fbe2353161e05f18646d7999452f801a4e1f0378522b9850ab"


def fetch(url, output=None):
    args = ["curl", "-fsSL", "--proto", "=https", "--max-redirs", "4",
            "--connect-timeout", "8", "--max-time", "110" if output else "18",
            "--max-filesize", "100000000" if output else "6000000"]
    if output:
        args += ["--retry", "2", "-o", str(output)]
    return subprocess.check_output(args + ["--", url])


def text(raw):
    clean = html.unescape(re.sub(r"<[^>]*>", " ", raw or ""))
    return " ".join(clean.split())


def summary(raw):
    excerpt = re.split(r" #| Subscribe:| The post |\[Watch\]|https?://|\[Read more\]", text(raw))[0].strip()
    if excerpt.startswith('#'):
        return ''
    if re.match(r"^(?:Our videos are made possible|Avoid your blindspots|Sources & further reading|"
                r"Sponsor(?:ed)? (?:by|segment)|Try .{0,55} for free|Sign up for)", excerpt, re.I):
        return ""
    if len(excerpt) <= 210:
        return excerpt
    end = excerpt.rfind(". ", 40, 210)
    return excerpt[:end+1] if end > 0 else excerpt[:205].rsplit(" ", 1)[0] + "…"


def items(name):
    raw = fetch(SOURCES[name])
    if name == "Motionographer":
        # Unescaped query string separators in media:content URLs.
        raw = re.sub(rb'&(?!amp;|lt;|gt;|#|quot;|apos;)', b'&amp;', raw)
    feed = ET.fromstring(raw)
    if name in CHANNELS:
        for entry in feed.findall("{*}entry")[:10]:
            vid = entry.findtext("{*}videoId", "")
            if not re.fullmatch(r"[\w-]{11}", vid):
                continue
            date = datetime.fromisoformat(entry.findtext("{*}published")).astimezone(CST)
            yield [name, text(entry.findtext("{*}title")),
                   summary(entry.findtext(".//{*}description")),
                   "https://www.youtube.com/watch?v=" + vid, date.date().isoformat(),
                   f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"]
        return
    for entry in feed.findall(".//item")[:16]:
        url = entry.findtext("link", "").strip()
        if not url.startswith("https://") or urlparse(url).hostname != urlparse(SOURCES[name]).hostname:
            continue
        title = text(entry.findtext("title"))
        if not title or "t-shirt" in title.lower():
            continue
        date = parsedate_to_datetime(entry.findtext("pubDate")).astimezone(CST)
        img = next((m.get("url") for m in entry.findall("{*}content")
                    if m.get("url", "").startswith("https://") and m.get("medium") != "video"), "")
        yield [name, title, summary(entry.findtext("description")), url, date.date().isoformat(), img]


def source(name):
    try:
        rows = list(items(name))
        print(name, len(rows), flush=True)
        return rows
    except Exception as exc:
        print(name, str(exc), file=sys.stderr)
        return []


def cover(row):
    if not row[5]:
        try:
            doc = fetch(row[3]).decode(errors="ignore")
            match = re.search(r"""og:image["']\s+content=["'](https?://[^"']+)""", doc)
            if match:
                row[5] = html.unescape(match[1]).replace("http://", "https://", 1)
        except subprocess.CalledProcessError:
            pass
    return row


def translate(rows):
    """Use the OPUS EN-ZH weights distributed by Argos, with a CPU-only runtime."""
    import ctranslate2
    import sentencepiece
    with tempfile.TemporaryDirectory() as tmp:
        package = Path(tmp) / "model.zip"
        fetch(f"https://argos-net.com/v1/{MODEL}.argosmodel", package)
        if hashlib.sha256(package.read_bytes()).hexdigest() != CHECKSUM:
            raise ValueError("Translation model checksum mismatch")
        with ZipFile(package) as archive:
            archive.extractall(tmp)
        folder = Path(tmp) / MODEL
        tok = sentencepiece.SentencePieceProcessor(model_file=str(folder / "sentencepiece.model"))
        engine = ctranslate2.Translator(str(folder / "model"), device="cpu", intra_threads=2)
        batch = [r[j] for r in rows for j in (1, 2)]
        cleaned = [re.sub(r"\s*\|\s*(?:BBC Earth|Planet Earth III).*", "", s) for s in batch]
        encoded = [tok.encode(s, out_type=str) for s in cleaned]
        output = engine.translate_batch(encoded, max_batch_size=10, beam_size=3,
                                        repetition_penalty=1.08, max_decoding_length=160)
        for i, row in enumerate(rows):
            for j in range(2):
                tok_ids = output[2*i+j].hypotheses[0]
                decoded = "".join(tok_ids).replace("▁", " ").strip()
                if re.search(r"原始内容存档|原文存档|原始内容归档", decoded):
                    decoded = re.sub(r"^.*?\)\.?\s*", "", decoded, count=1)
                decoded = decoded.replace("长尾马戏团", "长尾猕猴").replace("苹果卫视", "Apple Watch")
                if re.search(r"[一-鿿]{2,}", row[j+1]):
                    decoded = row[j+1]
                row.append((decoded or row[j+1]) if row[j+1] else "")


def update(old):
    known = {r[3] for r in old}
    videos = {(r[0], r[1].casefold(), r[4]) for r in old if r[0] in CHANNELS}
    new = []
    with cf.ThreadPoolExecutor(4) as pool:
        batches = list(pool.map(source, SOURCES))
        if not any(batches):
            raise RuntimeError("All feeds unavailable. Existing publication preserved.")
        for row in sorted((r for batch in batches for r in batch), key=lambda r: r[4], reverse=True):
            video = (row[0], row[1].casefold(), row[4])
            if row[0] in CHANNELS and video in videos:
                continue
            if row[3] not in known and keep(row):
                if row[0] in CHANNELS:
                    videos.add(video)
                known.add(row[3])
                new.append(row)
        new = list(pool.map(cover, new[:50]))
    if new:
        translate(new)
    new = [r for r in new if keep(r)]
    print(f"New: {len(new)}. Archive: {len(old)+len(new)}")
    archive = sorted(new + old, key=lambda r: r[4], reverse=True)
    with cf.ThreadPoolExecutor(4) as pool:
        archive = list(pool.map(measure, archive))
    added = datetime.now(CST).isoformat(timespec="seconds")
    for row in new:
        if len(row) == 8:
            row.append({})
        row[8]["added"] = added
    print(f"HD covers: {sum(len(r)>8 and r[8].get('w',0)>=1200 and r[8].get('h',0)>=600 for r in archive)}")
    return archive


def build(rows):
    rows = [r for r in rows if keep(r)]
    if not rows or not all(len(r) in (8, 9) and r[3].startswith("https://")
                           and re.fullmatch(r"\d{4}-\d{2}-\d{2}", r[4]) for r in rows):
        raise ValueError("Invalid or empty collection")
    data = json.dumps(rows, ensure_ascii=False, indent=1)
    template = Path("template.html").read_text()
    page = template.replace("DATA_HERE", data.replace("<", r"\u003c"))
    DATA.write_text(data)
    Path("index.html").write_text(page)


if __name__ == "__main__":
    previous = json.loads(DATA.read_text()) if DATA.exists() else []
    previous = [r for r in previous if keep(r)]
    build(previous if "build" in sys.argv else update(previous))

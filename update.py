"""Build FRAME, keeping one entry per URL. Run from the project directory."""
import concurrent.futures as cf
import hashlib
import html
import json
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
import macro
from selection import keep
from covers import measure
import re
import os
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
    **{name: channel[0] for name, channel in macro.CHANNELS.items()},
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
    return subprocess.check_output(args + ["--", url], stderr=subprocess.PIPE)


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


def video_summary(name, raw):
    if name not in macro.CHANNELS:
        return summary(raw)
    # Descriptions often start with a paid promotion or an external URL.
    for part in (raw or "").splitlines():
        line = summary(part)
        if len(line) >= 30 and not re.search(
                r"^(?:go to|visit |watch (?:my|the|this)|check out|get |find out more|"
                r"sign up|save |join |follow |subscribe|support |head to|use (?:my|code))|"
                r"\b(?:sponsor\w*|patreon|nebula\.tv|merch|discount|free trial|promo code)\b",
                line, re.I):
            return line
    return ""


def failure_code(exc):
    if isinstance(exc, subprocess.CalledProcessError):
        status = re.search(rb"returned error: (\d{3})", exc.stderr or b"")
        return "HTTP " + status[1].decode() if status else f"curl {exc.returncode}"
    return type(exc).__name__


def feed_bytes(name):
    try:
        return fetch(SOURCES[name])
    except subprocess.CalledProcessError as exc:
        if name not in CHANNELS or failure_code(exc) != "HTTP 404":
            raise
        # An uploads playlist is another public Atom feed for this channel.
        return fetch("https://www.youtube.com/feeds/videos.xml?playlist_id=UU" + CHANNELS[name][2:])


def page_json(doc, field):
    match = re.search(r"\b" + field + r"\s*=\s*(?=\{)", doc)
    if not match:
        return {}
    return json.JSONDecoder().raw_decode(doc, match.end())[0]


def public_videos(name, known):
    """Use public video metadata only when the Atom service is unavailable."""
    channel = CHANNELS[name]
    doc = fetch(f"https://www.youtube.com/channel/{channel}/videos").decode(errors="replace")
    page = page_json(doc, "ytInitialData")
    tabs = page.get("contents", {}).get("twoColumnBrowseResultsRenderer", {}).get("tabs", [])
    owner = page.get("metadata", {}).get("channelMetadataRenderer", {}).get("externalId")
    if owner and owner != channel:
        raise ValueError("Unexpected channel ID")
    listed = {}
    for tab in tabs:
        listing = tab.get("tabRenderer", {}).get("content", {}).get("richGridRenderer", {})
        for item in listing.get("contents", []):
            video = item.get("richItemRenderer", {}).get("content", {})
            lockup = video.get("lockupViewModel", {})
            renderer = video.get("videoRenderer", {})
            vid = (renderer.get("videoId") or
                   (lockup.get("contentId") if lockup.get("contentType") == "LOCKUP_CONTENT_TYPE_VIDEO" else ""))
            if vid and re.fullmatch(r"[\w-]{11}", vid) and not renderer.get("upcomingEventData"):
                title = renderer.get("title", {})
                label = lockup.get("metadata", {}).get("lockupMetadataViewModel", {}).get("title", {})
                listed[vid] = (label.get("content") or title.get("simpleText") or
                               "".join(p.get("text", "") for p in title.get("runs", [])))
    if not listed:
        raise ValueError("No public videos found")
    for vid, heading in list(listed.items())[:8]:
        url = "https://www.youtube.com/watch?v=" + vid
        if url in known:
            continue
        doc = fetch(url).decode(errors="replace")
        page = page_json(doc, "ytInitialPlayerResponse")
        info = page.get("videoDetails", {})
        metadata = page.get("microformat", {}).get("playerMicroformatRenderer", {})
        date = metadata.get("publishDate") or metadata.get("uploadDate")
        if info.get("isUpcoming") or info.get("isLiveContent"):
            continue
        if info and (info.get("channelId") != channel or info.get("videoId") != vid):
            continue
        # The verified channel listing can supply a public title without an
        # exact publication date. Never invent a date from "two weeks ago".
        title = text(info.get("title") or (heading if owner == channel else ""))
        if not title:
            continue
        published = ""
        if date:
            stamp = datetime.fromisoformat(date)
            published = (stamp.astimezone(CST) if stamp.tzinfo else stamp).date().isoformat()
        yield [name, title, video_summary(name, info.get("shortDescription")),
               url, published, f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"]


def items(name, known=frozenset()):
    try:
        raw = feed_bytes(name)
    except subprocess.CalledProcessError as exc:
        if name not in macro.CHANNELS or failure_code(exc) not in (
                "HTTP 404", "HTTP 500", "HTTP 502", "HTTP 503", "HTTP 504"):
            raise
        yield from public_videos(name, known)
        return
    if name == "Motionographer":
        # Unescaped query string separators in media:content URLs.
        raw = re.sub(rb'&(?!amp;|lt;|gt;|#|quot;|apos;)', b'&amp;', raw)
    feed = ET.fromstring(raw)
    if name in CHANNELS:
        channel_id = feed.findtext("{*}channelId") or feed.findtext("{*}author/{*}uri", "").split("/")[-1]
        for entry in feed.findall("{*}entry")[:10]:
            if name in macro.CHANNELS:
                owner = entry.findtext("{*}channelId") or channel_id
                if owner not in (CHANNELS[name], CHANNELS[name][2:]):
                    raise ValueError("Unexpected channel ID")
            vid = entry.findtext("{*}videoId", "")
            if not re.fullmatch(r"[\w-]{11}", vid):
                continue
            if name in macro.CHANNELS and any("/shorts/" in link.get("href", "")
                                               for link in entry.findall("{*}link")):
                continue
            date = datetime.fromisoformat(entry.findtext("{*}published")).astimezone(CST)
            yield [name, text(entry.findtext("{*}title")),
                   video_summary(name, entry.findtext(".//{*}description")),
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


def source(name, known=frozenset()):
    try:
        rows = list(items(name, known))
        print(name, len(rows), flush=True)
        return rows, ""
    except Exception as exc:
        code = failure_code(exc)
        print(name, code, file=sys.stderr)
        return [], code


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
    undated = {r[3]: r for r in old if not r[4]}
    videos = {(r[0], r[1].casefold(), r[4]) for r in old if r[0] in CHANNELS}
    new = []
    with cf.ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda name: source(name, known), SOURCES))
        batches = [batch for batch, error in results]
        report = ", ".join(f"{name} " + (error or f"{sum(keep(r) for r in batch)}/{len(batch)}")
                           for name, (batch, error) in zip(SOURCES, results))
        if os.getenv("GITHUB_ACTIONS"):
            print(f"::notice title=Sources::Kept/received before deduplication: {report}", flush=True)
        if not any(batches):
            raise RuntimeError("All feeds unavailable. Existing publication preserved.")
        epic_added = False
        for row in sorted((r for batch in batches for r in batch), key=lambda r: r[4], reverse=True):
            video = (row[0], row[1].casefold(), row[4])
            if row[3] in undated and row[4] and row[0] == undated[row[3]][0]:
                undated[row[3]][4] = row[4]
                videos.add(video)
            if row[0] in CHANNELS and video in videos:
                continue
            if row[0] == "Epic Spaceman" and epic_added:
                continue
            if row[3] not in known and keep(row):
                if row[0] == "Epic Spaceman":
                    epic_added = True
                if row[0] in CHANNELS:
                    videos.add(video)
                known.add(row[3])
                new.append(row)
        new = list(pool.map(cover, new[:50]))
    if new:
        translate(new)
    new = [r for r in new if keep(r)]
    for row in new:
        if row[0] in macro.CHANNELS and not row[7]:
            row[7] = row[0] + " 出品。原频道未提供可用的文字简介。"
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
                           and (re.fullmatch(r"\d{4}-\d{2}-\d{2}", r[4]) or
                                (r[4] == "" and r[0] in macro.CHANNELS)) for r in rows):
        raise ValueError("Invalid or empty collection")
    data = json.dumps(rows, ensure_ascii=False, indent=1)
    template = Path("template.html").read_text()
    channels = json.dumps(macro.CHANNELS, ensure_ascii=False)
    page = template.replace("MACRO_HERE", channels.replace("<", r"\u003c"))
    page = page.replace("SOURCES_HERE", json.dumps(list(SOURCES), ensure_ascii=False))
    page = page.replace("DATA_HERE", data.replace("<", r"\u003c"))
    DATA.write_text(data)
    Path("index.html").write_text(page)


if __name__ == "__main__":
    previous = json.loads(DATA.read_text()) if DATA.exists() else []
    previous = [r for r in previous if keep(r)]
    build(previous if "build" in sys.argv else update(previous))

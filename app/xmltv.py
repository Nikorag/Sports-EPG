# We only build XML here and never parse untrusted XML, so the stdlib module is fine.
import xml.etree.ElementTree as ET  # nosec B405

from .schedule import get_tz


def _ts(dt, tz) -> str:
    return dt.astimezone(tz).strftime("%Y%m%d%H%M%S %z")


def render(channels: list[dict], progs: dict[str, list[dict]], settings: dict, abs_url) -> bytes:
    """channels: config dicts; progs: channel id -> programmes; abs_url: str -> absolute URL."""
    lang = settings.get("language") or "en"
    root = ET.Element("tv", {"generator-info-name": "sports-xmltv"})
    for ch in channels:
        c = ET.SubElement(root, "channel", {"id": ch["id"]})
        ET.SubElement(c, "display-name", {"lang": lang}).text = ch["name"]
        if ch.get("logo"):
            ET.SubElement(c, "icon", {"src": abs_url(ch["logo"])})
    for ch in channels:
        tz = get_tz(ch.get("timezone"), settings["timezone"])
        for p in progs.get(ch["id"], []):
            e = ET.SubElement(root, "programme", {"start": _ts(p["start"], tz),
                                                  "stop": _ts(p["end"], tz), "channel": ch["id"]})
            ET.SubElement(e, "title", {"lang": lang}).text = p["title"]
            if p["desc"]:
                ET.SubElement(e, "desc", {"lang": lang}).text = p["desc"]
            for cat in ["Sports"] + p["category"] if p["game"] else ["Sports"]:
                ET.SubElement(e, "category", {"lang": lang}).text = cat
            if p["icon"]:
                ET.SubElement(e, "icon", {"src": abs_url(p["icon"])})
    ET.indent(root)
    body = ET.tostring(root, encoding="utf-8")
    return b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE tv SYSTEM "xmltv.dtd">\n' + body

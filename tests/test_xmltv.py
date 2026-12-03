import xml.etree.ElementTree as ET
from datetime import UTC, datetime

from app import xmltv

from .conftest import channel, settings


def prog(title="Chelsea v Arsenal", game=True, icon="https://img/c.png", desc="d"):
    return {"start": datetime(2026, 12, 2, 19, 45, tzinfo=UTC),
            "end": datetime(2026, 12, 2, 21, 45, tzinfo=UTC), "title": title, "desc": desc,
            "icon": icon, "game": game, "category": ["Soccer", "Premier League"] if game else []}


def render(progs, ch=None, st=None, abs_url=lambda u: u):
    ch = ch or channel()
    return xmltv.render([ch], {ch["id"]: progs}, st or settings(), abs_url)


def test_output_is_well_formed_xmltv():
    out = render([prog()])
    assert out.startswith(b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE tv SYSTEM "xmltv.dtd">')
    root = ET.fromstring(out)
    assert root.tag == "tv"
    c = root.find("channel")
    assert c.get("id") == "arsenal.eng.1" and c.find("display-name").text == "Arsenal"
    assert c.find("icon").get("src") == "https://img/arsenal.png"
    p = root.find("programme")
    assert p.get("channel") == "arsenal.eng.1" and p.find("title").text == "Chelsea v Arsenal"
    assert [x.text for x in p.findall("category")] == ["Sports", "Soccer", "Premier League"]


def test_times_use_the_channel_time_zone():
    p = ET.fromstring(render([prog()], ch=channel(timezone="America/New_York"))).find("programme")
    assert p.get("start") == "20261202144500 -0500" and p.get("stop") == "20261202164500 -0500"
    p = ET.fromstring(render([prog()], st=settings(timezone="Europe/London"))).find("programme")
    assert p.get("start") == "20261202194500 +0000"


def test_offline_programmes_only_get_the_sports_category():
    p = ET.fromstring(render([prog("Channel Offline", game=False)])).find("programme")
    assert [x.text for x in p.findall("category")] == ["Sports"]


def test_special_characters_are_escaped():
    out = render([prog(title="Tom & Jerry <FC> \"quoted\"", desc="a < b & c")])
    p = ET.fromstring(out).find("programme")
    assert p.find("title").text == 'Tom & Jerry <FC> "quoted"' and p.find("desc").text == "a < b & c"
    assert b"<FC>" not in out


def test_relative_logos_become_absolute():
    ch = channel(logo="/logos/a.png")
    out = render([prog(icon="/logos/b.png")], ch=ch, abs_url=lambda u: "http://host:8080/" + u.lstrip("/"))
    root = ET.fromstring(out)
    assert root.find("channel/icon").get("src") == "http://host:8080/logos/a.png"
    assert root.find("programme/icon").get("src") == "http://host:8080/logos/b.png"


def test_missing_icon_and_desc_are_omitted():
    p = ET.fromstring(render([prog(icon="", desc="")])).find("programme")
    assert p.find("icon") is None and p.find("desc") is None


def test_empty_guide_is_still_valid():
    root = ET.fromstring(xmltv.render([], {}, settings(), lambda u: u))
    assert root.tag == "tv" and not list(root)

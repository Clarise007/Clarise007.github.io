#!/usr/bin/env python3
"""Парсит XML-фид профиля Steam (https://steamcommunity.com/id/<vanity>/?xml=1)
и обновляет JSON со статусом «сейчас играю» для страницы /view/games/.

Использование:
    python3 tools/steam_status.py steam.xml data/steam.json

Если фид недоступен, приватный или в нём нет нужных полей — файл не трогаем,
чтобы на сайте остался прошлый статус.
"""
import json
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone


def text(root, tag):
    el = root.find(tag)
    if el is None or el.text is None:
        return None
    return el.text.strip() or None


def build(xml_path):
    root = ET.parse(xml_path).getroot()
    if root.tag != "profile":
        return None, "root is <%s>, not <profile>" % root.tag

    privacy = text(root, "privacyState")
    if privacy and privacy != "public":
        return None, "profile privacy is %s" % privacy

    state = text(root, "onlineState") or "offline"
    game = None
    info = root.find("inGameInfo")
    if info is not None:
        name = text(info, "gameName")
        appid = text(info, "gameID")
        if name:
            game = {
                "name": name,
                "appid": appid,
            }
            if appid:
                game["link"] = "https://store.steampowered.com/app/%s/" % appid
            elif text(info, "gameLink"):
                game["link"] = text(info, "gameLink")

    return {
        "name": text(root, "steamID"),
        "steamID64": text(root, "steamID64"),
        "state": state,
        "online": state != "offline",
        "game": game,
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }, None


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2

    xml_path, out_path = sys.argv[1], sys.argv[2]

    try:
        data, err = build(xml_path)
    except ET.ParseError as exc:
        data, err = None, "cannot parse XML: %s" % exc

    if data is None:
        print("steam status not updated: %s" % err)
        return 0

    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    old = None
    if os.path.exists(out_path):
        with open(out_path, encoding="utf-8") as fh:
            old = fh.read()
    if old == payload:
        print("steam status unchanged")
        return 0

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(payload)
    print("steam status written: %s (%s)" % (out_path, data["state"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

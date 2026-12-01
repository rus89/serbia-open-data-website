#!/usr/bin/env python3
"""Check live Android onboarding screens and write a side-by-side screenshot gallery."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET


# Package suffix, display name, scaffold RGB, and titles in swipe order.
APPS = {
    "udahni": ("Udahni", "fafafa", ["Dobrodošli", "Pregled", "Mapa", "Moji alergeni"]),
    "saobracajke": ("Saobracajke", "0a1628", [
        "Dobrodošli", "Pregled i poređenje", "Mapa i lista nezgoda", "Razumevanje podataka",
    ]),
    "rpg_claude": ("GeoAgro Srbija", "f5f2ec", ["Dobrodošli", "Pregled", "Opštine", "Trendovi", "Mapa"]),
}


def adb(serial, *args):
    return subprocess.check_output(["adb", "-s", serial, *map(str, args)], timeout=40)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def snapshot(serial, app):
    dump = adb(serial, "exec-out", "uiautomator", "dump", "/dev/tty")
    if b"<hierarchy" not in dump:
        # The accessibility bridge can briefly return a null root after a transition.
        time.sleep(0.5)
        dump = adb(serial, "exec-out", "uiautomator", "dump", "/dev/tty")
    start, end = dump.find(b"<hierarchy"), dump.find(b"</hierarchy>")
    require(start >= 0 and end >= start, f"Android UI dump unavailable: {dump[:200]!r}")
    root = ET.fromstring(dump[start:end + len(b"</hierarchy>")])
    nodes = [n for n in root.iter("node") if n.get("package") == f"com.serbiaOpenData.{app}"]
    require(nodes, f"{app} must be in the foreground")
    return nodes


def bounds(node):
    return tuple(map(int, re.findall(r"-?\d+", node.attrib["bounds"])))


def center(rect):
    left, top, right, bottom = rect
    return (left + right) // 2, (top + bottom) // 2


def label(node):
    return node.get("content-desc") or node.get("text", "")


def find(nodes, text):
    # Flutter can expose a page as one heading-and-description accessibility node.
    matches = [node for node in nodes if label(node).partition("\n")[0] == text]
    require(len(matches) == 1, f"Expected one visible {text!r}, found {len(matches)}")
    return matches[0]


def check_card(nodes, title, action, density):
    card = find(nodes, title)
    heading = bounds(card)
    frame = bounds(next(n for n in nodes if n.get("resource-id") == "android:id/content"))
    skip, advance = (find(nodes, name) for name in ("Preskoči", action))
    for button in (skip, advance):
        require(button.get("clickable") == button.get("enabled") == "true", f"{label(button)} is disabled")
    labels = {label(n) for n in nodes}
    require(not labels.intersection({"Nazad", "Kratak vodič", "Kratki vodič"}), "Unexpected header or Back button")
    require(("Počni" if action == "Dalje" else "Dalje") not in labels, "Unexpected extra primary action")

    left, right = bounds(skip), bounds(advance)
    if not label(card).partition("\n")[2].strip():
        body = [bounds(n) for n in nodes if label(n) and heading[3] < bounds(n)[1] < left[1]]
        require(any(abs(r[1] - heading[3] - 16 * density) <= 2 and
                    abs(center(r)[0] - center(frame)[0]) <= 2 for r in body),
                "Expected a centered description 16 dp below the heading")
    require(abs(center(heading)[0] - center(frame)[0]) <= 2, "Heading is off center")
    require(abs(left[0] - frame[0] - 24 * density) <= 2 and
            abs(frame[2] - right[2] - 24 * density) <= 2, "Expected 24 dp footer side insets")
    require(abs(center(left)[1] - center(right)[1]) <= 2 and
            center(left)[1] > frame[3] * 0.8, "Expected both actions in the bottom row")
    return left, right, frame


def check_dots(serial, left, right, density, background, page, count):
    # Android's raw screencap has a 12- or 16-byte header and packed RGBA/RGBX pixels.
    raw = adb(serial, "exec-out", "screencap")
    width, height, fmt = struct.unpack_from("<III", raw)
    offset = len(raw) - width * height * 4
    require(fmt in (1, 2) and offset in (12, 16), "Expected an Android RGBA/RGBX emulator screenshot")
    y = center(left)[1]
    row = memoryview(raw)[offset + 4 * width * y:offset + 4 * width * (y + 1)]
    bg = bytes.fromhex(background)
    require(row[0:3] == bg, f"Expected app background #{background}")
    between_buttons = range(left[2], right[0])
    runs = []
    for painted, pixels in groupby(between_buttons, key=lambda x: row[x * 4:x * 4 + 3] != bg):
        if painted:
            xs = list(pixels)
            runs.append((xs[0], xs[-1] + 1))
    widths = [end - start for start, end in runs]
    expected = [(16 if index == page else 8) for index in range(count)]
    require(len(widths) == count and all(abs(px / density - dp) <= 1.5 for px, dp in zip(widths, expected)),
            f"Expected dot widths {expected} dp, measured {[round(px / density, 1) for px in widths]}")
    require(abs((runs[0][0] + runs[-1][1] - width) / 2) <= 6 * density, "Progress dots are off center")
    require(all(abs((b[0] - a[1]) / density - 8) <= 1.5 for a, b in zip(runs, runs[1:])),
            "Expected 8 dp spaces between dots")


def swipe(serial, frame, forward):
    x1, _, x2, _ = frame
    y = center(frame)[1]
    # Travel past the page's midpoint even if a busy emulator drops fling events.
    near, far = x1 + (x2 - x1) // 8, x2 - (x2 - x1) // 8
    start, end = (far, near) if forward else (near, far)
    adb(serial, "shell", "input", "swipe", start, y, end, y, 300)
    time.sleep(0.45)


def capture(app, serial, output):
    name, background, titles = APPS[app]
    density_report = adb(serial, "shell", "wm", "density").decode()
    density = int(re.findall(r"density: (\d+)", density_report)[-1]) / 160
    for page, title in enumerate(titles):
        try:
            nodes = snapshot(serial, app)
            # Save the actual screen even when a layout assertion fails.
            (output / f"{app}-{page + 1}.png").write_bytes(adb(serial, "exec-out", "screencap", "-p"))
            action = "Počni" if page + 1 == len(titles) else "Dalje"
            left, right, frame = check_card(nodes, title, action, density)
            check_dots(serial, left, right, density, background, page, len(titles))
            if page == 0:
                swipe(serial, frame, forward=True)
                find(snapshot(serial, app), titles[1])
                swipe(serial, frame, forward=False)
                find(snapshot(serial, app), title)
            if action == "Dalje":
                adb(serial, "shell", "input", "tap", *center(right))
                time.sleep(0.45)
        except (ValueError, StopIteration, subprocess.SubprocessError) as error:
            raise ValueError(f"{name}, page {page + 1} ({title}): {error}") from error

    for title in reversed(titles[:-1]):
        swipe(serial, frame, forward=False)
        try:
            find(snapshot(serial, app), title)
        except ValueError as error:
            raise ValueError(f"{name}, swiping back to {title!r}: {error}") from error
    print(f"PASS {name}: {len(titles)} cards, swipe, actions, insets, palette and visible dots", flush=True)


def gallery(output, apps):
    rows = []
    for app in apps:
        name, _, titles = APPS[app]
        cards = "".join(f'<figure><img src="{app}-{i}.png" alt="{title}"><figcaption>{i}. {title}</figcaption></figure>'
                        for i, title in enumerate(titles, 1))
        rows.append(f"<section><h2>{name}</h2>{cards}</section>")
    html = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Onboarding comparison</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{font:16px system-ui;margin:1rem}main{display:flex;gap:1rem}section{flex:1;min-width:0}
h2{font-size:1.1rem}figure{margin:0 0 1rem}img{width:100%;max-height:70vh;object-fit:contain;background:#eee}
figcaption{text-align:center}</style><h1>Onboarding comparison</h1><main>"""
    (output / "index.html").write_text(html + "".join(rows) + "</main></html>", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for app, (name, _, _) in APPS.items():
        parser.add_argument("--" + app.replace("_", "-"), metavar="SERIAL", help=f"{name} emulator, open on card 1")
    parser.add_argument("--out", type=Path, default=Path(tempfile.gettempdir()),
                        help="Parent directory for the comparison (default: system temporary directory)")
    args = parser.parse_args()
    devices = {app: getattr(args, app) for app in APPS if getattr(args, app)}
    if not devices or len(set(devices.values())) != len(devices):
        parser.error("Pass one or more apps, each with its own emulator serial")
    args.out.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="onboarding-", dir=args.out))
    print(f"Saving screenshots to {output}", flush=True)
    with ThreadPoolExecutor(max_workers=len(devices)) as pool:
        jobs = [pool.submit(capture, app, serial, output) for app, serial in devices.items()]
        for job in jobs:
            job.result()
    gallery(output, devices)
    print(output / "index.html")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))

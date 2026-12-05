#!/usr/bin/env python3
"""Kiryana order engine CLI.

  python run.py <messages.txt>     process a file of messages, one per line:
                                   +92-3xx-xxxxxxx | message text
  python run.py --audio note.ogg --from +92-3xx-xxxxxxx
  python run.py --image list.jpg --from +92-3xx-xxxxxxx
  python run.py --reset            throw away state and start from data/

State lives in data/state.json so orders, stock, memory and the owner
queue persist between runs, exactly like the live system.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import engine as eng

ROOT = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(ROOT, "data", "state.json")


def load_state():
    if os.path.exists(STATE):
        with open(STATE) as f:
            return json.load(f)
    return eng.load_store(os.path.join(ROOT, "data"))


def save_state(store):
    # Atomic write: a crash mid-write must not corrupt state.json.
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(store, f, indent=1, ensure_ascii=False)
    os.replace(tmp, STATE)


def show(result):
    print("REPLY:", result["reply"])
    tr = result["trace"]
    print("  kind=%s | steps=%d | flags=%s | tokens=%s" % (
        result["kind"], len(tr["steps"]),
        [f["flag"] for f in tr["flags"]] or "-", tr["tokens"]))
    if result.get("order"):
        print("  order=%s status=%s total=Rs %s" % (
            result["order"]["id"], result["order"]["status"],
            result["order"]["total"]))


def main(argv):
    if "--reset" in argv:
        if os.path.exists(STATE):
            os.remove(STATE)
        print("State reset from data/ seed files.")
        return 0
    store = load_state()
    if "--audio" in argv or "--image" in argv:
        mode = "--audio" if "--audio" in argv else "--image"
        path = argv[argv.index(mode) + 1]
        phone = argv[argv.index("--from") + 1] if "--from" in argv else ""
        with open(path, "rb") as f:
            blob = f.read()
        if mode == "--audio":
            result = eng.process_audio(store, phone, blob, os.path.basename(path))
        else:
            result = eng.process_image(store, phone, blob)
        show(result)
        save_state(store)
        return 0
    if len(argv) < 2:
        print(__doc__)
        return 1
    with open(argv[1]) as f:
        lines = [l.strip() for l in f if l.strip()]
    for line in lines:
        if "|" not in line:
            print("SKIP (expected 'phone | text'):", line)
            continue
        phone, text = [p.strip() for p in line.split("|", 1)]
        print("\n>>> %s: %s" % (phone, text))
        show(eng.process_message(store, phone, text))
    save_state(store)
    summary = eng.daily_summary(store)
    print("\nDAILY SUMMARY:", summary)
    print("OWNER QUEUE:", [(q["id"], q["type"], q["status"])
                           for q in store["owner_queue"]])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

#!/usr/bin/env python3
"""
Parse README.md (the Big Ass Data Broker Opt-Out List) into a structured, machine-readable
data/badbool.json + data/badbool.csv, preserving the priority symbols, section, and opt-out links.

Intended to be contributed upstream (yaelwrites/Big-Ass-Data-Broker-Opt-Out-List) so the list
becomes programmatically usable while the README stays the human-facing source of truth.

The structured output inherits the README's license (CC BY-NC-SA 4.0) — it's a remix of the same
material. Attribution: Yael Grauer / BADBOOL.
"""
import json, re, os, csv

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(HERE, "README.md")
OUT_JSON = os.path.join(HERE, "data", "badbool.json")
OUT_CSV = os.path.join(HERE, "data", "badbool.csv")

SYMBOLS = {
    "💐": "crucial",
    "☠": "high-priority",
    "🎫": "requires-id",
    "📞": "requires-phone",
    "💰": "charges-money",
}
LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
# opt-out links are the ones whose anchor text or URL looks like an opt-out/removal/suppression
OPTOUT_HINT = re.compile(r"opt.?out|removal|remove|suppress|delete|do.?not.?sell|privacy", re.I)

def main():
    text = open(README, encoding="utf-8").read()
    # split on level-3 headers (### Name) but keep the current level-2 section as the category
    section = None
    entries = []
    cur = None
    for line in text.splitlines():
        h2 = re.match(r"^##\s+(.*)", line)
        h3 = re.match(r"^###\s+(.*)", line)
        if h2:
            section = h2.group(1).strip()
            continue
        if h3:
            if cur:
                entries.append(cur)
            raw = h3.group(1).strip()
            syms = [s for s in SYMBOLS if s in raw]
            name = raw
            for s in SYMBOLS:
                name = name.replace(s, "")
            name = name.strip()
            cur = {
                "name": name,
                "section": section or "",
                "priority": [SYMBOLS[s] for s in syms],
                "crucial": "💐" in syms,
                "high_priority": "☠" in syms,
                "requires_id": "🎫" in syms,
                "requires_phone": "📞" in syms,
                "charges_money": "💰" in syms,
                "opt_out_url": "",
                "links": [],
                "instructions": "",
            }
            continue
        if cur is not None and line.strip():
            # accumulate body
            cur["instructions"] = (cur["instructions"] + " " + line.strip()).strip()
            for label, url in LINK_RE.findall(line):
                cur["links"].append({"label": label.strip(), "url": url})
                # pick the first opt-out-looking link as the primary opt_out_url
                if not cur["opt_out_url"] and (OPTOUT_HINT.search(label) or OPTOUT_HINT.search(url)):
                    cur["opt_out_url"] = url
    if cur:
        entries.append(cur)

    # only keep entries under the actual broker sections (skip "Search Engines" intro etc. if no links)
    brokers = [e for e in entries if e["links"] or e["section"].lower() not in ("",)]
    # if no opt_out_url matched but there's exactly one link, use it
    for e in brokers:
        if not e["opt_out_url"] and len(e["links"]) == 1:
            e["opt_out_url"] = e["links"][0]["url"]
        # trim instructions to a sane length for the structured file
        e["instructions"] = e["instructions"][:500]

    meta = {
        "_meta": {
            "source": "Big Ass Data Broker Opt-Out List (BADBOOL), Yael Grauer",
            "source_url": "https://github.com/yaelwrites/Big-Ass-Data-Broker-Opt-Out-List",
            "license": "CC BY-NC-SA 4.0",
            "attribution": "Yael Grauer / BADBOOL",
            "generated_by": "scripts/parse_to_structured.py (machine-readable view of README.md)",
            "total": len(brokers),
            "with_opt_out_url": sum(1 for e in brokers if e["opt_out_url"]),
            "crucial": sum(1 for e in brokers if e["crucial"]),
        },
        "brokers": brokers,
    }
    json.dump(meta, open(OUT_JSON, "w"), indent=1, ensure_ascii=False)

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "section", "crucial", "high_priority", "requires_id",
                    "requires_phone", "charges_money", "opt_out_url"])
        for e in brokers:
            w.writerow([e["name"], e["section"], e["crucial"], e["high_priority"],
                        e["requires_id"], e["requires_phone"], e["charges_money"], e["opt_out_url"]])

    print(f"parsed {len(brokers)} brokers, {meta['_meta']['with_opt_out_url']} with opt-out URLs, "
          f"{meta['_meta']['crucial']} crucial → data/badbool.json + .csv")

if __name__ == "__main__":
    main()

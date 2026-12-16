"""Render every diagram into ../ (the diagrams folder).  Usage:  python3 build.py
All values live in data.py; the drawing code is in diagrams_*.py; primitives in lib.py."""
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

MODULES = ["diagrams_a", "diagrams_b", "diagrams_c", "diagrams_d", "guide_network", "guide_setup"]
FILES = {
    "d01": "01-platform-overview.html", "d02": "02-management-groups-policy.html", "d03": "03-hub-spoke-network.html",
    "d04": "04-ip-address-plan.html", "d05": "05-naming-and-tagging.html", "d06": "06-ai-gateway.html",
    "d07": "07-agent-landing-zone.html", "d08": "08-end-to-end-request.html", "d09": "09-identity-and-access.html",
    "d10": "10-delivery-pipelines.html", "d11": "11-observability-security.html", "d12": "12-lab-lifecycle-cost.html", "d13": "13-network-guide.html", "d14": "14-setup-guide.html",
}


def main():
    only = set(sys.argv[1:])
    built = []
    for m in MODULES:
        try:
            mod = importlib.import_module(m)
        except ModuleNotFoundError as e:
            if e.name == m:
                continue
            raise
        for fn, fname in FILES.items():
            if only and fn not in only:
                continue
            f = getattr(mod, fn, None)
            if f is None:
                continue
            with open(os.path.join(OUT, fname), "w", encoding="utf-8") as fh:
                fh.write(f())
            built.append(fname)
    if not only:
        built += importlib.import_module("docs_pages").build()
        with open(os.path.join(os.path.dirname(OUT), "index.html"), "w", encoding="utf-8") as fh:
            fh.write('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=diagrams/index.html">'
                     '<title>Zava — project context</title></head><body><p><a href="diagrams/index.html">Open the Zava diagrams and documents</a></p></body></html>\n')
        built.append("../index.html")
    idx = importlib.import_module("index_page")
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(idx.render())
    print("built:", ", ".join(built) + ", index.html")


if __name__ == "__main__":
    main()

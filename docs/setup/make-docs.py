"""Turns the app's walkthroughs into pages: python docs/setup/make-docs.py"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
guides = json.loads((HERE / "../../app/src/guides.json").read_text(encoding="utf-8"))
for name, guide in guides.items():
    if name == "_readme":
        continue
    lines = [f"# DayGoof server: {guide['title'][0].lower() + guide['title'][1:]}", "", guide["short"], "",
             "The pictures are simplified drawings, so the real pages can look a little different.", ""]
    for number, step in enumerate(guide["steps"], 1):
        lines += [f"## {number}. {step['title']}", "", step["text"].replace("this phone", "your phone"), ""]
        if "copy" in step:
            lines += [f"    {step['copy']}", ""]
        if "link" in step:
            lines += [f"**[Open the page]({step['link']})**", ""]
        lines += [f"![{step['title']}](../../app/assets/guides/{step['gif']}.gif)", ""]
    (HERE / f"{name}.md").write_text("\n".join(lines), encoding="utf-8")

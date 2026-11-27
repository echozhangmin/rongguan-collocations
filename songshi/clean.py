"""Clean the raw wikitext of the Songshi (宋史, 496 juan) from Wikisource.

Unlike the Siku Changbian, this edition is punctuated, so sentences can be
used as segmentation units (like the Zizhi tongjian pipeline).
 - {{header2|...}}  -> removed, but its section field (juan title, e.g.
   卷一百六十一 志第一百十四 職官一) is extracted into juan_meta.json
 - {{YL|X}}          -> X (era-year)
 - other templates (元朝作品, CBox, gap, ul, *) -> removed
 - -{X}- conversion marks -> X; [[a|b]] -> b; == headings == kept as text
Output: data/songshi_main.txt (one juan per line, punctuation kept),
data/manifest.json (juan numbers), data/juan_meta.json (juan -> category).
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
RAW = HERE / "data" / "raw_pages.json"

HEADER = re.compile(r"\{\{header2(.*?)\}\}", re.S)
NOTES = re.compile(r"\|notes\s*=")
CAT = re.compile(r"(本紀|志|表|列傳)")


def find_template_end(text, start):
    depth, i = 0, start
    while i < len(text) - 1:
        if text[i:i + 2] == "{{":
            depth += 1
            i += 2
        elif text[i:i + 2] == "}}":
            depth -= 1
            i += 2
            if depth == 0:
                return i
        else:
            i += 1
    return len(text)


def inner_of(tpl):
    body = tpl[2:-2]
    depth, buf = 0, ""
    for ch in body:
        if ch in "{[":
            depth += 1
        elif ch in "}]":
            depth -= 1
        if ch == "|" and depth == 0:
            return buf, body[len(buf) + 1:]
        buf += ch
    return buf, ""


def strip_md(s):
    return s.replace("'''", "").replace("''", "")


def render(content, keep_headings=True):
    out, i = [], 0
    while i < len(content):
        if content[i:i + 2] == "{{":
            end = find_template_end(content, i)
            tpl = content[i:end]
            name, rest = inner_of(tpl)
            name = name.strip()
            if name == "YL":
                out.append(rest.strip())
            elif name in ("gap", "CBox", "ul", "*", "元朝作品"):
                pass
            # unknown template: drop (header2 handled separately)
            i = end
        elif content[i:i + 2] == "[[":
            end = content.find("]]", i)
            end = len(content) if end == -1 else end + 2
            link = content[i + 2:end - 2]
            out.append(strip_md(link.split("|")[-1]))
            i = end
        elif content[i:i + 2] == "-{":
            end = content.find("}-", i)
            end = len(content) if end == -1 else end + 2
            inner = content[i + 2:end - 2]
            # -{A}->B- style pairs keep B; plain -{X}- keeps X
            m = re.match(r"([^>]*?)->(.*)", inner)
            out.append(strip_md(m.group(2) if m else inner))
            i = end
        else:
            out.append(content[i])
            i += 1
    return "".join(out)


def juan_meta(section_text):
    """Category label from the juan title, e.g. 志·職官 / 列傳."""
    s = strip_md(section_text)
    m = CAT.search(s)
    if not m:
        return "其他"
    cat = m.group(1)
    if cat == "志":
        # 志 name follows 志第一百十四: 職官一
        m2 = re.search(
            r"志第[零一二三四五六七八九十百]+\s*"
            r"([^\s一二三四五六七八九十百]{2,4})", s)
        return f"志·{m2.group(1)}" if m2 else "志"
    return cat


def clean_juan(wikitext):
    # locate {{header2 ... }} with balanced braces (it may nest {{*|...}})
    i = wikitext.find("{{header2")
    section = ""
    if i >= 0:
        end = find_template_end(wikitext, i)
        inner = wikitext[i + len("{{header2"):end - 2]
        sm = re.search(r"\|\s*section\s*=(.*?)(?=\|\s*\w+\s*=)",
                       inner, re.S)
        if sm:
            section = strip_md(render(sm.group(1)))
        body = wikitext[end:]
    else:
        body = wikitext
    # keep heading text, drop the == markers
    body = re.sub(r"^=+([^=].*?)=+\s*$", r"\1", body, flags=re.M)
    text = render(body)
    text = re.sub(r"[ \t\u3000]+", "", text)
    text = re.sub(r"\n+", "", text)
    return text, section


def main():
    pages = json.loads(RAW.read_text(encoding="utf-8"))
    titles = sorted(pages, key=lambda t: int(re.search(r"卷(\d+)", t).group(1)))

    main_lines, manifest, meta = [], [], {}
    for t in titles:
        juan = int(re.search(r"卷(\d+)", t).group(1))
        text, section = clean_juan(pages[t])
        manifest.append(juan)
        main_lines.append(text)
        if section:
            meta[juan] = juan_meta(section)
        else:  # no header2: category from the juan's opening line
            meta[juan] = juan_meta(text[:60])

    (HERE / "data" / "songshi_main.txt").write_text(
        "\n".join(main_lines), encoding="utf-8")
    (HERE / "data" / "manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8")
    (HERE / "data" / "juan_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False), encoding="utf-8")

    n = sum(len(l) for l in main_lines)
    hits = sum(l.count("冗官") for l in main_lines)
    print(f"juan: {len(main_lines)}")
    print(f"main text chars: {n}")
    print(f"冗官 hits: {hits}")
    cats = {}
    for j in manifest:
        cats[meta.get(j, "")] = cats.get(meta.get(j, ""), 0) + 1
    print("categories:", cats)


if __name__ == "__main__":
    main()

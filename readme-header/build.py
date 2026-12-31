# SPDX-FileCopyrightText: 2026 Unpxre (GitHub: UnpxreTW)
# SPDX-License-Identifier: Apache-2.0
"""做出插件 README 的頂圖：依系統語言換字，明暗各一張。

用法：build.py <插件名> <資料夾> [--check]

資料夾內要有 text/<語言>.json（一種語言一檔，至少要有 en.json）與 icon.svg，
輸出 intro-light.svg、intro-dark.svg 到同一個資料夾。
--check 不寫檔，只檢查欄位、字會不會太長，以及資料夾裡的圖是不是最新的。
"""
import argparse
import html
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = ("label", "summary", "feature", "support")
THEMES = ("light", "dark")
HEIGHT = 240
NARROW = 308  # 手機上看 GitHub 時的圖寬
MARGIN = 8  # 內容上下至少各留這麼多，才算放得下
MAX_LINE = 1000
RIGHT_TO_LEFT = {"ar", "dv", "fa", "he", "ps", "sd", "ug", "ur", "yi"}
XHTML = 'xmlns="http://www.w3.org/1999/xhtml"'
SVG = "{http://www.w3.org/2000/svg}"
# 圖案只收向量形狀與漸層：不收文字、點陣圖、腳本與外部連結
SHAPES = {"defs", "linearGradient", "radialGradient", "stop", "clipPath", "g", "path", "polygon", "polyline", "rect", "circle", "ellipse", "line"}
TRANSFORMS = {"transform", "gradientTransform"}
ATTRIBUTES = TRANSFORMS | set(
    "id d points x y x1 y1 x2 y2 cx cy r rx ry fx fy width height offset opacity fill fill-opacity fill-rule stroke stroke-width stroke-opacity"
    " stroke-linecap stroke-linejoin stroke-miterlimit stroke-dasharray stroke-dashoffset stop-color stop-opacity clip-path clip-rule clipPathUnits gradientUnits spreadMethod".split()
)


class Problem(Exception):
    """資料有問題；訊息直接給改檔的人看。"""


def load_texts(folder):
    """讀 text/*.json，回傳 {語言: {欄位: 文字}}。"""
    texts, primary = {}, {}
    for path in sorted((folder / "text").glob("*.json")):
        lang = path.stem
        if not re.fullmatch(r"[a-z]{2}(-[A-Za-z0-9]+)*", lang):
            raise Problem(f"{path.name}: name the file after a two-letter language code, such as ko.json or zh-TW.json")
        if lang[:2] in primary:
            raise Problem(f"{path.name}: {primary[lang[:2]]}.json already covers this language, and browsers can't tell regions apart here")
        primary[lang[:2]] = lang
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as error:
            raise Problem(f"{path.name}: not valid JSON ({error})") from error
        if not isinstance(data, dict) or set(data) != set(FIELDS):
            raise Problem(f"{path.name}: needs exactly these fields: {', '.join(FIELDS)}")
        for field, value in data.items():
            if not isinstance(value, str) or not value.strip() or any(unicodedata.category(char) in ("Cc", "Cs", "Zl", "Zp") or char in "\ufffe\uffff" for char in value):
                raise Problem(f"{path.name}: {field} must be one line of text")
        texts[lang] = data
    if "en" not in texts:
        raise Problem("text/en.json is missing; it is shown when there is no translation")
    return texts


def text_width(text, size):
    """估文字寬度（px），寧可高估：CI 沒有瀏覽器，也不知道讀者用哪種字型。"""
    total = 0.0
    for char in text:
        if unicodedata.category(char) in ("Mn", "Me", "Cf"):
            continue
        if unicodedata.east_asian_width(char) in "WF":
            total += 1
        elif char.isspace() or char in ".,:;'’|!()[]ijlftrI·":
            total += 0.36
        elif char in "mwMW@%&—жмшщыюфЖМШЩЫЮФ":
            total += 0.96
        else:
            total += 0.74 if char.isupper() else 0.6
    return total * size


# 逐字可斷的文字：中日韓，以及不用空白分詞的泰、寮、緬、高棉文（瀏覽器在詞界斷，行數可能略多）
ANYWHERE = "\u0e00-\u0eff\u1000-\u109f\u1100-\u11ff\u1780-\u17ff\u2e80-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef"
OPENING = "「『（《〈【〔［｛(\\["  # 不能放行尾
CLOSING = "、。，．！？：；」』）》〉】〕］｝…‥・～ー々,.!?:;)\\]%"  # 不能放行首
HYPHEN = "\\-\u00ad\u200b"  # 後面可以斷：連字號、軟連字號、零寬空格
PIECE = re.compile(f" +|[{OPENING}]*(?:[{ANYWHERE}]|[^ {ANYWHERE}{HYPHEN}]*[{HYPHEN}]|[^ {ANYWHERE}{HYPHEN}]+)[{CLOSING}]*")


def line_count(text, size, width):
    """估文字在這個寬度會排成幾行；有放不進一行的長字就報錯。"""
    lines, used = 1, 0.0
    for piece in PIECE.findall(text):
        need = text_width(piece, size)
        if piece.isspace():
            used += need
        elif need > width:
            raise Problem(f'"{piece}" is wider than the panel')
        elif used + need > width:
            lines, used = lines + 1, need
        else:
            used += need
    return lines


def height(name, text):
    """估內容在手機寬度的面板裡有多高；數字照 addon.css 的窄版。"""
    full = NARROW - 2 * 16
    side = full - 64 - 12
    head = max(64, 20 * line_count(text["label"], 14, side) + 36 * line_count(name, 32, side))
    return head + 12 + 22 * sum(line_count(text[field], 16, full) for field in FIELDS[1:])


def check_fit(name, texts):
    """只看手機寬度：寬版的字欄更寬、行數不會更多，這裡放得下，寬版就不會超出圖高。"""
    limit = HEIGHT - 2 * MARGIN
    for lang, text in texts.items():
        try:
            need = height(name, text)
        except Problem as error:
            raise Problem(f"{lang}.json: {error}") from error
        if need > limit:
            raise Problem(f"{lang}.json: too long for a phone screen (needs about {need}px, has {limit}px); shorten the text")


def emit(element):
    """一個元素一行，方便在 PR 上看差異。"""
    tag = element.tag.removeprefix(SVG)
    attributes = "".join(f' {key}="{html.escape(" ".join(value.split()))}"' for key, value in element.items())
    if len(element) == 0:
        return f"<{tag}{attributes}/>\n"
    return f"<{tag}{attributes}>\n{''.join(map(emit, element))}</{tag}>\n"


def symbol(folder):
    """把插件的圖案與刮痕放進共用金框，組成一個 <symbol>。"""
    try:
        icon = ET.parse(folder / "icon.svg").getroot()
    except ET.ParseError as error:
        raise Problem(f"icon.svg: not valid XML ({error})") from error
    frame = ET.parse(HERE / "frame.svg").getroot()
    view = frame.get("viewBox")
    if dict(icon.attrib) != {"viewBox": view}:
        raise Problem(f'icon.svg: the <svg> tag must have viewBox="{view}" and no other attributes')
    parts = {}
    for element in icon:
        part = "defs" if element.tag == f"{SVG}defs" else element.get("id") if element.tag == f"{SVG}g" else None
        if part not in ("defs", "art", "wear") or part in parts:
            raise Problem('icon.svg: the top level holds one <g id="art">, at most one <defs> and at most one <g id="wear">, nothing else')
        parts[part] = element
    if "art" not in parts:
        raise Problem('icon.svg: needs a <g id="art"> with the drawing')
    if len(parts["art"].attrib) > 1:
        raise Problem('icon.svg: <g id="art"> is clipped to the frame and takes no other attributes; put them on a group inside it')
    for element in list(icon.iter())[1:]:
        tag = element.tag.removeprefix(SVG)
        if tag not in SHAPES:
            raise Problem(f"icon.svg: only plain shapes and gradients are allowed, found <{tag}>")
        for key, value in element.items():
            if key not in ATTRIBUTES:
                raise Problem(f"icon.svg: {key} is not allowed on <{tag}>")
            # 括號只留給變形，以及指向同一檔的 url(#…)；反斜線能把 url 寫成別的樣子
            if "\\" in value or ("(" in value and key not in TRANSFORMS and not re.fullmatch(r"url\(#[\w-]+\)", value)):
                raise Problem(f'icon.svg: {key}="{value}" is not allowed; use a plain value, a #rrggbb color or url(#id)')
    art, wear = parts["art"], parts.get("wear", ())
    slot = frame.find(f".//{SVG}g[@id='wear']")
    if "wear" in parts:
        slot.attrib.update(wear.attrib)
    del slot.attrib["id"]
    slot.extend(wear)
    frame.find(f"{SVG}defs").extend(parts.get("defs", ()))
    ids = ["icon"] + [element.get("id") for root in (frame, art) for element in root.iter() if element.get("id")]
    if len(ids) != len(set(ids)):
        raise Problem("icon.svg: an id is used twice, or is already used by frame.svg or build.py")
    used = {name for root in (frame, art) for element in root.iter() for value in element.attrib.values() for name in re.findall(r"url\(#([\w-]+)\)", value)}
    if used - set(ids):
        raise Problem(f"icon.svg: nothing has the id {', '.join(sorted(used - set(ids)))}")
    del art.attrib["id"]
    art.set("clip-path", "url(#frame-inner)")
    frame.append(art)
    return f'<symbol id="icon" viewBox="{view}">\n{"".join(map(emit, frame))}</symbol>\n'


def page(name, lang, text):
    """一種語言的面板。"""
    line = {field: html.escape(value) for field, value in text.items()}
    direction = ' dir="rtl"' if lang[:2] in RIGHT_TO_LEFT else ""
    return f'''<div class="page" lang="{lang}"{direction}>
<div class="box">
<div class="in">
<svg class="icon" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><use href="#icon"/></svg>
<div class="label">{line["label"]}</div>
<h1 class="name">{html.escape(name)}</h1>
<p class="summary">{line["summary"]}</p>
<p class="feature">{line["feature"]}</p>
<p class="support">{line["support"]}</p>
</div>
</div>
</div>
'''


def render(name, texts, icon, theme):
    """組出整張 SVG。"""
    css = re.sub(r"/\*.*?\*/\n?", "", (HERE / "addon.css").read_text(encoding="utf-8"), flags=re.S).strip()
    # Safari 看 systemLanguage，只比對前兩碼；英文不列，和沒有翻譯的語言一起落到最後一塊
    known = "".join(
        f'<foreignObject systemLanguage="{lang[:2]}" width="100%" height="{HEIGHT}">\n<div {XHTML}>\n{page(name, lang, text)}</div>\n</foreignObject>\n'
        for lang, text in texts.items() if lang != "en"
    )
    chinese = next((lang for lang in texts if lang[:2] == "zh"), None)
    fallback = page(name, "en", texts["en"])
    if chinese:
        # Chrome 在圖片裡不認 systemLanguage，都會走到這裡，再以按鈕字寬分出中文
        fallback = f'''<div class="flow">
<div class="probe"><input type="submit"/><input type="reset"/></div>
<div class="pick">
{page(name, chinese, texts[chinese])}{fallback}</div>
</div>
'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" class="{theme}" style="--h:{HEIGHT}px" width="100%" height="{HEIGHT}">
<title>{html.escape(name)}</title>
<style><![CDATA[
{css}
]]></style>
{icon}<switch>
{known}<foreignObject width="100%" height="{HEIGHT}">
<div {XHTML} class="view">
{fallback}</div>
</foreignObject>
</switch>
</svg>
'''


def build(name, folder):
    """檢查資料並回傳 {檔名: 內容}；不寫檔。"""
    texts = load_texts(folder)
    check_fit(name, texts)
    icon = symbol(folder)
    images = {f"intro-{theme}.svg": render(name, texts, icon, theme) for theme in THEMES}
    for file, content in images.items():
        longest = max(map(len, content.splitlines()))
        if longest > MAX_LINE:
            raise Problem(f"{file}: a line has {longest} characters, the limit is {MAX_LINE}; split long paths in icon.svg")
    return images


def main(arguments=None):
    """命令列入口；回傳結束碼。"""
    parser = argparse.ArgumentParser(description="Build the README header images of an addon.")
    parser.add_argument("name", help="addon name, shown as is in every language")
    parser.add_argument("folder", type=Path, help="folder with text/*.json and icon.svg")
    parser.add_argument("--check", action="store_true", help="check only, write nothing")
    options = parser.parse_args(arguments)
    try:
        for file, content in build(options.name, options.folder).items():
            path = options.folder / file
            if not options.check:
                path.write_bytes(content.encode())
            elif not path.is_file() or path.read_bytes() != content.encode():
                raise Problem(f"{file} is out of date; run build.py without --check and commit the result")
    except (Problem, OSError) as error:
        print(f"{options.name}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

# SPDX-FileCopyrightText: 2026 Unpxre (GitHub: UnpxreTW)
# SPDX-License-Identifier: Apache-2.0
"""build.py 的測試；不需要瀏覽器。"""
import contextlib
import io
import json
import re
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import build

TESTDATA = Path(__file__).resolve().parent / "testdata"
XHTML = "{http://www.w3.org/1999/xhtml}"
ENGLISH = {"label": "Label", "summary": "Summary", "feature": "Feature", "support": "Support"}


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name) / "Rigel"
        shutil.copytree(TESTDATA / "Rigel", self.folder)

    def write(self, lang, **changes):
        text = {**ENGLISH, **changes}
        (self.folder / "text" / f"{lang}.json").write_text(json.dumps(text), encoding="utf-8")

    def edit_icon(self, old, new):
        path = self.folder / "icon.svg"
        source = path.read_text(encoding="utf-8")
        self.assertIn(old, source)
        path.write_text(source.replace(old, new, 1), encoding="utf-8")

    def run_main(self, *options):
        """回傳 (結束碼, 錯誤訊息)。"""
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = build.main(["Rigel", str(self.folder), *options])
        return code, errors.getvalue()

    def assert_rejected(self, message):
        code, errors = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn(message, errors)

    def regions(self):
        """依序回傳每一塊的 (systemLanguage, 塊內各面板的語言)。"""
        root = ET.fromstring(build.build("Rigel", self.folder)["intro-light.svg"])
        blocks = root.find(f"{build.SVG}switch")
        return [(block.get("systemLanguage"), [page.get("lang") for page in block.iter(f"{XHTML}div") if page.get("class") == "page"]) for block in blocks]

    def test_images_in_testdata_are_current(self):
        for folder in sorted(TESTDATA.iterdir()):
            with self.subTest(folder.name):
                self.assertEqual(build.main([folder.name, str(folder), "--check"]), 0)

    def test_check_reports_changed_text_and_writes_nothing(self):
        before = (self.folder / "intro-light.svg").read_bytes()
        self.write("en")
        code, errors = self.run_main("--check")
        self.assertEqual(code, 1)
        self.assertIn("out of date", errors)
        self.assertEqual((self.folder / "intro-light.svg").read_bytes(), before)
        self.assertEqual(self.run_main()[0], 0)
        self.assertEqual(self.run_main("--check")[0], 0)

    def test_check_reports_missing_image(self):
        (self.folder / "intro-dark.svg").unlink()
        code, errors = self.run_main("--check")
        self.assertEqual(code, 1)
        self.assertIn("intro-dark.svg", errors)

    def test_languages_come_before_the_fallback(self):
        self.write("ko")
        self.assertEqual(self.regions(), [("ko", ["ko"]), ("zh", ["zh-TW"]), (None, ["zh-TW", "en"])])

    def test_fallback_is_english_when_there_is_no_chinese(self):
        (self.folder / "text" / "zh-TW.json").unlink()
        self.write("ko")
        self.assertEqual(self.regions(), [("ko", ["ko"]), (None, ["en"])])

    def test_text_is_escaped(self):
        self.write("en", summary="Fast & <small>")
        root = ET.fromstring(build.build("Rigel", self.folder)["intro-light.svg"])
        self.assertIn("Fast & <small>", [element.text for element in root.iter(f"{XHTML}p")])

    def test_text_files_are_checked(self):
        cases = {
            "missing field": ("ko.json", '{"label": "a", "summary": "b", "feature": "c"}', "exactly these fields"),
            "extra field": ("ko.json", json.dumps({**ENGLISH, "name": "x"}), "exactly these fields"),
            "empty": ("ko.json", json.dumps({**ENGLISH, "label": " "}), "one line of text"),
            "two lines": ("ko.json", json.dumps({**ENGLISH, "label": "a\nb"}), "one line of text"),
            "half a character": ("ko.json", json.dumps({**ENGLISH, "label": "\ud83d"}), "one line of text"),
            "not text": ("ko.json", json.dumps({**ENGLISH, "label": 1}), "one line of text"),
            "broken": ("ko.json", "{", "not valid JSON"),
            "file name": ("korean.json", json.dumps(ENGLISH), "two-letter language code"),
            "second region": ("zh-CN.json", json.dumps(ENGLISH), "already covers"),
        }
        for case, (file, content, message) in cases.items():
            with self.subTest(case):
                path = self.folder / "text" / file
                path.write_text(content, encoding="utf-8")
                self.assert_rejected(message)
                path.unlink()

    def test_english_is_required(self):
        (self.folder / "text" / "en.json").unlink()
        self.assert_rejected("en.json is missing")

    def test_long_text_is_rejected(self):
        cases = {
            "words": ("en", {"summary": "many words " * 20}, "too long for a phone"),
            "Chinese": ("zh-TW", {"feature": "字" * 90}, "too long for a phone"),
            "one long word": ("en", {"summary": "W" * 40}, "wider than the panel"),
        }
        for case, (lang, changes, message) in cases.items():
            with self.subTest(case):
                self.write(lang, **changes)
                self.assert_rejected(message)
                self.write(lang)

    def test_line_count(self):
        self.assertEqual(build.line_count("字" * 10, 16, 160), 1)
        self.assertEqual(build.line_count("字" * 11, 16, 160), 2)
        # 句號與右括號不能放在行首，會帶著前一個字換行
        for closing in "。》」":
            self.assertEqual(build.line_count("字" * 10 + closing + "字" * 9, 16, 160), 3)
        # 左括號不能放在行尾，會跟著後一個字換行
        self.assertEqual(build.line_count("字" * 9 + "（" + "字" * 9, 16, 160), 2)
        self.assertEqual(build.line_count("字" * 9 + "（" + "字" * 10, 16, 160), 3)
        # 不斷行空格不能斷；泰文不用空白也能斷
        self.assertEqual(build.line_count("aaaa a", 10, 30), 2)
        with self.assertRaises(build.Problem):
            build.line_count("aaaa\u00a0a", 10, 30)
        self.assertEqual(build.line_count("ก" * 10, 10, 30), 2)
        # 連字號、軟連字號、零寬空格後面可以斷
        for hyphen in "-\u00ad\u200b":
            self.assertEqual(build.line_count(f"aaaa{hyphen}aaaa", 10, 30), 2)

    def test_text_width(self):
        self.assertAlmostEqual(build.text_width("aA 字m", 10), 6 + 7.4 + 3.6 + 10 + 9.6)
        self.assertEqual(build.text_width("e\u0301", 10), build.text_width("e", 10))

    def test_height(self):
        # 圖示 64＋間距 12＋三行各 22
        self.assertEqual(build.height("Rigel", ENGLISH), 142)
        # 標籤兩行時，標籤 40＋名字 36 比圖示高
        self.assertEqual(build.height("Rigel", {**ENGLISH, "label": "字" * 15}), 154)

    def test_longest_text_that_fits(self):
        # 字欄寬 276，一行 17 個字；六行是上限
        self.write("en", summary="字" * 68, feature="字" * 17, support="字" * 17)
        self.assertEqual(self.run_main()[0], 0)
        self.write("en", summary="字" * 69, feature="字" * 17, support="字" * 17)
        self.assert_rejected("too long for a phone")

    def test_space_before_french_punctuation(self):
        self.write("fr", summary="Prêt à l’emploi\u00a0! Oui\u202f!")
        self.assertEqual(self.run_main()[0], 0)

    def test_right_to_left(self):
        self.write("he")
        image = build.build("Rigel", self.folder)["intro-light.svg"]
        self.assertEqual(image.count('lang="he" dir="rtl"'), 1)
        self.assertEqual(image.count("dir="), 1)

    def test_icon_is_checked(self):
        cases = {
            "script": ('<g id="art">', '<g id="art"><script/>', "only plain shapes"),
            "event": ('<g id="art">', '<g id="art"><g onload="x"/>', "onload is not allowed"),
            "outside link": ("url(#back)", "url(https://example.com/a.svg#b)", "is not allowed"),
            "outside link, capitals": ("url(#back)", "URL(https://example.com/a.svg#b)", "is not allowed"),
            "outside link, escaped": ("url(#back)", "\\75rl", "is not allowed"),
            "href": ('id="back"', 'id="back" href="https://example.com/a.svg#b"', "href is not allowed"),
            "style": ("<rect", '<rect style="fill:red"', "style is not allowed"),
            "shape outside the groups": ('<g id="art">', '<circle r="1"/><g id="art">', "nothing else"),
            "paint on the svg tag": ("viewBox=", 'fill="red" viewBox=', "no other attributes"),
            "no drawing": ('id="art"', 'id="wear"', "nothing else"),
            "id taken by the frame": ('id="back"', 'id="frame-inner"', "id is used twice"),
            "id taken by the build": ('id="back"', 'id="icon"', "id is used twice"),
            "unknown id": ("url(#back)", "url(#bcak)", "nothing has the id bcak"),
            "attribute on the drawing": ('<g id="art">', '<g id="art" transform="scale(.5)">', "takes no other attributes"),
            "size": ("0 0 64 64", "0 0 32 32", "viewBox"),
            "long line": ("M32 32L", "M32 32" + "L1 1" * 300 + "L", "the limit is 1000"),
            "broken": ("</svg>", "", "not valid XML"),
        }
        original = (self.folder / "icon.svg").read_bytes()
        for case, (old, new, message) in cases.items():
            with self.subTest(case):
                self.edit_icon(old, new)
                self.assert_rejected(message)
                (self.folder / "icon.svg").write_bytes(original)

    def test_wear_is_optional(self):
        source = (self.folder / "icon.svg").read_text(encoding="utf-8")
        plain = re.sub(r'<g id="wear">.*(?=</svg>)', "", source, flags=re.S)
        self.assertNotEqual(plain, source)
        (self.folder / "icon.svg").write_text(plain, encoding="utf-8")
        self.assertEqual(self.run_main()[0], 0)


if __name__ == "__main__":
    unittest.main()

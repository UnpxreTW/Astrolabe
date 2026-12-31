# README header images

`build.py` draws the header image at the top of each addon's README. One SVG holds every language and shows the one that matches the reader's system. It needs Python 3.9 or later and nothing else.

## Add a language

1. In the addon's repository, copy `docs/readme/text/en.json` to a file named with your two-letter language code, such as `ko.json` or `fr.json`.
2. Translate the four values. Keep the field names, and keep each value on one line. The addon name is not translated, so it is not in the file.

   | Field | What it says |
   |---|---|
   | `label` | what this is, and the series it belongs to |
   | `summary` | what the addon does, in one sentence |
   | `feature` | one more thing worth knowing |
   | `support` | supported game versions |

3. Get this repository and build the images, then commit them with your file. Do this outside the addon's repository, and give the full path to its `docs/readme` folder:

   ```
   git clone https://github.com/UnpxreTW/Astrolabe.git
   cd Astrolabe
   python3 readme-header/build.py Rigel /path/to/Rigel/docs/readme
   ```

The build stops with a message if a field is missing or the text is too long for a phone screen. Add `--check` to run the same checks and compare the images without writing anything.

Which readers see your translation:

- **Safari** picks any language that has a file. It ignores the region, so each language can have only one file: `zh-TW.json` is shown to every Chinese reader.
- **Chrome** does not report the language inside images. The image measures the browser's own button labels instead, which only tells Chinese from the rest. Readers of every other language see English.
- **Firefox** has not been tested.

## Files

- `addon.css`: panel shape, type sizes and colors.
- `frame.svg`: the worn gold frame all addons share.
- `icon.svg` in each addon: the drawing inside the frame (`<g id="art">`) and that addon's own scratches (`<g id="wear">`, optional).
- `testdata/`: the text, icon and images of the four addons, used by the tests.

From the root of this repository, run the tests with `python3 -m unittest discover -s readme-header`.

---

## 加一種語言

`build.py` 產生各插件 README 最上面的頂圖。一張 SVG 裡放了所有語言，依讀者的系統語言顯示其中一種。只需要 Python 3.9 以上，不必安裝其他東西。

1. 在插件的倉庫裡，把 `docs/readme/text/en.json` 複製一份，檔名改成兩碼的語言代碼，例如 `ko.json`、`fr.json`。
2. 翻譯四個欄位的內容。欄位名稱不要改，每個欄位只寫一行。插件名字不翻譯，所以檔案裡沒有。

   | 欄位 | 內容 |
   |---|---|
   | `label` | 這是什麼、屬於哪個系列 |
   | `summary` | 用一句話說明插件做什麼 |
   | `feature` | 另一個值得知道的特點 |
   | `support` | 支援的遊戲版本 |

3. 取得這個倉庫，重新產生圖片，和語言檔一起提交。請在插件倉庫以外的地方執行，並填插件裡 `docs/readme` 的完整路徑：

   ```
   git clone https://github.com/UnpxreTW/Astrolabe.git
   cd Astrolabe
   python3 readme-header/build.py Rigel /path/to/Rigel/docs/readme
   ```

缺欄位，或文字太長、手機上放不下時，程式會停下來說明原因。加上 `--check` 會做同樣的檢查並比對圖片，不寫入任何檔案。

哪些讀者看得到翻譯：

- **Safari**：有語言檔的語言都認得。它不分地區，所以一種語言只能放一個檔；`zh-TW.json` 會顯示給所有中文讀者。
- **Chrome**：在圖片裡不提供讀者的語言。這裡改用瀏覽器內建按鈕的文字寬度判斷，只分得出中文和其他語言，其他語言一律顯示英文。
- **Firefox**：還沒有測過。

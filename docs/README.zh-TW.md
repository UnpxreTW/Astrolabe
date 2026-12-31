# Astrolabe

魔獸世界插件系列，支援正式版與永恆版。每個插件各有自己的倉庫，這裡是整個系列的總倉庫。

- [Rigel](https://github.com/UnpxreTW/Rigel)：內建傷害統計的另一種外觀，更接近遊戲本身的風格。
- [Deneb](https://github.com/UnpxreTW/Deneb)：在 Esc 選單旁放傳送、營地與專業技能的按鈕。
- [Pherkad](https://github.com/UnpxreTW/Pherkad)：給其他插件共用的程式庫。
- [Yildun](https://github.com/UnpxreTW/Yildun)：記下遊戲客戶端的資料，給插件開發者使用。

四個插件都還在實驗階段，多數還不能使用；目前的狀態請看各自的倉庫。

## 取得所有插件的原始碼

`addons/` 以 Git 子模組連到四個插件的倉庫。每個連結都固定在某一個提交，內容可能比插件自己的 `main` 分支舊。

```
git clone --recurse-submodules https://github.com/UnpxreTW/Astrolabe.git
```

GitHub 的 **Download ZIP** 不含子模組的內容，解壓縮後，子模組的資料夾是空的。只想下載其中一個插件，請到它自己的倉庫。

## 授權

Apache-2.0，見 `LICENSE` 與 `LICENSES/`（REUSE 佈局）。

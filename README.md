# Astrolabe

A series of World of Warcraft addons for Retail and WoW Forever. Each addon has its own repository, and this one brings the series together.

- [Rigel](https://github.com/UnpxreTW/Rigel): restyles the built-in damage meter to match the game's own look.
- [Deneb](https://github.com/UnpxreTW/Deneb): puts travel, camp and profession buttons beside the Esc menu.
- [Pherkad](https://github.com/UnpxreTW/Pherkad): a library for the other addons to share.
- [Yildun](https://github.com/UnpxreTW/Yildun): records information about the game client, for addon developers.

All four are experimental, and most of them can't be used yet. See each repository for its status.

[README in Traditional Chinese](docs/README.zh-TW.md)

## Get the source for all addons

`addons/` links to the four repositories as Git submodules. Each link is pinned to one commit, so it can be behind the addon's own `main` branch.

```
git clone --recurse-submodules https://github.com/UnpxreTW/Astrolabe.git
```

GitHub's **Download ZIP** leaves the submodule folders empty. To download a single addon, use its own repository.

## License

[Apache-2.0](LICENSE)

# Soundtrack · 声轨

[中文说明](README.zh-CN.md)

This player searches NetEase Cloud Music only. Each search returns up to 30 songs as JSON. Results are cached for 60 seconds. The player requests audio URLs only for playback and downloads. Download progress still uses server-sent events.

## Run locally

Start Music-123 or a compatible backend with GET endpoints `/cloudsearch`, `/song/url/v1` and `/lyric`. Set `MUSIC123_API` to its API base URL if it differs from `http://127.0.0.1:29001/api`. Configure any NetEase cookies on that backend only.

Run these commands from this directory.

```sh
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 or set `PORT` before starting. Search by title or artist and select a track to play. Click the cover for synchronized lyrics. Downloads are stored in `downloads/Netease`.

Adapted from the web player in [CharlesPikachu/musicdl](https://github.com/CharlesPikachu/musicdl).

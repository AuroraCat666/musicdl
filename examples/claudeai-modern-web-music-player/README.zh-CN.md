# 声轨 · Soundtrack

[English](README.md)

仅搜索网易云音乐。每次搜索最多返回 30 首歌曲，结果以 JSON 返回并缓存 60 秒。播放或下载时才请求音频地址，下载进度仍通过 SSE 推送。

## 本地运行

先启动 Music-123 或兼容服务，需支持 GET 请求访问 `/cloudsearch`、`/song/url/v1` 和 `/lyric`。默认接口地址为 `http://127.0.0.1:29001/api`，可通过环境变量 `MUSIC123_API` 修改。网易云 Cookie 只在该服务端配置。

在当前目录执行以下命令。

```sh
python -m pip install -r requirements.txt
python app.py
```

打开 http://127.0.0.1:5000 ，可用环境变量 `PORT` 修改端口。输入歌名或艺人搜索，选择歌曲播放，点击封面查看同步歌词。下载文件保存在 `downloads/Netease`。

改编自 [CharlesPikachu/musicdl](https://github.com/CharlesPikachu/musicdl) 的网页播放器。

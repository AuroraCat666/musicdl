# MusicDL · 声轨

声轨是一款可以在本机或 NAS 上运行的网易云音乐网页播放器。输入歌名或歌手名即可搜索，点击歌曲开始播放，点击封面打开同步歌词。

[播放器源码](examples/claudeai-modern-web-music-player/) · [English guide](examples/claudeai-modern-web-music-player/README.md) · [原版 MusicDL 命令行与 Python 文档](README.upstream.md)

## 搜索和播放

- 网页端只搜索网易云音乐，每次最多显示 30 首歌曲。同一进程会缓存搜索结果 60 秒。
- 搜索时只获取歌曲信息，点击播放或下载时才解析音频地址，减少搜索期间的网络请求和 CPU 开销。
- 下载面板显示进度和速度。文件保存在播放器目录的 `downloads/Netease/` 下，完成后可通过浏览器保存到本地。

单源搜索仅适用于这个网页播放器。仓库中的 MusicDL Python 库和命令行工具仍保留多平台功能。

## 快速启动

需要 Python、pip 和一个运行中的 Music-123 或兼容网易云 API 服务。播放器默认从 `http://127.0.0.1:29001/api` 请求数据。请先确认播放器所在的机器能访问该服务。

```bash
git clone https://github.com/AuroraCat666/musicdl.git
cd musicdl/examples/claudeai-modern-web-music-player
python -m pip install -r requirements.txt
python app.py
```

打开 [http://127.0.0.1:5000](http://127.0.0.1:5000)。如果需要修改下面的配置，请在运行 `python app.py` 前设置环境变量。

| 环境变量 | 默认值 | 用途 |
| --- | --- | --- |
| `MUSIC123_API` | `http://127.0.0.1:29001/api` | 网易云 API 基础地址，保留服务所需的路径前缀 |
| `PORT` | `5000` | 播放器监听端口 |

例如，API 服务在另一台机器上时，把下方的示例域名换成实际主机名。

**Linux / fnOS**

```bash
export MUSIC123_API="http://music.example.com:29001/api"
python app.py
```

**Windows PowerShell**

```powershell
$env:MUSIC123_API = "http://music.example.com:29001/api"
python app.py
```

## 常见问题

**为什么能打开页面，却搜不到歌？**

检查 `MUSIC123_API` 地址和路径前缀。播放器需要以下三个 GET 接口。若两个服务在不同容器中运行，请使用播放器容器可访问的服务名或主机地址，容器内的 `127.0.0.1` 指向容器自身。

| 接口 | 用途 |
| --- | --- |
| `/cloudsearch` | 按关键词搜索单曲 |
| `/song/url/v1` | 获取播放或下载地址 |
| `/lyric` | 获取带时间戳的歌词 |

**为什么有些歌曲能搜到却无法播放？**

歌曲可用性取决于平台授权和账号权限。如需登录，请在网易云 API 服务端配置 Cookie。请勿把 Cookie 写入前端或提交到仓库。

**为什么其他设备打不开页面？**

`python app.py` 默认只监听本机的 `127.0.0.1`。在 NAS 上长期运行时，建议使用生产环境的 WSGI 服务器，并通过带身份验证的 HTTPS 反向代理提供访问。播放器本身没有登录验证。

## 项目来源与许可

基于 [CharlesPikachu/musicdl](https://github.com/CharlesPikachu/musicdl) 开发。原作者的安装说明、支持平台、使用示例与免责声明保留在[原版文档](README.upstream.md)。

Copyright (c) 2018–2026 CharlesPikachu。项目采用 [PolyForm Noncommercial 1.0.0](LICENSE)，仅供非商业学习与研究。请仅播放和下载有权使用的内容，遵守平台条款与版权要求。

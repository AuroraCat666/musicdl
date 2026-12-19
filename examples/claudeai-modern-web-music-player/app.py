"""MusicDL web player using the local Music-123 NetEase API."""
import os, re, time, uuid, json, threading
from collections import OrderedDict
from urllib.parse import urlsplit
import requests
from flask import Flask, request, Response, jsonify, send_from_directory, stream_with_context

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(HERE, 'static')
DOWNLOAD_DIR = os.path.join(HERE, 'downloads')
API = os.getenv('MUSIC123_API', 'http://127.0.0.1:29001/api').rstrip('/')
CACHE = OrderedDict()
TRACKS = OrderedDict()
LOCK = threading.Lock()
DOWNLOADS = {}
DL_LOCK = threading.Lock()
HEADERS = {'Referer':'https://music.163.com/', 'User-Agent':'Mozilla/5.0'}
app = Flask(__name__, static_folder=None)

def netease(endpoint, ttl, **params):
    key = (endpoint, tuple(sorted(params.items())))
    with LOCK:
        hit = CACHE.get(key)
        if hit and hit[0] > time.monotonic():
            CACHE.move_to_end(key)
            return hit[1]
    with requests.get(API + '/' + endpoint, params=params, timeout=(3,15)) as r:
        r.raise_for_status()
        payload = r.json()
    if payload.get('code') != 200:
        raise ValueError('NetEase API error')
    with LOCK:
        CACHE[key] = (time.monotonic()+ttl, payload)
        if len(CACHE)>96:
            CACHE.popitem(last=False)
    return payload

def media_url(url):
    parsed = urlsplit(url or '')
    if parsed.scheme not in ('https','http') or not (parsed.hostname or '').endswith(('.126.net','.127.net')):
        raise ValueError('Missing media URL')
    return parsed._replace(scheme='https').geturl()

@app.get('/')
def index():
    return send_from_directory(STATIC_DIR, 'index.html')

@app.get('/static/<path:fname>')
def static_files(fname):
    return send_from_directory(STATIC_DIR, fname)

@app.get('/api/search')
@app.get('/api/cloudsearch')
def search():
    keyword = (request.args.get('keywords') or request.args.get('q') or '').strip()[:128]
    if not keyword:
        return jsonify(error='请输入搜索关键词'),400
    try:
        data = netease('cloudsearch',60,keywords=keyword,limit=30,type=1)
    except (requests.RequestException,ValueError):
        return jsonify(error='网易云搜索暂时不可用，请稍后重试'),502
    result = data.get('result') or {}
    songs = (result.get('songs') or [])[:30]
    with LOCK:
        for s in songs:
            token = str(s['id'])
            TRACKS[token] = (s['name'], ' / '.join(a['name'] for a in s.get('ar',[])))
            TRACKS.move_to_end(token)
        while len(TRACKS)>4096:
            TRACKS.popitem(last=False)
    return jsonify(code=200,result={'songCount':result.get('songCount',len(songs)),'songs':songs})

def resolve(token):
    data = netease('song/url/v1',120,id=token,level='exhigh')
    rows = data.get('data')
    if not rows or not rows[0]:
        raise ValueError('Unavailable')
    row = rows[0]
    ext = str(row.get('type') or 'mp3').lower()
    if ext not in ('mp3','flac','aac','m4a','ogg','wav'):
        ext = 'mp3'
    return media_url(row.get('url')),ext

@app.get('/api/stream/<int:token>')
def stream(token):
    try:
        url,ext = resolve(str(token))
        headers = dict(HEADERS)
        if request.headers.get('Range'):
            headers['Range'] = request.headers['Range']
        up = requests.get(url,headers=headers,stream=True,timeout=(8,30))
    except (requests.RequestException,ValueError):
        return jsonify(error='网易云暂未提供该音源'),502
    def chunks():
        with up:
            yield from up.iter_content(65536)
    out = {k:up.headers[k] for k in ['Content-Length','Content-Type','Content-Range','Accept-Ranges'] if k in up.headers}
    response = Response(chunks(),status=up.status_code,headers=out)
    response.call_on_close(up.close)
    return response

@app.get('/api/lyric/<int:token>')
def lyric(token):
    try:
        data=netease('lyric',3600,id=token)
        return jsonify(lyric=(data.get('lrc') or {}).get('lyric',''))
    except (requests.RequestException,ValueError):
        return jsonify(lyric='')

def run_download(download_id, token, track):
    try:
        url,ext=resolve(token)
        sub=os.path.join(DOWNLOAD_DIR,'Netease')
        os.makedirs(sub,exist_ok=True)
        fname=f"{_safe_name(track[0])[:38]} - {_safe_name(track[1])[:38]}.{ext}"
        path=os.path.join(sub,fname)
        tmp=path+'.'+download_id+'.part'
        with requests.get(url,headers=HEADERS,stream=True,timeout=(8,30)) as resp:
            resp.raise_for_status()
            total=int(resp.headers.get('Content-Length') or 0)
            _set_dl(download_id,status='downloading',total=total,name=fname,path=path)
            start=time.monotonic()
            done=0
            with open(tmp,'wb') as f:
                for chunk in resp.iter_content(262144):
                    f.write(chunk)
                    done+=len(chunk)
                    _set_dl(download_id,downloaded=done,speed=done/max(time.monotonic()-start,.01))
            os.replace(tmp,path)
            _set_dl(download_id,status='done',total=done,downloaded=done,speed=0)
    except (requests.RequestException,ValueError,OSError):
        _set_dl(download_id,status='error',message='该歌曲暂时无法下载')
    finally:
        if 'tmp' in locals() and os.path.isfile(tmp):
            os.unlink(tmp)

@app.post('/api/download')
def api_download():
    token = str((request.get_json(force=True,silent=True) or {}).get('token',''))
    with LOCK:
        track=TRACKS.get(token)
    if not track:
        return jsonify(error='请重新搜索后下载'),404
    did=uuid.uuid4().hex[:16]
    _set_dl(did,status='starting',downloaded=0,total=0,name=track[0])
    threading.Thread(target=run_download,args=(did,token,track),daemon=True).start()
    return jsonify(download_id=did)


def _safe_name(name):
    name = re.sub(r'[\\/:*?"<>|]', '_', name or 'track').strip()
    return name[:120] or 'track'


def _set_dl(download_id, **fields):
    with DL_LOCK:
        rec = DOWNLOADS.setdefault(download_id, {})
        rec.update(fields)
        rec['updated'] = time.time()


def _get_dl(download_id):
    with DL_LOCK:
        return dict(DOWNLOADS.get(download_id, {}))


# ---------------------------------------------------------------------------
@app.route('/api/download/<download_id>/progress')
def api_download_progress(download_id):
    @stream_with_context
    def generate():
        yield 'retry: 10000\n\n'
        while True:
            rec = _get_dl(download_id)
            if not rec:
                yield 'event: error\ndata: {"message":"unknown download"}\n\n'
                return
            yield f'event: progress\ndata: {json.dumps(rec, ensure_ascii=False)}\n\n'
            if rec.get('status') in ('done', 'error'):
                return
            time.sleep(0.3)

    return Response(generate(), mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@app.route('/api/file/<download_id>')
def api_file(download_id):
    rec = _get_dl(download_id)
    if not rec or rec.get('status') != 'done' or not rec.get('path'):
        return 'not ready', 404
    path = rec['path']
    return send_from_directory(os.path.dirname(path), os.path.basename(path), as_attachment=True)


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f'\n  🎵  Music player running at  http://127.0.0.1:{port}\n')
    app.run(host='127.0.0.1', port=port, threaded=True, debug=False)

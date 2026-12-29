"""Small web client. Free public map servers are slow at times, so it waits and tries again."""
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from . import __version__

AGENT = f"yardage-book-skill/{__version__} (+https://github.com/LotusFlowerRain/yardage-book)"


def request(url, data=None, timeout=120, tries=4):
    body = urllib.parse.urlencode(data).encode() if data else None
    problem = None
    for attempt in range(tries):
        try:
            r = urllib.request.Request(url, body, {"User-Agent": AGENT, "Accept": "*/*"})
            with urllib.request.urlopen(r, timeout=timeout) as f:
                return f.read()
        except urllib.error.HTTPError as e:
            problem = e
            if e.code in (400, 401, 403, 404, 405, 406):
                break
        except Exception as e:
            problem = e
        if attempt < tries - 1:
            time.sleep(3 * (attempt + 1))
    host = urllib.parse.urlparse(url).netloc
    raise RuntimeError(f"{host}: {problem}")


def get(url, params=None, **kw):
    return request(url + ("?" + urllib.parse.urlencode(params) if params else ""), **kw)


def post(url, data, **kw):
    return request(url, data, **{"tries": 2, **kw})


def say(text):
    print(text, file=sys.stderr, flush=True)

"""Minimal Meta Graph API client for Hear About AI.

The System User token is never stored in code or files. In the cloud environment
the network proxy adds it to every request to graph.facebook.com. The Page token
is fetched at runtime from that, kept in memory only, and never printed.
"""
import json
import os
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

VERSION = "v27.0"
GRAPH = f"https://graph.facebook.com/{VERSION}"
PAGE_ID = "1552206884649352"      # Facebook Page: Hear About AI
IG_USER_ID = "17841438395203333"  # Instagram: @hearaboutai


class GraphError(RuntimeError):
    pass


def _req(method, url, params=None):
    data = None
    if method == "GET" and params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    elif params is not None:
        data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try:
            msg = json.loads(body).get("error", {}).get("message", body)
        except ValueError:
            msg = body
        raise GraphError(f"{method} {url.split('?')[0]} -> {e.code}: {msg}") from None


def get(path, **params):
    return _req("GET", f"{GRAPH}/{path}", params)


def post(path, **params):
    return _req("POST", f"{GRAPH}/{path}", params)


_page_token = None


def page_token():
    global _page_token
    if _page_token is None:
        _page_token = get(PAGE_ID, fields="access_token")["access_token"]
    return _page_token


def curl_json(args):
    """Run curl (multipart uploads) and parse JSON. Never echoes the arguments."""
    out = subprocess.run(["curl", "-s", "-S"] + args, capture_output=True, text=True, timeout=900)
    try:
        j = json.loads(out.stdout)
    except ValueError:
        raise GraphError(f"bad response from upload: {out.stdout[:300]} {out.stderr[:300]}") from None
    if isinstance(j, dict) and "error" in j:
        raise GraphError(j["error"].get("message", str(j["error"])))
    return j


def rupload(url, path):
    """Binary upload to rupload.facebook.com using the Page token."""
    size = os.path.getsize(path)
    return curl_json(["-X", "POST", url, "-H", f"Authorization: OAuth {page_token()}",
                      "-H", "offset: 0", "-H", f"file_size: {size}", "--data-binary", f"@{path}"])


def wait_container(cid, timeout=900):
    t0 = time.time()
    while True:
        s = get(cid, fields="status_code,status")
        code = s.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise GraphError(f"container {cid} {code}: {s.get('status')}")
        if time.time() - t0 > timeout:
            raise GraphError(f"container {cid} still {code} after {timeout}s")
        time.sleep(5)

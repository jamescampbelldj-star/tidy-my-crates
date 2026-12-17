"""Tiny Lexicon local-API helper (stdlib only). Lexicon must be open with the API enabled
(Lexicon > Settings > Integrations). Default http://localhost:48624/v1."""
import json, sys, urllib.request, urllib.error, urllib.parse

BASE = "http://localhost:48624/v1"

def call(method, path, body=None, query=None):
    url = BASE + path + ("?" + urllib.parse.urlencode(query, doseq=True) if query else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data, {"Content-Type": "application/json"}, method=method)
    try:
        raw = urllib.request.urlopen(req, timeout=300).read()
    except urllib.error.HTTPError as e:
        sys.exit(f"Lexicon API error {e.code} on {method} {path}: {e.read()[:300].decode('utf-8','ignore')}")
    except urllib.error.URLError:
        sys.exit("Can't reach Lexicon. Open Lexicon and turn on Settings > Integrations > Local API, then try again.")
    return json.loads(raw) if raw else {}

def all_tracks(fields, page=1000):
    out, off = [], 0
    while True:
        r = call("GET", "/tracks", query={"limit": page, "offset": off, "fields": fields})["data"]
        out += r["tracks"]
        off += page
        if off >= r["total"]:
            return out

def playlist_tree():
    return call("GET", "/playlists")["data"]["playlists"]

def walk(nodes, parent_path=()):
    for n in nodes:
        yield n, parent_path
        yield from walk(n.get("playlists", []), parent_path + (n["name"],))

def playlist_track_ids(pid):
    return call("GET", "/playlist", query={"id": pid})["data"]["playlist"].get("trackIds", [])

def root_id():
    for n in playlist_tree():
        if n["name"] == "ROOT":
            return n["id"]
    sys.exit("Couldn't find Lexicon's ROOT playlist folder.")

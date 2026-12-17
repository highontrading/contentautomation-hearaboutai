"""Publish rendered media to Instagram (and the Facebook Page)."""
import json
from . import graph as g


def upload_page_photo(path):
    """Upload a JPEG to the Page as an unpublished photo. Returns (photo_id, public_cdn_url).

    The CDN URL is what Instagram fetches the image from, so no other hosting is needed.
    """
    up = g.curl_json(["-X", "POST", f"{g.GRAPH}/{g.PAGE_ID}/photos", "-F", f"source=@{path}",
                      "--form-string", "published=false", "--form-string", f"access_token={g.page_token()}"])
    pid = up["id"]
    img = g.get(pid, fields="images", access_token=g.page_token())
    return pid, img["images"][0]["source"]


def ig_permalink(media_id):
    return g.get(media_id, fields="permalink").get("permalink")


def ig_reel(video, caption, cover_offset_ms=1000):
    c = g.post(f"{g.IG_USER_ID}/media", media_type="REELS", upload_type="resumable",
               caption=caption, share_to_feed="true", thumb_offset=str(cover_offset_ms))
    g.rupload(f"https://rupload.facebook.com/ig-api-upload/{g.VERSION}/{c['id']}", video)
    g.wait_container(c["id"])
    m = g.post(f"{g.IG_USER_ID}/media_publish", creation_id=c["id"])
    return {"ig_media_id": m["id"], "ig_permalink": ig_permalink(m["id"])}


def ig_carousel(images, caption):
    if not 2 <= len(images) <= 10:
        raise g.GraphError("Instagram carousels need 2 to 10 images")
    photos = [upload_page_photo(p) for p in images]
    children = []
    for _, url in photos:
        children.append(g.post(f"{g.IG_USER_ID}/media", image_url=url, is_carousel_item="true")["id"])
    for cid in children:
        g.wait_container(cid)
    parent = g.post(f"{g.IG_USER_ID}/media", media_type="CAROUSEL", children=",".join(children), caption=caption)
    g.wait_container(parent["id"])
    m = g.post(f"{g.IG_USER_ID}/media_publish", creation_id=parent["id"])
    return {"ig_media_id": m["id"], "ig_permalink": ig_permalink(m["id"]), "_fb_photo_ids": [p for p, _ in photos]}


def ig_image(image, caption):
    _, url = upload_page_photo(image)
    c = g.post(f"{g.IG_USER_ID}/media", image_url=url, caption=caption)
    g.wait_container(c["id"])
    m = g.post(f"{g.IG_USER_ID}/media_publish", creation_id=c["id"])
    return {"ig_media_id": m["id"], "ig_permalink": ig_permalink(m["id"])}


def fb_reel(video, caption):
    tok = g.page_token()
    start = g.post(f"{g.PAGE_ID}/video_reels", upload_phase="start", access_token=tok)
    vid = start["video_id"]
    g.rupload(f"https://rupload.facebook.com/video-upload/{g.VERSION}/{vid}", video)
    g.post(f"{g.PAGE_ID}/video_reels", upload_phase="finish", video_id=vid,
           video_state="PUBLISHED", description=caption, access_token=tok)
    return {"fb_video_id": vid}


def fb_photos(photo_ids, caption):
    tok = g.page_token()
    params = {"message": caption, "access_token": tok}
    for i, pid in enumerate(photo_ids):
        params[f"attached_media[{i}]"] = json.dumps({"media_fbid": pid})
    r = g.post(f"{g.PAGE_ID}/feed", **params)
    return {"fb_post_id": r["id"]}


def recent_posts(limit=40):
    """Recent Instagram posts (for duplicate checks)."""
    d = g.get(f"{g.IG_USER_ID}/media", fields="caption,timestamp,media_product_type,permalink", limit=str(limit))
    return [{"time": m["timestamp"], "type": m.get("media_product_type"), "link": m.get("permalink"),
             "first_line": (m.get("caption") or "").split("\n")[0][:160]} for m in d.get("data", [])]


def recent_captions(limit=8):
    """Full captions of the latest posts (used to avoid repeating the same music track)."""
    d = g.get(f"{g.IG_USER_ID}/media", fields="caption", limit=str(limit))
    return [m.get("caption") or "" for m in d.get("data", [])]


def valid_handles(handles):
    """Which @handles are real Instagram business/creator accounts (safe to mention)."""
    ok = {}
    for h in handles:
        h = h.lstrip("@")
        try:
            d = g.get(g.IG_USER_ID, fields=f"business_discovery.username({h}){{username,followers_count}}")
            ok[h] = d["business_discovery"].get("followers_count")
        except g.GraphError:
            ok[h] = None
    return ok

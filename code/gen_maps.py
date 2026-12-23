#!/usr/bin/env python3
"""Deterministic sample room-layout generator for Signature Space Mapping.
Writes a sharded archive: data/maps.json is a small manifest
({total, shard_size, shards:[{file,count,first_id,last_id}]}) and the records
live in data/maps-000.json, data/maps-001.json, ... (SHARD_SIZE each, well
under GitHub's 100 MB per-file limit). Also writes data/stats.json.
A legacy single-file data/maps.json ({total, maps:[...]}) is still readable
and is migrated to shards on the next run.
Samples are CLEARLY labeled kind:'sample' — never posed as real user maps.
IDs: JAH-MAP-######, sequential from data/stats.json next_index (never reused).
"""
import argparse, glob, json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
MAPS_JSON = os.path.join(DATA, "maps.json")
STATS_JSON = os.path.join(DATA, "stats.json")
SHARD_SIZE = 50000

TYPES = [
    ("Studio Flat", ["living", "kitchen nook", "bath"]),
    ("One-Bedroom", ["living", "bedroom", "kitchen", "bath"]),
    ("Two-Bedroom", ["living", "bedroom A", "bedroom B", "kitchen", "bath"]),
    ("Home Office", ["office", "hall", "bath"]),
    ("Garage Workshop", ["garage", "workshop", "storage"]),
    ("Kitchen Diner", ["kitchen", "dining", "pantry"]),
    ("Loft", ["loft", "studio", "bath"]),
    ("Cabin", ["great room", "bunk", "porch"]),
]

ADJ = ["Maple", "Cedar", "Birch", "Elm", "Oak", "Pine", "Ash", "Willow",
       "North", "South", "East", "West", "Sunny", "Quiet", "Cozy", "Bright"]

def gen_one(rng, idx):
    tname, rooms_t = rng.choice(TYPES)
    name = "%s %s %d" % (rng.choice(ADJ), tname, rng.randint(2, 98))
    # lay rooms out in a row with slight jitter
    x = 0.0
    rooms, doors = [], []
    for r in rooms_t:
        w = round(rng.uniform(8, 16), 1)
        h = round(rng.uniform(8, 14), 1)
        rooms.append({"x": round(x, 1), "y": 0.0, "w": w, "h": h, "label": r})
        if x > 0:
            doors.append({"x": round(x, 1), "y": round(h / 2, 1)})
        x += w
    blurb = "%s sample layout: %s." % (tname.lower(), ", ".join(rooms_t))
    return {"id": "JAH-MAP-%06d" % idx, "name": name, "kind": "sample",
            "blurb": blurb, "rooms": rooms, "doors": doors}

def load_stats():
    if os.path.exists(STATS_JSON):
        return json.load(open(STATS_JSON))
    return {"next_index": 1, "total": 0}

def load_maps():
    """Read the archive in either sharded-manifest or legacy single-file form."""
    if not os.path.exists(MAPS_JSON):
        return []
    with open(MAPS_JSON) as f:
        j = json.load(f)
    if "maps" in j:
        return j.get("maps", [])
    maps = []
    for shard in j.get("shards", []):
        path = os.path.join(DATA, os.path.basename(shard["file"]))
        with open(path) as f:
            maps.extend(json.load(f).get("maps", []))
    if len(maps) != j.get("total", len(maps)):
        raise SystemExit("shard count mismatch: manifest total %s, loaded %d"
                         % (j.get("total"), len(maps)))
    return maps

def write_maps(maps):
    """Write records as SHARD_SIZE shards plus the maps.json manifest.
    Unchanged shards serialize byte-identically, so a drip only changes the
    last shard, the manifest, and stats."""
    shards = []
    keep = set()
    for i in range(0, len(maps), SHARD_SIZE):
        chunk = maps[i:i + SHARD_SIZE]
        fname = "maps-%03d.json" % (i // SHARD_SIZE)
        keep.add(fname)
        with open(os.path.join(DATA, fname), "w") as f:
            json.dump({"shard": i // SHARD_SIZE, "count": len(chunk),
                       "maps": chunk}, f)
        shards.append({"file": fname, "count": len(chunk),
                       "first_id": chunk[0]["id"], "last_id": chunk[-1]["id"]})
    for stale in glob.glob(os.path.join(DATA, "maps-[0-9][0-9][0-9].json")):
        if os.path.basename(stale) not in keep:
            os.remove(stale)
    manifest = {"total": len(maps), "shard_size": SHARD_SIZE, "shards": shards}
    with open(MAPS_JSON, "w") as f:
        json.dump(manifest, f, indent=1)
        f.write("\n")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=34034)
    args = ap.parse_args()
    os.makedirs(DATA, exist_ok=True)
    stats = load_stats()
    maps = load_maps()
    have = {m["id"] for m in maps}
    rng = random.Random(args.seed + stats["next_index"])
    added = 0
    for _ in range(args.n):
        idx = stats["next_index"]
        rec = gen_one(rng, idx)
        if rec["id"] in have:
            continue
        maps.append(rec)
        have.add(rec["id"])
        stats["next_index"] = idx + 1
        added += 1
    stats["total"] = len(maps)
    write_maps(maps)
    with open(STATS_JSON, "w") as f:
        json.dump(stats, f, indent=1)
    print("MAPS: +%d samples, %d total (next %06d)" % (added, len(maps), stats["next_index"]))

if __name__ == "__main__":
    main()

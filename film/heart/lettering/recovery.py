"""Build or audit the two private Light asset volumes. Python 3.11+, standard library."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
from zipfile import ZipFile, ZipInfo, ZIP_STORED

MIB = 1 << 20
NAMES = ("01 - Lettering and Masks.zip", "02 - City Geometry and Masks.zip")
FONTS = (
    "glyphs/sources/PlusJakartaSans[wght].ttf",
    "glyphs/sources/LibreBaskerville-Italic[wght].ttf",
    "glyphs/sources/OFL-PlusJakartaSans.txt", "glyphs/sources/OFL-LibreBaskerville.txt",
    "glyphs/assets/Letters.blend", "glyphs/assets/main.npz", "glyphs/assets/italic.npz",
)
ASSETS = (
    FONTS + (
        "glyphs/checks/source.sha256", "glyphs/checks/mesh-test.json",
        "glyphs/checks/poses.json", "glyphs/checks/light-study.jpg", "glyphs/checks/pairings.jpg",
        "petal/opening.npz", "petal/release.zip", "petal/travel.zip",
        "petal/calibration.json", "petal/checks.json",
        "clean/clean.zip", "clean/checks/verification.json",
        "door/door.zip", "door/check.json",
        "space/flower.zip", "space/checks-final.csv", "space/rim-check.csv",
        "records/plan.json",
    ),
    ("west/city-geometry.zip", "west/city-masks.zip", "west/city-wing.zip"),
)
EDITORIAL = ("editorial/render.json", "editorial/shots.json")
ALLOWED = {".png", ".a8", ".f32", ".npy", ".npz", ".txt", ".json", ".csv"}
REVISIONS = ("comps/__init__.py", "comps/choreography.py", "comps/engine.py", "comps/expose.py")
# The original Light 01 volumes predate the current team filing instructions.
ORIGINAL_README_SHA256 = "47276dc9ea8959453908db450cae1b5ad75e7463c7a5cbf906128e87fbf054c7"
README = """ONE PETAL    LIGHT    01 + 02    PRIVATE RECOVERY

These volumes hold editable lettering and foreground data for the Light edition.
The base is Journey, 1920 by 1080 at 24 fps, 3,888 frames numbered from zero.
Use the code revision and original master matching the recovery records.
The records identify the planned edit and asset inputs. Keep the finished
delivery receipts separately to check the final picture and sound.

WHAT TO RETAIN

01  Lettering and Masks
    glyphs has the two original variable fonts, both license notices, editable
    Blender geometry, projection meshes and design checks. Open a working copy
    of Letters.blend in Blender 5.3.1. The 96-frame study is separate from the
    film clock. The alphabet contains 86 visible glyphs. Export changed meshes
    with the glyph editing script before making a new projection.
    petal has the opening, release and travel masks. The calibration summaries
    measure visible edges. Inspect frames 466 and 1337 if a letter crosses there.
    clean restores the two prior title areas from the original film.
    door supplies the town and entrance silhouettes with their moving anchors.
    space includes a separate optional final blossom mask for holdout testing.
    The presence of the mask does not imply lettering over the final blossom.
    records contains the original edit scan, including requested frame ranges.
    Each recovery record gives the code digests relative to the lettering
    package and the source master digest. Keep these with the delivery record.

02  City Geometry and Masks
    west has the camera and reduced visibility geometry, source notices,
    cropped city masks and the near wing for the lake shot. Preserve the
    original city project separately for materials and larger camera changes.

RESTORE IN A PRIVATE FOLDER

1. Check each outer ZIP against the SHA-256 in the private delivery record.
   Use a new empty folder outside version control. Extract both outer ZIPs
   into that same folder. Preserve subfolders. The README is identical in both.
   Keep every internal ZIP and NPZ intact. From the new folder run

   sha256sum -c MANIFEST-01.sha256
   sha256sum -c MANIFEST-02.sha256

   Each manifest covers all other members of its own volume. The ZIP comment
   identifies that manifest's SHA-256. A saved outer digest is the independent
   check. Keep both volumes and the notices together for future edits.

2. Set DATA to the restored folder, REPO to the corresponding code checkout,
   and WORK to a fresh private scratch folder. Use full local values. Set SOURCE
   to the separately preserved Journey master. Compare its SHA-256 with the
   source in the recovery record. Start the picture environment, then run

   export CODE="$REPO/film/heart/lettering"
   export PYTHONPATH="$CODE:$REPO/film:$REPO${PYTHONPATH:+:$PYTHONPATH}"
   export ONE_PETAL_WORK="$WORK"
   export ONE_PETAL_GLYPHS="$DATA/glyphs/assets"
   export ONE_PETAL_MATTES="$DATA/petal"
   export ONE_PETAL_CLEAN="$DATA/clean/clean.zip"
   export ONE_PETAL_DOOR="$DATA/door/door.zip"
   export ONE_PETAL_FLOWER="$DATA/space/flower.zip"
   export ONE_PETAL_WEST_MASKS="$DATA/west/city-masks.zip"
   export ONE_PETAL_WEST_WING="$DATA/west/city-wing.zip"
   export PLAN="$CODE/editorial/render.json" RENDERER="comps:composite"
   export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=1

3. Start a fresh process after setting these variables. Run

   python -c 'from comps import composite'
   python "$CODE/petal/check.py"
   python -m heart.lettering.delivery scan "$SOURCE" "$PLAN"

   Check the recorded revision and frame counts. Follow the delivery README
   for rendering and muxing. The recovery checks used Python 3.12.14,
   NumPy 2.3.5, OpenCV 5.1.0, SciPy 1.17.0, PyAV 19.1.0 and ModernGL 5.13.0.
   Use EGL with OpenGL 3.3 and FFmpeg for delivery. The repository
   holds the eastern masks, choreography, effects and code for these volumes.

Keep this in the private project. Retain both original ZIPs, the matching
repository revision, original Journey media, sound, captions, source
notices and delivery receipts. Work on copies. Store any modified assets
under a fresh revision. No voice tracks or tutorial videos are bundled.
""".encode("ascii")


def require(test, detail):
    if not test:
        raise ValueError(detail)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(file):
    with file.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def checksums(mapping):
    return "".join(f"{value}  {key}\n" for key, value in mapping.items()).encode("ascii")


def member_checks(z):
    names = z.namelist()
    require(len(names) == len(set(names)), "duplicated members")
    for item in z.infolist():
        n = item.filename
        require(n and not item.is_dir() and not n.startswith(("/", "\\")) and
                "\\" not in n and ":" not in n and not (set(n.split("/")) & {"", ".", ".."}) and
                not stat.S_ISLNK(item.external_attr >> 16) and not item.flag_bits & 1, "invalid entry")
    require(z.testzip() is None, "CRC mismatch")


def inspect_archive(stream, name):
    with ZipFile(stream) as z:
        member_checks(z)
        counts = Counter()
        for n in z.namelist():
            ext = PurePosixPath(n).suffix
            require(ext in ALLOWED or n == "SHA256SUMS", "unexpected payload")
            if name.endswith(".npz"):
                require(ext == ".npy", "unexpected NPZ payload")
            counts[ext or n] += 1
            if ext == ".npz":
                with z.open(n) as sub:
                    inspect_archive(sub, n)
        out = {"members": len(z.namelist()), "kinds": dict(counts)}
        if name == "west/city-geometry.zip":
            hashes = {n: digest(z.read(n)) for n in z.namelist() if n != "SHA256SUMS"}
            require(checksums(hashes) == z.read("SHA256SUMS"), "city geometry checksums")
        if "tracks.json" in z.namelist():
            tracks = json.loads(z.read("tracks.json"))
            out.update(frames=len(tracks["entries"]), samples=tracks["samples"],
                       schema=tracks["schema"], width=tracks["width"], height=tracks["height"])
        if name == "door/door.zip":
            out.update(frames=len(json.loads(z.read("anchors.json"))))
        return out


def provenance(root, code, source):
    plan = json.loads((root / "records/plan.json").read_bytes())
    revision = json.loads((code / EDITORIAL[0]).read_bytes())
    require(plan["source"] == sha(source), "original master digest")
    require(plan["plan"] == revision and plan["frames"] == 3888, "planned edit")
    for key in EDITORIAL + REVISIONS:
        if (root / key).exists():
            require(sha(root / key) == sha(code / key), "working and release versions differ")
    return {"edition": "Light", "revision": revision["revision"], "base": "Journey",
            "source_sha256": plan["source"], "width": 1920, "height": 1080,
            "fps": 24, "frame_count": plan["frames"], "frame_origin": 0,
            "requested_by_plan": plan["requested"], "groups_in_plan": plan["selected_groups"],
            "code_sha256": {k: sha(code / k) for k in EDITORIAL + REVISIONS}}


def stored_instructions(path):
    """Accept only known editions of the instructions when verifying a saved volume."""
    require(path.is_file() and not path.is_symlink() and path.stat().st_size < 100*MIB,
            "volume size or type")
    with ZipFile(path) as z:
        member_checks(z)
        require("README.txt" in z.namelist() and z.getinfo("README.txt").file_size < 64*1024,
                "invalid instructions")
        data = z.read("README.txt")
    require(data == README or digest(data) == ORIGINAL_README_SHA256, "changed instructions")
    return data


def inputs(root, idx, provenance_record, instructions=README):
    items = {}
    hashes = {}
    archives = {}
    for key in ASSETS[idx]:
        path = root / key
        require(path.is_file() and path.resolve() == path, "absent or linked input")
        hashes[key] = sha(path)
        items[key] = path
        if path.suffix in (".npz", ".zip"):
            archives[key] = inspect_archive(path, key)
    if idx == 0:
        glyphs = (root / "glyphs/checks/source.sha256").read_text().splitlines()
        declared = {"glyphs/" + s[66:]: s[:64] for s in glyphs}
        require(declared == {key: hashes[key] for key in FONTS}, "glyph checksums")
        for mesh in json.loads(items["glyphs/checks/mesh-test.json"].read_bytes()):
            require(mesh["sha256"] in (hashes[FONTS[-2]], hashes[FONTS[-1]]), "glyph mesh")
        clean = json.loads(items["clean/checks/verification.json"].read_bytes())
        require(clean["cache_sha256"] == hashes["clean/clean.zip"], "restoration checksums")
        require(json.loads(items["door/check.json"].read_bytes())["frames"] ==
                archives["door/door.zip"]["frames"] == 111, "door tracks")
    else:
        require(archives["west/city-masks.zip"]["frames"] == 530, "city frames")
        require(archives["west/city-wing.zip"]["frames"] == 262, "lake frames")
    part = f"{idx + 1:02d}"
    rec = dict(provenance_record, volume=part, archive_stats=archives, bytes_by_file={
        key: items[key].stat().st_size for key in ASSETS[idx]})
    receipt = (json.dumps(rec, indent=2, sort_keys=True) + "\n").encode("ascii")
    metadata = {"README.txt": instructions, f"RECOVERY-{part}.json": receipt}
    order = {**metadata, **items}
    expected = {**{k:digest(v) for k,v in metadata.items()}, **hashes}
    manifest_name = f"MANIFEST-{part}.sha256"
    order[manifest_name] = checksums(expected)
    expected[manifest_name] = digest(order[manifest_name])
    return order, expected, f"{expected[manifest_name]}  {manifest_name}".encode("ascii")


def build(path, items, comment):
    with ZipFile(path, "x", compression=ZIP_STORED) as z:
        for name, entry in items.items():
            info = ZipInfo(name, (2026, 12, 29, 0, 0, 0))
            info.external_attr = (stat.S_IFREG | 0o600) << 16
            with z.open(info, "w") as out:
                if isinstance(entry, bytes):
                    out.write(entry)
                else:
                    with entry.open("rb") as src:
                        shutil.copyfileobj(src, out, 256 * 1024)
        z.comment = comment


def verify(path, expected, comment):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size < 100*MIB, "volume size or type")
    with ZipFile(path) as z:
        member_checks(z)
        require(z.namelist() == list(expected) and z.comment == comment, "inventory or comment")
        for n, wanted in expected.items():
            with z.open(n) as stream:
                require(hashlib.file_digest(stream, "sha256").hexdigest() == wanted, f"changed {n}")
            if n.endswith((".zip", ".npz")):
                with z.open(n) as stream:
                    inspect_archive(stream, n)
    return {"sha256": sha(path), "bytes": path.stat().st_size, "members":len(expected),
            "manifest": comment.decode("ascii"), "hashes": expected}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("root","code","source","output"):
        p.add_argument("--"+key, type=Path, required=True)
    p.add_argument("--verify-only", action="store_true")
    args = p.parse_args()
    os.umask(0o077)
    root, code, output = args.root.resolve(), args.code.resolve(), args.output.resolve()
    require(output.is_dir() and not args.output.is_symlink(), "supply a private delivery folder")
    base = provenance(root, code, args.source)
    pending = []
    scratch = Path.cwd().resolve()
    require(args.verify_only or scratch.stat().st_dev == output.stat().st_dev, "use same filesystem")
    if not args.verify_only:
        require(not any(output.iterdir()), "use an empty delivery folder")
    instructions = stored_instructions(output / NAMES[0]) if args.verify_only else README
    for i,name in enumerate(NAMES):
        items, expected, comment = inputs(root, i, base, instructions)
        target = output / name
        local = target if args.verify_only else scratch / (name + ".checked")
        if not args.verify_only:
            build(local, items, comment)
        result = verify(local, expected, comment)
        pending.append((local, target, result))
    require(sum(o["bytes"] for _,_,o in pending) < 135*MIB, "combined budget")
    if not args.verify_only:
        require(not any(output.iterdir()), "changed delivery folder")
        for local, target, stats in pending:
            os.link(local, target)
            require(sha(target) == stats["sha256"], "released digest")
            local.unlink()
    print(json.dumps({target.name: stats for _,target,stats in pending}, indent=2))


if __name__ == "__main__":
    main()

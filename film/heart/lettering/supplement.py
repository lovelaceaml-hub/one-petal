"""Create or recheck Light's third recovery ZIP. Python 3.11+, standard library.

Use an existing private output folder. The first two volumes remain read only.
Build from a private working directory on the same filesystem as the output.
Only the third ZIP is published. --verify-only does not write anything.
"""
import argparse
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
from zipfile import BadZipFile, ZIP_STORED, ZipFile, ZipInfo

LIMIT = 100 << 20
EARLIER = ("01 - Lettering and Masks.zip", "02 - City Geometry and Masks.zip")
NAME = "03 - Scene materials and checks.zip"
MANIFEST = "MANIFEST-03.sha256"
MATERIALS = ("source/tissue.npz", "source/horizon.npz", "bud/bud.npz")
EDITORIAL = ("editorial/render.json", "editorial/shots.json")
STUDY = EDITORIAL + tuple("comps/" + key + ".py" for key in
                          ("__init__", "choreography", "engine", "expose"))
ASSETS = MATERIALS + ("plan.json", "archive/records/plan.json") + tuple("archive/" + k for k in STUDY)
TEXT = {".py", ".json", ".jsonl", ".csv", ".tsv", ".txt", ".log", ".md", ".srt", ".vtt", ".sha256"}
WORDS = ("ONE PETAL", "MOUNTAINS", "SEAS", "EAST", "WEST", "YOU")
README = """ONE PETAL   LIGHT   CURRENT EDIT   03

START HERE
Volume 03 supersedes the instructions in 01 and 02 for the current film.
Keep all three private volumes together. The first two supply shared assets,
including the original fonts, notices, editable Blender letters, restoration
patches and the foreground masks. Their earlier shot list and plan belong
to the light-01 study. The current pass is light-02.

The six placements read ONE PETAL, MOUNTAINS, SEAS, EAST, WEST and YOU.
Two more intervals restore the picture behind inherited titles. Everything
uses the original Journey clock, 1920 by 1080 at 24 fps, starting at frame 0.
The 03 plan is a scan of the edit. Only delivery checks confirm a print.

RESTORE
1. Compare the three ZIP digests with the independent delivery record before
   opening. Use a fresh folder outside the repository. Extract all three outer
   ZIPs into that same folder. The README shared by 01 and 02 is identical.
   Preserve internal ZIPs and NPZ files as they are. In that folder run

   sha256sum -c MANIFEST-01.sha256
   sha256sum -c MANIFEST-02.sha256
   sha256sum -c MANIFEST-03.sha256

   Each manifest checks every other member of its volume. Each outer ZIP
   comment records its own manifest hash. RECOVERY-03.json records the
   size and SHA-256 of the two earlier volumes and the original film.
   The source map covers the Python and JSON files in the lettering package
   as read from disk. Match it before rebuilding. Keep that code separately.

2. Supply full local values for DATA (restored folder), REPO (repository),
   SOURCE (original Journey master), WORK (fresh private scratch folder)
   and PRODUCTION (folder with the original three ZIPs). Use the picture
   environment. Set all variables before importing the compositor.

   export CODE="$REPO/film/heart/lettering"
   export PYTHONPATH="$CODE:$REPO/film:$REPO${PYTHONPATH:+:$PYTHONPATH}"
   export ONE_PETAL_WORK="$WORK"
   export ONE_PETAL_GLYPHS="$DATA/glyphs/assets"
   export ONE_PETAL_CLEAN="$DATA/clean/clean.zip"
   export ONE_PETAL_MATTES="$DATA/petal"
   export ONE_PETAL_WEST_MASKS="$DATA/west/city-masks.zip"
   export ONE_PETAL_WEST_WING="$DATA/west/city-wing.zip"
   export ONE_PETAL_TEXTURES="$DATA/source"
   export ONE_PETAL_HORIZON="$DATA/source/horizon.npz"
   export ONE_PETAL_BUD="$DATA/bud/bud.npz"
   export PLAN="$CODE/editorial/render.json" RENDERER="comps:composite"
   export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=1
   (cd "$CODE" && sha256sum -c "$DATA/CODE-03.sha256")
   python "$CODE/supplement.py" --verify-only --root "$DATA" --code "$CODE" --source "$SOURCE" --output "$PRODUCTION"
   python -m heart.lettering.delivery scan "$SOURCE" "$PLAN"

3. Compare the scan with plan.json at the root of the restored folder.
   Use the current editorial files and the delivery instructions in the code.
   The tissue cache contains petal and tree detail. The horizon cache holds
   light from the rendered stars and galaxy. The bud cache covers nearby
   flowers and a twig. Keep these files aligned with the original master.
   The optional checks folder holds private evidence such as caption files,
   measurements, receipts, guide generators and their checked illustration
   strips. Review scripts as text before use. The 03 record indexes all checks.
   Preserve the master, sound and finished prints separately.

EARLIER STUDY
Keep the archive folder out of the active import path. It holds the exact
light-01 editorial files, compositor and scan referenced by 01 and 02.
The original study uses the scan under records. To check both old volumes
with their original inputs, run

   python "$CODE/recovery.py" --verify-only --root "$DATA" --code "$DATA/archive" --source "$SOURCE" --output "$PRODUCTION"

To recreate the two study ZIPs, run that command without --verify-only and
point --output to a new empty private folder. Keep the original three ZIPs,
their notices and independent delivery records unchanged. Work on copies.
""".encode("ascii")


class Problem(ValueError):
    """Only fixed, non-sensitive messages reach the console."""


def need(ok, message):
    if not ok:
        raise Problem(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_info(path):
    need(path.is_file() and not path.is_symlink(), "Missing or linked reference file")
    with path.open("rb") as stream:
        return {"bytes": path.stat().st_size,
                "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}


def sums(values):
    return "".join(f"{values[key]}  {key}\n" for key in sorted(values)).encode("utf-8")


def safe(key):
    need(all(c.isprintable() and c not in ":\\\\" for c in key) and
         all(p and not p.startswith(".") and p == p.strip() for p in key.split("/")),
         "Unsafe member name")


def collect(folder, evidence=False):
    result = {}
    need(folder.is_dir() and not folder.is_symlink(), "Missing or linked input directory")
    for p in sorted(folder.rglob("*")):
        key = p.relative_to(folder).as_posix()
        if not evidence and "__pycache__" in key.split("/"):
            continue
        need(not p.is_symlink(), "Linked input")
        if p.is_dir():
            continue
        if not evidence and p.suffix not in (".py", ".json"):
            continue
        safe(key)
        need(p.is_file() and p.stat().st_size < LIMIT, "Invalid input")
        if evidence:
            validate_evidence(key, p.read_bytes())
            key = "checks/" + key
        result[key] = p
    need(result and len(result) == len({k.casefold() for k in result}), "Empty or duplicate inventory")
    return result


PLATE = re.compile(
    r"(?:catalog/tabs/(?:T[0-9]{2}(?:\.[1-9])?|D[0-9]{2}|OP[0-9]{2})|"
    r"board/output/strips/(?:ch[1-7]|cue-sheet|[0-9]{2}-[a-zA-Z0-9-]+)|"
    r"board/output/history/earlier-layouts)\.jpg")


def validate_evidence(key, data):
    """Accept only the named guide illustrations and the text records."""
    if not PLATE.fullmatch(key):
        validate_text(key, data)
        return
    need(len(data) < 2 << 20 and data.startswith(b"\xff\xd8\xff")
         and data.endswith(b"\xff\xd9"), "Invalid guide illustration")
    # The archived strips use three-channel JPEG. Require the known JFIF
    # or encoder marker. Reject embedded EXIF, XMP and secondary images.
    pos = 2
    frame = False
    while pos < len(data) - 2:
        need(data[pos] == 255 and pos + 4 <= len(data), "Invalid marker")
        marker = data[pos+1]
        length = int.from_bytes(data[pos+2:pos+4], "big")
        need(length >= 2 and pos+length+2 <= len(data), "Invalid length")
        segment = data[pos+4:pos+2+length]
        pos += length + 2
        if marker == 224:
            need(len(segment) == 14 and segment.startswith(b"JFIF\0"), "Invalid JFIF")
        elif marker == 254:
            need(re.fullmatch(rb"Lavc[0-9.]{1,18}\0", segment), "Unexpected comment")
        elif marker in (192, 194):
            need(not frame and len(segment) == 15 and segment[0] == 8 and
                 segment[5] == 3 and 1 <= int.from_bytes(segment[1:3], "big") <= 1600
                 and 1 <= int.from_bytes(segment[3:5], "big") <= 2200, "Invalid frame")
            frame = True
        elif marker == 218:
            need(frame and len(segment) >= 6, "Missing frame")
            # Skip stuffed bytes and restart markers to the next table,
            # scan or end marker. Progressive JPEG has multiple scans.
            end = re.search(rb"\xff[^\x00\xd0-\xd7]", data[pos:])
            need(end is not None, "Unterminated scan")
            pos += end.start()
        else:
            need(marker in (196, 219, 221), "Unexpected marker")
    need(frame and pos == len(data)-2, "Trailing bytes")


def check_plates(hashes, read):
    """Compare JPEG identity with the inventory made before packaging."""
    plates = {k.removeprefix("checks/"): v for k,v in hashes.items()
              if k.startswith("checks/") and k.endswith(".jpg")}
    key = "checks/illustrations.sha256"
    if plates or key in hashes:
        need(key in hashes and sums(plates) == read(key), "Guide artwork mismatch")


def validate_text(key, data):
    suffix = Path(key).suffix.lower()
    need(suffix in TEXT, "Checks accept text receipts, captions or logs only")
    text = data.decode("utf-8-sig")
    need("\0" not in text and not re.search(
        r"(?i)-{5}BEGIN [^-]*PRIVATE KEY|bearer\s+[a-z0-9._-]{15,}|"
        r"(?:api[_-]?key|access[_-]?token|refresh[_-]?token|password)[\"']?\s*[:=]\s*[\"']?[^\s\"']{8,}|"
        r"data:[^,\s]+;base64,", text), "Remove credentials or embedded media from checks")
    if suffix == ".json":
        json.loads(text)
    if suffix == ".jsonl":
        for line in text.splitlines():
            if line.strip():
                json.loads(line)


def inventory(z):
    keys = z.namelist()
    need(len(keys) == len({key.casefold() for key in keys}), "Duplicate members")
    need(sum(i.file_size for i in z.infolist()) < LIMIT, "Archive exceeds limit")
    for i in z.infolist():
        safe(i.filename)
        need(not i.flag_bits & 1 and not stat.S_ISLNK(i.external_attr >> 16),
             "Encrypted or linked member")
    return keys


def inspect_material(handle, key):
    with ZipFile(handle) as z:
        names = inventory(z)
        if key == MATERIALS[0]:
            expected = {"tissue.npy": (523, 805, 3), "trees.npy": (330, 703, 3)}
        elif key == MATERIALS[1]:
            expected = {"dots.npy": (1080, 1920), "warm.npy": (1080, 1920), "gas.npy": (958, 870, 3)}
        else:
            expected = {f"{k}{i}.npy": ((3,) if k == "b" else None)
                        for i in range(275, 332) for k in "ab"}
        need(set(expected) == set(names), "Material index mismatch")
        for n in names:
            with z.open(n) as part:
                head = part.read(10)
                size = int.from_bytes(head[8:], "little")
                need(head[:8] == b"\x93NUMPY\x01\x00" and 0 < size <= 4096, "Invalid array header")
                meta = ast.literal_eval(part.read(size).decode("ascii"))
                kind = "<i2" if n.startswith("b") else "|u1"
                shape = meta["shape"]
                need(meta["descr"] == kind and meta["fortran_order"] is False and
                     all(type(a) is int and a > 0 for a in shape), "Invalid array type")
                need(shape == expected[n] if expected[n] else len(shape) == 2, "Invalid material shape")
                need(z.getinfo(n).file_size == 10 + size + math.prod(shape) * int(kind[-1]),
                     "Material length mismatch")
        need(z.testzip() is None, "Material CRC mismatch")


def old_references(volumes):
    result = {}
    reference = None
    for i, name in enumerate(EARLIER, 1):
        path = volumes / name
        result[f"0{i}"] = file_info(path)
        with ZipFile(path) as z:
            names = inventory(z)
            manifest = f"MANIFEST-0{i}.sha256"
            raw = z.read(manifest)
            need(z.comment == f"{sha(raw)}  {manifest}".encode(), "Historical manifest digest")
            lines = raw.decode("utf-8").splitlines()
            need({s[66:] for s in lines} == set(names) - {manifest} and len(lines) == len(names)-1,
                 "Historical manifest membership")
            for line in lines:
                with z.open(line[66:]) as member:
                    need(hashlib.file_digest(member, "sha256").hexdigest() == line[:64],
                         "Historical member digest")
            meta = json.loads(z.read(f"RECOVERY-0{i}.json"))
            current = (meta["code_sha256"], meta["source_sha256"])
            need(meta["revision"] == "light-01" and set(current[0]) == set(STUDY) and
                 (reference is None or reference == current), "Study provenance mismatch")
            reference = current
            if i == 1:
                scan = z.read("records/plan.json")
    return result, reference[0], reference[1], scan


def validate_plan(scan, base, revision):
    plan = scan["plan"]
    need(scan["source"] == base and scan["frames"] == 3888 and plan["revision"] == revision and
         scan["requested"] == sum(b-a for a, b in plan["ranges"]) and
         scan["selected_groups"] == len(scan["groups"]) and
         scan["encoded_at_most"] == sum(b-a for a, b in scan["groups"]) and
         scan["encoded_at_most"] + scan["retained_at_least"] == scan["frames"], "Wrong scan or source")
    return plan


def read_assets(root):
    entries = {}
    for name in ASSETS:
        p = root / name
        need(p.resolve() == p and p.is_file() and p.stat().st_size < LIMIT, "Missing or linked asset")
        entries[name] = p
    return entries


def create(path, root, code, source, extra, refs):
    items = read_assets(root)
    prior, _, base, _ = refs
    master = file_info(source)
    need(master["sha256"] == base, "Master differs from original")
    files = collect(code)
    mapping = {k: file_info(p)["sha256"] for k,p in files.items()}
    shots = json.loads(files[EDITORIAL[1]].read_bytes())
    scan = json.loads(items["plan.json"].read_bytes())
    need(validate_plan(scan, base, "light-02") == json.loads(files[EDITORIAL[0]].read_bytes()),
         "Current scan differs from release plan")
    cues = [[s["words"],s["start"],s["stop"]] for s in shots]
    need(tuple(c[0] for c in cues) == WORDS and all(c[1:] in scan["plan"]["ranges"] for c in cues),
         "Editorial words or timing differ")
    additions = collect(extra, True) if extra else {}
    if additions:
        check_plates({k:file_info(v)["sha256"] for k,v in additions.items()},
                     lambda k: additions[k].read_bytes())
    meta = {"volume":"03", "revision":"light-02", "study":"light-01", "journey":master,
            "earlier_volumes":prior, "code_sha256":mapping, "placements":cues,
            "checks":{k:file_info(p) for k,p in additions.items()}}
    items.update(additions)
    items["README-03.txt"] = README
    items["CODE-03.sha256"] = sums(mapping)
    items["RECOVERY-03.json"] = (json.dumps(meta, indent=2, sort_keys=True) + "\n").encode("utf-8")
    hashes = {k:sha(v) if isinstance(v, bytes) else file_info(v)["sha256"] for k,v in items.items()}
    items[MANIFEST] = sums(hashes)
    need(sum(len(v) if isinstance(v,bytes) else v.stat().st_size for v in items.values()) < LIMIT,
         "Volume exceeds size limit")
    with ZipFile(path, "x", compression=ZIP_STORED) as z:
        for n,p in items.items():
            info = ZipInfo(n, (2026,12,29,0,0,0))
            info.external_attr = (stat.S_IFREG | 0o600) << 16
            z.writestr(info, p if isinstance(p, bytes) else p.read_bytes())
        z.comment = f"{sha(items[MANIFEST])}  {MANIFEST}".encode("ascii")


def verify(path, root, code, source, extra, refs):
    prior, study, base, historical_scan = refs
    result = file_info(path)
    need(result["bytes"] < LIMIT, "ZIP exceeds size limit")
    with ZipFile(path) as z:
        names = set(inventory(z))
        metadata = {"README-03.txt", "RECOVERY-03.json", "CODE-03.sha256", MANIFEST}
        need(metadata <= names, "Missing records")
        rec = json.loads(z.read("RECOVERY-03.json"))
        checks = rec["checks"]
        need(all(k.startswith("checks/") for k in checks) and
             names == set(ASSETS) | metadata | set(checks), "Unexpected payload")
        need(z.read("README-03.txt") == README and rec["volume"] == "03" and
             rec["revision"] == "light-02" and rec["study"] == "light-01", "Wrong release")
        hashes = {}
        for k in names - {MANIFEST}:
            with z.open(k) as f:
                hashes[k] = hashlib.file_digest(f, "sha256").hexdigest()
        manifest = z.read(MANIFEST)
        need(sums(hashes) == manifest and
             z.comment == f"{sha(manifest)}  {MANIFEST}".encode("ascii"), "Manifest mismatch")
        need(rec["earlier_volumes"] == prior and rec["journey"]["sha256"] == base and
             rec["journey"]["bytes"] > 0 and z.read("archive/records/plan.json") == historical_scan,
             "Prior volume identity mismatch")
        need(all(hashes["archive/"+k] == study[k] for k in STUDY), "Study code mismatch")
        need(validate_plan(json.loads(historical_scan),base,"light-01") ==
             json.loads(z.read("archive/editorial/render.json")), "Study scan mismatch")
        plan = validate_plan(json.loads(z.read("plan.json")), base, "light-02")
        need(tuple(c[0] for c in rec["placements"]) == WORDS and
             all(c[1:] in plan["ranges"] for c in rec["placements"]), "Placement mismatch")
        mapping = rec["code_sha256"]
        need(set(EDITORIAL).issubset(mapping) and z.read("CODE-03.sha256") == sums(mapping),
             "Current source manifest mismatch")
        for key,value in mapping.items():
            safe(key)
            need(key.endswith((".py",".json")) and re.fullmatch("[0-9a-f]{64}", value),
                 "Unexpected source type")
        for k in MATERIALS:
            with z.open(k) as stream:
                inspect_material(stream, k)
        for k,expected in checks.items():
            validate_evidence(k.removeprefix("checks/"),z.read(k))
            need(expected == {"bytes":z.getinfo(k).file_size, "sha256":hashes[k]},
                 "Receipt metadata mismatch")
        check_plates(hashes, z.read)
        if source is not None:
            need(file_info(source) == rec["journey"], "Master size or digest mismatch")
        if root is not None:
            for k,p in read_assets(root).items():
                need(file_info(p)["sha256"] == hashes[k], "Asset digest mismatch")
        if code is not None:
            current = {k:file_info(p)["sha256"] for k,p in collect(code).items()}
            need(mapping == current and json.loads((code/EDITORIAL[0]).read_bytes()) == plan,
                 "Current code or plan mismatch")
            shots = json.loads((code/EDITORIAL[1]).read_bytes())
            need(rec["placements"] == [[s["words"],s["start"],s["stop"]] for s in shots],
                 "Current cues mismatch")
        if extra is not None:
            need({k:file_info(p) for k,p in collect(extra, True).items()} == checks, "Receipt mismatch")
        return dict(result, revision="light-02", members=len(names), checks=len(checks),
                    code_files=len(mapping), manifest_sha256=sha(manifest),
                    earlier_volumes_verified=True, master_rechecked=source is not None,
                    code_rechecked=code is not None, inputs_rechecked=root is not None,
                    evidence_rechecked=extra is not None)


def run(args):
    out = args.output
    need(out.is_dir() and not out.is_symlink(), "Supply a private output folder")
    target = out / NAME
    if not args.verify_only:
        need(args.root and args.code and args.source, "Build requires --root, --code and --source")
        need(not target.exists() and not target.is_symlink(), "Existing third volume left untouched")
        need(out.stat().st_dev == Path.cwd().stat().st_dev, "Use scratch on output filesystem")
    root = args.root.resolve() if args.root else None
    refs = old_references(args.volumes or out)
    params = (root,args.code,args.source,args.extra,refs)
    if args.verify_only:
        return verify(target,*params)
    with tempfile.TemporaryDirectory(prefix="scene-", dir=Path.cwd()) as temp:
        path = Path(temp)/"packed.zip"
        create(path,*params)
        report = verify(path,*params)
        os.link(path,target)
        need(file_info(target)["sha256"] == report["sha256"], "Published checksum mismatch")
        return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,help="Current data folder containing source, bud, plan and archive")
    p.add_argument("--code",type=Path,help="Current lettering package on disk")
    p.add_argument("--source",type=Path,help="Original Journey master")
    p.add_argument("--output",type=Path,required=True,help="Folder for the third ZIP")
    p.add_argument("--volumes",type=Path,help="Read 01 and 02 here instead of the output folder")
    p.add_argument("--extra",type=Path,help="One curated folder of text evidence and optional guide strips")
    p.add_argument("--verify-only",action="store_true",help="Read only, compare any supplied inputs")
    os.umask(0o077)
    try:
        print(json.dumps(run(p.parse_args()),indent=2))
    except Problem as e:
        sys.exit(str(e))
    except (OSError,ValueError,TypeError,KeyError,IndexError,BadZipFile,SyntaxError,RuntimeError):
        sys.exit("Input, archive or evidence check failed")


if __name__ == "__main__":
    main()

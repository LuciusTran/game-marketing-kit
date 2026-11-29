"""Copy finished deliverables into a shared delivery folder: <root>/<Game Name>/<subdir>/...

The root comes from --root, else the GAME_MARKETING_DELIVERY_ROOT environment variable, else
`delivery.json` ({"delivery_root": "..."}) next to this skill's SKILL.md (written by install.py --delivery-root),
else an automatic per-OS default (Windows: data drive with most free space, e.g. D:\\Marketing_Game;
Linux: largest writable data volume under /mnt or /media, else ~/Marketing_Game; macOS: ~/Movies/Marketing_Game),
which is then saved to delivery.json so later deliveries use the same folder. `--show-root` prints the choice. Existing files are never overwritten unless --overwrite is given.
A delivery-manifest.json with sizes and SHA-256 is written in the game folder.
--zip then packs the game folder into <root>/<Game Name>/<Game Name>.zip (one file to send, kept inside the
game's own folder and excluded from itself); with --zip and no --item it only packs the existing folder.
The user guide <root>/HOW-TO-USE.md (from assets/delivery-guide.md) is created next to the game folders
when missing; an existing guide is never replaced.

python3 scripts/deliver.py --game "Game Name" --item video=/proj/Marketing/video/final.mp4 \
    --item store=/proj/StoreListing/google-play [--root /shared/Marketing] [--zip] [--overwrite] [--dry-run]
"""
import argparse, hashlib, json, os, platform, re, shutil, zipfile, datetime as dt
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]


FOLDER_NAME = 'Marketing_Game'
MIN_FREE_BYTES = 5 * 1024 ** 3


def _free(path):
    try:
        return shutil.disk_usage(path).free
    except OSError:
        return -1


def _writable(path):
    return os.path.isdir(path) and os.access(path, os.W_OK | os.X_OK)


def default_delivery_root(system=None):
    """Pick a sensible per-OS delivery folder when none is configured.

    Windows: the fixed data drive (not the system drive) with the most free space, e.g. D:\\Marketing_Game;
             falls back to %USERPROFILE%\\Documents\\Marketing_Game.
    Linux:   the writable data volume mounted under /mnt or /media/<user> with the most free space,
             e.g. /mnt/Data/Marketing_Game; falls back to ~/Marketing_Game.
    macOS:   ~/Movies/Marketing_Game.
    Volumes with less than 5 GB free are skipped.
    """
    system = system or platform.system()
    home = Path.home()
    if system == 'Windows':
        sys_drive = (os.environ.get('SystemDrive') or 'C:').upper().rstrip('\\')
        best = None
        for letter in 'DEFGHIJKLMNOPQRSTUVWXYZ':
            drive = f'{letter}:\\'
            if drive.upper().startswith(sys_drive) or not _writable(drive):
                continue
            free = _free(drive)
            if free >= MIN_FREE_BYTES and (best is None or free > best[1]):
                best = (drive, free)
        if best:
            return Path(best[0]) / FOLDER_NAME
        return home / 'Documents' / FOLDER_NAME
    if system == 'Darwin':
        return home / 'Movies' / FOLDER_NAME
    candidates = []
    user = os.environ.get('USER') or home.name
    for parent in (Path('/mnt'), Path('/media') / user, Path('/media'), Path('/run/media') / user):
        if not parent.is_dir():
            continue
        if os.path.ismount(parent) and _writable(parent) and _free(parent) >= MIN_FREE_BYTES:
            candidates.append((_free(parent), parent))  # the data disk itself is mounted at /mnt
        for mount in parent.iterdir():
            if mount.is_dir() and os.path.ismount(mount) and _writable(mount):
                free = _free(mount)
                if free >= MIN_FREE_BYTES:
                    candidates.append((free, mount))
    if candidates:
        return max(candidates)[1] / FOLDER_NAME
    return home / FOLDER_NAME


def resolve_root(cli, persist=True):
    """Delivery root: --root > GAME_MARKETING_DELIVERY_ROOT > delivery.json > per-OS default (then saved)."""
    if cli:
        return Path(cli), 'argument'
    if os.environ.get('GAME_MARKETING_DELIVERY_ROOT'):
        return Path(os.environ['GAME_MARKETING_DELIVERY_ROOT']), 'environment'
    cfg = SKILL / 'delivery.json'
    if cfg.exists():
        root = json.loads(cfg.read_text(encoding='utf-8')).get('delivery_root')
        if root:
            return Path(root), 'delivery.json'
    root = default_delivery_root()
    if persist:
        try:
            cfg.write_text(json.dumps({'delivery_root': str(root), 'chosen': 'automatic per-OS default'}, indent=1) + '\n', encoding='utf-8')
        except OSError:
            pass
    return root, 'automatic per-OS default'


def safe_name(name):
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', '', name).strip().strip('.')
    if not name:
        raise ValueError('Game name is empty after removing path characters')
    return name


def plan(items, dest):
    pairs = []
    for spec in items:
        if '=' not in spec:
            raise ValueError(f'--item needs SUBDIR=PATH: {spec}')
        sub, src = spec.split('=', 1)
        sub = sub.strip('/\\')
        if '..' in Path(sub).parts:
            raise ValueError(f'Invalid subdir {sub}')
        src = Path(src)
        if not src.exists():
            raise FileNotFoundError(src)
        if src.is_file():
            pairs.append((src, dest / sub / src.name))
        else:
            for f in sorted(p for p in src.rglob('*') if p.is_file()):
                pairs.append((f, dest / sub / src.name / f.relative_to(src)))
    return pairs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--game', help='game name as the folder name')
    ap.add_argument('--show-root', action='store_true', help='print the delivery root that would be used and exit')
    ap.add_argument('--item', action='append', default=[], help='SUBDIR=PATH (file or directory), repeatable')
    ap.add_argument('--zip', action='store_true', help='also pack the game folder into <root>/<Game Name>/<Game Name>.zip')
    ap.add_argument('--root')
    ap.add_argument('--overwrite', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    if not args.game and not args.show_root:
        ap.error('--game is required')
    root, source = resolve_root(args.root, persist=not args.dry_run and not args.show_root)
    if args.show_root:
        print(json.dumps(dict(delivery_root=str(root), source=source), indent=1, ensure_ascii=False))
        return
    root.mkdir(parents=True, exist_ok=True) if not args.dry_run else None
    if not args.item and not args.zip:
        ap.exit(2, 'Nothing to do: give --item SUBDIR=PATH and/or --zip.\n')
    dest = root / safe_name(args.game)
    archive = dest / (safe_name(args.game) + '.zip')
    if args.zip and archive.exists() and not args.overwrite:
        ap.exit(2, f'Nothing copied; {archive} exists (use --overwrite)\n')
    pairs = plan(args.item, dest)
    clashes = [str(d) for _, d in pairs if d.exists()]
    if clashes and not args.overwrite:
        ap.exit(2, 'Nothing copied; existing files (use --overwrite): ' + ', '.join(clashes[:10]) + '\n')
    files = []
    for src, d in pairs:
        files.append(dict(source=str(src), file=str(d.relative_to(dest)), bytes=src.stat().st_size,
                          sha256=hashlib.sha256(src.read_bytes()).hexdigest()))
        if not args.dry_run:
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, d)
    if files and not args.dry_run:
        manifest = dict(game=args.game, delivered_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), files=files)
        (dest / 'delivery-manifest.json').write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding='utf-8')
    zipped = None
    if args.zip:
        if not dest.is_dir() and not args.dry_run:
            ap.exit(2, f'No game folder to zip: {dest}\n')
        if not args.dry_run:
            tmp = archive.with_suffix('.zip.partial')
            with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
                for f in sorted(p for p in dest.rglob('*') if p.is_file() and p not in (archive, tmp)):
                    z.write(f, (Path(dest.name) / f.relative_to(dest)).as_posix())
            with zipfile.ZipFile(tmp) as z:
                bad = z.testzip()
                if bad:
                    tmp.unlink(); ap.exit(1, f'Zip check failed at {bad}\n')
                count = len(z.namelist())
            tmp.replace(archive)
            zipped = dict(zip=str(archive), entries=count, bytes=archive.stat().st_size)
        else:
            zipped = dict(zip=str(archive), dry_run=True)
    guide = root / 'HOW-TO-USE.md'
    guide_written = False
    if not guide.exists() and (SKILL / 'assets' / 'delivery-guide.md').is_file() and not args.dry_run and root.is_dir():
        shutil.copy2(SKILL / 'assets' / 'delivery-guide.md', guide)
        guide_written = True
    print(json.dumps(dict(destination=str(dest), files=len(files), dry_run=args.dry_run, archive=zipped,
                          guide=str(guide), guide_written=guide_written), indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()

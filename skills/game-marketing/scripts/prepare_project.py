"""Create a portable creative workspace and unique runs; never overwrite existing files."""
import argparse
import datetime as dt
import json
from pathlib import Path
import sys
import uuid

SKILL = Path(__file__).resolve().parents[1]
TEMPLATES = SKILL / 'assets' / 'templates'


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + '\n'


def positive(value):
    result = int(value)
    if result <= 0:
        raise argparse.ArgumentTypeError('must be positive')
    return result


def initialize(directory, game_name, engine, width, height, fps, dry_run=False):
    directory = Path(directory).resolve()
    if width % 2 or height % 2:
        raise ValueError('Choose even dimensions for the bundled yuv420p MP4 encoder.')
    names = ['brief.md', 'game-profile.json', 'storyboard.json', 'review-policy.json', 'review-report.md']
    payloads = {name: (TEMPLATES / name).read_text(encoding='utf-8') for name in names}
    profile = json.loads(payloads['game-profile.json'])
    profile.update(game_name=game_name, engine=engine)
    profile['output'] = dict(width=width, height=height, fps=fps)
    payloads['game-profile.json'] = dump(profile)
    collisions = [str(directory / name) for name in names if (directory / name).exists()]
    if collisions:
        raise FileExistsError('Nothing written; existing files: ' + ', '.join(collisions))
    if directory.exists() and not directory.is_dir():
        raise ValueError('Workspace destination must be a directory.')
    if not dry_run:
        directory.mkdir(parents=True, exist_ok=True)
        for name, content in payloads.items():
            with (directory / name).open('x', encoding='utf-8', newline='\n') as stream:
                stream.write(content)
    return dict(action='init', directory=str(directory), files=names, dry_run=dry_run,
                next='Fill native adapter mappings, brief, storyboard and policy before capturing.')


def new_run(directory, dry_run=False):
    directory = Path(directory).resolve()
    profile = json.loads((directory / 'game-profile.json').read_text(encoding='utf-8'))
    output = profile['output']
    for name in ('width', 'height', 'fps'):
        if isinstance(output[name], bool) or not isinstance(output[name], (int, float)) or output[name] <= 0:
            raise ValueError('Invalid output ' + name)
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    run_id = stamp + '-' + uuid.uuid4().hex[:12]
    target = directory / 'runs' / run_id
    manifest = dict(schema_version=1, run_id=run_id, synthetic=False, complete=False,
                    expected_frame_count=None, fps=output['fps'], width=output['width'], height=output['height'],
                    frames='frames.jsonl', events='events.jsonl', audio_audit='audio-audit.json',
                    source=dict(complete=False, run_id=run_id, final_media=None, final_media_sha256=None),
                    mechanics_fidelity=dict(status='not_measured', method=None, evidence=[]))
    if not dry_run:
        target.mkdir(parents=True, exist_ok=False)
        with (target / 'capture-manifest.json').open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(dump(manifest))
    return dict(action='new-run', run_id=run_id, directory=str(target), dry_run=dry_run,
                manifest=manifest,
                next='Adapter writes real frames/events; set capture completion only after flushing and restoring state. Bind final-media hash and decoded audio audit after encoding.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    init = sub.add_parser('init')
    init.add_argument('directory', type=Path)
    init.add_argument('--game-name', required=True)
    init.add_argument('--engine', choices=['unity', 'unreal', 'godot', 'custom', 'prerecorded'], required=True)
    # No defaults: the brief (common.md) resolves orientation, size and fps; a script default
    # silently overriding it produced 60 fps portrait workspaces for 30 fps landscape games.
    init.add_argument('--width', type=positive, required=True)
    init.add_argument('--height', type=positive, required=True)
    init.add_argument('--fps', type=positive, required=True)
    init.add_argument('--dry-run', action='store_true')
    run = sub.add_parser('new-run')
    run.add_argument('directory', type=Path)
    run.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    try:
        if args.command == 'init':
            result = initialize(args.directory, args.game_name, args.engine, args.width, args.height, args.fps, args.dry_run)
        else:
            result = new_run(args.directory, args.dry_run)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, str(error) + '\n')
    print(dump(result))


if __name__ == '__main__':
    main()

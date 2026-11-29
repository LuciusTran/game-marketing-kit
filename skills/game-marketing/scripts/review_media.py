#!/usr/bin/env python3
"""Render recorded capture frames. Synthetic inputs test this helper, not a game."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from fractions import Fraction

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont


ASSETS = Path(__file__).resolve().parent.parent / "assets"


class MediaError(ValueError):
    pass


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path):
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def integer(value, name: str, minimum=0) -> int:
    if type(value) is not int or value < minimum:
        raise MediaError(f"{name} must be an integer >= {minimum}")
    return value


def number(value, name: str, minimum=None, maximum=None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise MediaError(f"{name} must be a finite number")
    if minimum is not None and value < minimum or maximum is not None and value > maximum:
        raise MediaError(f"{name} must be between {minimum} and {maximum}")
    return float(value)


def relative_file(base: Path, value, name: str) -> Path:
    if not isinstance(value, str) or not value or Path(value).is_absolute():
        raise MediaError(f"{name} must be a nonempty relative file path")
    path = (base / value).resolve()
    if not path.is_file():
        raise MediaError(f"{name} does not exist: {path}")
    return path


@dataclass
class Capture:
    path: Path
    manifest: dict
    frames_path: Path
    frames: list
    images: list
    protected: set

    @property
    def size(self):
        return self.manifest["width"], self.manifest["height"]

    @property
    def fps(self):
        return self.manifest["fps"]


def pointer_values(pointer: dict):
    if not isinstance(pointer, dict):
        raise MediaError("pointer must be an object")
    visible = pointer.get("visible")
    if visible is None:
        state = pointer.get("state")
        if state not in {"hidden", "enter", "hover", "press", "drag", "lift", "glide", "transit", "exit"}:
            raise MediaError("pointer needs boolean visible or an explicit supported state")
        visible = state != "hidden"
    if type(visible) is not bool:
        raise MediaError("pointer.visible must be boolean")
    if not visible:
        return None
    tip = pointer.get("tip_px")
    if not isinstance(tip, list) or len(tip) != 2:
        raise MediaError("visible pointer.tip_px must contain x and y")
    x, y = (number(value, "pointer.tip_px") for value in tip)
    scale = number(pointer.get("scale", 1), "pointer.scale", 0.001, 8)
    angle = number(pointer.get("angle_deg", 0), "pointer.angle_deg")
    alpha = number(pointer.get("alpha", 1), "pointer.alpha", 0, 1)
    contact = pointer.get("contact", False)
    if type(contact) is not bool:
        raise MediaError("pointer.contact must be boolean")
    return (x, y), scale, angle, alpha, contact


def load_capture(path: Path) -> Capture:
    path = path.resolve()
    manifest = read_json(path)
    if not isinstance(manifest, dict) or type(manifest.get("schema_version")) is not int or manifest["schema_version"] != 1:
        raise MediaError("manifest.schema_version must be numeric 1")
    run = manifest.get("run_id")
    if not isinstance(run, str) or not run.strip():
        raise MediaError("manifest.run_id must be nonempty")
    if type(manifest.get("synthetic")) is not bool:
        raise MediaError("manifest.synthetic must be boolean")
    if manifest.get("complete") is not True:
        raise MediaError("capture manifest is incomplete")
    expected = integer(manifest.get("expected_frame_count"), "expected_frame_count", 1)
    integer(manifest.get("width"), "width", 1)
    integer(manifest.get("height"), "height", 1)
    number(manifest.get("fps"), "fps", 0.001, 1000)
    source = manifest.get("source")
    if not isinstance(source, dict) or source.get("complete") is not True or source.get("run_id") != run:
        raise MediaError("source must be complete and have the current run_id")
    frames_path = relative_file(path.parent, manifest.get("frames"), "frames")
    protected = {path, frames_path}
    if source.get("final_media") is not None:
        final = relative_file(path.parent, source["final_media"], "source.final_media")
        protected.add(final)
        if source.get("final_media_sha256") is not None and sha256(final) != source["final_media_sha256"]:
            raise MediaError("source.final_media_sha256 does not match the existing media")
    elif source.get("final_media_sha256") is not None:
        raise MediaError("source.final_media_sha256 requires final_media")
    frames, images = [], []
    with frames_path.open("r", encoding="utf-8-sig") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            frame = json.loads(line)
            if not isinstance(frame, dict) or type(frame.get("frame")) is not int or frame["frame"] != len(frames):
                raise MediaError(f"frames line {line_number}: frame indices must be contiguous from 0")
            if frame.get("run_id") != run:
                raise MediaError(f"frame {frame['frame']}: run_id differs from manifest")
            shot = frame.get("shot", frame.get("shot_id"))
            if not isinstance(shot, str) or not shot:
                raise MediaError(f"frame {frame['frame']}: shot or shot_id must be nonempty")
            image = relative_file(frames_path.parent, frame.get("image"), f"frame {frame['frame']}.image")
            with Image.open(image) as decoded:
                if decoded.size != (manifest["width"], manifest["height"]):
                    raise MediaError(f"image dimensions differ from manifest: {image}")
                decoded.load()
            if "pointer" in frame:
                pointer_values(frame["pointer"])
            frames.append(frame)
            images.append(image)
            protected.add(image)
    if len(frames) != expected:
        raise MediaError(f"expected {expected} frames; found {len(frames)}")
    return Capture(path, manifest, frames_path, frames, images, protected)


def pointer_affine(anchor, tip, scale, angle_deg):
    """Inverse affine mapping: source anchor lands on recorded tip, clockwise angle."""
    angle = math.radians(angle_deg)
    cosine, sine = math.cos(angle) / scale, math.sin(angle) / scale
    return (cosine, sine, anchor[0] - cosine * tip[0] - sine * tip[1],
            -sine, cosine, anchor[1] + sine * tip[0] - cosine * tip[1])


class Hand:
    def __init__(self, image_path: Path, metadata_path: Path, width_fraction: float):
        self.image_path, self.metadata_path = image_path.resolve(), metadata_path.resolve()
        self.image = Image.open(self.image_path).convert("RGBA")
        metadata = read_json(self.metadata_path)
        logical_anchor = metadata.get("anchor")
        canvas = metadata.get("canvas")
        if not isinstance(logical_anchor, list) or len(logical_anchor) != 2:
            raise MediaError("hand metadata needs anchor: [x, y]")
        if not isinstance(canvas, list) or len(canvas) != 2:
            raise MediaError("hand metadata needs canvas: [width, height]")
        for bound in canvas:
            integer(bound, "hand canvas", 1)
        for coordinate, bound in zip(logical_anchor, canvas):
            number(coordinate, "hand anchor", 0, bound - 1)
        raster_scale = (self.image.width / canvas[0], self.image.height / canvas[1])
        if not math.isclose(*raster_scale, rel_tol=1e-6):
            raise MediaError("hand metadata canvas and PNG must have the same aspect ratio")
        self.anchor = [coordinate * factor for coordinate, factor in zip(logical_anchor, raster_scale)]
        bbox = self.image.getchannel("A").getbbox()
        if bbox is None:
            raise MediaError("hand image is transparent")
        self.opaque_width = bbox[2] - bbox[0]
        self.width_fraction = number(width_fraction, "hand_width_fraction", 0.001, 1)

    def composite(self, frame: Image.Image, pointer: dict) -> Image.Image:
        values = pointer_values(pointer)
        if values is None:
            return frame
        tip, scale, angle, alpha, contact = values
        actual_scale = frame.width * self.width_fraction * scale / self.opaque_width
        hand = self.image.transform(frame.size, Image.Transform.AFFINE,
                                    pointer_affine(self.anchor, tip, actual_scale, angle),
                                    resample=Image.Resampling.BICUBIC)
        hand.putalpha(hand.getchannel("A").point(lambda value: round(value * alpha)))
        shadow_alpha = Image.new("L", frame.size)
        offset = max(1, round(frame.width * (0.004 if contact else 0.008)))
        shadow_alpha.paste(hand.getchannel("A"), (offset, offset))
        shadow_alpha = shadow_alpha.filter(ImageFilter.GaussianBlur(max(1, frame.width * (0.003 if contact else 0.006))))
        shadow_alpha = shadow_alpha.point(lambda value: round(value * (0.18 if contact else 0.24)))
        shadow = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        shadow.putalpha(shadow_alpha)
        return Image.alpha_composite(Image.alpha_composite(frame.convert("RGBA"), shadow), hand).convert("RGB")


def dissolve_frame(frame: Image.Image, card: Image.Image, progress: float) -> Image.Image:
    """The last dissolve frame equals the card exactly; the hold cannot jump."""
    progress = number(progress, "dissolve progress", 0, 1)
    if progress == 1:
        return card.copy()
    backdrop = frame.filter(ImageFilter.GaussianBlur(18 * frame.width / 1080 * progress))
    backdrop = ImageEnhance.Brightness(backdrop).enhance(1 - 0.35 * progress)
    return Image.blend(backdrop, card, progress)


class Render:
    def __init__(self, capture: Capture, args):
        self.capture = capture
        self.first = integer(args.first_frame, "first_frame")
        self.last = len(capture.frames) if args.last_frame is None else integer(args.last_frame, "last_frame", 1)
        if not 0 <= self.first < self.last <= len(capture.frames):
            raise MediaError("selected interval must satisfy 0 <= first < last <= frame count")
        self.card = None
        self.card_path = None
        self.dissolve = self.hold = 0
        self.protected = set(capture.protected)
        if args.end_card:
            self.card_path = Path(args.end_card).resolve()
            with Image.open(self.card_path) as image:
                if image.size != capture.size:
                    raise MediaError("end card must have the manifest dimensions")
                self.card = image.convert("RGB")
            self.protected.add(self.card_path)
            self.dissolve = integer(args.dissolve_frames, "dissolve_frames", 1)
            self.hold = integer(args.end_card_frames, "end_card_frames", 0)
            if self.dissolve > self.last - self.first:
                raise MediaError("dissolve_frames exceeds selected source length")
        self.hand = None
        if not args.no_pointer and any("pointer" in frame and pointer_values(frame["pointer"]) is not None
                                       for frame in capture.frames[self.first:self.last]):
            self.hand = Hand(Path(args.hand_image), Path(args.hand_metadata), args.hand_width_fraction)
            self.protected.update((self.hand.image_path, self.hand.metadata_path))
        self.count = self.last - self.first + self.hold

    def frame(self, output_index: int) -> Image.Image:
        if not 0 <= output_index < self.count:
            raise MediaError("output frame outside rendered interval")
        source_index = self.first + output_index
        if source_index >= self.last:
            return self.card.copy()
        with Image.open(self.capture.images[source_index]) as image:
            frame = image.convert("RGB")
        data = self.capture.frames[source_index]
        if self.hand and "pointer" in data:
            frame = self.hand.composite(frame, data["pointer"])
        if self.card is not None and source_index >= self.last - self.dissolve:
            progress = (source_index - (self.last - self.dissolve) + 1) / self.dissolve
            frame = dissolve_frame(frame, self.card, progress)
        return frame

    def metadata(self):
        capture = self.capture
        return {
            "schema_version": 1, "run_id": capture.manifest["run_id"],
            "synthetic": capture.manifest["synthetic"],
            "evidence_status": "rendered_only_not_reviewed",
            "manifest": {"path": str(capture.path), "sha256": sha256(capture.path)},
            "frames": {"path": str(capture.frames_path), "sha256": sha256(capture.frames_path)},
            "source": capture.manifest["source"],
            "source_interval": {"first_frame": self.first, "last_frame_exclusive": self.last},
            "timeline_mapping": {
                "retained_source": {"source_first_frame": self.first, "source_last_frame_exclusive": self.last,
                                    "output_first_frame": 0, "output_last_frame_exclusive": self.last - self.first,
                                    "mapping": "output_frame = source_frame - source_interval.first_frame"},
                "dissolve": None if self.card is None else
                {"output_first_frame": self.last - self.first - self.dissolve,
                 "output_last_frame_exclusive": self.last - self.first,
                 "source_first_frame": self.last - self.dissolve, "source_last_frame_exclusive": self.last,
                 "effects": "progressive_blur_darkening_and_card_blend; final_frame_equals_card"},
                "hold": None if not self.hold else
                {"output_first_frame": self.last - self.first, "output_last_frame_exclusive": self.count,
                 "source_frame": None, "presentation_only": True},
                "pointer_composited": self.hand is not None,
                "final_frames": "already_composited; do_not_apply_pointer_or_end_card_again",
            },
            "render_settings": {"width": capture.size[0], "height": capture.size[1], "fps": capture.fps,
                                "output_frame_count": self.count, "duration_s": self.count / capture.fps,
                                "dissolve_frames": self.dissolve, "end_card_hold_frames": self.hold,
                                "end_card": None if self.card is None else
                                {"path": str(self.card_path), "sha256": sha256(self.card_path)},
                                "hand": None if self.hand is None else
                                {"image": str(self.hand.image_path), "image_sha256": sha256(self.hand.image_path),
                                 "metadata": str(self.hand.metadata_path), "metadata_sha256": sha256(self.hand.metadata_path),
                                 "anchor_raster_px": self.hand.anchor, "width_fraction": self.hand.width_fraction,
                                 "angle_convention": "clockwise_degrees", "origin": "top_left"}},
        }


def ensure_outputs(paths, protected, overwrite=False):
    resolved = [Path(path).resolve() for path in paths]
    for index, path in enumerate(resolved):
        for source in set(protected) | set(resolved[:index]):
            if path == source or path.exists() and source.exists() and path.samefile(source):
                raise MediaError(f"output collides with an input or another output: {path}")
        if path.exists() and not overwrite:
            raise MediaError(f"output exists (use --overwrite for generated outputs only): {path}")
        if path.exists() and not path.is_file():
            raise MediaError(f"output is not a file: {path}")
    return resolved


def probe(path: Path, executable="ffprobe"):
    completed = subprocess.run([executable, "-v", "error", "-count_frames", "-show_streams", "-show_format",
                                "-of", "json", str(path)], capture_output=True, text=True, check=False)
    if completed.returncode:
        raise MediaError(f"ffprobe failed: {completed.stderr.strip()}")
    return json.loads(completed.stdout)


def require_command(command):
    if shutil.which(command) is None:
        raise MediaError(f"required command not found: {command}")


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def encode(args):
    require_command(args.ffmpeg)
    require_command(args.ffprobe)
    capture = load_capture(Path(args.manifest))
    render = Render(capture, args)
    if capture.size[0] % 2 or capture.size[1] % 2:
        raise MediaError("H.264 yuv420p requires even width and height")
    audio = None
    audio_probe = None
    if args.audio:
        audio = Path(args.audio).resolve()
        if not audio.is_file():
            raise MediaError(f"audio does not exist: {audio}")
        audio_probe = probe(audio, args.ffprobe)
        if not any(stream.get("codec_type") == "audio" for stream in audio_probe["streams"]):
            raise MediaError("audio input has no audio stream")
        render.protected.add(audio)
    output = Path(args.output).resolve()
    if output.suffix.lower() != ".mp4":
        raise MediaError("encode output must have .mp4 extension")
    metadata_path = output.with_suffix(output.suffix + ".metadata.json")
    ensure_outputs([output, metadata_path], render.protected, args.overwrite)
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=".render-", suffix=".mp4", dir=output.parent)
    os.close(fd)
    temporary = Path(temporary_name)
    duration = render.count / capture.fps
    command = [args.ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-video_size", f"{capture.size[0]}x{capture.size[1]}", "-framerate", str(capture.fps), "-i", "pipe:0"]
    if audio:
        command += ["-i", str(audio)]
    command += ["-map", "0:v:0", "-c:v", "libx264", "-preset", "medium", "-crf", str(args.crf), "-pix_fmt", "yuv420p"]
    if audio:
        command += ["-map", "1:a:0", "-af", f"apad=whole_dur={duration:.9f},atrim=duration={duration:.9f},asetpts=PTS-STARTPTS",
                    "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-ar", "48000"]
    command += ["-t", f"{duration:.9f}", "-movflags", "+faststart", str(temporary)]
    process = None
    try:
        with tempfile.TemporaryFile(mode="w+b", dir=output.parent) as errors:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errors)
            try:
                for frame_index in range(render.count):
                    process.stdin.write(render.frame(frame_index).tobytes())
                process.stdin.close()
            except (BrokenPipeError, OSError):
                try:
                    process.stdin.close()
                except OSError:
                    pass
            process.wait()
            errors.seek(0)
            diagnostic = errors.read().decode("utf-8", errors="replace")
            if process.returncode:
                raise MediaError(f"ffmpeg failed ({process.returncode}): {diagnostic.strip()}")
        inspection = probe(temporary, args.ffprobe)
        video = next((stream for stream in inspection["streams"] if stream.get("codec_type") == "video"), {})
        if int(video.get("nb_read_frames", -1)) != render.count:
            raise MediaError("encoded frame count differs from requested count")
        if (video.get("width"), video.get("height")) != capture.size or video.get("pix_fmt") != "yuv420p" or video.get("codec_name") != "h264":
            raise MediaError("encoded video dimensions, codec or pixel format differ from requested settings")
        if abs(float(video.get("duration", 0)) - duration) > max(0.02, 0.5 / capture.fps):
            raise MediaError("encoded video duration differs from requested duration")
        if not math.isclose(float(Fraction(video.get("avg_frame_rate", "0/1"))), capture.fps, rel_tol=1e-6, abs_tol=1e-5):
            raise MediaError("encoded frame rate differs from requested frame rate")
        if audio:
            encoded_audio = next((stream for stream in inspection["streams"] if stream.get("codec_type") == "audio"), {})
            if float(encoded_audio.get("duration", 0)) < duration - 0.06:
                raise MediaError("encoded audio is clipped before the full video duration")
        metadata = render.metadata()
        metadata.update({"output": str(output), "output_sha256": sha256(temporary), "ffprobe": inspection,
                         "audio": None if audio is None else {"path": str(audio), "sha256": sha256(audio),
                         "input_ffprobe": audio_probe, "alignment": "provided_mix_time_zero_equals_rendered_clip_time_zero",
                         "processing": "pad_silence_or_trim_to_video_duration; AAC_stereo_48000Hz"},
                         "encoding": {"codec": "libx264", "pixel_format": "yuv420p", "crf": args.crf}})
        metadata["ffprobe"]["format"]["filename"] = str(output)
        ensure_outputs([output, metadata_path], render.protected, args.overwrite)
        os.replace(temporary, output)
        write_json(metadata_path, metadata)
    finally:
        if process is not None and process.poll() is None:
            process.kill()
            process.wait()
        temporary.unlink(missing_ok=True)
    return metadata_path


def sample_indices(count, fps, sample_fps):
    number(sample_fps, "sample_fps", 0.001, fps)
    indices, previous, step = [], -1, 0
    while True:
        index = round(step * fps / sample_fps)
        if index >= count:
            break
        if index != previous:
            indices.append(index)
            previous = index
        step += 1
    return indices


def sheet_image(render, indices, thumb_width, columns):
    thumb_height = round(thumb_width * render.capture.size[1] / render.capture.size[0])
    label_height, gap = 40, 8
    actual_columns = min(columns, len(indices))
    rows = math.ceil(len(indices) / columns)
    sheet = Image.new("RGB", (actual_columns * (thumb_width + gap) + gap,
                              rows * (thumb_height + label_height + gap) + gap), (26, 27, 30))
    draw, font = ImageDraw.Draw(sheet), ImageFont.load_default(size=12)
    for cell, index in enumerate(indices):
        x, y = gap + cell % columns * (thumb_width + gap), gap + cell // columns * (thumb_height + label_height + gap)
        thumbnail = render.frame(index).resize((thumb_width, thumb_height), Image.Resampling.LANCZOS)
        sheet.paste(thumbnail, (x, y))
        source_index = render.first + index
        shot = "end-card" if source_index >= render.last else str(render.capture.frames[source_index].get("shot", render.capture.frames[source_index].get("shot_id")))
        label = f"out {index}  {index / render.capture.fps:.3f}s"
        draw.text((x, y + thumb_height + 3), label, fill="white", font=font)
        draw.text((x, y + thumb_height + 19), f"{'hold' if source_index >= render.last else 'src ' + str(source_index)} | {shot}"[:max(12, thumb_width // 7)], fill=(190, 194, 200), font=font)
    return sheet


def sheets(args):
    capture = load_capture(Path(args.manifest))
    render = Render(capture, args)
    integer(args.thumb_width, "thumb_width", 40)
    integer(args.columns, "columns", 1)
    if args.thumb_width > 640 or args.columns > 12:
        raise MediaError("bounded sheets require thumb_width <= 640 and columns <= 12")
    integer(args.join_window, "join_window", 2)
    if args.join_window > 120:
        raise MediaError("join_window must be <= 120; sheets are paginated at four rows")
    out_dir = Path(args.out_dir).resolve()
    page_size = args.columns * 4
    samples = sample_indices(render.count, capture.fps, args.sample_fps)
    plans = []
    for page, start in enumerate(range(0, len(samples), page_size), 1):
        plans.append((out_dir / f"contacts-{page:04d}.png", samples[start:start + page_size]))
    for join in dict.fromkeys(args.joins):
        integer(join, "join frame", 1)
        start = join - args.join_window // 2
        stop = start + args.join_window
        if start < 0 or stop > render.count:
            raise MediaError(f"join {join} lacks {args.join_window} consecutive context frames")
        for page, offset in enumerate(range(start, stop, page_size), 1):
            plans.append((out_dir / f"join-{join:06d}-{page:02d}.png", list(range(offset, min(offset + page_size, stop)))))
    metadata_path = out_dir / "sheets.metadata.json"
    ensure_outputs([path for path, _ in plans] + [metadata_path], render.protected, args.overwrite)
    out_dir.mkdir(parents=True, exist_ok=True)
    artifacts = []
    for path, indices in plans:
        sheet_image(render, indices, args.thumb_width, args.columns).save(path)
        artifacts.append({"file": path.name, "sha256": sha256(path), "output_frames": indices})
    metadata = render.metadata()
    metadata.update({"sheets": artifacts, "sheet_settings": {"sample_fps": args.sample_fps,
                    "thumb_width": args.thumb_width, "columns": args.columns, "max_rows_per_page": 4,
                    "joins": args.joins, "join_window": args.join_window},
                    "limitation": "Pre-encode render sheets; no decoded playback, audio sync or creative approval is implied."})
    write_json(metadata_path, metadata)
    return metadata_path


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    commands = result.add_subparsers(dest="command", required=True)
    for command in ("encode", "sheets"):
        child = commands.add_parser(command)
        child.add_argument("--manifest", required=True)
        child.add_argument("--first-frame", type=int, default=0)
        child.add_argument("--last-frame", type=int, help="Exclusive source frame bound")
        child.add_argument("--end-card")
        child.add_argument("--dissolve-frames", type=int, default=12)
        child.add_argument("--end-card-frames", type=int, default=120)
        child.add_argument("--hand-image", default=str(ASSETS / "hand-pointer.png"))
        child.add_argument("--hand-metadata", default=str(ASSETS / "hand-pointer.json"))
        child.add_argument("--hand-width-fraction", type=float, default=0.245)
        child.add_argument("--no-pointer", action="store_true")
        child.add_argument("--overwrite", action="store_true")
        if command == "encode":
            child.add_argument("--output", required=True)
            child.add_argument("--audio", help="Already mixed track aligned to rendered clip time zero")
            child.add_argument("--ffmpeg", default="ffmpeg")
            child.add_argument("--ffprobe", default="ffprobe")
            child.add_argument("--crf", type=int, choices=range(0, 52), default=18)
            child.set_defaults(function=encode)
        else:
            child.add_argument("--out-dir", required=True)
            child.add_argument("--sample-fps", type=float, default=4)
            child.add_argument("--thumb-width", type=int, default=270)
            child.add_argument("--columns", type=int, default=5)
            child.add_argument("--joins", type=int, nargs="*", default=[])
            child.add_argument("--join-window", type=int, default=12)
            child.set_defaults(function=sheets)
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        output = args.function(args)
    except (MediaError, OSError, ValueError, KeyError, TypeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(f"Generated {output}. Rendering is not evidence approval.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

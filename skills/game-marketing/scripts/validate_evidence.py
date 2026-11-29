#!/usr/bin/env python3
"""Validate v1 normalized creative evidence. Python standard library only.

This consumes measurements; it does not extract them from media or approve art.
Exit codes: 0 measured pass, 1 observed failure, 2 incomplete evidence.
"""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys


CHECKS = (
    "capture_integrity", "camera_rotation", "camera_position", "camera_yaw",
    "subject_overlap", "hero_framing", "sky", "background_enemies", "finger",
    "ui_fades", "time_ramps", "missiles", "smoke", "audio_sync",
)


class Missing(ValueError):
    pass


def require(obj, key):
    if not isinstance(obj, dict) or key not in obj or obj[key] is None:
        raise Missing("Missing measurement: " + key)
    return obj[key]


def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise Missing("Expected finite number: " + label)
    return value


def num(obj, key):
    return number(require(obj, key), key)


def vector(value, length, label):
    if not isinstance(value, list) or len(value) != length:
        raise Missing("Expected %s values: %s" % (length, label))
    return [number(v, label) for v in value]


def array(obj, key):
    value = require(obj, key)
    if not isinstance(value, list):
        raise Missing("Expected list: " + key)
    return value


def boolean(obj, key):
    value = require(obj, key)
    if not isinstance(value, bool):
        raise Missing("Expected boolean: " + key)
    return value


def distance(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def read_json(path):
    with path.open(encoding="utf-8-sig") as handle:
        return json.load(handle)


def read_jsonl(path):
    with path.open(encoding="utf-8-sig") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def referenced(root, value):
    if not isinstance(value, str) or not value.strip():
        raise Missing("Missing referenced file path")
    path = Path(value)
    return path if path.is_absolute() else root / path


def result(check, status, observed=None, scope=None, reason=None):
    item = {"id": check, "status": status, "observed": observed or {}, "scope": scope or {}}
    if reason:
        item["reason"] = reason
    return item


def checked(observed, violations):
    return ("fail" if violations else "pass", observed, violations)


def probe_final_media(path, executable=None):
    executable = executable or shutil.which("ffprobe")
    if not executable:
        raise Missing("ffprobe unavailable; install/provide it with --ffprobe to measure final encoded media")
    command = [str(executable), "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
               "stream=width,height,avg_frame_rate,r_frame_rate,nb_frames,nb_read_frames", "-of", "json", str(path)]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Missing("Cannot probe final encoded media: " + str(error)) from error
    if completed.returncode:
        raise Missing("Final media probe failed: " + completed.stderr.strip()[:500])
    streams = array(json.loads(completed.stdout), "streams")
    if len(streams) != 1:
        raise Missing("Final media probe did not identify a video stream")
    stream = streams[0]
    try:
        fps = float(Fraction(require(stream, "avg_frame_rate")))
        nominal_fps = float(Fraction(require(stream, "r_frame_rate")))
        count = int(require(stream, "nb_read_frames"))
    except (ValueError, ZeroDivisionError) as error:
        raise Missing("Final media probe lacks usable counted frames/fps") from error
    if count <= 0 or fps <= 0 or abs(fps - nominal_fps) > 0.000001:
        raise Missing("Final media requires a measured constant output-frame timeline")
    return {"frame_count": count, "fps": fps, "width": num(stream, "width"), "height": num(stream, "height"), "method": "ffprobe -count_frames on final encoded bytes"}


def selected_frames(frames, policy):
    shots = policy.get("shots", "all")
    if shots != "all" and (not isinstance(shots, list) or not shots):
        raise Missing("shots must be 'all' or a nonempty list")
    selected = [f for f in frames if shots == "all" or require(f, "shot_id") in shots]
    if not selected:
        raise Missing("No output frames in declared scope")
    if shots != "all":
        absent = set(shots) - {require(f, "shot_id") for f in selected}
        if absent:
            raise Missing("Missing declared shots: " + ", ".join(sorted(absent)))
    return selected


def pairs(frames, cut_frames=()):
    return [(a, b) for a, b in zip(frames, frames[1:]) if b["frame"] == a["frame"] + 1 and b["frame"] not in cut_frames]


def visible_subjects(frame):
    subjects = array(frame, "subjects")
    ids = []
    for subject in subjects:
        identity = require(subject, "id")
        if not isinstance(identity, str) or not identity.strip() or identity in ids:
            raise Missing("Subject IDs must be nonempty and unique per output frame")
        ids.append(identity)
        require(subject, "role")
    return [s for s in subjects if boolean(s, "visible")]


def bbox(subject):
    box = vector(require(subject, "bbox"), 4, "bbox [x,y,width,height]")
    if box[2] <= 0 or box[3] <= 0:
        raise Missing("Visible bbox has nonpositive area")
    return box


def intersects_viewport(subject):
    x, y, width, height = bbox(subject)
    return min(1, x + width) > max(0, x) and min(1, y + height) > max(0, y)


def capture_integrity(manifest, frames, events, audio, root, thresholds, ffprobe=None):
    issues = []
    run_id = require(manifest, "run_id")
    if not isinstance(run_id, str) or not run_id.strip():
        raise Missing("run_id must be a nonempty current-run identifier")
    expected = num(manifest, "expected_frame_count")
    fps, width, height = [num(manifest, k) for k in ("fps", "width", "height")]
    if expected <= 0 or int(expected) != expected or fps <= 0 or min(width, height) <= 0 or int(width) != width or int(height) != height:
        raise Missing("Invalid expected frame count or output metadata")
    if not boolean(manifest, "complete"):
        raise Missing("Manifest is not complete")
    source = require(manifest, "source")
    if not boolean(source, "complete"):
        raise Missing("Source completion marker is absent/false")
    if require(source, "run_id") != run_id:
        issues.append("Source belongs to a different run_id")
    if len(frames) != expected:
        issues.append("Expected %s frames, received %s" % (expected, len(frames)))
    for index, frame in enumerate(frames):
        if num(frame, "frame") != index:
            issues.append("Noncontiguous/duplicate/out-of-order frame at row %s" % index)
        if require(frame, "run_id") != run_id:
            issues.append("Stale frame run_id at row %s" % index)
        if require(frame, "schema_version") != 1:
            issues.append("Unsupported frame schema at row %s" % index)
        require(frame, "shot_id")
        for key, value in (("fps", fps), ("width", width), ("height", height)):
            if num(frame, key) != value:
                issues.append("Frame %s %s differs from output metadata" % (index, key))
        if abs(num(frame, "time_s") - index / fps) > 0.000001:
            issues.append("Frame %s timestamp differs from output-frame timeline" % index)
    ids = set()
    for event in events:
        event_id = require(event, "id")
        if not isinstance(event_id, str) or not event_id.strip() or not isinstance(require(event, "type"), str) or not event["type"].strip():
            raise Missing("Events require nonempty string id and type")
        if event_id in ids:
            issues.append("Duplicate event id: " + str(event_id))
        ids.add(event_id)
        if require(event, "run_id") != run_id:
            issues.append("Stale event run_id: " + str(event_id))
        if require(event, "schema_version") != 1:
            issues.append("Unsupported event schema: " + str(event_id))
        event_frame = num(event, "frame")
        if int(event_frame) != event_frame or not 0 <= event_frame < expected:
            issues.append("Event outside output-frame timeline: " + str(event_id))
        elif event_frame < len(frames) and require(event, "shot_id") != frames[int(event_frame)]["shot_id"]:
            issues.append("Event shot differs from its output frame: " + str(event_id))
    if audio is not None:
        if require(audio, "run_id") != run_id:
            issues.append("Stale audio audit run_id")
        if require(audio, "schema_version") != 1:
            issues.append("Unsupported audio audit schema")
    media_hash = require(source, "final_media_sha256")
    if not isinstance(media_hash, str) or len(media_hash) != 64:
        raise Missing("final_media_sha256 must identify final rendered media")
    media_path = referenced(root, require(source, "final_media"))
    digest = hashlib.sha256()
    with media_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest().lower() != media_hash.lower():
        issues.append("Final media bytes do not match source hash")
    if audio is not None and require(audio, "final_media_sha256") != media_hash:
        issues.append("Audio audit is not bound to the final media hash")
    encoded = probe_final_media(media_path, ffprobe)
    for key, expected_value in (("frame_count", expected), ("fps", fps), ("width", width), ("height", height)):
        if abs(num(encoded, key) - expected_value) > 0.000001:
            issues.append("Final encoded %s differs from normalized output-frame manifest" % key)
    return checked({"frame_count": len(frames), "expected_frame_count": expected,
                    "fps": fps, "width": width, "height": height,
                    "final_media_sha256": digest.hexdigest(), "encoded_media": encoded}, issues)


def camera_check(check, frames, t, permitted_cuts):
    cut_frames = []
    if not isinstance(permitted_cuts, list):
        raise Missing("permitted_cuts must be an explicit list")
    for cut in permitted_cuts:
        frame = num(cut, "frame")
        if frame < 1 or int(frame) != frame or not isinstance(cut.get("reason"), str) or not cut["reason"].strip():
            raise Missing("Permitted cuts need a positive integer frame and explicit reason")
        cut_frames.append(frame)
    adjacent = pairs(frames, cut_frames)
    if not adjacent:
        raise Missing("Need adjacent measured output frames outside explicitly permitted cuts")
    values, issues = [], []
    if check == "camera_rotation":
        limit = num(t, "max_degrees_per_frame")
        for a, b in adjacent:
            qs = [vector(require(require(f, "camera"), "rotation_xyzw"), 4, "quaternion") for f in (a, b)]
            norms = [math.sqrt(sum(v * v for v in q)) for q in qs]
            if any(n <= 0 or abs(n - 1) > 0.01 for n in norms):
                raise Missing("Camera rotation requires normalized, nonzero quaternions")
            dot = abs(sum(x * y for x, y in zip(*qs)) / (norms[0] * norms[1]))
            values.append(math.degrees(2 * math.acos(min(1, dot))))
    elif check == "camera_position":
        limit = num(t, "max_pivot_distance_fraction_per_frame")
        for a, b in adjacent:
            ca, cb = require(a, "camera"), require(b, "camera")
            pa = vector(require(ca, "position"), 3, "camera.position")
            pb = vector(require(cb, "position"), 3, "camera.position")
            pivot = vector(require(ca, "pivot"), 3, "camera.pivot")
            radius = distance(pa, pivot)
            if radius <= 0:
                raise Missing("Camera-pivot distance must be positive")
            values.append(distance(pa, pb) / radius)
    else:
        limit = num(t, "max_speed_change_degrees_per_second")
        speeds = []
        for a, b in adjacent:
            dt = num(b, "time_s") - num(a, "time_s")
            if dt <= 0:
                raise Missing("Camera timestamps must increase")
            speed = (num(require(b, "camera"), "yaw_unwrapped_deg") - num(require(a, "camera"), "yaw_unwrapped_deg")) / dt
            speeds.append((a["frame"], b["frame"], a["shot_id"], speed))
        values = [abs(b[3] - a[3]) for a, b in zip(speeds, speeds[1:]) if a[1] == b[0]]
        if not values:
            raise Missing("Need three consecutive unwrapped yaw observations outside permitted cuts")
    if max(values) > limit + 1e-9:
        issues.append("Observed maximum exceeds threshold")
    return checked({"maximum": max(values), "limit": limit, "samples": len(values), "permitted_cut_frames": cut_frames}, issues)


def geometry_check(check, frames, t):
    values, issues = [], []
    if check == "sky":
        limit = num(t, "max_fraction")
        values = [num(f, "sky_fraction") for f in frames]
        if any(v < 0 or v > 1 for v in values):
            raise Missing("sky_fraction must be in [0,1]")
        if max(values) > limit:
            issues.append("Sky fraction exceeds threshold")
        return checked({"maximum_fraction": max(values), "limit": limit}, issues)
    for frame in frames:
        subjects = visible_subjects(frame)
        if any(not intersects_viewport(subject) for subject in subjects):
            issues.append("visible=true bbox has no viewport intersection at frame %s" % frame["frame"])
        subjects = [subject for subject in subjects if intersects_viewport(subject)]
        if check == "subject_overlap":
            boxes = [bbox(s) for s in subjects]
            maximum = 0.0
            for i, a in enumerate(boxes):
                for b in boxes[i + 1:]:
                    overlap = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])) * max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
                    maximum = max(maximum, overlap / min(a[2] * a[3], b[2] * b[3]))
            values.append(maximum)
            if maximum > num(t, "max_overlap_fraction"):
                issues.append("Visible-subject overlap at frame %s" % frame["frame"])
        else:
            heroes = [s for s in subjects if require(s, "role") == require(t, "hero_role")]
            if not heroes:
                raise Missing("No visible designated hero at frame %s" % frame["frame"])
            if check == "hero_framing":
                for hero in heroes:
                    x, y, w, h = bbox(hero)
                    margin = min(x, y, 1 - x - w, 1 - y - h)
                    values.append({"margin": margin, "height": h})
                    if margin < num(t, "min_margin") or not num(t, "min_height") <= h <= num(t, "max_height"):
                        issues.append("Hero framing at frame %s" % frame["frame"])
            else:
                depths = [num(s, "camera_depth") for s in heroes]
                if any(depth <= 0 for depth in depths):
                    raise Missing("Visible hero camera depth must be positive")
                depth_reference = require(t, "hero_depth_reference")
                if depth_reference not in ("centroid", "furthest"):
                    raise Missing("hero_depth_reference must be centroid or furthest")
                hero_depth = sum(depths) / len(depths) if depth_reference == "centroid" else max(depths)
                enemies = [s for s in subjects if require(s, "role") == require(t, "enemy_role")]
                if any(num(s, "camera_depth") <= 0 for s in enemies):
                    raise Missing("Visible enemy camera depth must be positive")
                minimum = num(t, "min_background_enemies")
                if minimum < 1:
                    raise Missing("min_background_enemies must be at least one")
                behind = sum(num(s, "camera_depth") > hero_depth for s in enemies)
                values.append(behind >= minimum)
    if check == "hero_framing":
        observed = {"minimum_margin": min(v["margin"] for v in values), "minimum_height": min(v["height"] for v in values), "maximum_height": max(v["height"] for v in values)}
    elif check == "subject_overlap":
        observed = {"maximum_overlap_fraction": max(values), "pairs_scope": "all visible subjects, every selected frame"}
    else:
        fraction = sum(values) / len(values)
        if fraction < num(t, "min_background_fraction"):
            issues.append("Fraction of output frames with enough background enemies is below threshold")
        observed = {"qualifying_frame_count": sum(values), "total_frame_count": len(values), "background_frame_fraction": fraction,
                    "minimum_background_enemies": num(t, "min_background_enemies"), "hero_depth_reference": require(t, "hero_depth_reference"),
                    "depth_rule": "visible viewport-intersecting enemy camera_depth > declared hero depth reference"}
    return checked(observed, issues)


def finger_check(frames, t):
    issues, head_errors, press_errors, press_lengths, steps = [], [], [], [], []
    previous, previous_state = None, "hidden"
    first_presses, first_routes = {}, {}
    measured = interactions = 0
    route_mode = require(t, "route_mode")
    if route_mode not in ("endpoint", "freehand", "none"):
        raise Missing("finger.route_mode must be endpoint, freehand or none")
    preexisting = array(t, "preexisting_route_actors") if route_mode != "none" else []
    states = {"hidden", "enter", "hover", "press", "drag", "lift", "glide", "transit", "exit"}
    for frame in frames:
        finger = require(frame, "finger")
        state = require(finger, "state")
        if state not in states:
            raise Missing("Unknown measured finger state: " + str(state))
        visible = boolean(finger, "visible")
        if visible == (state == "hidden"):
            issues.append("Finger visible/state mismatch at frame %s" % frame["frame"])
        routes = {}
        for route in (array(frame, "routes") if route_mode != "none" else []):
            actor = require(route, "actor_id")
            if actor in routes:
                raise Missing("Duplicate actor in rendered route inventory")
            routes[actor] = route
            if boolean(route, "rendered"):
                if require(route, "head_source") != "rendered_path":
                    raise Missing("Route head must come from actual game-rendered path, not an input command or a guide copy")
                vector(require(route, "head_px"), 2, "actual rendered route head")
                if num(route, "length_px") < 0:
                    raise Missing("Rendered route length must be nonnegative")
                first_routes.setdefault(actor, frame["frame"])
        if not visible:
            previous = None
            previous_state = "hidden"
            continue
        measured += 1
        head = vector(require(finger, "head_px"), 2, "actual fingertip anchor")
        if state in ("press", "drag"):
            interactions += 1
            if previous_state == "hidden":
                issues.append("Finger appears directly in %s at frame %s" % (state, frame["frame"]))
        if state == "press":
            kind = require(finger, "target_kind")
            if kind == "actor":
                actor = require(finger, "actor_id")
                first_presses.setdefault(actor, frame["frame"])
                center = vector(require(finger, "actor_center_px"), 2, "actual actor center")
                error = distance(head, center)
                press_errors.append(error)
                if error > num(t, "max_press_center_error_px"):
                    issues.append("Press misses actor center at frame %s" % frame["frame"])
                if route_mode == "freehand":
                    route = routes.get(actor)
                    length = num(route, "length_px") if route and route["rendered"] else 0
                    press_lengths.append(length)
                    if not num(t, "min_press_route_length_px") <= length <= num(t, "max_press_route_length_px"):
                        issues.append("Rendered route length during freehand press at frame %s" % frame["frame"])
            elif kind == "ui":
                x, y, width, height = vector(require(finger, "button_rect_px"), 4, "actual UI button rectangle")
                if width <= 0 or height <= 0:
                    raise Missing("Actual UI button rectangle must have positive size")
                if not (x <= head[0] <= x + width and y <= head[1] <= y + height):
                    issues.append("Press outside actual button at frame %s" % frame["frame"])
            else:
                raise Missing("Press target_kind must be actor or ui")
        elif state == "drag" and route_mode != "none":
            actor = require(finger, "actor_id")
            route = routes.get(actor)
            if route is None or not route["rendered"]:
                issues.append("No actual rendered route during drag at frame %s" % frame["frame"])
            else:
                error = distance(head, vector(require(route, "head_px"), 2, "actual rendered route head"))
                head_errors.append(error)
                if error > num(t, "max_drag_head_error_px"):
                    issues.append("Fingertip/actual route head distance at frame %s" % frame["frame"])
        if previous and previous["frame"] + 1 == frame["frame"]:
            step = distance(previous["head"], head)
            steps.append(step)
            if step > num(t, "max_step_px"):
                issues.append("Finger step at frame %s" % frame["frame"])
        previous = {"head": head, "shot_id": frame["shot_id"], "frame": frame["frame"]}
        previous_state = state
    route_leads = {}
    for actor, first_route in first_routes.items():
        if actor in preexisting:
            continue
        if actor not in first_presses:
            issues.append("Rendered route has no measured press for actor " + actor)
        else:
            route_leads[actor] = first_presses[actor] - first_route
            if route_leads[actor] > num(t, "max_route_lead_frames"):
                issues.append("Route renders before permitted press for actor " + actor)
    if not measured or not steps or not interactions:
        raise Missing("Need measured interaction states and consecutive visible fingertip anchors")
    return checked({"route_mode": route_mode, "maximum_drag_head_error_px": max(head_errors) if head_errors else None,
                    "maximum_press_center_error_px": max(press_errors) if press_errors else None,
                    "maximum_press_route_length_px": max(press_lengths) if press_lengths else None,
                    "maximum_step_px": max(steps), "route_lead_frames_by_actor": route_leads, "visible_frames": measured,
                    "mechanics_fidelity": "not proven by guide geometry"}, issues)


def ramp_check(check, frames, events, t):
    event_type = "ui_fade" if check == "ui_fades" else "time_ramp"
    selected = [e for e in events if require(e, "type") == event_type and e.get("shot_id") in {f["shot_id"] for f in frames}]
    if not selected:
        raise Missing("No explicit " + event_type + " events")
    if check == "ui_fades":
        channels = array(t, "channels")
        if not channels or set(channels) - {e.get("channel") for e in selected}:
            raise Missing("Explicit fade event missing for a required actual UI channel")
    by_frame = {f["frame"]: f for f in frames}
    issues, durations = [], []
    for event in selected:
        start, end = num(event, "frame"), num(event, "end_frame")
        if int(start) != start or int(end) != end or end <= start:
            raise Missing("Ramp needs integer start/end output frames with end > start")
        start, end = int(start), int(end)
        durations.append(end - start)
        if end - start < num(t, "min_frames"):
            issues.append("Ramp shorter than min_frames: " + event["id"])
        values = []
        for index in range(start, end + 1):
            if index not in by_frame or by_frame[index]["shot_id"] != event["shot_id"]:
                raise Missing("Ramp extends beyond measured frames of its shot: " + event["id"])
            frame = by_frame[index]
            values.append(num(require(frame, "ui"), require(event, "channel")) if check == "ui_fades" else num(frame, "time_scale"))
        if check == "ui_fades" and any(value < 0 or value > 1 for value in values):
            raise Missing("Actual UI opacity must be in [0,1]")
        before, after, tolerance = num(event, "from"), num(event, "to"), num(t, "tolerance")
        direction = 1 if after > before else -1
        if before == after:
            raise Missing("Ramp endpoints do not describe a transition")
        if abs(values[0] - before) > tolerance or abs(values[-1] - after) > tolerance:
            issues.append("Measured ramp endpoints disagree with event: " + event["id"])
        if any(direction * (b - a) < -tolerance for a, b in zip(values, values[1:])):
            issues.append("Measured ramp is nonmonotonic: " + event["id"])
        changing = sum(abs(b - a) > tolerance for a, b in zip(values, values[1:]))
        if changing < num(t, "min_frames"):
            issues.append("Actual changed frame intervals below min_frames: " + event["id"])
    return checked({"event_count": len(selected), "minimum_duration_frames": min(durations)}, issues)


def missile_check(frames, events, t):
    shots = {f["shot_id"] for f in frames}
    launches = [e for e in events if e.get("type") == "missile_launch" and e.get("shot_id") in shots]
    if not launches:
        raise Missing("No actual missile launches in scope")
    terminal_types = {"missile_hit", "missile_flares", "missile_detonation"}
    issues, outcomes, ids = [], [], set()
    for launch in launches:
        missile_id = require(launch, "missile_id")
        if missile_id in ids:
            raise Missing("Missile identifiers must be unique per run")
        ids.add(missile_id)
        outcomes_for_missile = [e for e in events if e.get("missile_id") == missile_id and e.get("type") in terminal_types and num(e, "frame") >= num(launch, "frame")]
        if len(outcomes_for_missile) != 1:
            issues.append("Missile %s has %s terminal outcomes; offscreen is not terminal" % (missile_id, len(outcomes_for_missile)))
            continue
        outcome = outcomes_for_missile[0]
        delay = num(outcome, "frame") - num(launch, "frame")
        if delay > num(t, "timeout_frames"):
            issues.append("Missile %s exceeded timeout" % missile_id)
        outcomes.append({"missile_id": missile_id, "outcome": outcome["type"], "delay_frames": delay})
    return checked({"launch_count": len(launches), "outcomes": outcomes}, issues)


def smoke_check(frames, policy, t):
    if policy.get("shots") == "all" or not isinstance(policy.get("shots"), list):
        raise Missing("Smoke applicability must declare shot IDs explicitly")
    counts = {}
    for frame in frames:
        counts.setdefault(frame["shot_id"], 0)
        count = num(require(frame, "smoke"), "creative_count")
        if count < 0 or int(count) != count:
            raise Missing("Creative smoke count must be a nonnegative integer")
        counts[frame["shot_id"]] = max(counts[frame["shot_id"]], count)
    return checked({"maximum_creative_count_by_shot": counts, "native_effects": "excluded; separate game-authenticity review"}, ["Creative smoke exceeds policy in shot " + shot for shot, count in counts.items() if count > num(t, "max_creative_count")])


def audio_check(manifest, frames, events, audit, t):
    if not boolean(audit, "complete") or not boolean(audit, "decoded_final_audio"):
        raise Missing("Audio must be audited from decoded final muxed output")
    if require(audit, "run_id") != require(manifest, "run_id"):
        return checked({}, ["Stale audio audit"])
    if require(audit, "final_media_sha256") != require(require(manifest, "source"), "final_media_sha256"):
        return checked({}, ["Audio audited from different media"])
    types = array(t, "required_event_types")
    if not types:
        raise Missing("At least one required audio event type must be declared")
    shots = {f["shot_id"] for f in frames}
    visual = [e for e in events if e.get("type") in types and e.get("shot_id") in shots]
    absent_types = set(types) - {e["type"] for e in visual}
    if absent_types:
        raise Missing("Required visual audio-event types absent: " + ", ".join(sorted(absent_types)))
    measured = array(audit, "events")
    if not measured:
        raise Missing("Decoded-final audio audit has no measurements")
    indexed = {}
    for entry in measured:
        event_id = require(entry, "event_id")
        if event_id in indexed:
            return checked({}, ["Duplicate audio audit event: " + str(event_id)])
        indexed[event_id] = entry
    all_visual = {e["id"]: e for e in events}
    if set(indexed) - set(all_visual):
        return checked({}, ["Audio audit refers to missing visual events"])
    missing = [e["id"] for e in visual if e["id"] not in indexed]
    if missing:
        raise Missing("Missing decoded audio audit for visual events: " + ", ".join(missing))
    low, high = num(t, "min_delay_frames"), num(t, "max_delay_frames")
    if high < low:
        raise Missing("Audio max_delay_frames must be at least min_delay_frames")
    issues, delays = [], []
    for event in visual:
        entry = indexed[event["id"]]
        if num(entry, "visual_frame") != num(event, "frame"):
            issues.append("Audio audit visual frame mismatch: " + event["id"])
        sample, rate = num(entry, "audio_sample"), num(entry, "sample_rate")
        if sample < 0 or int(sample) != sample or rate <= 0 or int(rate) != rate:
            raise Missing("Audio sample/rate must be measured nonnegative integer sample and positive integer rate")
        delay = sample / rate * num(manifest, "fps") - num(event, "frame")
        delays.append(delay)
        if not low - 1e-9 <= delay <= high + 1e-9:
            issues.append("Audio delay outside declared policy: " + event["id"])
    return checked({"audited_events": len(delays), "required_visual_events": len(visual), "minimum_delay_frames": min(delays), "maximum_delay_frames": max(delays)}, issues)


def validate(manifest_path, policy_path, ffprobe=None):
    report = {"schema_version": 1, "status": "incomplete", "checks": [],
              "human_creative_review": {"status": "not_measured", "reason": "Metrics do not approve creative quality."},
              "mechanics_fidelity": {"status": "not_measured", "reason": "Requires native-planner/actor-trace review by a game adapter or human; guide geometry cannot establish it."}}
    try:
        manifest, policy = read_json(manifest_path), read_json(policy_path)
        if type(require(manifest, "schema_version")) is not int or type(require(policy, "schema_version")) is not int or manifest["schema_version"] != 1 or policy["schema_version"] != 1:
            raise Missing("Unsupported schema_version (expected numeric 1)")
        report["run_id"] = require(manifest, "run_id")
        report["synthetic"] = boolean(manifest, "synthetic")
        report["evidence_kind"] = "synthetic fixture; not evidence of a real game" if report["synthetic"] else "supplied measurement evidence"
        root = manifest_path.parent
        inputs, input_errors = {}, {}
        for key, reader in (("frames", read_jsonl), ("events", read_jsonl), ("audio_audit", read_json)):
            try:
                inputs[key] = reader(referenced(root, require(manifest, key)))
            except (OSError, ValueError, TypeError) as error:
                input_errors[key] = str(error)
        specs = require(policy, "checks")
        if not isinstance(specs, dict):
            raise Missing("policy.checks must be an object")
        extra = set(specs) - set(CHECKS)
        if extra:
            report["checks"].append(result("unsupported_checks", "not_measured", reason=", ".join(sorted(extra))))
        for check in CHECKS:
            spec = specs.get(check)
            scope = {"shots": spec.get("shots", "all")} if isinstance(spec, dict) else {}
            try:
                if not isinstance(spec, dict):
                    raise Missing("No explicit policy for " + check)
                required, applicable = boolean(spec, "required"), boolean(spec, "applicable")
                scope["required"] = required
                if check == "capture_integrity" and spec.get("shots", "all") != "all":
                    raise Missing("Capture integrity must cover all output frames")
                if not applicable:
                    reason = require(spec, "reason")
                    if required or not isinstance(reason, str) or not reason.strip():
                        raise Missing("n/a requires required=false and a specific nonempty justification")
                    report["checks"].append(result(check, "not_applicable", scope=scope, reason=reason))
                    continue
                dependencies = ["frames"]
                if check in ("capture_integrity", "ui_fades", "time_ramps", "missiles", "audio_sync"):
                    dependencies.append("events")
                audio_applicable = isinstance(specs.get("audio_sync"), dict) and specs["audio_sync"].get("applicable") is not False
                if check == "audio_sync" or (check == "capture_integrity" and audio_applicable):
                    dependencies.append("audio_audit")
                errors = [key + ": " + input_errors[key] for key in dependencies if key in input_errors]
                if errors:
                    raise Missing("; ".join(errors))
                frames = selected_frames(inputs["frames"], spec)
                scope.update({"frame_count": len(frames), "first_frame": frames[0]["frame"], "last_frame": frames[-1]["frame"]})
                thresholds = require(spec, "thresholds")
                if check == "capture_integrity":
                    status, observed, issues = capture_integrity(manifest, inputs["frames"], inputs["events"], inputs.get("audio_audit") if audio_applicable else None, root, thresholds, ffprobe)
                elif check.startswith("camera_"):
                    status, observed, issues = camera_check(check, frames, thresholds, policy.get("permitted_cuts", []))
                elif check in ("subject_overlap", "hero_framing", "sky", "background_enemies"):
                    status, observed, issues = geometry_check(check, frames, thresholds)
                elif check == "finger":
                    status, observed, issues = finger_check(frames, thresholds)
                elif check in ("ui_fades", "time_ramps"):
                    status, observed, issues = ramp_check(check, frames, inputs["events"], thresholds)
                elif check == "missiles":
                    status, observed, issues = missile_check(frames, inputs["events"], thresholds)
                elif check == "smoke":
                    status, observed, issues = smoke_check(frames, spec, thresholds)
                else:
                    status, observed, issues = audio_check(manifest, frames, inputs["events"], inputs["audio_audit"], thresholds)
                item = result(check, status, observed, scope)
                if issues:
                    item["violations"] = issues
                report["checks"].append(item)
            except (Missing, OSError, ValueError, TypeError, KeyError, IndexError, AttributeError) as error:
                report["checks"].append(result(check, "not_measured", scope=scope, reason=str(error)))
        # Integrity cannot be waived for an otherwise applicable evidence report.
        integrity = next(c for c in report["checks"] if c["id"] == "capture_integrity")
        if integrity["status"] == "not_applicable":
            integrity.update(status="not_measured", reason="Capture integrity is mandatory and cannot be waived")
        disposition = manifest.get("mechanics_fidelity")
        if isinstance(disposition, dict):
            report["mechanics_fidelity"]["provided_disposition"] = disposition
        mechanics_policy = require(policy, "mechanics_fidelity")
        mechanics_required = boolean(mechanics_policy, "required")
        report["mechanics_fidelity"]["required"] = mechanics_required
        if mechanics_required:
            # Validate the existence of an external disposition, never infer its truth from metrics.
            if not isinstance(disposition, dict) or disposition.get("status") not in ("reviewed", "failed"):
                report["checks"].append(result("mechanics_disposition", "not_measured", reason="Required external mechanics disposition is missing"))
            elif not all(isinstance(disposition.get(k), str) and disposition[k].strip() for k in ("reviewer", "method")) or not isinstance(disposition.get("evidence"), list) or not disposition["evidence"]:
                report["checks"].append(result("mechanics_disposition", "not_measured", reason="Mechanics disposition needs reviewer, method and evidence references"))
            elif disposition.get("run_id") != manifest["run_id"]:
                report["checks"].append(result("mechanics_disposition", "not_measured", reason="External mechanics disposition is not bound to the current run_id"))
            elif any(type(disposition.get(k)) is not bool for k in ("native_movement_preserved", "route_override_used", "actor_trace_compared")):
                report["checks"].append(result("mechanics_disposition", "not_measured", reason="External review must explicitly address native movement, route override and actual actor-trace comparison"))
            else:
                missing_paths = [str(p) for p in disposition["evidence"] if not referenced(root, p).is_file()]
                if missing_paths:
                    report["checks"].append(result("mechanics_disposition", "not_measured", reason="Missing external review evidence: " + ", ".join(missing_paths)))
                else:
                    failed = disposition["status"] == "failed" or not disposition["native_movement_preserved"] or disposition["route_override_used"] or not disposition["actor_trace_compared"]
                    report["mechanics_fidelity"]["status"] = "external_failure" if failed else "externally_reviewed"
                    report["checks"].append(result("mechanics_disposition", "fail" if failed else "pass", observed={"external_disposition_present": True, "independently_verified_by_this_script": False}))
        elif not mechanics_policy.get("reason"):
            report["checks"].append(result("mechanics_disposition", "not_measured", reason="Omitting external mechanics disposition requires a justification"))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError) as error:
        report["checks"].append(result("input_contract", "not_measured", reason=str(error)))
    statuses = [c["status"] for c in report["checks"]]
    report["status"] = "fail" if "fail" in statuses else "incomplete" if not statuses or "not_measured" in statuses else "pass"
    report["status_scope"] = "Declared technical checks and presence of required external dispositions; not creative approval or verification that an adapter measured honestly."
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ffprobe", type=Path, help="Optional ffprobe executable; otherwise use PATH")
    args = parser.parse_args()
    report = validate(args.manifest, args.policy, args.ffprobe)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("%s: %s (%s)" % (report["status"], args.output, report.get("evidence_kind", "inputs unavailable")))
    return {"pass": 0, "fail": 1, "incomplete": 2}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())

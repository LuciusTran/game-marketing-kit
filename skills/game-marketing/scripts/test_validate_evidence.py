#!/usr/bin/env python3
"""Synthetic regression tests. All generated artifacts live in TemporaryDirectory."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
SCRIPT = Path(__file__).with_name("validate_evidence.py")
SKILL = SCRIPT.parent.parent
spec = importlib.util.spec_from_file_location("validate_evidence", SCRIPT)
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="creative-evidence-test-", dir=os.environ.get("CREATIVE_TEST_TMP"))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        probe_patch = patch.object(validator, "probe_final_media", return_value={"frame_count": 4, "fps": 30, "width": 720, "height": 1280, "method": "synthetic unit-test double, not a decode"})
        self.probe = probe_patch.start()
        self.addCleanup(probe_patch.stop)
        examples = SKILL / "assets" / "examples"
        self.manifest = json.loads((examples / "capture-manifest.json").read_text(encoding="utf-8"))
        self.audio = json.loads((examples / "audio-audit.json").read_text(encoding="utf-8"))
        self.frames = [json.loads(line) for line in (examples / "frames.jsonl").read_text(encoding="utf-8").splitlines()]
        self.events = [json.loads(line) for line in (examples / "events.jsonl").read_text(encoding="utf-8").splitlines()]
        self.policy = json.loads((SKILL / "assets" / "examples" / "review-policy-tactical.json").read_text(encoding="utf-8"))
        self.policy["mechanics_fidelity"] = {"required": False, "reason": "Synthetic validator regression fixture; no game mechanics exist."}
        for check in ("ui_fades", "time_ramps"):
            self.policy["checks"][check]["thresholds"]["min_frames"] = 2
        media = b"SYNTHETIC VALIDATOR FIXTURE, NOT VIDEO OR GAME EVIDENCE\n"
        (self.root / "synthetic-final.bin").write_bytes(media)
        digest = hashlib.sha256(media).hexdigest()
        self.manifest["source"]["final_media_sha256"] = digest
        self.audio["final_media_sha256"] = digest

    def write(self):
        for name, value in (("capture-manifest.json", self.manifest), ("audio-audit.json", self.audio), ("policy.json", self.policy)):
            (self.root / name).write_text(json.dumps(value), encoding="utf-8")
        for name, rows in (("frames.jsonl", self.frames), ("events.jsonl", self.events)):
            (self.root / name).write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    def validate(self):
        self.write()
        return validator.validate(self.root / "capture-manifest.json", self.root / "policy.json")

    def check(self, report, name):
        return next(c for c in report["checks"] if c["id"] == name)

    def test_complete_synthetic_metrics_pass_without_creative_approval(self):
        report = self.validate()
        self.assertEqual(report["status"], "pass", report)
        self.assertTrue(report["synthetic"])
        self.assertEqual(report["human_creative_review"]["status"], "not_measured")
        self.assertEqual(report["mechanics_fidelity"]["status"], "not_measured")

    def test_missing_input_is_incomplete(self):
        self.write()
        (self.root / "frames.jsonl").unlink()
        report = validator.validate(self.root / "capture-manifest.json", self.root / "policy.json")
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(self.check(report, "capture_integrity")["status"], "not_measured")

    def test_missing_manifest_cli_exits_two_and_writes_report(self):
        self.write()
        output = self.root / "result.json"
        completed = subprocess.run([sys.executable, "-B", str(SCRIPT), "--manifest", str(self.root / "absent.json"), "--policy", str(self.root / "policy.json"), "--output", str(output)], capture_output=True, text=True)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertEqual(json.loads(output.read_text())["status"], "incomplete")

    def test_stale_run_id_fails(self):
        self.frames[1]["run_id"] = "previous-run"
        report = self.validate()
        self.assertEqual(report["status"], "fail")
        self.assertEqual(self.check(report, "capture_integrity")["status"], "fail")

    def test_stale_completion_marker_fails(self):
        self.manifest["source"]["run_id"] = "previous-run"
        self.assertEqual(self.check(self.validate(), "capture_integrity")["status"], "fail")

    def test_noncontiguous_frames_and_wrong_dimensions_fail(self):
        self.frames[2]["frame"] = 3
        self.frames[1]["width"] = 1080
        self.assertEqual(self.check(self.validate(), "capture_integrity")["status"], "fail")

    def test_final_media_hash_is_checked_against_bytes(self):
        (self.root / "synthetic-final.bin").write_bytes(b"changed final bytes")
        self.assertEqual(self.check(self.validate(), "capture_integrity")["status"], "fail")

    def test_excessive_quaternion_delta_detects_non_yaw_rotation(self):
        self.frames[1]["camera"]["rotation_xyzw"] = [1, 0, 0, 0]
        self.assertEqual(self.check(self.validate(), "camera_rotation")["status"], "fail")

    def test_position_is_relative_to_camera_pivot_distance(self):
        self.frames[1]["camera"]["position"][0] = 1
        self.assertEqual(self.check(self.validate(), "camera_position")["status"], "fail")

    def test_unwrapped_yaw_speed_change(self):
        for frame, yaw in zip(self.frames, [350, 355, 360, 365]):
            frame["camera"]["yaw_unwrapped_deg"] = yaw
        self.assertEqual(self.check(self.validate(), "camera_yaw")["status"], "pass")
        self.frames[-1]["camera"]["yaw_unwrapped_deg"] = 380
        self.assertEqual(self.check(self.validate(), "camera_yaw")["status"], "fail")

    def test_overlap_covers_enemy_enemy_pairs(self):
        self.frames[1]["subjects"][2]["bbox"] = list(self.frames[1]["subjects"][1]["bbox"])
        self.assertEqual(self.check(self.validate(), "subject_overlap")["status"], "fail")

    def test_framing_applies_only_to_hero(self):
        self.frames[1]["subjects"][1]["bbox"] = [-0.02, 0.2, 0.04, 0.04]
        self.assertEqual(self.check(self.validate(), "hero_framing")["status"], "pass")

    def test_background_fraction_uses_depth_and_threshold(self):
        for frame in self.frames[:2]:
            frame["subjects"][1]["camera_depth"] = 10
            frame["subjects"][2]["camera_depth"] = 10
        self.assertEqual(self.check(self.validate(), "background_enemies")["status"], "pass")
        self.policy["checks"]["background_enemies"]["thresholds"]["min_background_fraction"] = 0.75
        result = self.check(self.validate(), "background_enemies")
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["observed"]["qualifying_frame_count"], 2)
        self.assertEqual(result["observed"]["total_frame_count"], 4)

    def test_missing_background_depth_is_not_measured(self):
        del self.frames[1]["subjects"][2]["camera_depth"]
        self.assertEqual(self.check(self.validate(), "background_enemies")["status"], "not_measured")

    def test_finger_step_uses_actual_head_positions(self):
        self.frames[3]["finger"]["head_px"] = [500, 640]
        self.frames[3]["routes"][0]["head_px"] = [500, 640]
        self.assertEqual(self.check(self.validate(), "finger")["status"], "fail")

    def test_missing_actual_ui_channel_is_not_measured(self):
        del self.frames[1]["ui"]["tutorial"]
        self.assertEqual(self.check(self.validate(), "ui_fades")["status"], "not_measured")

    def test_long_event_cannot_hide_single_frame_fade(self):
        self.frames[1]["ui"]["tutorial"] = 0
        self.assertEqual(self.check(self.validate(), "ui_fades")["status"], "fail")

    def test_time_ramp_must_change_over_minimum_frames(self):
        self.frames[1]["time_scale"] = 1
        self.assertEqual(self.check(self.validate(), "time_ramps")["status"], "fail")

    def test_offscreen_missile_is_not_successful_terminal(self):
        self.events[-1]["type"] = "missile_offscreen"
        report = self.validate()
        self.assertEqual(report["status"], "fail")
        self.assertEqual(self.check(report, "missiles")["status"], "fail")

    def test_missile_timeout_fails(self):
        self.policy["checks"]["missiles"]["thresholds"]["timeout_frames"] = 1
        self.assertEqual(self.check(self.validate(), "missiles")["status"], "fail")

    def test_smoke_must_have_explicit_declared_shots(self):
        self.policy["checks"]["smoke"]["shots"] = "all"
        self.assertEqual(self.check(self.validate(), "smoke")["status"], "not_measured")

    def test_missing_one_audio_event_is_not_measured(self):
        self.audio["events"].pop()
        report = self.validate()
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(self.check(report, "audio_sync")["status"], "not_measured")

    def test_missing_visual_event_cannot_pass_audio(self):
        self.events = [e for e in self.events if e["id"] != "hit-1"]
        self.assertNotEqual(self.check(self.validate(), "audio_sync")["status"], "pass")

    def test_audio_delay_is_from_samples_not_asserted_status(self):
        self.audio["events"][1]["audio_sample"] = 1600
        self.audio["events"][1]["status"] = "pass"
        self.assertEqual(self.check(self.validate(), "audio_sync")["status"], "fail")

    def test_empty_required_events_do_not_pass(self):
        self.events = []
        report = self.validate()
        for check in ("audio_sync", "ui_fades", "time_ramps", "missiles"):
            self.assertEqual(self.check(report, check)["status"], "not_measured")

    def test_all_missing_policy_checks_do_not_pass(self):
        self.policy["checks"] = {}
        report = self.validate()
        self.assertEqual(report["status"], "incomplete")
        self.assertFalse(any(c["status"] == "pass" for c in report["checks"]))

    def test_justified_not_applicable_and_unjustified_waiver(self):
        self.policy["checks"]["finger"] = {"required": False, "applicable": False, "reason": "This brief contains no tutorial pointer."}
        self.assertEqual(self.check(self.validate(), "finger")["status"], "not_applicable")
        self.policy["checks"]["finger"].pop("reason")
        self.assertEqual(self.check(self.validate(), "finger")["status"], "not_measured")

    def test_optional_missing_measurement_remains_incomplete(self):
        self.policy["checks"]["sky"]["required"] = False
        del self.frames[0]["sky_fraction"]
        self.assertEqual(self.validate()["status"], "incomplete")

    def test_required_mechanics_disposition_missing_is_incomplete(self):
        self.policy["mechanics_fidelity"] = {"required": True}
        self.assertEqual(self.validate()["status"], "incomplete")

    def test_camera_jump_at_shot_boundary_is_checked(self):
        for index, frame in enumerate(self.frames):
            frame["shot_id"] = "shot-01" if index < 2 else "shot-02"
            frame["camera"]["position"] = [0 if index < 2 else 10, 0, -10]
            frame["camera"]["rotation_xyzw"] = [0, 0, 0, 1] if index < 2 else [1, 0, 0, 0]
            frame["camera"]["yaw_unwrapped_deg"] = 0 if index < 2 else 180
        self.events[-1]["shot_id"] = "shot-02"
        report = self.validate()
        for check in ("camera_rotation", "camera_position", "camera_yaw"):
            self.assertEqual(self.check(report, check)["status"], "fail", check)
        self.policy["permitted_cuts"] = [{"frame": 2, "reason": "Brief explicitly requires a hard cut at the chapter boundary."}]
        report = self.validate()
        for check in ("camera_rotation", "camera_position"):
            self.assertEqual(self.check(report, check)["status"], "pass", check)

    def test_offscreen_enemy_flag_cannot_count_as_background(self):
        for frame in self.frames:
            frame["subjects"][1]["camera_depth"] = 10
            frame["subjects"][2]["bbox"] = [1.2, 0.2, 0.1, 0.1]
        result = self.check(self.validate(), "background_enemies")
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["observed"]["qualifying_frame_count"], 0)

    def test_background_centroid_rule_is_explicit(self):
        for frame in self.frames:
            frame["subjects"][0]["camera_depth"] = 10
            frame["subjects"].append({"id": "h2", "role": "hero", "visible": True, "bbox": [0.6, 0.4, 0.1, 0.1], "camera_depth": 150})
        self.assertEqual(self.check(self.validate(), "background_enemies")["status"], "pass")
        self.policy["checks"]["background_enemies"]["thresholds"]["hero_depth_reference"] = "furthest"
        self.assertEqual(self.check(self.validate(), "background_enemies")["status"], "fail")

    def test_forbidden_creative_smoke_and_native_effects_are_distinct(self):
        self.frames[1]["smoke"]["native_effect_count"] = 100
        self.assertEqual(self.check(self.validate(), "smoke")["status"], "pass")
        self.frames[1]["smoke"]["creative_count"] = 1
        self.assertEqual(self.check(self.validate(), "smoke")["status"], "fail")

    def test_silent_clip_does_not_require_audio_audit(self):
        self.policy["checks"]["audio_sync"] = {"required": False, "applicable": False, "reason": "Brief requests a silent clip."}
        self.manifest.pop("audio_audit")
        report = self.validate()
        self.assertEqual(self.check(report, "capture_integrity")["status"], "pass")
        self.assertEqual(report["status"], "pass")

    def test_audio_policy_can_explicitly_allow_larger_delay(self):
        self.audio["events"][1]["audio_sample"] = 5600
        self.assertEqual(self.check(self.validate(), "audio_sync")["status"], "fail")
        self.policy["checks"]["audio_sync"]["thresholds"]["max_delay_frames"] = 2
        self.assertEqual(self.check(self.validate(), "audio_sync")["status"], "pass")

    def test_finger_hidden_to_press_fails(self):
        self.frames[1]["finger"] = {"visible": False, "state": "hidden"}
        self.assertEqual(self.check(self.validate(), "finger")["status"], "fail")

    def test_finger_uses_actual_rendered_route_head(self):
        self.frames[3]["routes"][0]["head_source"] = "input_command"
        self.assertEqual(self.check(self.validate(), "finger")["status"], "not_measured")

    def test_endpoint_native_route_length_is_not_freehand_constraint(self):
        self.frames[2]["routes"][0]["length_px"] = 500
        self.assertEqual(self.check(self.validate(), "finger")["status"], "pass")
        self.policy["checks"]["finger"]["thresholds"]["route_mode"] = "freehand"
        self.assertEqual(self.check(self.validate(), "finger")["status"], "fail")

    def test_route_lead_negative_allowed_early_render_fails(self):
        self.frames[2]["routes"] = []
        result = self.check(self.validate(), "finger")
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["observed"]["route_lead_frames_by_actor"]["h1"], -1)
        self.frames[1]["routes"] = [dict(self.frames[3]["routes"][0])]
        self.assertEqual(self.check(self.validate(), "finger")["status"], "fail")

    def test_non_route_pointer_still_measures_step_and_press(self):
        self.policy["checks"]["finger"]["thresholds"]["route_mode"] = "none"
        for frame in self.frames:
            frame.pop("routes")
        self.assertEqual(self.check(self.validate(), "finger")["status"], "pass")
        self.frames[2]["finger"]["actor_center_px"] = [500, 640]
        self.assertEqual(self.check(self.validate(), "finger")["status"], "fail")

    def test_encoded_frame_count_must_match_final_timeline(self):
        self.probe.return_value["frame_count"] = 6
        self.assertEqual(self.check(self.validate(), "capture_integrity")["status"], "fail")

    def test_unavailable_final_media_probe_is_not_measured(self):
        self.probe.side_effect = validator.Missing("ffprobe unavailable")
        self.assertEqual(self.check(self.validate(), "capture_integrity")["status"], "not_measured")

    def test_pointer_hover_glide_transit_states_share_contract(self):
        for state in ("hover", "glide", "transit"):
            with self.subTest(state=state):
                self.frames[1]["finger"]["state"] = state
                self.assertEqual(self.check(self.validate(), "finger")["status"], "pass")


if __name__ == "__main__":
    unittest.main(verbosity=2)

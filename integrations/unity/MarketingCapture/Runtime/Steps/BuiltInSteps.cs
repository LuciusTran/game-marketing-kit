using System.Globalization;
using UnityEngine;

namespace GameMarketingKit.Capture.Steps
{
    internal static class Arg
    {
        public static float F(string[] a, int i, float fallback = 0f) =>
            i < a.Length && float.TryParse(a[i], NumberStyles.Float, CultureInfo.InvariantCulture, out var v) ? v : fallback;
        public static int I(string[] a, int i, int fallback = 0) =>
            i < a.Length && int.TryParse(a[i], NumberStyles.Integer, CultureInfo.InvariantCulture, out var v) ? v : fallback;
    }

    /// <summary><c>glide X Y FRAMES</c> — move the hand to output pixel (X, Y), top-left origin.</summary>
    public sealed class GlideStep : IMarketingStep
    {
        public string Op => "glide";
        public void Execute(MarketingCaptureSession s, string[] a) =>
            s.Pointer.GlideTo(new Vector2(Arg.F(a, 0), Arg.F(a, 1)), Arg.I(a, 2, 8), s.CurrentFrame);
    }

    /// <summary><c>hide</c> — the hand leaves the frame.</summary>
    public sealed class HidePointerStep : IMarketingStep
    {
        public string Op => "hide";
        public void Execute(MarketingCaptureSession s, string[] a) => s.Pointer.Hide();
    }

    /// <summary>
    /// <c>cam X Y SIZE SECONDS</c> — smoothly move Camera.main to world (X, Y) and set its orthographic size
    /// (or field of view for perspective cameras). For games whose camera controller overwrites the camera
    /// every frame, register a game-specific step that drives that controller instead.
    /// </summary>
    public sealed class CameraStep : IMarketingStep
    {
        public string Op => "cam";

        public void Execute(MarketingCaptureSession s, string[] a)
        {
            var cam = Camera.main;
            if (cam == null) { s.LogEvent("step_failed", "cam: no Camera.main"); return; }
            var tween = cam.GetComponent<CameraTween>();
            if (tween == null) tween = cam.gameObject.AddComponent<CameraTween>(); // Unity objects: no '??' (fake null)
            tween.hideFlags = HideFlags.DontSave;
            tween.Begin(new Vector3(Arg.F(a, 0), Arg.F(a, 1), cam.transform.position.z), Arg.F(a, 2, cam.orthographic ? cam.orthographicSize : cam.fieldOfView),
                Mathf.Max(0.0001f, Arg.F(a, 3, 0.5f)));
            s.LogEvent("camera_move", null, cam.transform.position);
        }
    }

    /// <summary><c>note TEXT...</c> — write a free-form marker event (useful for edit decisions).</summary>
    public sealed class NoteStep : IMarketingStep
    {
        public string Op => "note";
        public void Execute(MarketingCaptureSession s, string[] a) => s.LogEvent("note", string.Join(" ", a));
    }

    /// <summary><c>timescale VALUE</c> — staged slow motion; logged as a time_ramp-relevant change.</summary>
    public sealed class TimeScaleStep : IMarketingStep
    {
        public string Op => "timescale";
        public void Execute(MarketingCaptureSession s, string[] a)
        {
            Time.timeScale = Mathf.Max(0f, Arg.F(a, 0, 1f));
            s.LogEvent("time_scale_set", Time.timeScale.ToString(CultureInfo.InvariantCulture));
        }
    }

    /// <summary>Game-time camera interpolation used by <see cref="CameraStep"/>.</summary>
    public sealed class CameraTween : MonoBehaviour
    {
        private Vector3 _fromPos, _toPos;
        private float _fromSize, _toSize, _duration, _elapsed;
        private bool _active;

        public void Begin(Vector3 position, float size, float seconds)
        {
            var cam = GetComponent<Camera>();
            _fromPos = transform.position; _toPos = position;
            _fromSize = cam.orthographic ? cam.orthographicSize : cam.fieldOfView; _toSize = size;
            _duration = seconds; _elapsed = 0f; _active = true;
        }

        private void LateUpdate()
        {
            if (!_active) return;
            _elapsed += Time.deltaTime;
            float u = Mathf.Clamp01(_elapsed / _duration);
            u = u * u * (3f - 2f * u);
            var cam = GetComponent<Camera>();
            transform.position = Vector3.Lerp(_fromPos, _toPos, u);
            if (cam.orthographic) cam.orthographicSize = Mathf.Lerp(_fromSize, _toSize, u);
            else cam.fieldOfView = Mathf.Lerp(_fromSize, _toSize, u);
            if (u >= 1f) _active = false;
        }
    }
}

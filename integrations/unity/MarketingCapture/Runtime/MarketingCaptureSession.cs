using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEngine;

namespace GameMarketingKit.Capture
{
    /// <summary>
    /// Records a deterministic gameplay take for the game-marketing skill.
    ///
    /// Each output frame: scheduled steps run, the pointer advances, the frame is rendered and saved as
    /// images/frame-NNNNNN.png, and one row is appended to frames.jsonl (camera, pointer, UI alpha, custom fields).
    /// Steps and game hooks append native events to events.jsonl through <see cref="LogEvent"/>.
    /// Game time advances exactly 1/fps per output frame (Time.captureFramerate), so slow PNG encoding never
    /// changes gameplay timing. Every temporary change (capture rate, time scale, run-in-background, UI alpha,
    /// camera pose) is restored on completion, error and destruction.
    ///
    /// Typical use from an editor bridge (e.g. an MCP "execute C#" tool) or the bundled editor window:
    /// <code>
    /// var session = MarketingCaptureSession.Create(outputDir, frameCount: 900, fps: 30);
    /// session.HideUi = true;
    /// session.Register(new MyGameDragStep());          // game-specific actions
    /// session.LoadSteps(File.ReadAllLines(stepsPath));
    /// session.Begin();
    /// </code>
    /// </summary>
    public sealed class MarketingCaptureSession : MonoBehaviour
    {
        public string OutputDirectory { get; private set; }
        public int FrameCount { get; private set; } = 300;
        public int Fps { get; private set; } = 30;
        public string ShotId = "take";
        public bool HideUi;
        public int CurrentFrame { get; private set; }
        public bool IsRunning { get; private set; }
        public MarketingPointer Pointer { get; } = new MarketingPointer();
        public UiPresentation Ui { get; } = new UiPresentation();

        /// <summary>Extra per-frame fields (e.g. actor positions, budget). Called right before a row is written.</summary>
        public event Action<JsonLine> FrameFields;
        /// <summary>Raised once after the take completed or failed, after restoration.</summary>
        public event Action<bool> Finished;

        private readonly Dictionary<string, IMarketingStep> _steps = new Dictionary<string, IMarketingStep>(StringComparer.OrdinalIgnoreCase);
        private readonly List<(int frame, string op, string[] args)> _plan = new List<(int, string, string[])>();
        private readonly List<(int frame, Action action)> _deferred = new List<(int, Action)>();
        private StreamWriter _frames, _events;
        private string _runId;
        private bool _restored = true;
        private int _originalCaptureRate;
        private float _originalTimeScale;
        private bool _originalRunInBackground;
        private Vector3 _originalCameraPosition;
        private float _originalCameraSize;
        private Quaternion _originalCameraRotation;

        /// <summary>Creates a session on a new GameObject. Call <see cref="Begin"/> in Play mode.</summary>
        public static MarketingCaptureSession Create(string outputDirectory, int frameCount, int fps = 30)
        {
            var go = new GameObject("MarketingCaptureSession");
            var session = go.AddComponent<MarketingCaptureSession>();
            session.OutputDirectory = outputDirectory;
            session.FrameCount = Mathf.Max(1, frameCount);
            session.Fps = Mathf.Max(1, fps);
            session.RegisterBuiltIns();
            return session;
        }

        public void Register(IMarketingStep step) => _steps[step.Op] = step;

        /// <summary>
        /// Parses step lines: "frame op arg1 arg2 ...". '#' starts a comment. Use '_' for spaces inside an argument
        /// (steps may convert it back, e.g. "Machine_Gun").
        /// </summary>
        public void LoadSteps(IEnumerable<string> lines)
        {
            foreach (var raw in lines)
            {
                var line = raw.Split('#')[0].Trim();
                if (line.Length == 0) continue;
                var parts = line.Split((char[])null, StringSplitOptions.RemoveEmptyEntries);
                if (parts.Length < 2 || !int.TryParse(parts[0], NumberStyles.Integer, CultureInfo.InvariantCulture, out int frame))
                    throw new FormatException("Bad step line (expected 'frame op args...'): " + raw);
                _plan.Add((frame, parts[1].ToLowerInvariant(), parts.Skip(2).ToArray()));
            }
            var unknown = _plan.Select(p => p.op).Distinct().Where(op => !_steps.ContainsKey(op)).ToArray();
            if (unknown.Length > 0) throw new ArgumentException("No step handler registered for: " + string.Join(", ", unknown));
        }

        /// <summary>Runs <paramref name="action"/> <paramref name="frames"/> output frames from now (e.g. after a pointer glide).</summary>
        public void After(int frames, Action action) => _deferred.Add((CurrentFrame + Mathf.Max(0, frames), action));

        /// <summary>Appends one native event row to events.jsonl at the current output frame.</summary>
        public void LogEvent(string type, string asset = null, Vector3? world = null, JsonLine extra = null)
        {
            if (_events == null) return;
            var row = new JsonLine()
                .Add("schema_version", 1).Add("run_id", _runId).Add("id", Guid.NewGuid().ToString("N"))
                .Add("shot_id", ShotId).Add("frame", CurrentFrame).Add("time_s", CurrentFrame / (double)Fps)
                .Add("type", type).Add("asset", asset);
            if (world.HasValue && Camera.main != null)
            {
                var vp = Camera.main.WorldToViewportPoint(world.Value);
                row.Add("world", new[] { world.Value.x, world.Value.y, world.Value.z }).Add("viewport", new[] { vp.x, vp.y });
            }
            if (extra != null) row.Add("extra", extra);
            _events.WriteLine(row.ToString());
        }

        public void Begin()
        {
            if (!Application.isPlaying) throw new InvalidOperationException("Enter Play mode before starting a capture.");
            if (string.IsNullOrEmpty(OutputDirectory)) throw new InvalidOperationException("OutputDirectory is empty.");
            Directory.CreateDirectory(Path.Combine(OutputDirectory, "images"));
            _runId = Path.GetFileName(OutputDirectory.TrimEnd('/', '\\'));
            _originalCaptureRate = Time.captureFramerate;
            _originalTimeScale = Time.timeScale;
            _originalRunInBackground = Application.runInBackground;
            var cam = Camera.main;
            if (cam != null)
            {
                _originalCameraPosition = cam.transform.position;
                _originalCameraRotation = cam.transform.rotation;
                _originalCameraSize = cam.orthographic ? cam.orthographicSize : cam.fieldOfView;
            }
            _restored = false;
            Application.runInBackground = true;
            Time.captureFramerate = Fps;
            if (HideUi) { Ui.Capture(); Ui.SetAlpha(0f); }
            _frames = new StreamWriter(Path.Combine(OutputDirectory, "frames.jsonl"));
            _events = new StreamWriter(Path.Combine(OutputDirectory, "events.jsonl"));
            WriteStatus("capturing", 0);
            IsRunning = true;
            StartCoroutine(Run());
        }

        private IEnumerator Run()
        {
            bool complete = false;
            try
            {
                for (CurrentFrame = 0; CurrentFrame < FrameCount; CurrentFrame++)
                {
                    foreach (var step in _plan.Where(p => p.frame == CurrentFrame).ToList())
                    {
                        try { _steps[step.op].Execute(this, step.args); }
                        catch (Exception e) { LogEvent("step_failed", step.op, null, new JsonLine().Add("message", e.Message)); }
                    }
                    foreach (var d in _deferred.Where(x => x.frame == CurrentFrame).ToList())
                    {
                        try { d.action(); }
                        catch (Exception e) { LogEvent("step_failed", "deferred", null, new JsonLine().Add("message", e.Message)); }
                        _deferred.Remove(d);
                    }
                    Pointer.Tick(CurrentFrame);
                    yield return new WaitForEndOfFrame();
                    RecordFrame();
                    Pointer.AfterRecord();
                }
                complete = true;
            }
            finally
            {
                Restore();
                WriteStatus(complete ? "complete" : "incomplete", complete ? FrameCount : CurrentFrame);
                IsRunning = false;
                Finished?.Invoke(complete);
                Destroy(gameObject);
            }
        }

        private void RecordFrame()
        {
            Texture2D image = null;
            try
            {
                image = ScreenCapture.CaptureScreenshotAsTexture();
                string name = "images/frame-" + CurrentFrame.ToString("D6") + ".png";
                File.WriteAllBytes(Path.Combine(OutputDirectory, name), image.EncodeToPNG());
                var row = new JsonLine()
                    .Add("schema_version", 1).Add("run_id", _runId).Add("frame", CurrentFrame).Add("time_s", CurrentFrame / (double)Fps)
                    .Add("shot_id", ShotId).Add("fps", Fps).Add("width", image.width).Add("height", image.height).Add("image", name)
                    .Add("time_scale", Time.timeScale).Add("simulation_time_s", Time.timeAsDouble)
                    .Add("pointer", Pointer.ToJson())
                    .Add("ui", new JsonLine().Add("hud", HideUi ? Ui.Alpha : 1f));
                var cam = Camera.main;
                if (cam != null)
                {
                    var p = cam.transform.position; var q = cam.transform.rotation;
                    row.Add("camera", new JsonLine()
                        .Add("position", new[] { p.x, p.y, p.z })
                        .Add("rotation_xyzw", new[] { q.x, q.y, q.z, q.w })
                        .Add(cam.orthographic ? "ortho_size" : "fov", cam.orthographic ? cam.orthographicSize : cam.fieldOfView));
                }
                FrameFields?.Invoke(row);
                _frames.WriteLine(row.ToString());
                if (CurrentFrame % 15 == 0) { _frames.Flush(); _events.Flush(); WriteStatus("capturing", CurrentFrame + 1); }
            }
            finally
            {
                if (image != null) Destroy(image);
            }
        }

        private void WriteStatus(string state, int written)
        {
            File.WriteAllText(Path.Combine(OutputDirectory, "status.json"),
                new JsonLine().Add("state", state).Add("frames_written", written).Add("expected", FrameCount)
                    .Add("restored", _restored).Add("run_id", _runId).ToString());
        }

        /// <summary>Restores every temporary change. Safe to call more than once.</summary>
        public void Restore()
        {
            if (_restored) return;
            Time.captureFramerate = _originalCaptureRate;
            Time.timeScale = _originalTimeScale;
            Application.runInBackground = _originalRunInBackground;
            if (HideUi) Ui.Restore();
            var cam = Camera.main;
            if (cam != null && RestoreCamera)
            {
                cam.transform.SetPositionAndRotation(_originalCameraPosition, _originalCameraRotation);
                if (cam.orthographic) cam.orthographicSize = _originalCameraSize; else cam.fieldOfView = _originalCameraSize;
            }
            _frames?.Flush(); _events?.Flush();
            _frames?.Dispose(); _events?.Dispose();
            _frames = null; _events = null;
            _restored = true;
        }

        /// <summary>Restore the camera pose after the take (disable when the game's camera controller owns it).</summary>
        public bool RestoreCamera = true;

        private void OnDestroy() => Restore();

        private void RegisterBuiltIns()
        {
            Register(new Steps.GlideStep());
            Register(new Steps.HidePointerStep());
            Register(new Steps.CameraStep());
            Register(new Steps.NoteStep());
            Register(new Steps.TimeScaleStep());
        }
    }
}

using UnityEngine;

namespace GameMarketingKit.Capture
{
    /// <summary>
    /// Pointer telemetry for the hand overlay. Positions are output pixels with a top-left origin.
    /// States follow the evidence contract: hidden, glide, hover, press, drag, lift.
    /// </summary>
    public sealed class MarketingPointer
    {
        public Vector2 Position { get; private set; } = new Vector2(-200f, -200f);
        public string State { get; private set; } = "hidden";
        public bool Visible { get; private set; }
        public bool Contact { get; private set; }

        private Vector2 _from, _to;
        private int _glideStart, _glideLength;

        /// <summary>Moves smoothly to <paramref name="target"/> over <paramref name="frames"/> frames.</summary>
        public void GlideTo(Vector2 target, int frames, int currentFrame)
        {
            if (!Visible)
            {
                Visible = true;
                Position = target + new Vector2(260f, 420f); // enter from the lower right
            }
            _from = Position;
            _to = target;
            _glideStart = currentFrame;
            _glideLength = Mathf.Max(1, frames);
            State = "glide";
            Contact = false;
        }

        public void Press(Vector2 at) { Position = at; Visible = true; State = "press"; Contact = true; }
        public void DragTo(Vector2 at) { Position = at; Visible = true; State = "drag"; Contact = true; }
        public void Lift() { State = "lift"; Contact = false; }
        public void Hide() { Visible = false; State = "hidden"; Contact = false; }

        /// <summary>Advances glide interpolation; call once per frame before recording.</summary>
        public void Tick(int frame)
        {
            if (State != "glide") return;
            float u = Mathf.Clamp01((frame - _glideStart) / (float)_glideLength);
            u = u * u * (3f - 2f * u);
            Position = Vector2.Lerp(_from, _to, u);
            if (frame - _glideStart >= _glideLength) State = "hover";
        }

        /// <summary>Call after recording a frame: one-frame states settle into hover.</summary>
        public void AfterRecord()
        {
            if (State == "press" || State == "lift") State = "hover";
        }

        public JsonLine ToJson() => new JsonLine()
            .Add("state", Visible ? State : "hidden")
            .Add("visible", Visible)
            .Add("tip_px", new[] { Position.x, Position.y })
            .Add("contact", Contact);

        /// <summary>Converts a Unity screen point (bottom-left origin) to output pixels (top-left origin).</summary>
        public static Vector2 FromUnityScreen(Vector2 unityScreen) => new Vector2(unityScreen.x, Screen.height - unityScreen.y);

        /// <summary>Converts output pixels (top-left origin) to a Unity screen point.</summary>
        public static Vector2 ToUnityScreen(Vector2 topLeft) => new Vector2(topLeft.x, Screen.height - topLeft.y);
    }
}

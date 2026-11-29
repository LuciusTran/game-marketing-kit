using System.Globalization;
using GameMarketingKit.Capture;
using UnityEngine;

namespace GameMarketingKit.Capture.Samples
{
    /// <summary>
    /// <c>spawn RESOURCES_PATH WX WY [FRAMES]</c> — demonstrates the "drag an item into the scene" pattern:
    /// the hand glides in, presses, drags to the drop point and releases; the object appears at release.
    /// In a real game, replace the Instantiate call with the game's own catalog/drag API so the native
    /// placement rules, sounds and effects apply. '_' in the path stands for a space.
    /// </summary>
    public sealed class SpawnDragStep : IMarketingStep
    {
        public string Op => "spawn";

        public void Execute(MarketingCaptureSession s, string[] a)
        {
            string path = a[0].Replace('_', ' ');
            var world = new Vector3(float.Parse(a[1], CultureInfo.InvariantCulture), float.Parse(a[2], CultureInfo.InvariantCulture), 0f);
            int frames = a.Length > 3 ? int.Parse(a[3], CultureInfo.InvariantCulture) : 12;
            var cam = Camera.main;
            Vector2 drop = MarketingPointer.FromUnityScreen(cam.WorldToScreenPoint(world));
            Vector2 start = drop + new Vector2(-230f, -170f);
            s.Pointer.GlideTo(start, 7, s.CurrentFrame);
            s.After(7, () =>
            {
                s.Pointer.Press(start);
                s.LogEvent("native_drag_begin", path);
                for (int i = 1; i <= frames; i++)
                {
                    float u = i / (float)frames;
                    var at = Vector2.Lerp(start, drop, u * u * (3f - 2f * u));
                    s.After(i, () => s.Pointer.DragTo(at));
                }
                s.After(frames, () =>
                {
                    var prefab = Resources.Load<GameObject>(path);
                    if (prefab == null) { s.LogEvent("step_failed", "spawn: Resources/" + path + " not found"); return; }
                    Object.Instantiate(prefab, world, Quaternion.identity);
                    s.Pointer.Lift();
                    s.LogEvent("native_drag_release", path, world);
                });
            });
        }
    }

    /// <summary>
    /// <c>use OBJECT_NAME METHOD</c> — tap an object and send it a message (e.g. "Use", "Detonate").
    /// Prefer calling the exact method the game's own tap/button handler calls.
    /// </summary>
    public sealed class TapSendMessageStep : IMarketingStep
    {
        public string Op => "use";

        public void Execute(MarketingCaptureSession s, string[] a)
        {
            var go = GameObject.Find(a[0].Replace('_', ' '));
            if (go == null) { s.LogEvent("step_failed", "use: " + a[0] + " not found"); return; }
            Vector2 at = MarketingPointer.FromUnityScreen(Camera.main.WorldToScreenPoint(go.transform.position));
            s.Pointer.GlideTo(at, 7, s.CurrentFrame);
            s.After(7, () =>
            {
                s.Pointer.Press(at);
                go.SendMessage(a.Length > 1 ? a[1] : "Use", SendMessageOptions.DontRequireReceiver);
                s.LogEvent("native_use", go.name, go.transform.position);
            });
        }
    }
}

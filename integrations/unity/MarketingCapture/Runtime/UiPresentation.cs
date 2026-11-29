using System.Collections.Generic;
using UnityEngine;

namespace GameMarketingKit.Capture
{
    /// <summary>
    /// Temporarily hides screen-space UI for clean gameplay footage by driving a CanvasGroup alpha on every root
    /// canvas. Game logic and input handlers keep running (nothing is disabled). Original alphas are restored, and
    /// CanvasGroups added by this class are removed again.
    /// </summary>
    public sealed class UiPresentation
    {
        private readonly List<(CanvasGroup group, bool added, float alpha)> _snapshot = new List<(CanvasGroup, bool, float)>();

        public float Alpha { get; private set; } = 1f;

        public void Capture()
        {
            _snapshot.Clear();
            foreach (var canvas in Object.FindObjectsByType<Canvas>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (!canvas.isRootCanvas || canvas.renderMode == RenderMode.WorldSpace || !canvas.gameObject.scene.IsValid()) continue;
                var group = canvas.GetComponent<CanvasGroup>();
                bool added = false;
                if (group == null)
                {
                    group = canvas.gameObject.AddComponent<CanvasGroup>();
                    group.hideFlags = HideFlags.DontSave;
                    added = true;
                }
                _snapshot.Add((group, added, group.alpha));
            }
        }

        /// <summary>Sets the presentation alpha (0 = hidden, 1 = original).</summary>
        public void SetAlpha(float alpha)
        {
            Alpha = Mathf.Clamp01(alpha);
            foreach (var entry in _snapshot)
                if (entry.group != null) entry.group.alpha = entry.alpha * Alpha;
        }

        public void Restore()
        {
            foreach (var entry in _snapshot)
            {
                if (entry.group == null) continue;
                if (entry.added) Object.Destroy(entry.group);
                else entry.group.alpha = entry.alpha;
            }
            _snapshot.Clear();
            Alpha = 1f;
        }
    }
}

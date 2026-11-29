using System.IO;
using UnityEditor;
using UnityEngine;

namespace GameMarketingKit.Capture.Editor
{
    /// <summary>
    /// Tools > Game Marketing Kit > Capture Window: start a take from a step file while in Play mode.
    /// Game-specific steps are discovered automatically: every non-abstract IMarketingStep type with a public
    /// parameterless constructor in loaded assemblies is registered (built-ins are always present).
    /// </summary>
    public sealed class MarketingCaptureWindow : EditorWindow
    {
        private string _stepsFile = "Marketing/steps/example.txt";
        private string _outputRoot = "Marketing/video/runs";
        private int _frames = 900;
        private int _fps = 30;
        private bool _hideUi = true;
        private MarketingCaptureSession _session;

        [MenuItem("Tools/Game Marketing Kit/Capture Window")]
        private static void Open() => GetWindow<MarketingCaptureWindow>("Marketing Capture");

        private void OnGUI()
        {
            EditorGUILayout.LabelField("Scripted gameplay capture", EditorStyles.boldLabel);
            _stepsFile = EditorGUILayout.TextField("Steps file", _stepsFile);
            _outputRoot = EditorGUILayout.TextField("Runs folder", _outputRoot);
            _frames = EditorGUILayout.IntField("Frames", _frames);
            _fps = EditorGUILayout.IntField("FPS", _fps);
            _hideUi = EditorGUILayout.Toggle("Hide UI", _hideUi);
            using (new EditorGUI.DisabledScope(!Application.isPlaying || (_session != null && _session.IsRunning)))
            {
                if (GUILayout.Button("Start capture")) StartCapture();
            }
            if (!Application.isPlaying) EditorGUILayout.HelpBox("Enter Play mode and set up the scene, then start.", MessageType.Info);
            if (_session != null && _session.IsRunning)
                EditorGUILayout.HelpBox($"Capturing frame {_session.CurrentFrame}/{_session.FrameCount}", MessageType.None);
        }

        private void StartCapture()
        {
            string run = Path.Combine(_outputRoot, System.DateTime.UtcNow.ToString("yyyyMMdd'T'HHmmss'Z'") + "-" + System.Guid.NewGuid().ToString("N").Substring(0, 12));
            _session = MarketingCaptureSession.Create(Path.GetFullPath(run), _frames, _fps);
            _session.HideUi = _hideUi;
            foreach (var type in TypeCache.GetTypesDerivedFrom<IMarketingStep>())
            {
                if (type.IsAbstract || type.GetConstructor(System.Type.EmptyTypes) == null) continue;
                _session.Register((IMarketingStep)System.Activator.CreateInstance(type));
            }
            _session.LoadSteps(File.ReadAllLines(_stepsFile));
            _session.Begin();
            Debug.Log("Marketing capture started: " + run);
        }

        private void Update()
        {
            if (_session != null && _session.IsRunning) Repaint();
        }
    }
}

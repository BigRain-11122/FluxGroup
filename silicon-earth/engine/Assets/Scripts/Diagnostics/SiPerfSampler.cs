// Silicon Earth original runtime performance sampler (2026-12-09, clean-room).
// Attach to a GameObject in the play scene. Samples frame time via unscaledDeltaTime,
// computes average FPS, 1% low FPS, p50/p95 frame time, and reports VRAM when available.
// Writes a JSON receipt only after a real Play session of sufficient length. Batchmode/editor
// headless sessions are explicitly rejected so this never fakes a GUI measurement.
using System;
using System.Collections.Generic;
using System.IO;
using Unity.Profiling;
using UnityEngine;

namespace SiliconEarth.Diagnostics
{
    [DisallowMultipleComponent]
    public sealed class SiPerfSampler : MonoBehaviour
    {
        [SerializeField] private bool autoStart = true;
        [SerializeField] private float sampleSeconds = 20f;
        [SerializeField] private int warmupFrames = 60;
        [SerializeField] private string outDir = "subsidiaries/cph4/tools/closure-reports";

        private readonly List<float> _frameMs = new List<float>(4096);
        private float _elapsed;
        private int _warmup;
        private bool _sampling;
        private bool _done;
        private string _label;

        // GPU 侧的"真数字"：不用静态估算，读数来自引擎渲染统计。
        // 若该平台/构建没有这些 marker，则如实写 renderStats=false，不编数。
        private ProfilerRecorder _recDraw, _recBatches, _recSetPass, _recTris, _recVerts;
        private double _sumDraw, _sumBatches, _sumSetPass, _sumTris, _sumVerts;
        private int _renderFrames;
        private bool _renderStats;
        private bool _recordersStarted;

        public bool IsDone => _done;
        public string Label => _label;

        private void Start()
        {
            _label = Screen.width + "x" + Screen.height + "_" + QualitySettings.names[QualitySettings.GetQualityLevel()];
            if (autoStart) Begin(_label);
        }

        public void Begin(string label)
        {
            _label = string.IsNullOrEmpty(label) ? "session" : label;
            _frameMs.Clear();
            _elapsed = 0f;
            _warmup = 0;
            _done = false;
            _sampling = true;
            _sumDraw = _sumBatches = _sumSetPass = _sumTris = _sumVerts = 0;
            _renderFrames = 0;
            StartRecorders();
        }

        private void StartRecorders()
        {
            if (_recordersStarted) return;
            _recordersStarted = true;
            try
            {
                _recDraw = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count");
                _recBatches = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Batches Count");
                _recSetPass = ProfilerRecorder.StartNew(ProfilerCategory.Render, "SetPass Calls Count");
                _recTris = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
                _recVerts = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Vertices Count");
                _renderStats = _recDraw.Valid;
            }
            catch (Exception e)
            {
                _renderStats = false;
                Debug.LogWarning("[SIPERF-RT] render stats unavailable: " + e.Message);
            }
        }

        private void OnDisable()
        {
            if (_recDraw.Valid) _recDraw.Dispose();
            if (_recBatches.Valid) _recBatches.Dispose();
            if (_recSetPass.Valid) _recSetPass.Dispose();
            if (_recTris.Valid) _recTris.Dispose();
            if (_recVerts.Valid) _recVerts.Dispose();
            _recordersStarted = false;
        }

        private void Update()
        {
            if (!_sampling || _done) return;
            if (_warmup < warmupFrames) { _warmup++; return; }

            float ms = Time.unscaledDeltaTime * 1000f;
            if (ms > 0f && ms < 1000f) _frameMs.Add(ms); // drop hitches >1s (tab switch / breakpoint)
            _elapsed += Time.unscaledDeltaTime;
            if (_renderStats)
            {
                _sumDraw += _recDraw.LastValue;
                _sumBatches += _recBatches.LastValue;
                _sumSetPass += _recSetPass.LastValue;
                _sumTris += _recTris.LastValue;
                _sumVerts += _recVerts.LastValue;
                _renderFrames++;
            }
            if (_elapsed >= sampleSeconds) Finish();
        }

        private void Finish()
        {
            _sampling = false;
            _done = true;
            // A headless/batchmode session is NOT a GUI measurement. Never emit a receipt that
            // claims mode "gui-play" from a machine that had no real graphics device.
            if (Application.isBatchMode ||
                SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null)
            {
                Debug.Log("[SIPERF-RT] SKIP headless session (not a GUI measurement)");
                return;
            }
            if (_frameMs.Count < 60) { Debug.LogWarning("[SIPERF-RT] too few samples: " + _frameMs.Count); return; }

            var sorted = new List<float>(_frameMs);
            sorted.Sort();
            float sum = 0f;
            for (int i = 0; i < sorted.Count; i++) sum += sorted[i];
            float avgMs = sum / sorted.Count;
            int p50 = Mathf.Clamp(Mathf.FloorToInt(sorted.Count * 0.50f), 0, sorted.Count - 1);
            int p95 = Mathf.Clamp(Mathf.FloorToInt(sorted.Count * 0.95f), 0, sorted.Count - 1);
            int p99 = Mathf.Clamp(Mathf.CeilToInt(sorted.Count * 0.99f) - 1, 0, sorted.Count - 1);
            float avgFps = 1000f / Mathf.Max(0.01f, avgMs);
            float low1Fps = 1000f / Mathf.Max(0.01f, sorted[p99]);

            long vram = SystemInfo.graphicsMemorySize; // MB, may be approximate on some drivers
            string json = "{\"phase\":\"PERF-RUNTIME\",\"mode\":\"gui-play\",\"label\":\"" + _label +
                          "\",\"samples\":" + sorted.Count +
                          ",\"avgFps\":" + avgFps.ToString("F1") +
                          ",\"low1Fps\":" + low1Fps.ToString("F1") +
                          ",\"avgMs\":" + avgMs.ToString("F2") +
                          ",\"p50Ms\":" + sorted[p50].ToString("F2") +
                          ",\"p95Ms\":" + sorted[p95].ToString("F2") +
                          ",\"p99Ms\":" + sorted[p99].ToString("F2") +
                          ",\"vramMB\":" + vram +
                          ",\"renderStats\":" + (_renderStats && _renderFrames > 0 ? "true" : "false") +
                          ",\"drawCallsAvg\":" + Avg(_sumDraw, _renderFrames) +
                          ",\"batchesAvg\":" + Avg(_sumBatches, _renderFrames) +
                          ",\"setPassAvg\":" + Avg(_sumSetPass, _renderFrames) +
                          ",\"trianglesAvg\":" + Avg(_sumTris, _renderFrames) +
                          ",\"gpu\":\"" + SystemInfo.graphicsDeviceName.Replace("\"", "") +
                          "\",\"resolution\":\"" + Screen.width + "x" + Screen.height +
                          "\",\"quality\":\"" + QualitySettings.names[QualitySettings.GetQualityLevel()] +
                          "\",\"time\":\"" + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "\"}";

            try
            {
                string root = Directory.GetCurrentDirectory();
                string dir = Path.Combine(root, outDir);
                if (!Directory.Exists(dir)) Directory.CreateDirectory(dir);
                string file = Path.Combine(dir, "perf-runtime-" + Sanitize(_label) + ".json");
                File.WriteAllText(file, json);
                Debug.Log("[SIPERF-RT] WROTE " + file + " " + json);
            }
            catch (Exception e)
            {
                Debug.LogWarning("[SIPERF-RT] write failed: " + e.Message);
            }
        }

        private static string Avg(double sum, int n)
        {
            if (n <= 0) return "null";
            return (sum / n).ToString("F0");
        }

        private static string Sanitize(string s)
        {
            foreach (char c in Path.GetInvalidFileNameChars()) s = s.Replace(c, '_');
            return s.Replace(' ', '_');
        }
    }
}

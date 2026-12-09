// 硅基世界显示设置页 + 首启检测（2026-12-08）。
// 动态生成 uGUI 面板：分辨率 / 显示模式 / VSync / 帧率上限 / 15s 回滚 / 首启推荐。
using System.Collections.Generic;
using SiliconEarth.Quality;
using UnityEngine;
using UnityEngine.UI;

namespace SiliconEarth.Settings
{
    public sealed class DisplaySettings : MonoBehaviour
    {
        public KeyCode toggleKey = KeyCode.F10;
        public float applyTimeout = 15f;

        private Canvas _canvas;
        private GameObject _panel;
        private Text _resolutionText;
        private Text _modeText;
        private Text _vsyncText;
        private Text _fpsText;
        private Text _countdownText;
        private Text _recommendText;
        private readonly List<Resolution> _resolutions = new List<Resolution>();
        private int _resIndex;
        private FullScreenMode _mode = FullScreenMode.FullScreenWindow;
        private bool _vsync = true;
        private int _fps = 60;
        private bool _pending;
        private float _rollbackAt;
        private int _origW;
        private int _origH;
        private FullScreenMode _origMode;

        private static readonly int[] FpsOptions = { 30, 60, 120, -1 };
        private static readonly FullScreenMode[] Modes =
        {
            FullScreenMode.FullScreenWindow,
            FullScreenMode.ExclusiveFullScreen,
            FullScreenMode.Windowed
        };

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            var go = new GameObject("DisplaySettings");
            DontDestroyOnLoad(go);
            go.AddComponent<DisplaySettings>();
        }

        private void Awake()
        {
            BuildResolutions();
            BuildUI();
            LoadPrefs();
            RefreshLabels();
            _panel.SetActive(false);
            if (PlayerPrefs.GetInt("pc_first_run_done", 0) == 0)
            {
                ShowRecommendation();
                _panel.SetActive(true);
            }
        }

        private void Update()
        {
            if (Input.GetKeyDown(toggleKey) || Input.GetKeyDown(KeyCode.Escape))
                _panel.SetActive(!_panel.activeSelf);

            if (_pending)
            {
                float left = _rollbackAt - Time.unscaledTime;
                if (left <= 0f)
                {
                    Rollback();
                    return;
                }
                if (_countdownText != null)
                    _countdownText.text = "未确认将恢复原设置：" + Mathf.CeilToInt(left) + " 秒";
            }
        }

        private void BuildResolutions()
        {
            _resolutions.Clear();
            var seen = new HashSet<long>();
            foreach (var r in Screen.resolutions)
            {
                long key = (long)r.width * 100000 + r.height;
                if (seen.Add(key))
                    _resolutions.Add(r);
            }
            if (_resolutions.Count == 0)
                _resolutions.Add(new Resolution { width = 1920, height = 1080 });
            _resolutions.Sort((a, b) => (a.width * a.height).CompareTo(b.width * b.height));
            _resIndex = Mathf.Clamp(FindNativeIndex(), 0, _resolutions.Count - 1);
        }

        private int FindNativeIndex()
        {
            for (int i = 0; i < _resolutions.Count; i++)
                if (_resolutions[i].width == Screen.currentResolution.width &&
                    _resolutions[i].height == Screen.currentResolution.height)
                    return i;
            return _resolutions.Count - 1;
        }

        private void BuildUI()
        {
            var canvasGo = new GameObject("DisplaySettingsCanvas", typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            DontDestroyOnLoad(canvasGo);
            _canvas = canvasGo.GetComponent<Canvas>();
            _canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.matchWidthOrHeight = 0.5f;

            _panel = new GameObject("Panel", typeof(RectTransform), typeof(Image), typeof(VerticalLayoutGroup), typeof(ContentSizeFitter));
            _panel.transform.SetParent(canvasGo.transform, false);
            var panelRt = _panel.GetComponent<RectTransform>();
            panelRt.anchorMin = new Vector2(0.5f, 0.5f);
            panelRt.anchorMax = new Vector2(0.5f, 0.5f);
            panelRt.sizeDelta = new Vector2(760f, 720f);
            var bg = _panel.GetComponent<Image>();
            bg.color = new Color(0.04f, 0.05f, 0.08f, 0.94f);
            var layout = _panel.GetComponent<VerticalLayoutGroup>();
            layout.padding = new RectOffset(32, 32, 24, 24);
            layout.spacing = 14f;
            layout.childControlHeight = true;
            layout.childForceExpandHeight = false;
            var fitter = _panel.GetComponent<ContentSizeFitter>();
            fitter.verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            MakeLabel(_panel.transform, "显示设置", 34);
            _recommendText = MakeLabel(_panel.transform, "", 20);
            _resolutionText = MakeLabel(_panel.transform, "", 22);
            MakeButton(_panel.transform, "切换分辨率", CycleResolution);
            _modeText = MakeLabel(_panel.transform, "", 22);
            MakeButton(_panel.transform, "切换显示模式", CycleMode);
            _vsyncText = MakeLabel(_panel.transform, "", 22);
            MakeButton(_panel.transform, "切换垂直同步", ToggleVsync);
            _fpsText = MakeLabel(_panel.transform, "", 22);
            MakeButton(_panel.transform, "切换帧率上限", CycleFps);
            _countdownText = MakeLabel(_panel.transform, "", 20);
            MakeButton(_panel.transform, "应用并保留", Confirm);
            MakeButton(_panel.transform, "恢复默认", RestoreDefaults);
            MakeButton(_panel.transform, "关闭（F10 / Esc）", () => _panel.SetActive(false));
        }

        private Text MakeLabel(Transform parent, string text, int size)
        {
            var go = new GameObject("Label", typeof(RectTransform), typeof(Text));
            go.transform.SetParent(parent, false);
            var t = go.GetComponent<Text>();
            t.text = text;
            t.font = GetFont();
            t.fontSize = size;
            t.color = Color.white;
            t.alignment = TextAnchor.MiddleLeft;
            return t;
        }

        private Button MakeButton(Transform parent, string label, UnityEngine.Events.UnityAction onClick)
        {
            var go = new GameObject("Button", typeof(RectTransform), typeof(Image), typeof(Button), typeof(LayoutElement));
            go.transform.SetParent(parent, false);
            go.GetComponent<LayoutElement>().preferredHeight = 56f;
            var img = go.GetComponent<Image>();
            img.color = new Color(0.12f, 0.16f, 0.22f, 0.98f);
            var btn = go.GetComponent<Button>();
            btn.onClick.AddListener(onClick);
            var txt = new GameObject("Text", typeof(RectTransform), typeof(Text)).GetComponent<Text>();
            txt.transform.SetParent(go.transform, false);
            txt.text = label;
            txt.font = GetFont();
            txt.fontSize = 22;
            txt.alignment = TextAnchor.MiddleCenter;
            txt.color = Color.white;
            var rt = txt.rectTransform;
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
            return btn;
        }

        private static Font GetFont()
        {
            var f = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (f == null) f = Font.CreateDynamicFontFromOSFont("Microsoft YaHei", 22);
            return f;
        }

        private void CycleResolution()
        {
            _resIndex = (_resIndex + 1) % _resolutions.Count;
            RefreshLabels();
        }

        private void CycleMode()
        {
            int i = System.Array.IndexOf(Modes, _mode);
            _mode = Modes[(i + 1) % Modes.Length];
            RefreshLabels();
        }

        private void ToggleVsync()
        {
            _vsync = !_vsync;
            RefreshLabels();
        }

        private void CycleFps()
        {
            int i = System.Array.IndexOf(FpsOptions, _fps);
            _fps = FpsOptions[(i + 1) % FpsOptions.Length];
            RefreshLabels();
        }

        private void RefreshLabels()
        {
            var r = _resolutions[Mathf.Clamp(_resIndex, 0, _resolutions.Count - 1)];
            bool native = r.width == Screen.currentResolution.width && r.height == Screen.currentResolution.height;
            _resolutionText.text = "分辨率：" + r.width + "×" + r.height + (native ? "（原生）" : "");
            _modeText.text = "显示模式：" + _mode;
            _vsyncText.text = "垂直同步：" + (_vsync ? "开" : "关");
            _fpsText.text = "帧率上限：" + (_fps < 0 ? "无限制" : _fps.ToString());
        }

        private void Confirm()
        {
            _pending = false;
            _countdownText.text = "";
            SavePrefs();
            _panel.SetActive(false);
        }

        private void Apply()
        {
            _origW = Screen.width;
            _origH = Screen.height;
            _origMode = Screen.fullScreenMode;
            var r = _resolutions[Mathf.Clamp(_resIndex, 0, _resolutions.Count - 1)];
            Screen.SetResolution(r.width, r.height, _mode);
            QualitySettings.vSyncCount = _vsync ? 1 : 0;
            Application.targetFrameRate = _vsync ? -1 : _fps;
            _pending = true;
            _rollbackAt = Time.unscaledTime + applyTimeout;
        }

        private void Rollback()
        {
            _pending = false;
            if (_countdownText != null) _countdownText.text = "已恢复原设置";
            Screen.SetResolution(_origW, _origH, _origMode);
        }

        private void RestoreDefaults()
        {
            _resIndex = FindNativeIndex();
            _mode = FullScreenMode.FullScreenWindow;
            _vsync = true;
            _fps = 60;
            RefreshLabels();
            Apply();
        }

        private void ShowRecommendation()
        {
            int tier = PCQualityAutoSelect.RecommendedTier();
            string[] names = { "Low", "Medium", "High", "Ultra" };
            _recommendText.text = "检测到 " + SystemInfo.graphicsDeviceName + " / " + SystemInfo.graphicsMemorySize + "MB → 推荐 " + names[Mathf.Clamp(tier, 0, 3)] + " + 原生分辨率";
        }

        private void SavePrefs()
        {
            var r = _resolutions[Mathf.Clamp(_resIndex, 0, _resolutions.Count - 1)];
            PlayerPrefs.SetInt("pc_res_w", r.width);
            PlayerPrefs.SetInt("pc_res_h", r.height);
            PlayerPrefs.SetInt("pc_res_mode", (int)_mode);
            PlayerPrefs.SetInt("pc_vsync", _vsync ? 1 : 0);
            PlayerPrefs.SetInt("pc_fps", _fps);
            PlayerPrefs.SetInt("pc_first_run_done", 1);
            PlayerPrefs.Save();
        }

        private void LoadPrefs()
        {
            _mode = (FullScreenMode)PlayerPrefs.GetInt("pc_res_mode", (int)FullScreenMode.FullScreenWindow);
            _vsync = PlayerPrefs.GetInt("pc_vsync", 1) == 1;
            _fps = PlayerPrefs.GetInt("pc_fps", 60);
            int w = PlayerPrefs.GetInt("pc_res_w", 0);
            int h = PlayerPrefs.GetInt("pc_res_h", 0);
            if (w > 0 && h > 0)
            {
                for (int i = 0; i < _resolutions.Count; i++)
                {
                    if (_resolutions[i].width == w && _resolutions[i].height == h)
                    {
                        _resIndex = i;
                        break;
                    }
                }
            }
        }
    }
}

// 硅基世界原创实现，2026-12-09。场景切换（无无缝加载，按 CEO 令）。
// 一张图 = 一个 scene。换图 = 黑场淡出 -> LoadSceneAsync -> 淡入。
using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace SiliconEarth.World
{
    [DisallowMultipleComponent]
    public sealed class SiSceneTransition : MonoBehaviour
    {
        public static SiSceneTransition Instance { get; private set; }

        [SerializeField] private float fadeOutSeconds = 0.28f;
        [SerializeField] private float fadeInSeconds = 0.32f;
        [SerializeField] private Color fadeColor = Color.black;

        private Image _fade;
        private bool _busy;

        public bool IsBusy => _busy;

        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(gameObject); return; }
            Instance = this;
            DontDestroyOnLoad(gameObject);
            BuildOverlay();
        }

        private void BuildOverlay()
        {
            var canvasGo = new GameObject("SiFadeCanvas", typeof(Canvas), typeof(CanvasScaler));
            canvasGo.transform.SetParent(transform, false);
            var canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 32767;
            canvasGo.GetComponent<CanvasScaler>().uiScaleMode = CanvasScaler.ScaleMode.ConstantPixelSize;

            var imgGo = new GameObject("Fade", typeof(Image));
            imgGo.transform.SetParent(canvasGo.transform, false);
            var rt = imgGo.GetComponent<RectTransform>();
            rt.anchorMin = Vector2.zero; rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero; rt.offsetMax = Vector2.zero;
            _fade = imgGo.GetComponent<Image>();
            _fade.color = new Color(fadeColor.r, fadeColor.g, fadeColor.b, 0f);
            _fade.raycastTarget = false;
        }

        public void LoadScene(string sceneName)
        {
            if (_busy || string.IsNullOrEmpty(sceneName)) return;
            if (SceneManager.GetActiveScene().name == sceneName) return;
            StartCoroutine(LoadRoutine(sceneName));
        }

        private IEnumerator LoadRoutine(string sceneName)
        {
            _busy = true;
            _fade.raycastTarget = true;
            yield return Fade(0f, 1f, fadeOutSeconds);

            var op = SceneManager.LoadSceneAsync(sceneName, LoadSceneMode.Single);
            if (op == null)
            {
                Debug.LogError("[SISCENE] LoadSceneAsync null: " + sceneName + " (scene missing from Build Settings?)");
                _busy = false; _fade.raycastTarget = false;
                yield break;
            }
            while (!op.isDone) yield return null;

            yield return null;
            yield return Fade(1f, 0f, fadeInSeconds);
            _fade.raycastTarget = false;
            _busy = false;
        }

        private IEnumerator Fade(float from, float to, float seconds)
        {
            if (seconds <= 0f) { SetAlpha(to); yield break; }
            float t = 0f;
            while (t < seconds)
            {
                t += Time.unscaledDeltaTime;
                SetAlpha(Mathf.Lerp(from, to, Mathf.Clamp01(t / seconds)));
                yield return null;
            }
            SetAlpha(to);
        }

        private void SetAlpha(float a)
        {
            if (_fade == null) return;
            var c = _fade.color; c.a = a; _fade.color = c;
        }
    }
}

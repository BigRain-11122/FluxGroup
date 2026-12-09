// 硅基世界原创实现，2026-12-09。地图目录（图与 scene 一一对应）。
using UnityEngine;

namespace SiliconEarth.World
{
    [DisallowMultipleComponent]
    public sealed class SiMapCatalog : MonoBehaviour
    {
        public static SiMapCatalog Instance { get; private set; }

        [Tooltip("按顺序列出地图场景名，例如 Map_01, Map_02。换图 = 黑场切换场景。")]
        [SerializeField] private string[] mapScenes = { "Map_01" };

        private int _index;

        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(gameObject); return; }
            Instance = this;
            DontDestroyOnLoad(gameObject);
        }

        public int Count => mapScenes != null ? mapScenes.Length : 0;
        public string CurrentMap => Count == 0 ? null : mapScenes[Mathf.Clamp(_index, 0, Count - 1)];

        public bool LoadMap(int index)
        {
            if (Count == 0) return false;
            _index = ((index % Count) + Count) % Count;
            var tr = SiSceneTransition.Instance;
            if (tr == null) { Debug.LogError("[SIMAP] SiSceneTransition missing"); return false; }
            tr.LoadScene(mapScenes[_index]);
            return true;
        }

        public bool LoadNext() => LoadMap(_index + 1);
        public bool LoadPrevious() => LoadMap(_index - 1);
    }
}

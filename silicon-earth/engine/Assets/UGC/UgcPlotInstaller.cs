using System;
using System.Collections.Generic;
using UnityEngine;

namespace SiliconEarth.Ugc
{
    /// <summary>把一份 UgcPlot 还原成场景物体。几何来源用回调注入：
    /// 编辑器传 AssetDatabase 加载，运行时传 AssetBundle/Addressables——运行时模块不认识 Editor API。
    /// 放置口径与 UgcBuildWindow 一致：占地中心记录、底部贴地、90° 步进。</summary>
    public static class UgcPlotInstaller
    {
        /// <summary>prefabPath → prefab。返回 null 视为缺件，计入 missing。</summary>
        public delegate GameObject PrefabResolver(string prefabPath);

        public struct Result
        {
            public int placed;
            public int missing;
            public string[] missingIds;
            public GameObject[] objects;
        }

        public static Result Install(UgcPlot plot, PolygonModuleCatalog catalog, PrefabResolver resolver,
                                     Transform parent, Vector3 origin)
        {
            var result = new Result { placed = 0, missing = 0, missingIds = new string[0], objects = new GameObject[0] };
            if (plot == null || catalog == null || resolver == null) return result;

            var placements = plot.placements ?? new UgcPlacement[0];
            var made = new List<GameObject>(placements.Length);
            var missing = new List<string>();

            for (int i = 0; i < placements.Length; i++)
            {
                var p = placements[i];
                if (p == null || string.IsNullOrEmpty(p.moduleId)) continue;
                var m = catalog.Find(p.moduleId);
                if (m == null) { missing.Add(p.moduleId); continue; }

                var prefab = resolver(m.prefabPath);
                if (prefab == null) { missing.Add(p.moduleId); continue; }

                float scale = p.scaleStep == 0 ? 1f : (p.scaleStep == 1 ? 1.5f : 2f);
                var go = UnityEngine.Object.Instantiate(prefab, parent);
                go.name = m.id.Replace('/', '_');
                go.transform.position = origin + new Vector3(
                    p.position.x,
                    p.baseY + (m.size.y * 0.5f - m.center.y) * scale,
                    p.position.z);
                go.transform.rotation = Quaternion.Euler(0f, p.yaw, 0f);
                go.transform.localScale = Vector3.one * scale;

                var tag = go.GetComponent<UgcModuleInstance>();
                if (tag == null) tag = go.AddComponent<UgcModuleInstance>();
                tag.moduleId = m.id;
                tag.baseY = p.baseY;
                tag.yaw = p.yaw;
                tag.scaleStep = p.scaleStep;
                made.Add(go);
            }

            result.placed = made.Count;
            result.missing = missing.Count;
            result.missingIds = missing.ToArray();
            result.objects = made.ToArray();
            return result;
        }
    }
}

// 硅基世界原创只读快照读取（2026-12-09）。世界权威 → 客户端呈现的唯一入口。
// 纪律（ENGINE-BASE-v1 §一）：客户端只读快照，不发明世界状态；
// 这一层解析 region-view.json 里的 weather 块（由 m-w2-clock/weather.py 按 day 复算，
// m-f2-service 导出），客户端不自己抽签决定今天下不下雨。
using System;
using System.IO;
using UnityEngine;

namespace SiliconEarth.Weather
{
    /// <summary>单区当日天气。字段名与快照 JSON 一一对应，禁止改名。</summary>
    [Serializable]
    public sealed class SiWeatherRegion
    {
        public string region;
        public string season;
        public int season_index;
        public int day_of_season;
        public string kind;
        public float intensity;
        public float cloud;
        public float rain;
        public float snow;
        public float fog;
        public float storm;
        public float wind;
        public float temperature_c;
        public float wetness;
        public float snow_cover;

        public bool IsPrecipitating => rain > 0.01f || snow > 0.01f;
    }

    [Serializable]
    public sealed class SiTemperatureRange
    {
        public float min;
        public float mean;
        public float max;
    }

    /// <summary>整世界的当日天气（模型 silicon-weather-v1）。</summary>
    [Serializable]
    public sealed class SiWeatherDay
    {
        public string model;
        public int seed;
        public int day;
        public string season;
        public int season_index;
        public int day_of_season;
        public float sunrise;
        public float sunset;
        public float daylight_hours;
        public SiTemperatureRange temperature_c;
        public SiWeatherRegion[] regions;

        public SiWeatherRegion Find(string regionId)
        {
            if (regions == null) return null;
            for (int i = 0; i < regions.Length; i++)
                if (regions[i] != null && regions[i].region == regionId) return regions[i];
            return regions.Length > 0 ? regions[0] : null;
        }
    }

    /// <summary>只取快照里天气相关字段的窄视图；其余字段由 RegionView 负责。</summary>
    [Serializable]
    public sealed class SiSnapshotWeatherView
    {
        public int schema_version;
        public int day;
        public SiWeatherDay weather;
    }

    /// <summary>
    /// 快照定位与读取。路径顺序与 RegionView.ResolvePath 保持一致，
    /// 避免出现"界面读到了、天气没读到"的两套路径。
    /// </summary>
    public static class SiWeatherSnapshot
    {
        public const string FileName = "region-view.json";

        /// <summary>
        /// 纯校验：把 TryLoad 的拒收条件抽成无副作用入口，EditMode 可用内存视图覆盖边界，
        /// 不必改写真实 region-view.json（世界快照只读）。
        /// </summary>
        public static bool Validate(SiSnapshotWeatherView view, out string error)
        {
            error = null;
            if (view == null)
            {
                error = "区域快照为空";
                return false;
            }
            if (view.weather == null || view.weather.regions == null || view.weather.regions.Length == 0)
            {
                error = "快照缺 weather 块（世界导出器版本过旧）";
                return false;
            }
            if (view.weather.day != view.day)
            {
                error = "weather.day 与快照 day 不一致：" + view.weather.day + " vs " + view.day;
                return false;
            }
            return true;
        }

        public static bool TryLoad(out SiWeatherDay weather, out string path, out string error)
        {
            weather = null;
            path = ResolvePath();
            error = null;
            if (path == null)
            {
                error = "找不到区域快照 " + FileName;
                return false;
            }

            try
            {
                string json = File.ReadAllText(path);
                var view = JsonUtility.FromJson<SiSnapshotWeatherView>(json);
                if (!Validate(view, out error)) return false;
                weather = view.weather;
                return true;
            }
            catch (Exception ex)
            {
                error = "区域快照无法解析：" + ex.Message;
                return false;
            }
        }

        public static string ResolvePath()
        {
            string[] candidates =
            {
                Path.Combine(Application.dataPath, "..", FileName),
                Path.Combine(Application.dataPath, "..", "Build", "Windows", FileName),
                Path.Combine(Directory.GetCurrentDirectory(), FileName),
            };
            for (int i = 0; i < candidates.Length; i++)
                if (File.Exists(candidates[i])) return Path.GetFullPath(candidates[i]);
            return null;
        }
    }
}

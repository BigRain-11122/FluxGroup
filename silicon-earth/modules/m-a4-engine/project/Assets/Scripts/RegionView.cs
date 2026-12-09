using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;

[Serializable]
public class RegionEntry
{
    public string id;
    public string name;
    public int positivity;
    public string state;
    public int events;
}

[Serializable]
public class RegionViewData
{
    public int schema_version;
    public int day;
    public int seq;
    public RegionEntry[] regions;
}

/// Reads the settled region view exported by m-f2-service and shows it on screen.
/// The client only displays world state; it never writes it.
public class RegionView : MonoBehaviour
{
    public const int ExpectedSchema = 1;
    public const int ExpectedRegions = 9;
    public const string FileName = "region-view.json";

    private RegionViewData data;
    private string error;
    private Font font;
    private bool selfCheck;

    void Awake()
    {
        font = CreateFont();
        selfCheck = HasArgument("-selfcheck");
        Load();
        if (!selfCheck) return;

        if (data != null)
            Debug.Log(string.Format(
                "SELFCHECK OK schema={0} day={1} seq={2} regions={3} first={4}:{5}",
                data.schema_version, data.day, data.seq, data.regions.Length,
                data.regions[0].id, data.regions[0].state));
        else
            Debug.Log("SELFCHECK FAIL " + error);

        Application.Quit(data != null ? 0 : 1);
    }

    void Load()
    {
        string path = ResolvePath();
        if (path == null)
        {
            error = "找不到区域快照 " + FileName + "，世界数据未导出";
            return;
        }

        try
        {
            string json = File.ReadAllText(path, Encoding.UTF8);
            RegionViewData parsed = JsonUtility.FromJson<RegionViewData>(json);
            string problem = Validate(parsed);
            if (problem != null)
            {
                error = problem + "（" + path + "）";
                return;
            }
            data = parsed;
        }
        catch (Exception ex)
        {
            error = "区域快照无法解析：" + ex.Message;
        }
    }

    private static string Validate(RegionViewData view)
    {
        if (view == null) return "区域快照为空";
        if (view.schema_version != ExpectedSchema)
            return string.Format("快照版本不符：需要 {0}，实际 {1}", ExpectedSchema, view.schema_version);
        if (view.day <= 0) return "快照日期无效：" + view.day;
        if (view.regions == null || view.regions.Length != ExpectedRegions)
            return string.Format("区域数量不符：需要 {0}，实际 {1}",
                ExpectedRegions, view.regions == null ? 0 : view.regions.Length);

        var seen = new HashSet<string>();
        foreach (RegionEntry region in view.regions)
        {
            if (region == null) return "区域记录为空";
            if (string.IsNullOrEmpty(region.id) || region.id.Length != 3 || region.id[0] != 'R')
                return "区域编号无效：" + region.id;
            if (!seen.Add(region.id)) return "区域编号重复：" + region.id;
            if (string.IsNullOrEmpty(region.name)) return "区域缺少名称：" + region.id;
            if (string.IsNullOrEmpty(region.state)) return "区域缺少状态：" + region.id;
            if (region.positivity < 0 || region.positivity > 100)
                return "区域积极度越界：" + region.id + "=" + region.positivity;
        }
        return null;
    }

    private static string ResolvePath()
    {
        var candidates = new List<string>
        {
            Path.Combine(Application.dataPath, "..", FileName),
            Path.Combine(Application.dataPath, "..", "Build", "Windows", FileName),
            Path.Combine(Directory.GetCurrentDirectory(), FileName),
        };
        foreach (string candidate in candidates)
            if (File.Exists(candidate)) return Path.GetFullPath(candidate);
        return null;
    }

    private static bool HasArgument(string name)
    {
        foreach (string argument in Environment.GetCommandLineArgs())
            if (string.Equals(argument, name, StringComparison.OrdinalIgnoreCase)) return true;
        return false;
    }

    private static Font CreateFont()
    {
        try
        {
            Font dynamicFont = Font.CreateDynamicFontFromOSFont(
                new[] { "Microsoft YaHei", "SimHei", "Arial" }, 16);
            if (dynamicFont != null) return dynamicFont;
        }
        catch (Exception)
        {
            // Fall through to the built-in font when no OS font can be created.
        }
        return Resources.GetBuiltinResource<Font>("Arial.ttf");
    }

    void OnGUI()
    {
        if (font != null) GUI.skin.font = font;
        GUI.skin.label.fontSize = 16;

        if (error != null)
        {
            GUI.color = new Color(1f, 0.5f, 0.45f);
            GUI.Label(new Rect(24, 20, Screen.width - 48, 30), error);
            GUI.color = Color.white;
            return;
        }
        if (data == null) return;

        GUI.color = new Color(0.93f, 0.91f, 0.86f);
        GUI.Label(new Rect(24, 16, Screen.width - 48, 28),
            string.Format("第 {0} 天 · 序列 {1} · {2} 块地", data.day, data.seq, data.regions.Length));

        float y = 56;
        foreach (RegionEntry region in data.regions)
        {
            string line = string.Format("{0}  {1}   {2}   {3}   {4} 件",
                region.id, region.name, region.state, region.positivity, region.events);
            GUI.Label(new Rect(24, y, Screen.width - 48, 24), line);
            y += 26;
        }
        GUI.color = Color.white;
    }
}

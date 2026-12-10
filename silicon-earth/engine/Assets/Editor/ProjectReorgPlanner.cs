#if UNITY_EDITOR
// 硅基世界原创编辑器工具，2026-12-08。工程重组规划器：默认 DRY-RUN 只盘点不移动，显式 Apply 才用
// AssetDatabase.MoveAsset（保 GUID）把参考资产移入 Assets/_External/Reference/_Reference、体素遗留移入 Assets/_Archive。
// 目标目录 _Reference / _Archive 应加入 .gitignore，使干净 git 不含商业资产/遗留。
using System;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;
public static class ProjectReorgPlanner
{
    const string TAG = "SI-REORG";
    // src(Assets 相对) -> dst(Assets 相对) / label
    static readonly (string src, string dst, string label)[] Groups = new (string,string,string)[] {
        ("Assets/MK",                "Assets/_External/Reference/_Reference/MK-Toon",       "MK Toon(商业)"),
        ("Assets/StylizedWater2",    "Assets/_External/Reference/_Reference/StylizedWater2", "StylizedWater2(商业)"),
        ("Assets/_External/Vendor/ThirdParty/POLYGON","Assets/_External/Reference/_Reference/POLYGON",       "POLYGON(商业)"),
        ("Assets/_External/Vendor/ThirdParty/VFX/MISC-049","Assets/_External/Reference/_Reference/COZY",     "COZY 天气(商业)"),
        ("Assets/VoxelForge",        "Assets/_Archive/VoxelForge",      "体素线(已停)"),
    };
    public static void Run()   { Exec(false); }
    public static void Apply() { Exec(true);  }
    static void Exec(bool apply) { int exit=1; try { exit = DoRun(apply)?0:1; } catch(Exception e){ Debug.LogError("["+TAG+"] EX "+e); } finally { EditorApplication.Exit(exit); } }
    static bool DoRun(bool apply)
    {
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        string proj = Directory.GetCurrentDirectory();
        if (apply)
        {
            if (!AssetDatabase.IsValidFolder("Assets/_External/Reference/_Reference")) AssetDatabase.CreateFolder("Assets", "_Reference");
            if (!AssetDatabase.IsValidFolder("Assets/_Archive")) AssetDatabase.CreateFolder("Assets", "_Archive");
        }
        var sb = new StringBuilder();
        sb.AppendLine("["+TAG+"] MODE="+(apply?"APPLY":"DRY-RUN"));
        int moved=0, present=0;
        foreach (var g in Groups)
        {
            string absSrc = Path.Combine(proj, g.src.Replace("/", Path.DirectorySeparatorChar.ToString()));
            if (!Directory.Exists(absSrc)) { sb.AppendLine("  [skip] "+g.label+"  缺 "+g.src); continue; }
            present++;
            int files=0; long bytes=0;
            foreach (var f in Directory.EnumerateFiles(absSrc, "*", SearchOption.AllDirectories)) { files++; try { bytes += new FileInfo(f).Length; } catch {} }
            double mb = bytes/1048576.0;
            sb.AppendLine("  ["+(apply?"move":"plan")+"] "+g.label+"  "+g.src+" -> "+g.dst+"  files="+files+" size="+mb.ToString("F1")+"MB");
            if (apply)
            {
                var err = AssetDatabase.MoveAsset(g.src, g.dst);
                if (string.IsNullOrEmpty(err)) { moved++; sb.AppendLine("    MOVE-OK"); }
                else sb.AppendLine("    MOVE-ERR "+err);
            }
        }
        if (apply) AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        sb.AppendLine("["+TAG+"] SUMMARY present="+present+" moved="+moved+" VERDICT="+((!apply||moved==present)?"PASS":"FAIL"));
        Debug.Log(sb.ToString());
        // 落盘一份清单
        try { Directory.CreateDirectory(Path.Combine(proj,"Logs")); File.WriteAllText(Path.Combine(proj,"Logs","project-reorg-"+(apply?"apply":"dryrun")+".txt"), sb.ToString()); } catch {}
        return !apply || moved==present;
    }
}
#endif

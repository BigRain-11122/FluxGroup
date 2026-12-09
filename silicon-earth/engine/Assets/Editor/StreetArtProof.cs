using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class StreetArtProof
{
    [Serializable] class Work { public string kind; public int version; public float width; public string color; }
    static Material Mat(string hex, float metal = 0, float smooth = .2f)
    {
        ColorUtility.TryParseHtmlString(hex, out var c);
        var m = new Material(Shader.Find("Standard")); m.color = c;
        m.SetFloat("_Metallic", metal); m.SetFloat("_Glossiness", smooth); return m;
    }
    static GameObject Shape(string name, Vector3 pos, Vector3 size, Material mat, PrimitiveType type = PrimitiveType.Cube)
    {
        var go = GameObject.CreatePrimitive(type); go.name = name;
        go.transform.position = pos; go.transform.localScale = size;
        go.GetComponent<Renderer>().sharedMaterial = mat; return go;
    }
    static Work Read(string file, string kind, float min, float max)
    {
        var work = JsonUtility.FromJson<Work>(File.ReadAllText(file));
        if (work == null || work.kind != kind || work.version != 1 || float.IsNaN(work.width) ||
            work.width < min || work.width > max || !ColorUtility.TryParseHtmlString(work.color, out _))
            throw new InvalidDataException("Invalid " + kind);
        return work;
    }
    static void Shot(Camera camera, string path)
    {
        var rt = new RenderTexture(1200, 900, 24);
        var tex = new Texture2D(1200, 900, TextureFormat.RGB24, false);
        camera.targetTexture = rt; camera.Render();
        RenderTexture.active = rt; tex.ReadPixels(new Rect(0, 0, 1200, 900), 0, 0); tex.Apply();
        File.WriteAllBytes(path, tex.EncodeToPNG());
        RenderTexture.active = null; camera.targetTexture = null;
        UnityEngine.Object.DestroyImmediate(tex); UnityEngine.Object.DestroyImmediate(rt);
    }
    public static void Run()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        var output = Environment.GetEnvironmentVariable("SILICON_ART_OUT");
        Directory.CreateDirectory(output);
        var a = Path.Combine(output, "awning.json");
        var b = Path.Combine(output, "sign.json");
        if (!File.Exists(a)) File.WriteAllText(a, JsonUtility.ToJson(new Work {kind="awning", version=1, width=4.1f, color="#D97B5D"}, true));
        if (!File.Exists(b)) File.WriteAllText(b, JsonUtility.ToJson(new Work {kind="sign", version=1, width=2.1f, color="#F4BC55"}, true));
        var awning = Read(a, "awning", 2, 4.8f);
        var sign = Read(b, "sign", 1, 2.6f);
        var wall = Mat("#C6986F"); var trim = Mat("#2D574F"); var roof = Mat("#526A68", .25f, .42f);
        var glass = Mat("#6A9A93", .35f, .76f); var paving = Mat("#A9A092"); var road = Mat("#54626B", .05f, .28f);
        var cream = Mat("#E6D3AA"); var leaf = Mat("#638963"); var trunk = Mat("#705347");
        Shape("Base",new Vector3(0,-.55f,0),new Vector3(19,1,15),road);
        for(int x=-8;x<=8;x++) for(int z=-3;z<=5;z++)
            Shape("Pavers",new Vector3(x,-.04f,z),new Vector3(.97f,.14f,.97f), (x+z)%4==0 ? cream : paving);
        Shape("Store",new Vector3(0,1.25f,2),new Vector3(7,2.5f,4.4f),wall);
        Shape("Roof",new Vector3(0,2.6f,2),new Vector3(7.4f,.22f,4.8f),roof);
        Shape("Roof ridge",new Vector3(0,2.8f,2.4f),new Vector3(6.4f,.28f,2.9f),trim);
        for(int x=-3;x<=3;x++) Shape("Rib",new Vector3(x,2.98f,2.4f),new Vector3(.05f,.08f,2.9f),roof);
        Shape("Door",new Vector3(0,.92f,-.24f),new Vector3(1,1.78f,.1f),trim);
        Shape("Door glass",new Vector3(0,1.11f,-.31f),new Vector3(.63f,1.19f,.04f),glass);
        foreach(float x in new[]{-2.2f,2.2f}) {
            Shape("Window frame",new Vector3(x,1.18f,-.25f),new Vector3(1.55f,1.25f,.13f),trim);
            Shape("Window glass",new Vector3(x,1.18f,-.34f),new Vector3(1.31f,1.02f,.06f),glass);
            Shape("Window sill",new Vector3(x,.57f,-.39f),new Vector3(1.72f,.11f,.25f),cream);
        }
        var cloth = Mat(awning.color);
        for(int i=0;i<9;i++) {
            var strip=Shape("UGC awning strip",new Vector3(awning.width*((i+.5f)/9-.5f),2.16f,-.88f),new Vector3(awning.width/9,.07f,1.28f),i%2==0?cloth:cream);
            strip.transform.rotation=Quaternion.Euler(10,0,0);
        }
        foreach(float x in new[]{-.48f,.48f}) Shape("Awning post",new Vector3(awning.width*x,1,-1.46f),new Vector3(.07f,2,.07f),trim);
        Shape("UGC sign",new Vector3(2.33f,2.36f,-.49f),new Vector3(sign.width,.42f,.14f),Mat(sign.color,.25f,.52f));
        for(int i=0;i<3;i++) Shape("Sign graphic",new Vector3(2.33f+(i-1)*sign.width*.22f,2.36f,-.57f),new Vector3(.12f,.18f,.02f),trim).transform.rotation=Quaternion.Euler(0,0,45);
        foreach(float x in new[]{-5.35f,5.55f}) {
            Shape("Planter",new Vector3(x,.19f,-1.3f),new Vector3(1.12f,.38f,1.12f),cream);
            Shape("Trunk",new Vector3(x,.92f,-1.3f),new Vector3(.21f,1.6f,.21f),trunk);
            for(int i=0;i<5;i++) Shape("Canopy",new Vector3(x+Mathf.Sin(i*1.8f)*.45f,2+i*.09f,-1.3f+Mathf.Cos(i*1.8f)*.42f),new Vector3(1.15f,1.03f,1.08f),leaf,PrimitiveType.Sphere);
        }
        Shape("Workshop crate",new Vector3(-3.95f,.38f,-1.1f),new Vector3(.72f,.66f,.73f),wall);
        Shape("Street line",new Vector3(0,-.038f,-5),new Vector3(8,.02f,.07f),cream);
        var light = new GameObject("Sun").AddComponent<Light>();
        light.type=LightType.Directional; light.shadows=LightShadows.Soft; light.intensity=1.2f;
        light.color=new Color(1,.85f,.68f); light.transform.rotation=Quaternion.Euler(38,-34,0);
        QualitySettings.shadows=ShadowQuality.All; QualitySettings.shadowDistance=45;
        RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;
        RenderSettings.ambientLight=new Color(.34f,.38f,.42f);
        var fill=new GameObject("Sky fill").AddComponent<Light>();
        fill.type=LightType.Directional; fill.shadows=LightShadows.None; fill.intensity=.25f;
        fill.color=new Color(.67f,.79f,1); fill.transform.rotation=Quaternion.Euler(30,145,0);
        var cam=new GameObject("Orthographic proof").AddComponent<Camera>();
        cam.orthographic=true; cam.orthographicSize=7; cam.clearFlags=CameraClearFlags.SolidColor;
        cam.backgroundColor=new Color(.26f,.32f,.37f); cam.transform.position=new Vector3(9,16,-15);
        cam.transform.LookAt(new Vector3(0,.5f,0));
        Shot(cam,Path.Combine(output,"sunset.png"));
        light.transform.rotation=Quaternion.Euler(66,35,0); light.color=new Color(.82f,.89f,1); light.intensity=.8f;
        glass.EnableKeyword("_EMISSION");
        glass.SetColor("_EmissionColor", new Color(.32f,.15f,.045f));
        road.SetFloat("_Glossiness",.72f); paving.SetFloat("_Glossiness",.63f); paving.color*=.82f;
        Shot(cam,Path.Combine(output,"wet.png"));
        Debug.Log("STREET_ART_PROOF_OK awning="+awning.width+" sign="+sign.width);
    }
}

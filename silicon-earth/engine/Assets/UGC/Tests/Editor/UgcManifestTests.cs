using System.IO;
using NUnit.Framework;
using SiliconEarth.Ugc;
using UnityEngine;

namespace SiliconEarth.Ugc.Tests
{
    /// <summary>引擎侧清单闸：与 CONTRACTS/ugc-package.schema.json v1 同一把尺。读仓库里的参考样例包。</summary>
    public class UgcManifestTests
    {
        static string SampleJson()
        {
            var p = Path.Combine(Application.dataPath, "..", "..", "ugc-samples", "ugc-tool-wrench-001", "package.json");
            Assert.IsTrue(File.Exists(p), "样例包不存在：" + p);
            return File.ReadAllText(p);
        }

        [Test]
        public void ReferenceSample_IsValid_AndAdoptable()
        {
            UgcManifest m;
            string err;
            Assert.IsTrue(UgcManifest.TryParse(SampleJson(), out m, out err), err);
            Assert.AreEqual("low-power-wrench-001", m.id);
            Assert.AreEqual("1.0.0", m.version);
            Assert.IsTrue(m.IsAdoptable, "沙箱通过且已审核 → 可采用");
            Assert.IsTrue(m.affects.cost < 0, "采用后维修成本应下降");
        }

        [Test]
        public void WrongApi_IsRejected()
        {
            UgcManifest m; string err;
            Assert.IsFalse(UgcManifest.TryParse(SampleJson().Replace("silicon-earth/world/ugc/1", "other/1"), out m, out err));
            StringAssert.Contains("api", err);
        }

        [Test]
        public void MissingId_IsRejected()
        {
            UgcManifest m; string err;
            Assert.IsFalse(UgcManifest.TryParse("{\"api\":\"silicon-earth/world/ugc/1\",\"version\":\"1.0.0\"}", out m, out err));
            StringAssert.Contains("id", err);
        }

        [Test]
        public void BadVersion_IsRejected()
        {
            UgcManifest m; string err;
            Assert.IsFalse(UgcManifest.TryParse(SampleJson().Replace("\"1.0.0\"", "\"v1\""), out m, out err));
            StringAssert.Contains("version", err);
        }

        [Test]
        public void PendingModeration_IsNotAdoptable()
        {
            UgcManifest m; string err;
            Assert.IsTrue(UgcManifest.TryParse(SampleJson().Replace("\"approved\"", "\"pending\""), out m, out err), err);
            Assert.IsFalse(m.IsAdoptable, "待审的包不可采用");
        }

        [Test]
        public void SandboxFailed_IsNotAdoptable()
        {
            UgcManifest m; string err;
            Assert.IsTrue(UgcManifest.TryParse(SampleJson().Replace("\"passed\": true", "\"passed\": false"), out m, out err), err);
            Assert.IsFalse(m.IsAdoptable, "沙箱未过的包不可采用");
        }

        [Test]
        public void EntryOutsideAssets_IsRejected()
        {
            UgcManifest m; string err;
            Assert.IsFalse(UgcManifest.TryParse(SampleJson().Replace("Assets/UGC", "../UGC"), out m, out err));
            StringAssert.Contains("entry", err);
        }
    }
}

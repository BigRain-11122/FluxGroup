using NUnit.Framework;
using SiliconEarth.Ugc;
using UnityEngine;

namespace SiliconEarth.Ugc.Tests
{
    /// <summary>地块判据的回归：每条断言都要能在"故意破坏"时变红（承 2026-12-04 群审教训）。</summary>
    public sealed class UgcPlotValidatorTests
    {
        static PolygonModuleCatalog Catalog()
        {
            return new PolygonModuleCatalog
            {
                schema = PolygonModuleCatalog.SchemaConst,
                modules = new[]
                {
                    new PolygonModule
                    {
                        id = "ad-test/small-prop", category = "prop",
                        size = new Vector3(2f, 2f, 2f), center = new Vector3(0f, 1f, 0f),
                        cellsX = 1, cellsZ = 1
                    },
                    new PolygonModule
                    {
                        id = "ad-test/wide-shop", category = "building",
                        size = new Vector3(8f, 6f, 4f), center = new Vector3(0f, 3f, 0f),
                        cellsX = 4, cellsZ = 2
                    }
                }
            };
        }

        static UgcPlot Plot(params UgcPlacement[] placements)
        {
            return new UgcPlot
            {
                id = "test/p-0001",
                tileMeters = 64,
                gridMeters = 2,
                edges = new UgcEdgeSet { n = "road", e = "road", s = "road", w = "road" },
                placements = placements
            };
        }

        [Test]
        public void LegalPlot_HasNoIssues()
        {
            var plot = Plot(new UgcPlacement
            {
                moduleId = "ad-test/small-prop", position = new Vector3(32f, 0f, 32f), yaw = 0
            });
            var issues = UgcPlotValidator.Validate(plot, Catalog());
            Assert.That(issues.Length, Is.EqualTo(0), issues.Length > 0 ? issues[0].ToString() : "");
        }

        [Test]
        public void NullCatalog_IsReported()
        {
            var issues = UgcPlotValidator.Validate(Plot(), null);
            Assert.That(System.Array.Exists(issues, i => i.code == "CATALOG_NULL"), Is.True);
        }

        [Test]
        public void IllegalEdge_IsReported()
        {
            var plot = Plot();
            plot.edges.n = "lava";
            var issues = UgcPlotValidator.Validate(plot, Catalog());
            Assert.That(System.Array.Exists(issues, i => i.code == "PLOT_EDGE_VALUE"), Is.True);
        }

        [Test]
        public void UnknownModule_IsReported()
        {
            var issues = UgcPlotValidator.Validate(
                Plot(new UgcPlacement { moduleId = "nope/nope", position = new Vector3(10f, 0f, 10f) }), Catalog());
            Assert.That(System.Array.Exists(issues, i => i.code == "MODULE_UNKNOWN"), Is.True);
        }

        [Test]
        public void OutOfBounds_IsReported()
        {
            var issues = UgcPlotValidator.Validate(
                Plot(new UgcPlacement { moduleId = "ad-test/small-prop", position = new Vector3(100f, 0f, 10f) }), Catalog());
            Assert.That(System.Array.Exists(issues, i => i.code == "OUT_OF_BOUNDS"), Is.True);
        }

        [Test]
        public void Overlap_IsReported()
        {
            var issues = UgcPlotValidator.Validate(Plot(
                new UgcPlacement { moduleId = "ad-test/wide-shop", position = new Vector3(32f, 0f, 32f) },
                new UgcPlacement { moduleId = "ad-test/small-prop", position = new Vector3(32f, 0f, 32f) }
            ), Catalog());
            Assert.That(System.Array.Exists(issues, i => i.code == "OVERLAP"), Is.True);
        }

        [Test]
        public void BadYaw_IsReported()
        {
            var issues = UgcPlotValidator.Validate(
                Plot(new UgcPlacement { moduleId = "ad-test/small-prop", position = new Vector3(32f, 0f, 32f), yaw = 45 }), Catalog());
            Assert.That(System.Array.Exists(issues, i => i.code == "YAW_NOT_QUARTER"), Is.True);
        }

        [Test]
        public void RotatedFootprint_SwapsWidthAndDepth()
        {
            var catalog = Catalog();
            var shop = catalog.Find("ad-test/wide-shop");
            var at0 = UgcPlotValidator.Footprint(shop, new UgcPlacement { yaw = 0 }, 2, 1f);
            var at90 = UgcPlotValidator.Footprint(shop, new UgcPlacement { yaw = 90 }, 2, 1f);
            Assert.That(at0.width, Is.EqualTo(8f).Within(0.01f));
            Assert.That(at0.height, Is.EqualTo(4f).Within(0.01f));
            Assert.That(at90.width, Is.EqualTo(4f).Within(0.01f));
            Assert.That(at90.height, Is.EqualTo(8f).Within(0.01f));
        }
    }
}

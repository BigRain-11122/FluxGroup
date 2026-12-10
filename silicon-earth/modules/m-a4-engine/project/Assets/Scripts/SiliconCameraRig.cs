// ============================================================================
// L4 ENGINE SEAT - CAMERA CONTRACT + MINIMAL LOGICAL RIG (2026-12-06, job 15 / W3)
// AUTHORITY: silicon-earth/CONTRACTS/art-world-v1.json (single source of truth)
//            D23: ortho13 and 48 m domain both pinned; 46.22 m view width < 48 m
//            domain is covered by PAN, not by changing the camera.
// STATUS:    constants + deterministic read-only snapshot / digest validation +
//            pure-math pan quantisation. NOT engine-compiled, NOT in a scene.
// VERSION:   subsidiaries/cph4/subsidiaries/cph4/docs/engine-reference/unity/VERSION.md is ABSENT on this machine.
//            Every engine/version-bound API below is NOT ASSESSED. No UnityEngine
//            or URP API is asserted to exist in 2022.3.62t17 or any other build.
//            SHA-256 availability in the pinned runtime is NOT ASSESSED; the pure
//            .NET path is statically verified outside the repository (see gate doc).
// SCOPE:     no .meta edits, no DECISIONS.md edits, no commit.
// ============================================================================

using System;

namespace Flux.Engine
{
    /// <summary>World point stored as integer millimetres (art-world-v1.json units.coordStorage).</summary>
    public struct MmPoint3
    {
        public int X;
        public int Y;
        public int Z;

        public MmPoint3(int x, int y, int z) { X = x; Y = y; Z = z; }
    }

    public enum PixelSnapMode
    {
        None,
        /// <summary>Pan quantised to whole screen pixels; the only authoritative mode.</summary>
        ScreenPixel
    }

    /// <summary>
    /// Authoritative camera and unit constants. These are TARGET values, not the current
    /// state of the A4 scene (ortho8 / identity rotation) or FluxStreet
    /// (pitch60 / yaw0 / ortho7.4). Both are off-baseline per PANEL-VERDICT 2026-12-05.
    /// </summary>
    public sealed class CameraContract
    {
        public const string AuthorityPath = "silicon-earth/CONTRACTS/art-world-v1.json";
        public const string ExpectedCameraDigest =
            "sha256:db601ffa9609f16031dbc9393c0bb3f3b8493ab8107e484e87063e7b4336053a";

        public const string Projection = "orthographic";
        public const float EulerPitchDeg = 55f;
        public const float EulerYawDeg = 25f;
        public const float EulerRollDeg = 0f;
        public const float OrthographicSizeM = 13f;
        public const float DistanceM = 44f;
        public const float Aspect = 16f / 9f;
        public const float ViewHeightM = 26f;
        public const float ViewWidthM = 46.2222f;
        public const float GroundDepthM = 31.7424f;
        public const string PositionRule = "eye = followPoint - forward * 44";

        public const int EngineUnitMeters = 1;
        public const int PixelsPerMeter = 96;
        public const int Ppu = 96;
        public const int PixelsPerBlock = 1152;
        public const int BlockMeters = 12;
        public const int DomainMeters = 48;
        public const int BlocksPerSide = 4;

        public const int TerrainCellMm = 500;
        public const int StructureSnapMm = 250;
        public const int AttachmentSnapMm = 125;
        public const int HeightSnapMm = 50;

        public static readonly int[] WorldRotationsDeg = { 0, 90, 180, 270 };

        public const bool YawFixed = true;
        public const bool ZoomFixed = true;
        public const bool PanEnabled = true;
        public const bool CameraYawIsProjectionOnly = true;
        public const PixelSnapMode PixelSnap = PixelSnapMode.ScreenPixel;

        public static readonly CameraContract Instance = new CameraContract();
        private CameraContract() { }
    }

    public enum CameraCheckCode
    {
        Ok,
        ProjectionMismatch,
        EulerMismatch,
        OrthoSizeMismatch,
        DistanceMismatch,
        DigestMismatch,
        PanIllegal,
        ZoomIllegal,
        PixelSnapIllegal,
        UnitsMismatch,
        VersionNotAssessed
    }

    public sealed class CameraCheck
    {
        public CameraCheckCode Code { get; private set; }
        public string Detail { get; private set; }

        public CameraCheck(CameraCheckCode code, string detail)
        {
            Code = code;
            Detail = detail ?? string.Empty;
        }
    }

    /// <summary>
    /// Immutable read-only snapshot of the camera block. No setter, no mutable arrays;
    /// the canonical JSON is assembled from pinned literals, not float formatting, so the
    /// SHA-256 is byte-identical to art_world_check.py's sha(camera block).
    /// </summary>
    public sealed class CameraSnapshot
    {
        public string Projection { get; private set; }
        public int PitchDeg { get; private set; }
        public int YawDeg { get; private set; }
        public int RollDeg { get; private set; }
        public float OrthographicSizeM { get; private set; }
        public float DistanceM { get; private set; }
        public int AspectLiteral { get; private set; } // pinned token count only; canonical text is explicit
        public float ViewHeightM { get; private set; }
        public float ViewWidthM { get; private set; }
        public float GroundDepthM { get; private set; }
        public bool YawFixed { get; private set; }
        public bool ZoomFixed { get; private set; }
        public bool PanEnabled { get; private set; }
        public bool ProjectionYawOnly { get; private set; }
        public PixelSnapMode PixelSnap { get; private set; }
        public int PixelsPerMeter { get; private set; }
        public int TileMeters { get; private set; }
        public int DomainMeters { get; private set; }

        private CameraSnapshot() { }

        public static CameraSnapshot FromContract()
        {
            return new CameraSnapshot
            {
                Projection = CameraContract.Projection,
                PitchDeg = (int)CameraContract.EulerPitchDeg,
                YawDeg = (int)CameraContract.EulerYawDeg,
                RollDeg = (int)CameraContract.EulerRollDeg,
                OrthographicSizeM = CameraContract.OrthographicSizeM,
                DistanceM = CameraContract.DistanceM,
                AspectLiteral = 1,
                ViewHeightM = CameraContract.ViewHeightM,
                ViewWidthM = CameraContract.ViewWidthM,
                GroundDepthM = CameraContract.GroundDepthM,
                YawFixed = CameraContract.YawFixed,
                ZoomFixed = CameraContract.ZoomFixed,
                PanEnabled = CameraContract.PanEnabled,
                ProjectionYawOnly = CameraContract.CameraYawIsProjectionOnly,
                PixelSnap = CameraContract.PixelSnap,
                PixelsPerMeter = CameraContract.PixelsPerMeter,
                TileMeters = CameraContract.BlockMeters,
                DomainMeters = CameraContract.DomainMeters
            };
        }

        /// <summary>sorted keys, compact separators, ensure_ascii=False; pinned numeric literals.</summary>
        public string CanonicalCameraJson()
        {
            const string footprintNote =
                "26 / sin(55\u00b0)\u3002\u5c4f\u5e55\u4e0a 26m \u9ad8 \u2260 \u5730\u9762 26m \u6df1";
            const string snapNote =
                "\u5e73\u79fb\u91cf\u5316\u5230\u6574\u6570\u5c4f\u5e55\u50cf\u7d20\uff0c\u9632\u659c\u683c\u722c\u884c";

            return CanonicalJson.Object(
                CanonicalJson.Member("aspect", "1.7777777777777777"),
                CanonicalJson.Member("distanceM", "44"),
                CanonicalJson.Member("eulerDeg", CanonicalJson.Object(
                    CanonicalJson.Member("x", "55"),
                    CanonicalJson.Member("y", "25"),
                    CanonicalJson.Member("z", "0"))),
                CanonicalJson.Member("follow", CanonicalJson.Object(
                    CanonicalJson.Member("pan", CanonicalJson.Bool(PanEnabled)),
                    CanonicalJson.Member("yawFixed", CanonicalJson.Bool(YawFixed)),
                    CanonicalJson.Member("zoomFixed", CanonicalJson.Bool(ZoomFixed)))),
                CanonicalJson.Member("groundFootprintM", CanonicalJson.Object(
                    CanonicalJson.Member("depth", "31.7424"),
                    CanonicalJson.Member("note", CanonicalJson.Quote(footprintNote)),
                    CanonicalJson.Member("width", "46.2222"))),
                CanonicalJson.Member("orthographicSize", "13"),
                CanonicalJson.Member("pixelSnap", CanonicalJson.Object(
                    CanonicalJson.Member("mode", CanonicalJson.Quote("screenPixel")),
                    CanonicalJson.Member("note", CanonicalJson.Quote(snapNote)))),
                CanonicalJson.Member("positionRule", CanonicalJson.Quote(CameraContract.PositionRule)),
                CanonicalJson.Member("projection", CanonicalJson.Quote(Projection)),
                CanonicalJson.Member("projectionYawOnly", CanonicalJson.Bool(ProjectionYawOnly)),
                CanonicalJson.Member("viewM", CanonicalJson.Object(
                    CanonicalJson.Member("height", "26"),
                    CanonicalJson.Member("width", "46.2222"))));
        }

        public bool TryComputeDigest(out string digest, out string error)
        {
            return Sha256Hex.TryHashUtf8(CanonicalCameraJson(), out digest, out error);
        }

        /// <summary>Compare a snapshot against the contract constants. Empty array = intact.</summary>
        public CameraCheck[] ValidateAgainstContract()
        {
            var checks = new System.Collections.Generic.List<CameraCheck>();
            if (!string.Equals(Projection, CameraContract.Projection, StringComparison.Ordinal))
                checks.Add(new CameraCheck(CameraCheckCode.ProjectionMismatch, "projection=" + Projection));
            if (PitchDeg != (int)CameraContract.EulerPitchDeg || YawDeg != (int)CameraContract.EulerYawDeg ||
                RollDeg != (int)CameraContract.EulerRollDeg)
                checks.Add(new CameraCheck(CameraCheckCode.EulerMismatch,
                    "euler=" + PitchDeg + "/" + YawDeg + "/" + RollDeg));
            if (Math.Abs(OrthographicSizeM - CameraContract.OrthographicSizeM) > 1e-6f)
                checks.Add(new CameraCheck(CameraCheckCode.OrthoSizeMismatch, "ortho=" + OrthographicSizeM));
            if (Math.Abs(DistanceM - CameraContract.DistanceM) > 1e-6f)
                checks.Add(new CameraCheck(CameraCheckCode.DistanceMismatch, "distance=" + DistanceM));
            if (!YawFixed || !ZoomFixed || !ProjectionYawOnly)
                checks.Add(new CameraCheck(CameraCheckCode.PanIllegal, "yaw/zoom/projectionYaw flags drifted"));
            if (!PanEnabled)
                checks.Add(new CameraCheck(CameraCheckCode.PanIllegal, "pan disabled"));
            if (PixelSnap != PixelSnapMode.ScreenPixel)
                checks.Add(new CameraCheck(CameraCheckCode.PixelSnapIllegal, "pixelSnap=" + PixelSnap));
            string digest;
            string error;
            if (!TryComputeDigest(out digest, out error) ||
                !string.Equals(digest, CameraContract.ExpectedCameraDigest, StringComparison.Ordinal))
                checks.Add(new CameraCheck(CameraCheckCode.DigestMismatch, error ?? digest));
            // Engine binding and SHA-256 runtime availability are NOT ASSESSED here;
            // they are reported in W3-ENGINE-GATE.md, not smuggled into a PASS.
            return checks.ToArray();
        }
    }

    /// <summary>
    /// Rig intent + pure-math implementation. No UnityEngine.Camera reference is bound:
    /// the engine binding is a later, version-gated step and is NOT ASSESSED.
    /// </summary>
    public interface ICameraRig
    {
        CameraContract Contract { get; }
        MmPoint3 FollowPointMm { get; }

        /// <summary>Apply fixed camera values to the logical snapshot; reject on any drift.</summary>
        bool ApplyFixedCamera(MmPoint3 followPointMm);

        /// <summary>Pan-only. Rotate and zoom are refused by contract flags, not clamped.</summary>
        bool Pan(MmPoint3 deltaMm);

        /// <summary>
        /// Project the candidate offset to screen pixels, round to whole pixels,
        /// then invert the orthographic projection back to integer millimetres.
        /// Engine-equivalence of this basis convention is NOT ASSESSED.
        /// </summary>
        MmPoint3 SnapPanToScreenPixel(MmPoint3 candidateMm, int screenWidthPx, int screenHeightPx);

        /// <summary>Return all current violations; empty array means fixed camera intact.</summary>
        CameraCheck[] Validate();

        /// <summary>Canonical-serialise the camera block, then SHA-256 it.</summary>
        bool TryGetCameraDigest(out string digest);
    }

    /// <summary>Engine-independent rig: safe to exercise in a pure .NET harness.</summary>
    public sealed class PinnedCameraRig : ICameraRig
    {
        public const string EngineBindingStatus =
            "NOT ASSESSED: no UnityEngine.Camera binding; subsidiaries/cph4/subsidiaries/cph4/docs/engine-reference/unity/VERSION.md absent";

        private readonly CameraSnapshot snapshot;
        private MmPoint3 followPointMm;
        private CameraCheck[] lastChecks = new CameraCheck[0];

        public PinnedCameraRig() : this(CameraSnapshot.FromContract()) { }

        public PinnedCameraRig(CameraSnapshot snapshot)
        {
            this.snapshot = snapshot ?? CameraSnapshot.FromContract();
        }

        public CameraContract Contract { get { return CameraContract.Instance; } }
        public MmPoint3 FollowPointMm { get { return followPointMm; } }
        public CameraSnapshot Snapshot { get { return snapshot; } }
        public CameraCheck[] LastChecks { get { return (CameraCheck[])lastChecks.Clone(); } }

        public bool ApplyFixedCamera(MmPoint3 followPointMm)
        {
            lastChecks = snapshot.ValidateAgainstContract();
            if (lastChecks.Length > 0) return false;
            this.followPointMm = followPointMm;
            return true;
        }

        public bool Pan(MmPoint3 deltaMm)
        {
            if (!snapshot.PanEnabled || !CameraContract.PanEnabled)
            {
                lastChecks = new[] { new CameraCheck(CameraCheckCode.PanIllegal, "pan disabled by contract") };
                return false;
            }
            // Yaw and zoom are fixed; the interface deliberately exposes no method to change them.
            MmPoint3 snapped = SnapPanToScreenPixel(deltaMm, PreviewWidthPx, PreviewHeightPx);
            followPointMm = new MmPoint3(
                followPointMm.X + snapped.X,
                followPointMm.Y + snapped.Y,
                followPointMm.Z + snapped.Z);
            lastChecks = new CameraCheck[0];
            return true;
        }

        // Pan uses the pinned 16:9 preview viewport. Other screen sizes are supported
        // through the explicit SnapPanToScreenPixel overload.
        private const int PreviewWidthPx = 1920;
        private const int PreviewHeightPx = 1080;

        public MmPoint3 SnapPanToScreenPixel(MmPoint3 candidateMm, int widthPx, int heightPx)
        {
            if (widthPx <= 0 || heightPx <= 0) return candidateMm;
            double pitch = CameraContract.EulerPitchDeg * Math.PI / 180.0;
            double yaw = CameraContract.EulerYawDeg * Math.PI / 180.0;
            double sp = Math.Sin(pitch), cp = Math.Cos(pitch);
            double sy = Math.Sin(yaw), cy = Math.Cos(yaw);
            // right = (cy, 0, -sy); up = forward x right = (sy*sp, cp, cy*sp).
            double rx = cy, rz = -sy;
            double ux = sy * sp, uz = cy * sp;
            double sx = candidateMm.X * rx + candidateMm.Z * rz;
            double syScreen = candidateMm.X * ux + candidateMm.Z * uz;
            double mmPerPixel = CameraContract.ViewHeightM * 1000.0 / heightPx;
            double px = Math.Round(sx / mmPerPixel, MidpointRounding.AwayFromZero);
            double py = Math.Round(syScreen / mmPerPixel, MidpointRounding.AwayFromZero);
            double sxMm = px * mmPerPixel;
            double syMm = py * mmPerPixel;
            double det = rx * uz - rz * ux; // = sin(pitch) > 0 for the pinned camera
            if (Math.Abs(det) < 1e-9) return candidateMm;
            double dx = (sxMm * uz - rz * syMm) / det;
            double dz = (rx * syMm - sxMm * ux) / det;
            return new MmPoint3(
                (int)Math.Round(dx, MidpointRounding.AwayFromZero),
                candidateMm.Y,
                (int)Math.Round(dz, MidpointRounding.AwayFromZero));
        }

        public CameraCheck[] Validate()
        {
            return snapshot.ValidateAgainstContract();
        }

        public bool TryGetCameraDigest(out string digest)
        {
            string error;
            return snapshot.TryComputeDigest(out digest, out error);
        }
    }

    public static class CameraDigestRules
    {
        /// <summary>
        /// Recompute from the pinned camera block with the exact canonical order used by
        /// art_world_check.py; byte-for-byte comparison, no normalisation of the expected value.
        /// </summary>
        public static bool TryComputeExpectedDigest(out string digest, out string error)
        {
            return CameraSnapshot.FromContract().TryComputeDigest(out digest, out error);
        }

        public static bool MatchesExpected(string digest)
        {
            return string.Equals(digest, CameraContract.ExpectedCameraDigest, StringComparison.Ordinal);
        }

        /// <summary>Recompute-and-compare in one step; fails closed if hashing is unavailable.</summary>
        public static bool VerifyPinnedCamera(out string digest, out CameraCheck[] checks)
        {
            string error;
            checks = new CameraCheck[0];
            if (!TryComputeExpectedDigest(out digest, out error))
            {
                checks = new[] { new CameraCheck(CameraCheckCode.VersionNotAssessed, error) };
                return false;
            }
            if (!MatchesExpected(digest))
            {
                checks = new[] { new CameraCheck(CameraCheckCode.DigestMismatch, digest) };
                return false;
            }
            return true;
        }
    }
}

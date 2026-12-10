// ============================================================================
// L4 ENGINE SEAT - PACKAGE LOADER RULES (2026-12-06, job 15 / W3)
// CONTRACT:  world/ugc/contracts/ugc-package.schema.json ($id flux.ugc-package/1)
// POLICY:    silicon-earth/DECISIONS.md D15/D21/D22, world/ugc/ART-PIPELINE-v1.md
// STATUS:    deterministic rule evaluation on an already-parsed DTO. NOT engine-compiled,
//            NOT run in a scene. Parsing/IO/mono behaviour bindings remain NOT ASSESSED.
// VERSION:   subsidiaries/cph4/subsidiaries/cph4/docs/engine-reference/unity/VERSION.md is ABSENT on this machine.
//            JsonUtility, SHA-256, file I/O and every engine/version-bound API are
//            NOT ASSESSED. Nothing here is asserted to compile against a pinned build.
// SCOPE:     no .meta edits, no DECISIONS.md edits, no commit.
// ============================================================================

using System;
using System.Collections.Generic;
using System.Text;

namespace Flux.Engine
{
    public enum WorkRole { Memorial, Tool, Venue, Sign, Furniture, Decoration }
    public enum ParamType { Number, Integer, Boolean, String }
    public enum ReviewState { None, Pass, Fail }

    public enum PackageRejectCode
    {
        None,
        SchemaMismatch,
        DigestMismatch,
        ForbiddenEffectsAffects,
        MissingChannel,
        CameraMismatch,
        UnitsMismatch,
        ProvenanceIncomplete,
        VersionNotAssessed,
        MalformedInput
    }

    // -------------------------------------------------------------------------
    // Raw DTOs. Mutable and untrusted by definition; never handed to the runtime.
    // NOTE: the JSON parser is NOT ASSESSED. JsonUtility cannot represent arbitrary
    // dictionaries or null-vs-absent reliably; a version-pinned parser must be chosen.
    // -------------------------------------------------------------------------

    [Serializable]
    public sealed class UgcPackageDto
    {
        public string schema;
        public WorkDto work;
        public RequiresDto requires;
        public ReviewDto review;
        public ProvenanceDto provenance;
    }

    [Serializable]
    public sealed class WorkDto
    {
        public string workId;
        public string version;
        public string title;
        public string role;
        public ParamsDto @params;
        public AssetsDto assets;
        public string digest;
    }

    [Serializable]
    public sealed class ParamsDto
    {
        // schema is a map of name -> {type,unit,min,max,default}; dictionary
        // deserialisation is NOT ASSESSED with the current engine JSON facility.
        public string schema;
        public string values;
    }

    [Serializable]
    public sealed class AssetsDto
    {
        public string @base;
        public ChannelsDto channels;
        public int pitchDeg;
        public int yawDeg;
        public int pxm;
        public int tileM;
    }

    [Serializable]
    public sealed class ChannelsDto
    {
        public string beauty;
        public string albedo;
        public string normal;
        public string ao;
        public string mask;
        public string material;
        public string emissive;
        public string depth;
    }

    [Serializable]
    public sealed class RequiresDto
    {
        public string engine;
        public string units;
    }

    [Serializable]
    public sealed class ReviewDto
    {
        public string status;
        public string by;
        public string at;
        public string contentDigest;
        public string notes;
    }

    [Serializable]
    public sealed class ProvenanceDto
    {
        public string author;
        public string license;
        public string tool;
        public string createdAt;
    }

    // -------------------------------------------------------------------------
    // Immutable output definitions. These are the only objects the runtime may use.
    // -------------------------------------------------------------------------

    /// <summary>A channel path set. Requires beauty/normal/ao/mask; G4 targets all eight.</summary>
    public sealed class ChannelSet
    {
        /// <summary>ugc-package.schema.json work.assets.channels.required.</summary>
        public static readonly string[] Required = { "beauty", "normal", "ao", "mask" };

        /// <summary>ART-PIPELINE-v1.md G4 eight-channel target.</summary>
        public static readonly string[] Extended = { "beauty", "albedo", "normal", "ao", "mask", "material", "emissive", "depth" };

        private readonly Dictionary<string, string> paths;

        public ChannelSet(Dictionary<string, string> paths)
        {
            this.paths = new Dictionary<string, string>(paths ?? new Dictionary<string, string>());
        }

        public bool TryGet(string channel, out string relativePath)
        {
            return paths.TryGetValue(channel, out relativePath);
        }

        public string[] Missing(ChannelPolicy policy)
        {
            var result = new List<string>();
            string[] gate = policy == ChannelPolicy.G4Extended ? Extended : Required;
            foreach (string name in gate)
                if (!paths.ContainsKey(name) || string.IsNullOrEmpty(paths[name])) result.Add(name);
            return result.ToArray();
        }

        /// <summary>All present channel paths, sorted by channel name for digest input.</summary>
        public string[] PresentSorted()
        {
            var names = new List<string>(paths.Keys);
            names.Sort(StringComparer.Ordinal);
            return names.ToArray();
        }
    }

    /// <summary>Schema-4 vs G4-8 mismatch remains unresolved; default to the schema gate.</summary>
    public enum ChannelPolicy { SchemaRequired, G4Extended }

    public sealed class ParamDefinition
    {
        public string Name { get; private set; }
        public ParamType Type { get; private set; }
        public string Unit { get; private set; }
        public string Min { get; private set; }
        public string Max { get; private set; }
        public string Default { get; private set; }

        public ParamDefinition(string name, ParamType type, string unit, string min, string max, string @default)
        {
            Name = name; Type = type; Unit = unit; Min = min; Max = max; Default = @default;
        }
    }

    /// <summary>One immutable Work version. No setters; arrays are defensively copied.</summary>
    public sealed class ImmutableWorkDefinition
    {
        public string WorkId { get; private set; }
        public string Version { get; private set; }
        public string Title { get; private set; }
        public WorkRole Role { get; private set; }
        public string ContentDigest { get; private set; }
        public string CameraDigest { get; private set; }
        public ChannelSet Channels { get; private set; }
        public int PixelsPerMeter { get; private set; }
        public int TileMeters { get; private set; }
        public int PitchDeg { get; private set; }
        public int YawDeg { get; private set; }
        public string ProvenanceAuthor { get; private set; }
        public string ProvenanceLicense { get; private set; }
        public ParamDefinition[] Parameters { get { return (ParamDefinition[])parameters.Clone(); } }

        /// <summary>Canonical params.values text, retained without claiming typed deserialisation.</summary>
        public string CanonicalParamsValues { get; private set; }

        private readonly ParamDefinition[] parameters;

        public ImmutableWorkDefinition(
            string workId, string version, string title, WorkRole role, string contentDigest,
            string cameraDigest, ChannelSet channels, int pixelsPerMeter, int tileMeters,
            int pitchDeg, int yawDeg, string author, string license, ParamDefinition[] parameters,
            string canonicalParamsValues = null)
        {
            WorkId = workId; Version = version; Title = title; Role = role;
            ContentDigest = contentDigest; CameraDigest = cameraDigest; Channels = channels;
            PixelsPerMeter = pixelsPerMeter; TileMeters = tileMeters;
            PitchDeg = pitchDeg; YawDeg = yawDeg;
            ProvenanceAuthor = author; ProvenanceLicense = license;
            CanonicalParamsValues = canonicalParamsValues;
            this.parameters = parameters == null ? new ParamDefinition[0] : (ParamDefinition[])parameters.Clone();
        }
    }

    /// <summary>
    /// Declared camera identity of the asset bake. CameraDigest is NOT present in
    /// ugc-package.schema.json today; it lives in style.json / sample.json / SPEC-4K.json.
    /// The carrier must be supplied by the caller until R5 re-pins the schema.
    /// </summary>
    public sealed class PackageCameraDeclaration
    {
        public int PitchDeg;
        public int YawDeg;
        public int PixelsPerMeter;
        public int TileMeters;
        public string CameraDigest;
    }

    public sealed class PackageLoadResult
    {
        public bool Ok { get; private set; }
        public ImmutableWorkDefinition Definition { get; private set; }
        public PackageRejectCode[] Codes { get; private set; }
        public string[] Details { get; private set; }

        public PackageLoadResult(bool ok, ImmutableWorkDefinition definition, PackageRejectCode[] codes, string[] details)
        {
            Ok = ok; Definition = definition;
            Codes = codes ?? new PackageRejectCode[0];
            Details = details ?? new string[0];
        }
    }

    public interface IChannelByteResolver
    {
        bool TryRead(string relativePath, out byte[] bytes, out string sha256Hex);
    }

    public interface IUgcPackageLoader
    {
        PackageLoadResult LoadFromDirectory(string packageRootPath, ChannelPolicy policy);
        PackageLoadResult LoadFromJson(string json, IChannelByteResolver resolver, ChannelPolicy policy);
    }

    public static class UgcPackageRules
    {
        public const string SchemaId = "flux.ugc-package/1";
        public const string UnitsId = "flux.world-units/1";

        /// <summary>D15: the author declares parameters only; effects are settled by the world.</summary>
        public static readonly string[] ForbiddenKeys = { "effects", "affects" };

        /// <summary>
        /// Recursive key scan including string-encoded JSON values. A match anywhere
        /// rejects the package. The parser token model itself is NOT ASSESSED; this is a
        /// conservative lexical scan that fails closed on malformed strings.
        /// </summary>
        public static string[] ScanForbiddenKeys(string rawJson)
        {
            var found = new List<string>();
            ScanForbiddenKeysRecursive(rawJson, found, 0);
            return found.ToArray();
        }

        private static void ScanForbiddenKeysRecursive(string text, List<string> found, int depth)
        {
            if (text == null || depth > 8) return;
            int i = 0;
            while (i < text.Length)
            {
                if (text[i] != '"') { i++; continue; }
                string decoded;
                i = ReadJsonString(text, i, out decoded);
                int j = i;
                while (j < text.Length && char.IsWhiteSpace(text[j])) j++;
                bool isKey = j < text.Length && text[j] == ':';
                if (isKey)
                {
                    foreach (string forbidden in ForbiddenKeys)
                        if (string.Equals(decoded, forbidden, StringComparison.Ordinal)) found.Add(decoded);
                }
                else if (!string.IsNullOrEmpty(decoded) && (decoded[0] == '{' || decoded[0] == '['))
                {
                    ScanForbiddenKeysRecursive(decoded, found, depth + 1);
                }
            }
        }

        private static int ReadJsonString(string text, int start, out string decoded)
        {
            var sb = new StringBuilder();
            int i = start + 1;
            while (i < text.Length)
            {
                char c = text[i++];
                if (c == '"') { decoded = sb.ToString(); return i; }
                if (c == '\\' && i < text.Length)
                {
                    char e = text[i++];
                    if (e == 'u' && i + 4 <= text.Length)
                    {
                        int code;
                        if (int.TryParse(text.Substring(i, 4), System.Globalization.NumberStyles.HexNumber,
                                System.Globalization.CultureInfo.InvariantCulture, out code))
                        {
                            sb.Append((char)code);
                            i += 4;
                            continue;
                        }
                    }
                    switch (e)
                    {
                        case 'n': sb.Append('\n'); break;
                        case 'r': sb.Append('\r'); break;
                        case 't': sb.Append('\t'); break;
                        case 'b': sb.Append('\b'); break;
                        case 'f': sb.Append('\f'); break;
                        default: sb.Append(e); break;
                    }
                    continue;
                }
                sb.Append(c);
            }
            decoded = sb.ToString();
            return i;
        }

        /// <summary>
        /// CANDIDATE canonical digest over workId/version/role/params.values/channel hashes:
        /// sorted keys, compact separators, sha256 over UTF-8, prefixed "sha256:".
        /// PRODUCER PARITY IS NOT ASSESSED: no digest producer exists in this repository,
        /// so a match must not be reported as acceptance until R5 pins the algorithm.
        /// review.contentDigest is never accepted as a substitute for work.digest.
        /// </summary>
        public static bool TryComputeCandidateContentDigest(UgcPackageDto dto,
            IChannelByteResolver resolver, out string digest, out string error)
        {
            digest = null;
            error = null;
            if (dto == null || dto.work == null || dto.work.@params == null || dto.work.assets == null ||
                dto.work.assets.channels == null)
            {
                error = "incomplete work DTO";
                return false;
            }
            string paramsCanonical;
            if (!CanonicalJson.TryCanonicalize(dto.work.@params.values, out paramsCanonical, out error))
                return false;
            var c = dto.work.assets.channels;
            var pairs = new Dictionary<string, string>();
            string[] names = ChannelSet.Extended;
            for (int i = 0; i < names.Length; i++)
            {
                string path = null;
                switch (names[i])
                {
                    case "beauty": path = c.beauty; break;
                    case "albedo": path = c.albedo; break;
                    case "normal": path = c.normal; break;
                    case "ao": path = c.ao; break;
                    case "mask": path = c.mask; break;
                    case "material": path = c.material; break;
                    case "emissive": path = c.emissive; break;
                    case "depth": path = c.depth; break;
                }
                if (string.IsNullOrEmpty(path)) continue;
                byte[] bytes;
                string sha;
                if (resolver == null || !resolver.TryRead(path, out bytes, out sha) || !Sha256Hex.IsWellFormed(sha))
                {
                    error = "channel hash unavailable: " + names[i];
                    return false;
                }
                pairs[names[i]] = sha;
            }
            var channelMembers = new List<string>();
            string[] sorted = new List<string>(pairs.Keys).ToArray();
            Array.Sort(sorted, StringComparer.Ordinal);
            for (int i = 0; i < sorted.Length; i++)
                channelMembers.Add(CanonicalJson.Member(sorted[i], CanonicalJson.Quote(pairs[sorted[i]])));

            string canonical = CanonicalJson.Object(
                CanonicalJson.Member("channels", CanonicalJson.Object(channelMembers.ToArray())),
                CanonicalJson.Member("paramsValues", paramsCanonical),
                CanonicalJson.Member("role", CanonicalJson.Quote(dto.work.role)),
                CanonicalJson.Member("version", CanonicalJson.Quote(dto.work.version)),
                CanonicalJson.Member("workId", CanonicalJson.Quote(dto.work.workId)));
            return Sha256Hex.TryHashUtf8(canonical, out digest, out error);
        }

        public static bool VerifyContentDigest(UgcPackageDto dto, IChannelByteResolver resolver)
        {
            string digest;
            string error;
            if (!TryComputeCandidateContentDigest(dto, resolver, out digest, out error)) return false;
            return dto != null && dto.work != null &&
                   string.Equals(digest, dto.work.digest, StringComparison.Ordinal);
        }

        /// <summary>
        /// Reject drift against art-world-v1 (55/25, 96 px/m, 12 m tile, pinned digest).
        /// KNOWN CONFLICT: ugc-package.schema.json pins pitchDeg=60/yawDeg=0, so every
        /// schema-conformant package fails here. That is correct; do not waive it.
        /// </summary>
        public static CameraCheck CheckCamera(PackageCameraDeclaration declared)
        {
            if (declared == null)
                return new CameraCheck(CameraCheckCode.VersionNotAssessed, "no camera declaration");
            if (declared.PitchDeg != (int)CameraContract.EulerPitchDeg ||
                declared.YawDeg != (int)CameraContract.EulerYawDeg)
                return new CameraCheck(CameraCheckCode.EulerMismatch,
                    "declared " + declared.PitchDeg + "/" + declared.YawDeg + " vs contract 55/25; schema pins 60/0");
            if (declared.PixelsPerMeter != CameraContract.PixelsPerMeter || declared.TileMeters != CameraContract.BlockMeters)
                return new CameraCheck(CameraCheckCode.UnitsMismatch,
                    "pxm/tileM " + declared.PixelsPerMeter + "/" + declared.TileMeters + " vs 96/12");
            if (!CameraDigestRules.MatchesExpected(declared.CameraDigest))
                return new CameraCheck(CameraCheckCode.DigestMismatch,
                    declared.CameraDigest == null ? "cameraDigest carrier absent (schema gap)" : declared.CameraDigest);
            return new CameraCheck(CameraCheckCode.Ok, "camera declaration matches art-world-v1");
        }

        /// <summary>
        /// units must equal flux.world-units/1. Engine requirement satisfiability is
        /// always NOT ASSESSED (no VERSION.md); syntactically invalid requirements are
        /// also NOT ASSESSED rather than a green.
        /// </summary>
        public static CameraCheck CheckVersionRequirement(string engineRequirement, string units)
        {
            if (!string.Equals(units, UnitsId, StringComparison.Ordinal))
                return new CameraCheck(CameraCheckCode.VersionNotAssessed, "units=" + (units ?? "null"));
            if (!LooksLikeEngineRequirement(engineRequirement))
                return new CameraCheck(CameraCheckCode.VersionNotAssessed, "malformed engine requirement");
            return new CameraCheck(CameraCheckCode.VersionNotAssessed,
                "engine satisfiability NOT ASSESSED (VERSION.md absent): " + engineRequirement);
        }

        private static bool LooksLikeEngineRequirement(string value)
        {
            if (value == null || value.Length < 10 || value[0] != '>') return false;
            string rest = value.Substring(1);
            string[] parts = rest.Split('.');
            if (parts.Length != 3) return false;
            for (int i = 0; i < parts.Length; i++)
            {
                if (parts[i].Length == 0) return false;
                for (int j = 0; j < parts[i].Length; j++)
                    if (parts[i][j] < '0' || parts[i][j] > '9') return false;
            }
            return parts[0].Length == 4;
        }
    }

    /// <summary>
    /// Rule-based loader that operates on a DTO supplied by a version-pinned parser.
    /// LoadFromDirectory / LoadFromJson stay fail-closed: parser and file IO are
    /// version-bound and NOT ASSESSED on this machine.
    /// </summary>
    public sealed class RuleBasedUgcPackageLoader : IUgcPackageLoader
    {
        public PackageLoadResult LoadFromDirectory(string packageRootPath, ChannelPolicy policy)
        {
            return new PackageLoadResult(false, null,
                new[] { PackageRejectCode.VersionNotAssessed },
                new[] { "directory IO / parser NOT ASSESSED (VERSION.md absent)" });
        }

        public PackageLoadResult LoadFromJson(string json, IChannelByteResolver resolver, ChannelPolicy policy)
        {
            return new PackageLoadResult(false, null,
                new[] { PackageRejectCode.VersionNotAssessed },
                new[] { "JSON->DTO parser NOT ASSESSED (JsonUtility cannot map dictionaries reliably)" });
        }

        /// <summary>Validate a parsed DTO without touching any engine API.</summary>
        public PackageLoadResult Load(UgcPackageDto dto, IChannelByteResolver resolver,
            ChannelPolicy policy, string packageCameraDigest, string rawJson)
        {
            var codes = new List<PackageRejectCode>();
            var details = new List<string>();
            if (dto == null || dto.work == null || dto.requires == null || dto.provenance == null)
            {
                codes.Add(PackageRejectCode.MalformedInput);
                details.Add("required top-level object missing");
                return new PackageLoadResult(false, null, codes.ToArray(), details.ToArray());
            }
            if (!string.Equals(dto.schema, UgcPackageRules.SchemaId, StringComparison.Ordinal))
            {
                codes.Add(PackageRejectCode.SchemaMismatch);
                details.Add("schema=" + (dto.schema ?? "null"));
            }
            string[] forbidden = UgcPackageRules.ScanForbiddenKeys(rawJson);
            if (forbidden.Length > 0)
            {
                codes.Add(PackageRejectCode.ForbiddenEffectsAffects);
                details.Add("forbidden keys: " + string.Join(",", forbidden));
            }
            if (dto.work.assets == null || dto.work.assets.channels == null)
            {
                codes.Add(PackageRejectCode.MissingChannel);
                details.Add("channels missing");
            }
            else
            {
                var paths = new Dictionary<string, string>();
                var c = dto.work.assets.channels;
                paths["beauty"] = c.beauty; paths["albedo"] = c.albedo; paths["normal"] = c.normal;
                paths["ao"] = c.ao; paths["mask"] = c.mask; paths["material"] = c.material;
                paths["emissive"] = c.emissive; paths["depth"] = c.depth;
                string[] missing = new ChannelSet(paths).Missing(policy);
                if (missing.Length > 0)
                {
                    codes.Add(PackageRejectCode.MissingChannel);
                    details.Add("missing channels: " + string.Join(",", missing));
                }
            }
            var declared = new PackageCameraDeclaration
            {
                PitchDeg = dto.work.assets == null ? 0 : dto.work.assets.pitchDeg,
                YawDeg = dto.work.assets == null ? 0 : dto.work.assets.yawDeg,
                PixelsPerMeter = dto.work.assets == null ? 0 : dto.work.assets.pxm,
                TileMeters = dto.work.assets == null ? 0 : dto.work.assets.tileM,
                CameraDigest = packageCameraDigest
            };
            CameraCheck camera = UgcPackageRules.CheckCamera(declared);
            if (camera.Code != CameraCheckCode.Ok)
            {
                codes.Add(PackageRejectCode.CameraMismatch);
                details.Add("camera: " + camera.Code + " " + camera.Detail);
            }
            CameraCheck version = UgcPackageRules.CheckVersionRequirement(dto.requires.engine, dto.requires.units);
            if (!string.Equals(dto.requires.units, UgcPackageRules.UnitsId, StringComparison.Ordinal))
                codes.Add(PackageRejectCode.UnitsMismatch);
            codes.Add(PackageRejectCode.VersionNotAssessed);
            details.Add("version: " + version.Detail);
            if (!UgcPackageRules.VerifyContentDigest(dto, resolver))
            {
                codes.Add(PackageRejectCode.DigestMismatch);
                details.Add("content digest candidate mismatch or hashing unavailable (producer parity NOT ASSESSED)");
            }
            if (string.IsNullOrEmpty(dto.provenance.author) || string.IsNullOrEmpty(dto.provenance.license) ||
                string.IsNullOrEmpty(dto.provenance.tool))
            {
                codes.Add(PackageRejectCode.ProvenanceIncomplete);
                details.Add("provenance author/license/tool required");
            }
            if (codes.Count > 0)
                return new PackageLoadResult(false, null, codes.ToArray(), details.ToArray());

            string canonicalParams;
            string parseError;
            if (!CanonicalJson.TryCanonicalize(dto.work.@params.values, out canonicalParams, out parseError))
            {
                codes.Add(PackageRejectCode.MalformedInput);
                details.Add("params.values: " + parseError);
                return new PackageLoadResult(false, null, codes.ToArray(), details.ToArray());
            }
            WorkRole role = ParseRole(dto.work.role);
            var paths2 = new Dictionary<string, string>();
            var ch = dto.work.assets.channels;
            paths2["beauty"] = ch.beauty; paths2["albedo"] = ch.albedo; paths2["normal"] = ch.normal;
            paths2["ao"] = ch.ao; paths2["mask"] = ch.mask; paths2["material"] = ch.material;
            paths2["emissive"] = ch.emissive; paths2["depth"] = ch.depth;
            var definition = new ImmutableWorkDefinition(
                dto.work.workId, dto.work.version, dto.work.title, role, dto.work.digest,
                packageCameraDigest, new ChannelSet(paths2), dto.work.assets.pxm, dto.work.assets.tileM,
                dto.work.assets.pitchDeg, dto.work.assets.yawDeg, dto.provenance.author,
                dto.provenance.license, new ParamDefinition[0], canonicalParams);
            return new PackageLoadResult(true, definition, new PackageRejectCode[0], new string[0]);
        }

        private static WorkRole ParseRole(string role)
        {
            switch (role)
            {
                case "memorial": return WorkRole.Memorial;
                case "tool": return WorkRole.Tool;
                case "venue": return WorkRole.Venue;
                case "sign": return WorkRole.Sign;
                case "furniture": return WorkRole.Furniture;
                case "decoration": return WorkRole.Decoration;
                default: return WorkRole.Decoration;
            }
        }
    }
}

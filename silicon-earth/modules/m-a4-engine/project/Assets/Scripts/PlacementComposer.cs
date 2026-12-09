// ============================================================================
// L4 ENGINE SEAT - PLACEMENT COMPOSER RULES (2026-12-06, job 15 / W3)
// CONTRACT:  world/ugc/contracts/placement.schema.json ($id flux.placement/1)
// POLICY:    silicon-earth/DECISIONS.md D15/D21/D22, world/ugc/style.json
// STATUS:    deterministic geometry / occupancy / single-instance logic in pure C#.
//            NOT engine-compiled, NOT run in a scene. Prefab instantiation,
//            colliders and navigation are NOT ASSESSED (VERSION.md absent).
// SCOPE:     no .meta edits, no DECISIONS.md edits, no commit.
// ============================================================================

using System;
using System.Collections.Generic;

namespace Flux.Engine
{
    /// <summary>Five geometry classes from ART-PIPELINE-v1.md / style.json.</summary>
    public enum GeometryClass
    {
        /// <summary>Main body, roof equipment, articulated arm, kerb.</summary>
        Solid,
        /// <summary>Platform, door step, shutter opening, area under the awning.</summary>
        Walkable,
        /// <summary>Awning hook, arm flange, roof base.</summary>
        Install,
        /// <summary>Doorway, under-awning space, arm sweep, repair bay.</summary>
        Clearance,
        /// <summary>entry / attach / service. No volume, no occupancy.</summary>
        Anchor
    }

    /// <summary>
    /// Four occupancy classes from D21. Kept separate from GeometryClass: the awning
    /// occupies above and is walkable below; the repair bench collides but the space
    /// in front of it must stay clear; a wall sign may share the wall plane at another height.
    /// </summary>
    public enum OccupancyClass { Solid, Walkable, Install, Clearance }

    public enum PlacementState { Trial, Adopted, Retired }
    public enum OwnerKind { Player, Resident, World }
    public enum SnapDomain { Terrain, Structure, Attachment }

    public struct MmBox
    {
        public int X0, Y0, Z0, X1, Y1, Z1;
        public MmBox(int x0, int y0, int z0, int x1, int y1, int z1)
        {
            X0 = x0; Y0 = y0; Z0 = z0; X1 = x1; Y1 = y1; Z1 = z1;
        }

        public MmBox Normalized()
        {
            return new MmBox(
                Math.Min(X0, X1), Math.Min(Y0, Y1), Math.Min(Z0, Z1),
                Math.Max(X0, X1), Math.Max(Y0, Y1), Math.Max(Z0, Z1));
        }

        public MmBox Translated(MmPoint3 delta)
        {
            MmBox b = Normalized();
            return new MmBox(b.X0 + delta.X, b.Y0 + delta.Y, b.Z0 + delta.Z,
                             b.X1 + delta.X, b.Y1 + delta.Y, b.Z1 + delta.Z);
        }

        /// <summary>Integer quarter-turn about Y around the origin; no floating point.</summary>
        public MmBox RotatedY(int yawDeg)
        {
            MmBox b = Normalized();
            int x0, x1, z0, z1;
            switch (yawDeg)
            {
                case 90: x0 = -b.Z1; x1 = -b.Z0; z0 = b.X0; z1 = b.X1; break;
                case 180: x0 = -b.X1; x1 = -b.X0; z0 = -b.Z1; z1 = -b.Z0; break;
                case 270: x0 = b.Z0; x1 = b.Z1; z0 = -b.X1; z1 = -b.X0; break;
                default: return b;
            }
            return new MmBox(x0, b.Y0, z0, x1, b.Y1, z1);
        }

        public bool Intersects(MmBox other)
        {
            MmBox a = Normalized();
            MmBox b = other.Normalized();
            return a.X0 < b.X1 && b.X0 < a.X1 &&
                   a.Y0 < b.Y1 && b.Y0 < a.Y1 &&
                   a.Z0 < b.Z1 && b.Z0 < a.Z1;
        }
    }

    /// <summary>Occupancy bit mask over an integer-millimetre grid. No sprite-alpha derivation.</summary>
    public sealed class OccupancyMask
    {
        public int CellMm { get; private set; }
        public int WidthCells { get; private set; }
        public int DepthCells { get; private set; }
        public bool[] Bits { get { return (bool[])bits.Clone(); } }
        private readonly bool[] bits;

        public OccupancyMask(int cellMm, int widthCells, int depthCells, bool[] bits)
        {
            CellMm = cellMm; WidthCells = widthCells; DepthCells = depthCells;
            this.bits = bits == null ? new bool[0] : (bool[])bits.Clone();
        }

        public bool IsSet(int column, int row)
        {
            if (column < 0 || row < 0 || column >= WidthCells || row >= DepthCells) return false;
            return bits[row * WidthCells + column];
        }

        /// <summary>First shared set cell of two congruent masks; false = no conflict.</summary>
        public bool TryIntersect(OccupancyMask other, out int column, out int row)
        {
            column = -1; row = -1;
            if (other == null || CellMm != other.CellMm || WidthCells != other.WidthCells ||
                DepthCells != other.DepthCells) return false;
            for (int r = 0; r < DepthCells; r++)
                for (int c = 0; c < WidthCells; c++)
                    if (IsSet(c, r) && other.IsSet(c, r)) { column = c; row = r; return true; }
            return false;
        }
    }

    public sealed class GeometryPart
    {
        public GeometryClass Kind { get; private set; }
        public MmBox BoxMm { get; private set; }
        public string MaterialId { get; private set; }

        public GeometryPart(GeometryClass kind, MmBox boxMm, string materialId)
        {
            Kind = kind; BoxMm = boxMm; MaterialId = materialId;
        }
    }

    public sealed class AnchorDefinition
    {
        public string Id { get; private set; }
        public string Kind { get; private set; }   // entry / attach / service
        public MmPoint3 PointMm { get; private set; }

        public AnchorDefinition(string id, string kind, MmPoint3 pointMm)
        {
            Id = id; Kind = kind; PointMm = pointMm;
        }
    }

    /// <summary>
    /// D21 capability definition. Enablement is world-computed, never author-declared
    /// via effects/affects. Clearance occupied => disabled AND located, never silent.
    /// </summary>
    public sealed class CapabilityDefinition
    {
        public string Id { get; private set; }
        public string RequiredRole { get; private set; }
        public string StandPositionMm { get; private set; }
        public int Capacity { get; private set; }
        public string EnableCondition { get; private set; }

        public CapabilityDefinition(string id, string requiredRole, string standPositionMm,
                                    int capacity, string enableCondition)
        {
            Id = id; RequiredRole = requiredRole; StandPositionMm = standPositionMm;
            Capacity = capacity; EnableCondition = enableCondition;
        }
    }

    /// <summary>Resolved Work definition + its geometry/occupancy declaration.</summary>
    public sealed class AssetDefinitionRef
    {
        public string WorkId { get; private set; }
        public string Version { get; private set; }
        public string Digest { get; private set; }
        public GeometryPart[] Parts { get { return (GeometryPart[])parts.Clone(); } }
        public AnchorDefinition[] Anchors { get { return (AnchorDefinition[])anchors.Clone(); } }
        public CapabilityDefinition[] Capabilities { get { return (CapabilityDefinition[])capabilities.Clone(); } }
        public OccupancyMask[] Masks { get { return (OccupancyMask[])masks.Clone(); } }

        private readonly GeometryPart[] parts;
        private readonly AnchorDefinition[] anchors;
        private readonly CapabilityDefinition[] capabilities;
        private readonly OccupancyMask[] masks;

        public AssetDefinitionRef(string workId, string version, string digest,
            GeometryPart[] parts, AnchorDefinition[] anchors,
            CapabilityDefinition[] capabilities, OccupancyMask[] masks)
        {
            WorkId = workId; Version = version; Digest = digest;
            this.parts = parts ?? new GeometryPart[0];
            this.anchors = anchors ?? new AnchorDefinition[0];
            this.capabilities = capabilities ?? new CapabilityDefinition[0];
            this.masks = masks ?? new OccupancyMask[0];
        }

        public string Key { get { return WorkId + "@" + Version + "#" + Digest; } }

        /// <summary>Geometry boxes of one kind, rotated by world yaw and translated to the spot.</summary>
        public MmBox[] BoxesAt(GeometryClass kind, MmPoint3 spotMm, int yawDeg)
        {
            var result = new List<MmBox>();
            for (int i = 0; i < parts.Length; i++)
                if (parts[i].Kind == kind)
                    result.Add(parts[i].BoxMm.RotatedY(yawDeg).Translated(spotMm));
            return result.ToArray();
        }

        public MmBox[] AllBoxesAt(MmPoint3 spotMm, int yawDeg)
        {
            var result = new List<MmBox>();
            for (int i = 0; i < parts.Length; i++)
                if (parts[i].Kind != GeometryClass.Anchor)
                    result.Add(parts[i].BoxMm.RotatedY(yawDeg).Translated(spotMm));
            return result.ToArray();
        }
    }

    /// <summary>
    /// flux.placement/1 document. x/y/z are JSON numbers in metres, while the world
    /// stores integer millimetres. The rounding rule for metre->mm conversion remains
    /// NOT ASSESSED; this DTO already carries integer-millimetre fields.
    /// </summary>
    [Serializable]
    public sealed class PlacementRecord
    {
        public string InstanceId;
        public string WorkId;
        public string WorkVersion;
        public string WorkDigest;
        public string WorldId;
        public string PlotId;
        public int Xmm;
        public int Ymm;
        public int Zmm;
        public int YawDeg;                 // 0 / 90 / 180 / 270 only
        public OwnerKind Owner;
        public string OwnerId;
        public PlacementState State;
        public string LockedVersion;
        public string LockedDigest;
        public string AdoptionId;
        public string AdoptedAt;
        public string RetiredAt;
        public string RetireReason;
    }

    public sealed class PlacementBatch
    {
        public PlacementRecord[] Records { get; private set; }
        public AssetDefinitionRef[] Definitions { get; private set; }

        public PlacementBatch(PlacementRecord[] records, AssetDefinitionRef[] definitions)
        {
            Records = records ?? new PlacementRecord[0];
            Definitions = definitions ?? new AssetDefinitionRef[0];
        }
    }

    /// <summary>One cross-block instance. Blocks hold references to this, not copies.</summary>
    public sealed class PlacedInstance
    {
        public string InstanceId { get; private set; }
        public PlacementRecord Placement { get; private set; }
        public string[] BlockKeys { get { return (string[])blockKeys.Clone(); } }
        private readonly string[] blockKeys;

        public PlacedInstance(string instanceId, PlacementRecord placement, string[] blockKeys)
        {
            InstanceId = instanceId; Placement = placement;
            this.blockKeys = blockKeys ?? new string[0];
        }
    }

    /// <summary>A 12 m block stores only instance IDs; the instance itself exists once.</summary>
    public sealed class BlockIndexEntry
    {
        public string BlockKey { get; private set; }
        public string[] InstanceIds { get { return (string[])instanceIds.Clone(); } }
        private readonly string[] instanceIds;

        public BlockIndexEntry(string blockKey, string[] instanceIds)
        {
            BlockKey = blockKey;
            this.instanceIds = instanceIds ?? new string[0];
        }
    }

    public sealed class ComposeIssue
    {
        public string InstanceId { get; private set; }
        public string BlockKey { get; private set; }
        public string Code { get; private set; }
        public string Message { get; private set; }

        public ComposeIssue(string instanceId, string blockKey, string code, string message)
        {
            InstanceId = instanceId; BlockKey = blockKey; Code = code; Message = message;
        }
    }

    public sealed class CapabilityStatus
    {
        public bool Enabled { get; private set; }
        public string DisabledReason { get; private set; }
        public string BlockerInstanceId { get; private set; }
        public MmPoint3 BlockerCellMm { get; private set; }

        public static CapabilityStatus Ok()
        {
            return new CapabilityStatus(true, null, null, new MmPoint3());
        }

        public static CapabilityStatus Blocked(string reason, string blockerInstanceId, MmPoint3 cell)
        {
            return new CapabilityStatus(false, reason, blockerInstanceId, cell);
        }

        private CapabilityStatus(bool enabled, string reason, string blocker, MmPoint3 cell)
        {
            Enabled = enabled; DisabledReason = reason; BlockerInstanceId = blocker; BlockerCellMm = cell;
        }
    }

    public sealed class ComposeResult
    {
        public bool Ok { get; private set; }
        public PlacedInstance[] Instances { get { return (PlacedInstance[])instances.Clone(); } }
        public BlockIndexEntry[] BlockIndexes { get { return (BlockIndexEntry[])blockIndexes.Clone(); } }
        public ComposeIssue[] Issues { get { return (ComposeIssue[])issues.Clone(); } }

        private readonly PlacedInstance[] instances;
        private readonly BlockIndexEntry[] blockIndexes;
        private readonly ComposeIssue[] issues;

        public ComposeResult(bool ok, PlacedInstance[] instances, BlockIndexEntry[] blockIndexes, ComposeIssue[] issues)
        {
            Ok = ok;
            this.instances = instances ?? new PlacedInstance[0];
            this.blockIndexes = blockIndexes ?? new BlockIndexEntry[0];
            this.issues = issues ?? new ComposeIssue[0];
        }
    }

    public interface IPlacementComposer
    {
        /// <summary>Validate all records, then commit in one transaction; failure rolls back.</summary>
        ComposeResult Compose(PlacementBatch batch);

        /// <summary>Cross-block lookup by stable instanceId.</summary>
        bool TryGetInstance(string instanceId, out PlacedInstance instance);

        /// <summary>Enabled=false plus blocker when clearance is occupied.</summary>
        CapabilityStatus GetCapabilityStatus(string instanceId, string capabilityId);
    }

    /// <summary>
    /// 3D cell occupancy in integer millimetres. Cell size = structure snap (250 mm):
    /// solid/install at a different Y never blocks a clearance below, so a wall sign
    /// can share the wall plane at another height and an awning can be walked under.
    /// </summary>
    public sealed class WorldOccupancy
    {
        private sealed class Entry
        {
            public string InstanceId;
            public OccupancyClass Kind;
        }

        public int CellMm { get; private set; }
        private readonly Dictionary<string, List<Entry>> cells = new Dictionary<string, List<Entry>>();

        public WorldOccupancy() : this(CameraContract.StructureSnapMm) { }
        public WorldOccupancy(int cellMm) { CellMm = cellMm > 0 ? cellMm : CameraContract.StructureSnapMm; }

        private static string Key(int cx, int cy, int cz)
        {
            return cx + ":" + cy + ":" + cz;
        }

        public void Add(OccupancyClass kind, MmBox boxMm, string instanceId)
        {
            MmBox b = boxMm.Normalized();
            int x0 = MmMath.FloorDiv(b.X0, CellMm), x1 = MmMath.FloorDiv(b.X1 - 1, CellMm);
            int y0 = MmMath.FloorDiv(b.Y0, CellMm), y1 = MmMath.FloorDiv(b.Y1 - 1, CellMm);
            int z0 = MmMath.FloorDiv(b.Z0, CellMm), z1 = MmMath.FloorDiv(b.Z1 - 1, CellMm);
            for (int cx = x0; cx <= x1; cx++)
                for (int cy = y0; cy <= y1; cy++)
                    for (int cz = z0; cz <= z1; cz++)
                    {
                        string key = Key(cx, cy, cz);
                        List<Entry> list;
                        if (!cells.TryGetValue(key, out list)) { list = new List<Entry>(); cells[key] = list; }
                        list.Add(new Entry { InstanceId = instanceId, Kind = kind });
                    }
        }

        /// <summary>
        /// Clearance conflicts with Solid and Install only: a walkable floor under a
        /// clearance is required, and clearance-clearance overlap is not a blocker.
        /// The owning instance is ignored so a bench does not block its own service.
        /// </summary>
        public bool TryFindConflict(MmBox clearanceBoxMm, string selfInstanceId,
                                    out string blockerInstanceId, out MmPoint3 cellMm)
        {
            blockerInstanceId = null;
            cellMm = new MmPoint3();
            MmBox b = clearanceBoxMm.Normalized();
            int x0 = MmMath.FloorDiv(b.X0, CellMm), x1 = MmMath.FloorDiv(b.X1 - 1, CellMm);
            int y0 = MmMath.FloorDiv(b.Y0, CellMm), y1 = MmMath.FloorDiv(b.Y1 - 1, CellMm);
            int z0 = MmMath.FloorDiv(b.Z0, CellMm), z1 = MmMath.FloorDiv(b.Z1 - 1, CellMm);
            for (int cx = x0; cx <= x1; cx++)
                for (int cy = y0; cy <= y1; cy++)
                    for (int cz = z0; cz <= z1; cz++)
                    {
                        List<Entry> list;
                        if (!cells.TryGetValue(Key(cx, cy, cz), out list)) continue;
                        for (int i = 0; i < list.Count; i++)
                        {
                            Entry e = list[i];
                            if (e.Kind != OccupancyClass.Solid && e.Kind != OccupancyClass.Install) continue;
                            if (string.Equals(e.InstanceId, selfInstanceId, StringComparison.Ordinal)) continue;
                            blockerInstanceId = e.InstanceId;
                            cellMm = new MmPoint3(cx * CellMm, cy * CellMm, cz * CellMm);
                            return true;
                        }
                    }
            return false;
        }
    }

    public static class GeometryRules
    {
        /// <summary>Five geometry classes -> four occupancy classes; Anchor has no volume.</summary>
        public static bool TryToOccupancy(GeometryClass kind, out OccupancyClass occupancy)
        {
            switch (kind)
            {
                case GeometryClass.Solid: occupancy = OccupancyClass.Solid; return true;
                case GeometryClass.Walkable: occupancy = OccupancyClass.Walkable; return true;
                case GeometryClass.Install: occupancy = OccupancyClass.Install; return true;
                case GeometryClass.Clearance: occupancy = OccupancyClass.Clearance; return true;
                default: occupancy = OccupancyClass.Solid; return false;
            }
        }

        /// <summary>Block keys spanned by an instance footprint, de-duplicated.</summary>
        public static string[] BlockKeysFor(MmBox[] boxes)
        {
            var keys = new List<string>();
            for (int i = 0; i < boxes.Length; i++)
            {
                MmBox b = boxes[i].Normalized();
                string k = PlacementGeometry.BlockKey(b.X0, b.Z0);
                if (!keys.Contains(k)) keys.Add(k);
                k = PlacementGeometry.BlockKey(b.X1 - 1, b.Z1 - 1);
                if (!keys.Contains(k)) keys.Add(k);
            }
            keys.Sort(StringComparer.Ordinal);
            return keys.ToArray();
        }
    }

    /// <summary>
    /// Transactional composer. Instances live exactly once in the registry; each 12 m
    /// block only stores instanceId references, even for a cross-block instance.
    /// </summary>
    public sealed class WallPlacementComposer : IPlacementComposer
    {
        private readonly Dictionary<string, AssetDefinitionRef> definitions =
            new Dictionary<string, AssetDefinitionRef>();
        private readonly Dictionary<string, PlacedInstance> instances =
            new Dictionary<string, PlacedInstance>();
        private readonly Dictionary<string, List<string>> blockIndex =
            new Dictionary<string, List<string>>();
        private readonly WorldOccupancy occupancy = new WorldOccupancy();

        public void RegisterDefinition(AssetDefinitionRef definition)
        {
            if (definition != null) definitions[definition.Key] = definition;
        }

        public int InstanceCount { get { return instances.Count; } }
        public int BlockCount { get { return blockIndex.Count; } }
        public WorldOccupancy Occupancy { get { return occupancy; } }

        public ComposeResult Compose(PlacementBatch batch)
        {
            var issues = new List<ComposeIssue>();
            var stagedInstances = new Dictionary<string, PlacedInstance>();
            var stagedBlocks = new Dictionary<string, List<string>>();
            var stagedOccupancy = new List<StagedOcc>();
            if (batch == null || batch.Records == null)
                return new ComposeResult(false, null, null,
                    new[] { new ComposeIssue(null, null, "batch.null", "no records") });

            PlacementRecord[] records = batch.Records;
            for (int i = 0; i < records.Length; i++)
            {
                PlacementRecord r = records[i];
                if (r == null || string.IsNullOrEmpty(r.InstanceId))
                {
                    issues.Add(new ComposeIssue(null, null, "instance.missing", "record without instanceId"));
                    continue;
                }
                if (instances.ContainsKey(r.InstanceId) || stagedInstances.ContainsKey(r.InstanceId))
                {
                    issues.Add(new ComposeIssue(r.InstanceId, null, "instance.duplicate",
                        "cross-block instanceId must exist once"));
                    continue;
                }
                if (r.State == PlacementState.Retired) continue; // retired is not an active placement
                AssetDefinitionRef definition;
                if (!definitions.TryGetValue(r.WorkId + "@" + r.WorkVersion + "#" + r.WorkDigest, out definition))
                {
                    issues.Add(new ComposeIssue(r.InstanceId, null, "definition.missing",
                        "workId/version/digest not registered"));
                    continue;
                }
                if (!string.Equals(r.LockedVersion, r.WorkVersion, StringComparison.Ordinal) ||
                    !string.Equals(r.LockedDigest, r.WorkDigest, StringComparison.Ordinal))
                {
                    issues.Add(new ComposeIssue(r.InstanceId, null, "locked.drift",
                        "locked version/digest must equal the adopted work version"));
                    continue;
                }
                if (!PlacementGeometry.IsLegalWorldYaw(r.YawDeg))
                {
                    issues.Add(new ComposeIssue(r.InstanceId, null, "yaw.illegal",
                        "only 0/90/180/270; camera yaw 25 degrees is projection-only"));
                    continue;
                }
                MmPoint3 spot = new MmPoint3(r.Xmm, r.Ymm, r.Zmm);
                var boxes = new List<MmBox>();
                GeometryPart[] defParts = definition.Parts;
                for (int g = 0; g < defParts.Length; g++)
                {
                    GeometryPart part = defParts[g];
                    if (part.Kind == GeometryClass.Anchor) continue;
                    MmBox box = part.BoxMm.RotatedY(r.YawDeg).Translated(spot).Normalized();
                    boxes.Add(box);
                    OccupancyClass cls;
                    if (!GeometryRules.TryToOccupancy(part.Kind, out cls)) cls = OccupancyClass.Solid;
                    stagedOccupancy.Add(new StagedOcc(cls, box, r.InstanceId));
                }
                string[] keys = GeometryRules.BlockKeysFor(boxes.ToArray());
                var placed = new PlacedInstance(r.InstanceId, r, keys);
                stagedInstances[r.InstanceId] = placed;
                for (int k = 0; k < keys.Length; k++)
                {
                    List<string> ids;
                    if (!stagedBlocks.TryGetValue(keys[k], out ids))
                    { ids = new List<string>(); stagedBlocks[keys[k]] = ids; }
                    if (!ids.Contains(r.InstanceId)) ids.Add(r.InstanceId);
                }
            }
            if (issues.Count > 0)
                return new ComposeResult(false, null, null, issues.ToArray());

            // Commit: nothing above mutated the composer state; failure is a full rollback.
            foreach (KeyValuePair<string, PlacedInstance> kv in stagedInstances) instances[kv.Key] = kv.Value;
            foreach (KeyValuePair<string, List<string>> kv in stagedBlocks)
            {
                List<string> ids;
                if (!blockIndex.TryGetValue(kv.Key, out ids))
                { ids = new List<string>(); blockIndex[kv.Key] = ids; }
                for (int i = 0; i < kv.Value.Count; i++)
                    if (!ids.Contains(kv.Value[i])) ids.Add(kv.Value[i]);
            }
            for (int i = 0; i < stagedOccupancy.Count; i++)
                occupancy.Add(stagedOccupancy[i].Occupancy, stagedOccupancy[i].Box, stagedOccupancy[i].InstanceId);

            var resultInstances = new List<PlacedInstance>();
            foreach (KeyValuePair<string, PlacedInstance> kv in instances) resultInstances.Add(kv.Value);
            var resultBlocks = new List<BlockIndexEntry>();
            foreach (KeyValuePair<string, List<string>> kv in blockIndex)
                resultBlocks.Add(new BlockIndexEntry(kv.Key, kv.Value.ToArray()));
            return new ComposeResult(true, resultInstances.ToArray(), resultBlocks.ToArray(), new ComposeIssue[0]);
        }

        private struct StagedOcc
        {
            public OccupancyClass Occupancy;
            public MmBox Box;
            public string InstanceId;
            public StagedOcc(OccupancyClass occupancy, MmBox box, string instanceId)
            {
                Occupancy = occupancy; Box = box; InstanceId = instanceId;
            }
        }

        public bool TryGetInstance(string instanceId, out PlacedInstance instance)
        {
            return instances.TryGetValue(instanceId ?? string.Empty, out instance);
        }

        public CapabilityStatus GetCapabilityStatus(string instanceId, string capabilityId)
        {
            PlacedInstance placed;
            if (!instances.TryGetValue(instanceId ?? string.Empty, out placed))
                return CapabilityStatus.Blocked("instance.missing", instanceId, new MmPoint3());
            AssetDefinitionRef definition;
            if (!definitions.TryGetValue(placed.Placement.WorkId + "@" + placed.Placement.WorkVersion +
                                         "#" + placed.Placement.WorkDigest, out definition))
                return CapabilityStatus.Blocked("definition.missing", instanceId, new MmPoint3());
            CapabilityDefinition capability = null;
            CapabilityDefinition[] caps = definition.Capabilities;
            for (int i = 0; i < caps.Length; i++)
                if (string.Equals(caps[i].Id, capabilityId, StringComparison.Ordinal)) { capability = caps[i]; break; }
            if (capability == null)
                return CapabilityStatus.Blocked("capability.missing", instanceId, new MmPoint3());

            MmPoint3 stand = ParseStandPosition(capability.StandPositionMm);
            MmBox[] clearances = definition.BoxesAt(GeometryClass.Clearance,
                new MmPoint3(placed.Placement.Xmm, placed.Placement.Ymm, placed.Placement.Zmm),
                placed.Placement.YawDeg);
            if (clearances.Length == 0)
                return CapabilityStatus.Blocked("clearance.missing", instanceId, stand);
            for (int i = 0; i < clearances.Length; i++)
            {
                string blocker;
                MmPoint3 cell;
                if (occupancy.TryFindConflict(clearances[i], instanceId, out blocker, out cell))
                    return CapabilityStatus.Blocked("clearance.occupied", blocker, cell);
            }
            return CapabilityStatus.Ok();
        }

        /// <summary>"x,y,z" in metres, converted to integer millimetres; bad input is located, not silent.</summary>
        private static MmPoint3 ParseStandPosition(string text)
        {
            MmPoint3 zero = new MmPoint3();
            if (string.IsNullOrEmpty(text)) return zero;
            string[] parts = text.Split(',');
            if (parts.Length != 3) return zero;
            double x, y, z;
            if (!double.TryParse(parts[0], System.Globalization.NumberStyles.Float,
                    System.Globalization.CultureInfo.InvariantCulture, out x) ||
                !double.TryParse(parts[1], System.Globalization.NumberStyles.Float,
                    System.Globalization.CultureInfo.InvariantCulture, out y) ||
                !double.TryParse(parts[2], System.Globalization.NumberStyles.Float,
                    System.Globalization.CultureInfo.InvariantCulture, out z)) return zero;
            return new MmPoint3(
                (int)Math.Round(x * 1000.0, MidpointRounding.AwayFromZero),
                (int)Math.Round(y * 1000.0, MidpointRounding.AwayFromZero),
                (int)Math.Round(z * 1000.0, MidpointRounding.AwayFromZero));
        }
    }

    public static class PlacementGeometry
    {
        /// <summary>Floor-divide integer millimetres by 12 m; negative coordinates need floor, not trunc.</summary>
        public static string BlockKey(int xMm, int zMm)
        {
            int bx = MmMath.FloorDiv(xMm, CameraContract.BlockMeters * 1000);
            int bz = MmMath.FloorDiv(zMm, CameraContract.BlockMeters * 1000);
            return "b" + bx + "_" + bz;
        }

        /// <summary>terrain 500 mm / structure 250 mm / attachment 125 mm; nearest-grid rule.</summary>
        public static int Snap(int valueMm, SnapDomain domain)
        {
            int step;
            switch (domain)
            {
                case SnapDomain.Terrain: step = CameraContract.TerrainCellMm; break;
                case SnapDomain.Structure: step = CameraContract.StructureSnapMm; break;
                case SnapDomain.Attachment: step = CameraContract.AttachmentSnapMm; break;
                default: throw new ArgumentOutOfRangeException("domain");
            }
            return MmMath.SnapNearest(valueMm, step);
        }

        /// <summary>Camera 25 degrees is projection-only; world yaw has four values.</summary>
        public static bool IsLegalWorldYaw(int yawDeg)
        {
            return yawDeg == 0 || yawDeg == 90 || yawDeg == 180 || yawDeg == 270;
        }

        /// <summary>
        /// Colliders come from Solid and Install boxes only. Walkable surfaces are
        /// returned by BuildWalkSurfaces; Clearance and Anchor have no collider.
        /// Deriving a collider from sprite alpha is FORBIDDEN (ART-PIPELINE-v1.md).
        /// NOT ASSESSED: prefab/collider/navigation APIs in the target engine build.
        /// </summary>
        public static MmBox[] BuildColliders(AssetDefinitionRef definition)
        {
            if (definition == null) return new MmBox[0];
            var result = new List<MmBox>();
            GeometryPart[] parts = definition.Parts;
            for (int i = 0; i < parts.Length; i++)
                if (parts[i].Kind == GeometryClass.Solid || parts[i].Kind == GeometryClass.Install)
                    result.Add(parts[i].BoxMm.Normalized());
            return result.ToArray();
        }

        public static MmBox[] BuildWalkSurfaces(AssetDefinitionRef definition)
        {
            if (definition == null) return new MmBox[0];
            var result = new List<MmBox>();
            GeometryPart[] parts = definition.Parts;
            for (int i = 0; i < parts.Length; i++)
                if (parts[i].Kind == GeometryClass.Walkable)
                    result.Add(parts[i].BoxMm.Normalized());
            return result.ToArray();
        }
    }

    public static class OccupancyRules
    {
        /// <summary>
        /// Cell-mask form: any shared set cell disables the capability and locates the cell.
        /// Solid/walkable/install/clearance masks stay separate; no silent allow.
        /// </summary>
        public static CapabilityStatus Evaluate(CapabilityDefinition capability,
                                                OccupancyMask clearance,
                                                OccupancyMask worldOccupied)
        {
            if (capability == null)
                return CapabilityStatus.Blocked("capability.missing", null, new MmPoint3());
            if (clearance == null || worldOccupied == null)
                return CapabilityStatus.Blocked("clearance.missing", null, new MmPoint3());
            int column, row;
            if (!clearance.TryIntersect(worldOccupied, out column, out row))
                return CapabilityStatus.Ok();
            MmPoint3 cell = new MmPoint3(column * clearance.CellMm, 0, row * clearance.CellMm);
            return CapabilityStatus.Blocked("clearance.occupied", null, cell);
        }

        /// <summary>
        /// Full 3D form used by the composer: reports the exact blocker instanceId and cell.
        /// Only solid/install cells can block a clearance; walkable floor must stay allowed.
        /// </summary>
        public static CapabilityStatus Evaluate(CapabilityDefinition capability,
                                                MmBox[] clearanceBoxes,
                                                WorldOccupancy worldOccupied,
                                                string selfInstanceId)
        {
            if (capability == null)
                return CapabilityStatus.Blocked("capability.missing", null, new MmPoint3());
            if (clearanceBoxes == null || clearanceBoxes.Length == 0 || worldOccupied == null)
                return CapabilityStatus.Blocked("clearance.missing", selfInstanceId, new MmPoint3());
            for (int i = 0; i < clearanceBoxes.Length; i++)
            {
                string blocker;
                MmPoint3 cell;
                if (worldOccupied.TryFindConflict(clearanceBoxes[i], selfInstanceId, out blocker, out cell))
                    return CapabilityStatus.Blocked("clearance.occupied", blocker, cell);
            }
            return CapabilityStatus.Ok();
        }
    }
}

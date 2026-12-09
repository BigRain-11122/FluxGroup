using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

public static class StreetLayerPreviewCheck
{
    [Serializable] sealed class Layer { public string id; public bool visible; }
    [Serializable] sealed class Slot { public string id, role; public int[] anchorPx; }
    [Serializable] sealed class Draft
    {
        public string schema, id;
        public bool previewOnly;
        public int tileMeters;
        public Layer[] layers;
        public Slot[] slots;
    }
    [Serializable] sealed class Receipt
    {
        public string schema = "silicon-earth.art-preview-receipt/1";
        public string id;
        public int layerCount, slotCount;
        public bool previewOnly = true;
    }

    static Draft Validate(string json)
    {
        var draft = JsonUtility.FromJson<Draft>(json);
        if (draft == null || draft.schema != "silicon-earth.art-preview/1" ||
            draft.id != "repair-shop-front" || !draft.previewOnly || draft.tileMeters != 12 ||
            draft.layers == null || draft.slots == null)
            throw new InvalidDataException("Invalid scene preview");
        var layers = new HashSet<string> { "terrain", "road", "paving", "building", "props", "awning", "sign" };
        foreach (var layer in draft.layers)
            if (layer == null || !layers.Remove(layer.id)) throw new InvalidDataException("Invalid layer ID");
        var roles = new Dictionary<string, string> {
            {"shop.awning.front","awning"}, {"shop.sign.front","sign"}, {"shop.entry","navigation"}
        };
        foreach (var slot in draft.slots)
        {
            if (slot == null || string.IsNullOrEmpty(slot.id) || !roles.TryGetValue(slot.id, out var role) ||
                role != slot.role || slot.anchorPx == null || slot.anchorPx.Length != 2 ||
                Array.Exists(slot.anchorPx, coordinate => coordinate < 0 || coordinate >= 1254))
                throw new InvalidDataException("Invalid preview slot");
            roles.Remove(slot.id);
        }
        if (layers.Count != 0 || roles.Count != 0) throw new InvalidDataException("Incomplete scene preview");
        return draft;
    }

    public static void Run()
    {
        var input = Environment.GetEnvironmentVariable("SILICON_LAYER_DRAFT");
        var output = Environment.GetEnvironmentVariable("SILICON_LAYER_RECEIPT");
        if (string.IsNullOrEmpty(input) || string.IsNullOrEmpty(output))
            throw new InvalidDataException("Set SILICON_LAYER_DRAFT and SILICON_LAYER_RECEIPT");
        var draft = Validate(File.ReadAllText(input));
        File.WriteAllText(output, JsonUtility.ToJson(new Receipt {
            id = draft.id, layerCount = draft.layers.Length, slotCount = draft.slots.Length
        }, true));
        Debug.Log("STREET_LAYER_PREVIEW_OK 7 layers / 3 slots");
    }
}

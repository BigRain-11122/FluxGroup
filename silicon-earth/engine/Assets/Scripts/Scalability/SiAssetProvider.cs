// Silicon Earth original scalability seam (2026-12-09).
// Purpose: pin the boundary for future Addressables / streaming WITHOUT pulling the package in
// now. Gameplay code talks to ISiAssetProvider only, so swapping in Addressables later does not
// touch call sites. MMO requirement: assets must be loadable/unloadable by chunk key.
using System;
using System.Threading.Tasks;
using UnityEngine;

namespace SiliconEarth.Scalability
{
    /// <summary>Chunk key convention: "district:{x}_{z}" / "prop:{id}". Keep stable.</summary>
    public interface ISiAssetProvider
    {
        Task<T> LoadAsync<T>(string key) where T : UnityEngine.Object;
        void Release(string key);
        /// <summary>Unload everything whose key starts with the prefix (chunk eviction).</summary>
        void ReleasePrefix(string prefix);
    }

    /// <summary>Editor/single-player fallback: Resources-free, direct reference lookup.</summary>
    public sealed class SiDirectAssetProvider : ISiAssetProvider
    {
        public Task<T> LoadAsync<T>(string key) where T : UnityEngine.Object
        {
            // Placeholder implementation: returns null until a real catalog exists.
            // Documented seam only — does not fake content.
            return Task.FromResult<T>(null);
        }
        public void Release(string key) { }
        public void ReleasePrefix(string prefix) { }
    }
}

// Silicon Earth original networking seam (2026-12-09).
// HONEST STATUS: the project has ZERO networking today. MMO scale requires server authority +
// AOI interest management. This file does not implement any of that; it pins the boundary so
// gameplay code never grows a hard dependency on a specific transport.
// Design notes (to implement later):
//  - Server authoritative: client predicts, server reconciles.
//  - Snapshot + diff per AOI cell; clock sync via SiClockSnapshot (already serializable).
//  - Transport candidates: KCP/WebSocket; serialization: protobuf/flatbuffer.
using System;
using System.Collections.Generic;

namespace SiliconEarth.Scalability
{
    public struct SiNetSnapshot
    {
        public uint Tick;
        public double ServerDayPhase;   // feeds SiliconChronos.Restore()
        public byte[] Payload;
    }

    public interface ISiNetTransport
    {
        bool IsConnected { get; }
        void Connect(string endpoint);
        void Disconnect();
        void Send(SiNetSnapshot snapshot);
        event Action<SiNetSnapshot> OnSnapshot;
        /// <summary>AOI: subscribe/unsubscribe cell keys so the server can cull updates.</summary>
        void SetInterest(IReadOnlyCollection<string> cellKeys);
    }

    /// <summary>Offline stand-in so single-player keeps working unchanged.</summary>
    public sealed class SiOfflineTransport : ISiNetTransport
    {
        public bool IsConnected { get { return false; } }
        public void Connect(string endpoint) { }
        public void Disconnect() { }
        public void Send(SiNetSnapshot snapshot) { }
        public event Action<SiNetSnapshot> OnSnapshot;
        public void SetInterest(IReadOnlyCollection<string> cellKeys) { }
    }
}

using UnityEngine;

namespace SiliconEarth.Ugc
{
    /// <summary>场景里一块 POLYGON 模块的标记组件：记录它来自目录里的哪个模块、转了多少度。
    /// 导出地块时不靠物体名字猜，只读这个组件。必须顶层（嵌套类型不会生成 MonoScript）。</summary>
    public sealed class UgcModuleInstance : MonoBehaviour
    {
        public string moduleId;
        public float baseY;
        public int yaw;
        public int scaleStep;

        /// <summary>地块局部坐标（由导出器按地块原点换算，不在这里缓存）。</summary>
        public Vector3 LocalPosition => transform.position;
    }
}

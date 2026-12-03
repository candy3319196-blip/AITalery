"""认知层 World Model。

当前：
- graph.py —— 地图连通图（Dijkstra 跨图导航，通用算法已测试）
- loader.py —— sqlite（wz_data/maple.sqlite）→ 传送门/刷怪点查询 + MapGraph 构建（合成库集成测试通过）
阶段 0：真实 WZ 解析产物灌入 sqlite。
阶段 2：foothold 平台可达图（依赖 WZ 几何 + 跳跃实测校准）。
"""

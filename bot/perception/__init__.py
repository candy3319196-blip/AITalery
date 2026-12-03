"""感知层 Perception。

当前：
- bars.py —— 血蓝条填充比例读数（通用算法，已用合成图像验证）
- capture.py —— 窗口定位 + GDI 截屏（ctypes 无依赖，API 级验证通过；真实画面需活动桌面）
- snapshot.py —— capture + bars → GameState 快照管线（合成画面集成测试通过）
阶段 1：条区域校准、增益图标模板匹配、真实截屏接入。
阶段 2：小地图解析 + 参照物 → 角色坐标估计。
阶段 3：OCR（NPC 对话 / 任务窗口 / 聊天）。
"""

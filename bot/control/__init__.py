"""执行层 Actuation。

当前：keys.py —— 键鼠模拟骨架（dry-run 审计轨迹 + 拟人化延迟）。
阶段 1：接入 pydirectinput 真实输入；阶段 2：移动原语（走/跳/爬绳/梯/传送门）。

安全约束：所有动作先经过 safety 层急停检查。
"""

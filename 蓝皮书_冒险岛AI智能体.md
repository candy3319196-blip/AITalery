# 冒险岛(私服) AI 智能体 —— 计划蓝皮书

> 版本: v2.0(四路调研已回填)
> 日期: 2026-12-03
> 定位: 纯视觉 + 大模型(LLM)驱动的游戏智能体, 个人研究用途
> 约束红线: 不读取/不修改游戏进程内存, 不注入游戏进程, 一切决策基于屏幕画面

---

## 0. TL;DR(结论先行)

**结论: 完全可行, 且项目骨架已存在(约 50% 前期工作已完成)。** 四路调研(开源生态/感知层/Agent 框架/拟人化与风险)全部完成, 关键结论:

1. **架构 = 双环 + 状态机骨架 + LLM 大脑**: 快环(纯 CV + 规则, 端到端 25–50ms, 20–40Hz)负责战斗反应与安全守卫; 慢环(本地 VLM/LLM, 0.5–2s, 异步)负责规划/异常/聊天应答; 外层有限状态机保证安全, 状态内 LLM 自由规划。
2. **可抄的现成答案**: KenYu 冒险岛视觉 bot 做"四肢"(直接 fork); TerraBlind 做 boss 战"小脑"三层架构; Voyager 技能库 + Cradle 截图进键鼠出流水线; MineWright 拟人化手册做输出层。
3. **选型定稿**: 采集 dxcam(DXGI) · 检测 YOLO11s+ByteTrack · OCR PP-OCRv5 只切 ROI · VLM 本地 Qwen3-VL-4B/8B · 编排 LangGraph(原型 smolagents) · 记忆 SQLite(结构化)+Qdrant/Chroma(向量, bge-m3) · 输入从软件级起步, 长期换硬件 HID/双机隔离。
4. **风险红线**: 只读屏幕、只发硬件输入、自用+测试号+零商业化; 销售/代装/打金牟利即触刑法 285 条第 3 款(违法所得 5000 元即"情节严重")。
5. **决策已拍板**: 输入=硬件 HID(Arduino Leonardo, 正式挂机前切换); LLM=A→B 渐进(现阶段 DSH 指挥 → 阶段 2 接 API)。**下一步**: 你按 [docs/阶段0信息清单.md](docs/阶段0信息清单.md) 提供服务器/角色信息与截图, 即可开工阶段 1(原地打怪+自动吃药 MVP)。

---

## 1. 项目目标与边界

### 1.1 目标
1. 构建一个"像真人一样"玩冒险岛私服的 AI 智能体, 以纯屏幕视觉为唯一感知输入。
2. 接入大模型, 负责高层规划、异常处置、聊天应答。
3. 具备可迭代的常识知识库(私服规则、地图、职业、技能、路线)与记忆系统。
4. 能接受人类派发的任务(刷怪、跑图、打 boss、做任务), 并逐步学会新任务、沉淀新技能。
5. 拟人化: 操作节奏、轨迹、作息类人; 能识别 GM 盘查并像真人应答或主动停手。

### 1.2 明确不做的事(边界)
- ❌ 不读内存、不注入 DLL、不 hook 游戏进程、不解包客户端(仅限查询公开资料)。
- ❌ 不破坏服务器、不刷漏洞、不传播给他人、不与商业变现挂钩。
- ❌ 不做"全自动 24 小时无人值守工作室"形态; 以"个人研究 + 人机协同"为形态。
- ⚠️ 接受账号可能被封的风险, 使用测试账号。

### 1.3 与"传统脚本"的区别
| 维度 | 传统脚本(按键精灵/内存挂) | 本项目(AI 智能体) |
|---|---|---|
| 感知 | 内存/坐标硬编码 | 视觉(OCR+检测+VLM) |
| 决策 | 固定脚本 if-else | LLM 规划 + 状态机骨架 |
| 知识 | 写死在代码里 | 知识库 + 记忆, 可增量学习 |
| 异常 | 崩溃/卡死 | 反思重试、人工接管、GM 应答 |
| 扩展 | 改代码 | 派发自然语言任务 |

---

## 2. 现状调研: 开源项目与视频参考 —— 调研结论

> 一句话落地路径: **KenYu 仓库做四肢 → GroundingDINO/YOLO 换掉模板匹配做眼睛 → OmniParser/OS-Atlas 管 UI 与弹窗 → LLM(规划+技能库+拟人对话)做大脑 → TerraBlind 式快循环做 boss 小脑 → MineWright 手册做拟人输出层。**

### 2.1 通用 LLM 游戏智能体(借鉴架构)
| 项目 | 定位 | 可借鉴点 | 局限 |
|---|---|---|---|
| [Voyager](https://github.com/MineDojo/Voyager) | Minecraft 终身学习里程碑 | **技能库 + 自动课程 + 迭代反馈**三件套, 直接抄技能库模式 | 依赖游戏 API/文字状态, 非纯视觉 |
| [Cradle](https://github.com/BAAI-Agents/Cradle) ([论文](https://ar5iv.labs.arxiv.org/html/2403.03186)) | 首个"截图进、键鼠出"通用计算机控制 | **六大模块流水线(信息收集/反思/任务推理/技能策展/动作规划/记忆)与我们架构最接近** | 秒级延迟, 无法应对 boss 战高频操作; 已停更 |
| [PokéAgent](https://github.com/sethkarten/continual-harness) ([论文](https://arxiv.org/abs/2603.15563)) | 宝可梦速通基准 | 手写规则引擎负责底层可靠操作(寻路/战斗), LLM 只做高层决策; 长时间挂机上下文压缩策略 | 回合制, 无实时压力 |
| [JARVIS-1](https://github.com/CraftJarvis/JARVIS-1) | Minecraft 多任务 | **规划器(慢)与控制器(快)解耦** | 依赖 MC 内部 API; 学术原型 |
| [VARP](https://varp-agent.github.io/) ([论文](https://arxiv.org/html/2409.12889)) | 纯视觉 ARPG(《黑神话:悟空》) | 三库架构(situation/action/human-guided); 人类操作轨迹蒸馏为动作模板 → 对标"打 boss 技能组合" | 代码未开源, 只能读论文。注: 此 VARP 非微软出品 |
| [Agent S](https://github.com/simular-ai/Agent-S) | 开源计算机使用智能体 | 经验库 + grounding 模型工程实现, 工程化程度高 | 面向桌面软件, 游戏画面无优化 |
| [GITM](https://github.com/OpenGVLab/GITM) | Minecraft 文本知识驱动 | 任务分解与状态追踪写法 | 纯文本, 已停更 |
| World of Bits / MiniWoB | 2017 网页操作基准 | 证明"像素进+键鼠出"范式可行 | 概念参考 |
| Lumine-Agent(字节)/GameScaling(米哈游/清华, [报道](https://m.163.com/dy/article/LAVSQNOT0511AQHO.html)) | 工业界 VLA 玩 20+ 游戏 | 证明"游戏画面→键鼠序列"端到端可行 | 权重未开源/未针对 MMO |

### 2.2 视觉/UI 零件(我们的感知流水线组件)
- [OmniParser](https://github.com/microsoft/OmniParser)(微软): 截屏→可点击元素框+局部语义; 用于冒险岛 UI(技能栏/背包/对话框/GM 弹窗)结构化标注。
- [UI-TARS](https://github.com/bytedance/UI-TARS)(字节, 1.5-7B 开源): GUI 原生智能体模型, 直接输出结构化动作 → **"小脑"候选**, 需游戏画面微调。
- [ShowUI](https://github.com/showlab/ShowUI): 同生态, 可二选一。
- [OS-Atlas](https://github.com/OS-Copilot/OS-Atlas)(4B/7B): 动作接地到屏幕坐标, 解决"VLM 报坐标不准"痛点。
- [GroundingDINO](https://github.com/IDEA-Research/GroundingDINO): 开放词汇检测 → **怪物/传送门/NPC 检测首选**(文字 prompt 零样本出框, 20ms 级), 比模板匹配泛化强。

### 2.3 MapleStory/2D 横版 MMO 现有开源(核心可抄区)
| 项目 | 价值 | 备注 |
|---|---|---|
| [KenYu910645/MapleStoryAutoLevelUp](https://github.com/KenYu910645/MapleStoryAutoLevelUp) | **"四肢"起点, 建议直接 fork**: 纯视觉(OpenCV+模拟键盘)、小地图定位、怪物模板匹配、路线巡逻+录制器(F1-F4 边玩边录)、自动喝药、解符文、卡住检测 | 无 LLM; 模板匹配对皮肤/缩放敏感 |
| [Kisnnnnn/maplestory-auto-ds](https://github.com/Kisnnnnn/maplestory-auto-ds) | 国服 v079/v083: WGC 窗口捕获(遮挡也能截)、4 种移动模式、**卡住检测+反向跳跃脱困 watchdog**、**"测谎报警"功能(GM 弹窗感知)** | **作者被封 3 个号的实战教训, 必读 README/issue** |
| [foreveryuim/MapleStoryAutoLevelUp-Optimized](https://github.com/foreveryuim/MapleStoryAutoLevelUp-Optimized) | KenYu 加固版: 检测阈值工程化打磨("safer input control") | 对比 diff 学习阈值调优 |
| [Aynamuk/MapleStoryAutoLevelUp-CN](https://github.com/Aynamuk/MapleStoryAutoLevelUp-CN) | 国服怀旧服中文版, 血蓝监控+自动喝药三模块可直接移植 | 无 LLM |
| [TinForge/MS-ML-Bot](https://github.com/TinForge/MS-ML-Bot) | YOLOv5n 实时检测(玩家/怪物/地面/梯子) | 证明 YOLO 系跑冒险岛实时检测可行 |
| [TerraBlind](https://github.com/Reisenbug/TerraBlind)(MIT) | **"打 boss"架构现成答案**: LLM 慢循环(规划/查Wiki/写JS策略) + Jev 快决策模型(boss 走位逐帧) + 执行层(寻路/瞄准/物理推演); 任务 DAG、Code-as-Policies、技能库、失败证据留存 | Terraria; 把感知层换成截屏即我们需要的设计 |
| 内存外挂生态(仅了解,不采用): qlvbrknp/maple-bot、abc21086999/maple_script、tanjeffreyz/auto-maple | 注入/封包方案, 必被检测 | 反例: 国服怀旧服监测"远程程序/虚拟机/按键精灵"([官方公告](https://mxdc.web.sdo.com/web2/newsContent.html?id=396049&CategoryID=8469)) |

### 2.4 中文社区 / B 站视频
- 《冒险岛大地图A星寻路》([BV148C4BfEcc](https://www.bilibili.com/video/BV148C4BfEcc), 10.5万播放): 图色脚本阶段性总结, 地图拼接+A* 寻路, 明确推荐 KenYu 仓库 —— 中文圈最贴近的资料。
- 《NVIDIA 的新 AI: 掌握 Minecraft 速度提升 15 倍!》([BV1wo4y1N7Zk](https://www.bilibili.com/video/BV1wo4y1N7Zk)): Voyager 官方演示中文解说, 理解"技能库"最直观。
- Cradle 玩《荒野大镖客2》演示: [机器之心图文](https://new.qq.com/rain/a/20240313A05OIR00) + [官方项目页](https://baai-agents.github.io/Cradle/)。
- 《Lumine 2: 首个能够完整通关 3A 游戏的通用 AI 智能体》([BV1eh1oz7E8a](https://www.bilibili.com/video/BV1eh1oz7E8a)): 效果上限参考(原神 14.3 小时通关蒙德主线)。
- TerraBlind boss 战实录: [大师模式肉前全 boss](https://www.bilibili.com/video/BV1Boe26JEh4)、[14分钟速通肉山](https://www.bilibili.com/video/BV1PmbP6ZEJc)。

### 2.5 拟人化/反检测公开资料
- [MineWright HUMANIZATION_TECHNIQUES.md](https://github.com/SuperInstance/MineWright/blob/main/docs/research/HUMANIZATION_TECHNIQUES.md): 最系统的实操手册, 反作弊阈值: 鼠标速度方差<10、按键间隔<10ms、点击坐标方差<±1px 即可疑。
- [Human-AI Collaborative Bot Detection in MMORPGs](https://browse-export.arxiv.org/pdf/2508.20578): 刷怪机器人行为检测研究 → 路线与在线时长也必须加随机。
- 国服 GM 盘查现状: 怀旧服随机弹**图形验证码/测谎弹窗, 倒计时仅 3 秒**([消费保案例](https://www.xfb365.com/tousu/collective/378596)); 私服 GM 多为人工私聊盘问 → 常驻"弹窗检测器"+ LLM 拟人应答(延迟 5-30 秒回复)。

### 2.6 Top 5 必看资料
1. [KenYu910645/MapleStoryAutoLevelUp](https://github.com/KenYu910645/MapleStoryAutoLevelUp) —— 直接 fork 的视觉四肢底座。
2. [TerraBlind](https://github.com/Reisenbug/TerraBlind) + [boss 战视频](https://www.bilibili.com/video/BV1Boe26JEh4) —— 打 boss 三层架构现成答案。
3. [MineWright 拟人化手册](https://github.com/SuperInstance/MineWright/blob/main/docs/research/HUMANIZATION_TECHNIQUES.md) —— 反检测参数清单。
4. [Cradle 论文](https://ar5iv.labs.arxiv.org/html/2403.03186) —— 截图进键鼠出完整流水线。
5. [Voyager](https://github.com/MineDojo/Voyager) + [中文解说 BV1wo4y1N7Zk](https://www.bilibili.com/video/BV1wo4y1N7Zk) —— 技能库+自动课程+迭代反馈。

---

## 3. 总体架构(自研设计)

### 3.1 分层架构

```
┌─────────────────────────────────────────────────────────────┐
│ 任务层  用户/调度器派发自然语言任务 → 任务队列 → 结果报告       │
├─────────────────────────────────────────────────────────────┤
│ 决策层  LLM Agent: 规划(Planner) / 执行调度(Executor) /       │
│         反思(Critic·Reflexion) / 聊天应答(Responder)          │
│         ↓ 调用工具(actions)                    ↑ 状态快照     │
├─────────────────────────────────────────────────────────────┤
│ 记忆层  工作记忆(当前帧状态/目标/最近事件)                      │
│         情景记忆(会话轨迹, 向量化)  ←──→  知识库 RAG          │
│         语义记忆(地图/怪物/职业/技能/道具)                     │
│         程序记忆(技能库 skill library: 参数化函数+自然语言SOP) │
├─────────────────────────────────────────────────────────────┤
│ 感知层  截屏(30+FPS) → CV管线(OCR/检测/小地图解析/状态读取)    │
│         → 结构化世界状态 JSON + 事件流(掉血/进图/GM消息...)    │
├─────────────────────────────────────────────────────────────┤
│ 执行层  动作执行器: 移动/跳跃/攻击/技能/吃药/传送/聊天打字      │
│         ↓(经拟人层整形)                                       │
│ 拟人层  轨迹生成(贝塞尔+噪声)/节奏随机/反应时分布/作息/AFK      │
│         GM 检测与应答(优先级最高, 可抢占其他行为)              │
├─────────────────────────────────────────────────────────────┤
│ 输入注入(方案 A/B/C, 见第 7 章)                               │
├─────────────────────────────────────────────────────────────┤
│ 监控层  心跳、日志回放(截图+决策)、异常熔断、远程控制台         │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 核心设计原则

1. **双环控制(快环 + 慢环)**
   - 快环(反应性, 10~100ms): 纯规则/轻模型 —— 血少自动吃药、被打自动反击、掉线重连、GM 消息立即停手。不经过 LLM。
   - 慢环(认知性, 0.5~5s): LLM 规划 —— 去哪、打什么、换什么技能循环、异常策略。
   - 理由: LLM 延迟(本地 VLM 数百 ms ~ API 秒级)不可能做战斗反应; 真人也是"反射 + 思考"两层。

2. **状态机骨架 + LLM 大脑**
   - 每个任务模板对应一个有限状态机(寻路→接怪→输出循环→拾取→补给→返回), 状态迁移由规则保证安全;
   - LLM 只在"状态迁移决策点"和"异常分支"介入, 而不是每帧都问。
   - 理由: 纯 LLM 自由操作在 2D 横版战斗里会大量乱跳乱按; 纯状态机则失去泛化能力。

3. **感知与决策解耦**
   - 感知层持续跑(轻量管线 30+FPS, 输出世界状态 JSON 缓存 + 事件流);
   - 决策层按需取快照/订阅事件; 两进程间用共享内存/ZeroMQ 通信, 避免 Python GIL 互踩。

4. **一切行为可回放可审计**
   - 每帧截图抽帧存档 + 决策日志(状态→思考→动作), 用于调试、复盘、人工标注数据集(反哺检测模型训练)。

5. **知识即数据, 数据即资产**
   - 地图/怪物/职业/技能/路线全部存成结构化数据 + 文档, 与代码分离; 游戏内新学到的东西自动沉淀进知识库。

### 3.3 数据流(端到端)

```
屏幕 ──采集──> 帧队列 ──轻量CV──> 世界状态缓存(JSON: 位置/血量/怪物/小地图/地图名/聊天)
                                        │(事件: 掉血>阈值 / GM消息 / 进新图 / 掉落物)
                                        ▼
                            决策循环(tick 或 事件驱动)
  状态快照 + 知识库RAG上下文 + 记忆摘要 ──> LLM ──> 动作计划(高层)
                                        ▼
                      动作执行器 → 分解为底层原语(move_to/jump/attack/skill(n))
                                        ▼
                      拟人层整形(轨迹/节奏/延迟) ──> 输入注入 ──> 游戏
```

---

## 4. 感知层设计 —— 调研结论

### 4.1 屏幕采集
- **推荐: dxcam(DXGI Desktop Duplication 后端, 1080p 60–120fps, 环缓冲+零拷贝)**; 备选 WGC(dxcam `backend="winrt"`)、mss。
- 依据: DDA 在 240Hz 输出上实测 239 FPS vs mss(GDI BitBlt) 75.87 FPS; DDA 直读 GPU 显存, CPU 占用极低。多显示器用 `device_idx/output_idx` 指定; 窗口被遮挡(非最小化)用 WGC(DWM 合成仍能采到)。
- **最小化窗口采不到** → 虚拟显示器方案(游戏始终"渲染可见"于虚拟屏)或保持窗口遮挡但非最小化 + WGC。OBS 虚拟摄像头引入 1–3 帧编码延迟, 不进闭环。
- 预估: 采集 0–8ms(120Hz 帧间隔)+拷贝 <1ms; CPU<3%, GPU≈0。

### 4.2 OCR
- **推荐: PP-OCRv5(det+rec) 经 RapidOCR(ONNX, CPU) 只跑固定 ROI**; 高频数字 ROI 转 TensorRT。
- 核心策略: **从不全屏 OCR** —— 只切 ROI(地图名条/聊天框/血蓝数字/怪物头顶伤害数字), 单 ROI 5–15ms。全屏 OCR 在 4090 上也要 300ms 级(实测基准)。
- 细节: 伤害数字用"数字白名单+跨 3–5 帧多数投票"去抖; 聊天/地图名 2–5Hz 低频识别, 地图名只在换图瞬间事件触发。

### 4.3 目标检测与跟踪
- **推荐: YOLO11s/m(640, TensorRT FP16)+ ByteTrack**; 静态 UI/传送门用 matchTemplate 多尺度金字塔(<1ms)。
- 依据: YOLO11 官方 T4-TRT10 实测 11n 1.5ms / 11s 2.5ms / 11m 4.7ms(4090 更快); ByteTrack 在 MOT17 上仅比 BoT-SORT 低 1.9pt 但无需 ReID。
- **数据量**: 3–5 类(角色/怪物/传送门/掉落物/NPC), 1000–3000 张标注帧(≈1–5 万实例)可达 mAP50>0.85。半自动流水线: ①官方 sprite 素材贴图合成正样本(maplestory-auto-ds 用素材模板+0.46 阈值实测可刷怪); ②COCO 预训练 YOLO/GroundingDINO 预标 → Label Studio/CVAT 修正; ③ByteTrack 传播框只标关键帧; ④加"无怪帧"负样本 + 伤害数字/特效扰动增强。
- **小地图**: 固定 ROI+模板匹配定框, 颜色分割玩家黄点/怪物点/传送门点 → 全局坐标, 与屏幕检测局部坐标对齐。

### 4.4 多模态 VLM(慢环)
- **推荐: 本地 Qwen3-VL-4B/8B(或 Qwen2.5-VL-7B-AWQ)+ vLLM 只做"慢环"**; UI 定位用 UI-TARS-1.5-7B。
- 依据: vLLM 实测 Qwen2.5-VL-7B(A100) 132 tok/s、单请求约 2s → 进不了 100–500ms 环, 定位为 **0.5–2Hz 慢环或事件触发**(换图/任务更新/聊天/死亡)。UI-TARS-1.5-7B 在 ScreenSpot-Pro 定位 61.6(OpenAI CUA 仅 23.4), 直接输出点击坐标。
- GPT-4o 单图 0.5–2s、单图约 $0.015 起且需联网 → 长期挂机成本不可接受, 仅离线对比用。
- **混合调度**: 30Hz 热环=传统 CV; VLM 由状态机触发 + CV 低置信升级; VLM 结论回写为规则/模板缓存, 同场景不再调用。

### 4.5 低延迟闭环工程要点
- 采集(dxcam C++ 内核)与 TensorRT 推理天然释放 GIL, 仍按 采集→视觉→决策→执行 拆 4 进程隔离抖动; 热循环 `gc.disable()`、预分配 numpy、零拷贝 `grab_view`。
- 建议: TensorRT 推理服务用 C++ 进程(单 CUDA 上下文 + CUDA Graph); 决策层留 Python。
- IPC: 帧走共享内存环缓冲(`multiprocessing.shared_memory`, 零拷贝 µs 级); 命令/事件走 ZeroMQ(ipc:// RTT≈10µs; gRPC≈1ms 仅跨机用)。

### 4.6 冒险岛 2D 识别实战技巧
- 小地图: 右上固定 ROI; 玩家=高亮箭头/黄点, 怪物=红/黄点, 传送门=蓝点; [auto-maple-plus](https://github.com/ckwon10/auto-maple-plus) 用四叉树记录布局+A* 寻路。
- 地图名: 进图顶部短暂浮现, 事件触发 OCR 一次并缓存, 勿逐帧识别。
- 血蓝条: **固定坐标算红/蓝像素占比比 OCR 更快更稳**, 数字仅做校验。
- 掉落物: 金币袋/装备图标模板匹配 + 发光高亮色彩分割。

### 4.7 感知层技术栈总表
| 层 | 推荐 | 备选 | 延迟/开销 |
|---|---|---|---|
| 采集 | dxcam(DXGI DDA, 60–120fps 零拷贝) | WGC(dxcam winrt)/mss | 0–8ms, CPU<3% |
| 检测 | YOLO11s/m TRT FP16@640 | YOLOv10n(NMS-free)/YOLOv8s | 2–5ms GPU |
| 跟踪 | ByteTrack | BoT-SORT(需 ReID) | <1ms CPU |
| OCR | PP-OCRv5(RapidOCR ONNX) 仅 ROI | PaddleOCR-TRT/EasyOCR | 5–15ms/ROI |
| 静态UI | matchTemplate 多尺度 | 小分类模型 | <1ms |
| VLM 慢环 | Qwen3-VL-4B/8B + vLLM(AWQ) | Qwen2.5-VL-7B / 云端 GPT-4o | 0.5–2s, 异步 |
| UI 定位 | UI-TARS-1.5-7B | OmniParser + VLM | 0.5–2s, 按需 |
| IPC | 共享内存环缓冲 + ZeroMQ | gRPC(跨机) | <0.1ms / 10µs |

### 4.8 端到端延迟预算(1080p, RTX 4090)
| 环节 | 耗时 | 备注 |
|---|---|---|
| 采集 dxcam@120Hz | 0–8 ms | 帧间隔约 8ms |
| 共享内存传输 | <0.1 ms | 零拷贝 |
| YOLO11s 检测+后处理 | 2–5 ms | TRT FP16 |
| ByteTrack 关联 | <1 ms | CPU |
| OCR(5–10 ROI 并行) | 5–15 ms | PP-OCRv5 ONNX |
| 模板匹配+小地图 | 1–3 ms | OpenCV |
| 决策(规则 FSM) | 1–5 ms | Python 进程 |
| 输入注入(硬件 HID) | 1–15 ms | 见第 7 章 |
| **热循环合计** | **约 25–50 ms** | 20–40Hz, 满足 30+ FPS |
| +VLM(事件触发, 异步) | +500–2000 ms | 不阻塞热环 |

> 结论: 纯 CV 热环端到端 25–50ms, 优于 100–500ms 目标; VLM 作为异步慢环叠加, 不牺牲敏捷性。你的高配机器完全够用, 瓶颈在决策层设计而非硬件。

感知层输出契约统一为附录 A 的 `WorldState` JSON(快照式供慢环、事件式供快环两种消费方式); 感知层只负责"看得准", 不负责"怎么玩"。

---

## 5. 决策层与 Agent 框架 —— 调研结论

> 完整报告: [docs/框架选型.md](docs/框架选型.md)。一句话结论: **LangGraph 做决策编排 + Voyager 式可执行技能库 + SQLite(结构化)+Qdrant/Chroma(向量)双存储 + bge-m3 本地嵌入 + ReAct/Reflexion 任务闭环 + Redis Streams 解耦感知/执行层, 单机多进程起步。**

### 5.1 编排框架对比与推荐
| 框架 | 状态管理 | 工具调用 | 人机协同(HITL) | 中文资料 | 生产可用 | 学习曲线 |
|---|---|---|---|---|---|---|
| LangGraph | 图+checkpointer 持久化、断点续跑、time-travel | 节点/工具, 原生循环 | interrupt() 原生暂停/审批/改状态 | 官方英文+社区中文镜像 | 高(Uber/Klarna 等) | 陡 |
| OpenAI Agents SDK | Session 持久化 | 函数工具(Pydantic)+MCP | 内置 | 官方含简体中文 | 高(轻量) | 平缓, 偏绑 OpenAI |
| smolagents | 进程内状态 | CodeAgent"代码即动作"/JSON 工具 | plan 定制 | 文档含中文 | 中(核心约千行) | 平缓, 模型无关 |
| CrewAI | Crew/Task/Flow | 内置工具 | 有 | 一般 | 中(黑盒、耗 token) | 平缓 |
| AutoGen/AG2 | 消息驱动 | 对话式 | 弱 | 少 | 研究性质 | 陡 |
| MetaGPT | SOP 流水线 | 面向软件开发 | 弱 | 少 | 不适配实时游戏 | 陡 |

**推荐: LangGraph 为主, smolagents 做快速原型。** 理由: 打怪/赶路本质是"状态×条件→动作"转移结构, checkpointer 支持断线恢复/失败回放/人工接管(interrupt), 正对应本项目"异常停下等人工"的起步形态。

### 5.2 技能库三层设计(Voyager 式混合)
1. **L0 原子动作** = 现有 control/keys + perception 原语(移动/攻击/吃药/传送);
2. **L1 复合技能** = 参数化 Python 函数, 自带前置条件与验证器;
3. **L2 规划脚本** = LLM 用 L0/L1 编排。
- 技能注册表(YAML/SQLite): name / description(向量检索用) / params_schema / preconditions / verify / rollback / success / fail 计数。
- 新技能产生: 任务成功轨迹 → LLM 抽象成 L1 函数 → 沙箱试运行+验证器 → 入库; 失败不入库并记失败经验; 执行前查前置条件, 执行后跑 verify, 连续失败熔断回滚。

### 5.3 记忆: 自研轻量四层(不引入完整记忆服务)
- 工作记忆(任务上下文, 进程内+Redis) / 情景记忆(轨迹 JSONL+SQLite, 可向量检索) / 语义记忆(事实, SQLite 结构化+向量) / 程序记忆(技能库+任务模板+规则)。
- 借鉴三点: Mem0 的"更新不追加(冲突则改写)"、Letta 的分层注入与 token 预算、Zep 的 valid_at/invalid_at 双时态字段。
- 若主栈定 LangGraph, 可用 LangMem 做类型化写入。

### 5.4 向量库与嵌入
- 向量库: **Qdrant(Docker)长期 / Chroma 嵌入式起步**(私服知识量级万级 chunk, 任何库都够, 选运维最省的); FAISS 无持久化, Milvus 运维重。
- 嵌入: **bge-m3**(MIT, 1024 维, dense+sparse 双路, 中文检索 ndcg@10 73.9) + **bge-reranker-v2-m3 精排**, dense+BM25 混合检索(RRF 融合)。
- "地图-怪物-等级-传送路线"是确定性关系数据 → **SQLite 主表+外键 + YAML 人可编辑源仓库 + 向量索引兜底**; Neo4j 图谱推迟(出现多跳查询且规模变大再引入)。

### 5.5 RAG 检索时机(成本敏感, 不能每轮全注入)
- 任务开始: 按模板关键词(map/mob)先查 SQLite 精确匹配, 向量 top-k 兜底, 一次性注入;
- 决策循环: 仅"找不到路/未知实体/无技能可用"时按需检索(工具触发);
- 反思后: 检索历史经验(情景记忆);
- **注入预算 ≤1.5–2K token**, 优先级: 程序规则 > 当前任务 > 事实 > 情景。

### 5.6 任务系统闭环
- 任务(自然语言+JSON 模板)→ **分解**(子目标) → **执行**(ReAct: 观察→推理→动作) → **验证**(血量/坐标/击杀数) → **反思**(Reflexion: 失败原因写入情景记忆) → **沉淀**(轨迹→技能/知识更新)。
- 模板库 tasks/*.json 参数化(Pydantic 校验), 与现有任务 DSL 同构。
- 容错: 子目标重试(指数退避 ≤3 次) → 连续失败熔断 → LangGraph interrupt 人工接管 → 轨迹归档复盘; 安全守卫(guard)优先级最高, 可无条件打断 LLM。
- **混合控制(推荐)**: 外层有限状态机(IDLE→PLAN→NAVIGATE→COMBAT→LOOT→REFLECT, 硬转移: 死亡/掉线/HP 过低), 状态内 LLM 自由规划微操作。

### 5.7 工程形态
- 关键库: langgraph、langchain-openai/litellm、pydantic v2、structlog、redis-py、sqlalchemy、qdrant-client/chromadb、FlagEmbedding、httpx。
- 解耦: 感知/执行层(游戏机侧进程)与决策层经 **Redis Streams**(状态快照事件+动作指令)通信; 单机高性能路径用共享内存; 跨机再升 gRPC/NATS。
- 部署: 单机多进程起步(Docker Compose: bot + agent + Redis + SQLite + Qdrant)。

### 5.8 与现有项目对齐的落地顺序
1. **阶段 1(现在)**: 沿用现有 inbox 任务 DSL + SQLite/YAML 知识库, 零新基建;
2. **阶段 2**: 引入 LangGraph 常驻决策进程 + Redis Streams + Qdrant/bge-m3;
3. **阶段 3**: 上线 Voyager 式技能生成与 Reflexion 反思闭环。

---

## 6. 记忆与知识系统(自研设计)

### 6.1 四层记忆
| 层 | 内容 | 实现 | 生命周期 |
|---|---|---|---|
| 工作记忆 | 当前目标、位置、血量、最近 N 条事件、已用技能 | 内存 dict / 结构化 JSON | 单次任务 |
| 情景记忆 | "昨天在蚂蚁洞刷怪 2 小时, 经验 X" 类轨迹 | 会话日志 + 向量库 | 长期 |
| 语义记忆 | 地图/怪物/职业/技能/道具/服务器常识 | 结构化 YAML+SQLite + 向量索引 | 长期, 人工+自动增补 |
| 程序记忆 | "如何从自由市场去蚂蚁洞" 类操作流程 | 技能库: 参数化函数 + 自然语言 SOP | 长期, 自动沉淀 |

### 6.2 常识知识库(储备区)的组织
```
data/knowledge/
├── server/            # 私服常识: 版本、倍率、规则、活动、频道、市场
│   ├── rules.md       # 服务器规则(什么算违规脚本, GM 检查习惯)
│   └── facts.yaml     # 结构化事实(倍率/等级上限/传送NPC等)
├── maps/              # 一张图一个文件
│   ├── 蚂蚁洞.yaml     # id/名称/怪物表/等级/相邻图/传送方式/注意点
│   └── ...
├── monsters/          # 怪物: 名称/等级/HP/经验/掉落/刷新图/弱点
├── classes/           # 职业: 转职、主攻技能循环、加点、Buff 链
├── skills/            # 技能: 键位、冷却、范围、使用场景
├── npcs/              # NPC: 位置、功能(传送/任务/商店)
├── items/             # 关键道具: 药水、回城卷、装备
├── tasks/             # 任务模板: 参数化任务定义(见 8.2)
└── routes/            # 路线: from→to 的移动 SOP(经哪张图、走哪个传送门)
```
- 每类数据 = 一份 YAML 结构化表 + 一篇 markdown 人话说明; 索引层做向量化供 RAG。
- **写入方式三种**: ①人工编写(初始化) ②游戏内 LLM 观察后提议新增, 经人工确认入库 ③任务成功后自动沉淀(见 8.4)。
- **版本管理**: 全部进 git, 支持回滚"学坏的知识"。

### 6.2.1 WZ 数据红利(项目独有优势)
v083 客户端 WZ 资源(Map.wz/Mob.wz/Skill.wz/Quest.wz/Npc.wz)包含**完整且确定**的地图几何(平台 foothold/绳索/梯子/传送门)、怪物刷新点、NPC 站位、技能数据 —— 可离线解析成 SQLite 作为语义记忆的地基, 视觉只做定位校准。这是比纯视觉瞎猜强一个量级的起点, 数据结构见 [docs/WZ数据设计.md](docs/WZ数据设计.md)。

### 6.3 知识图谱还是向量检索?
- 结构化关系(地图相邻、怪物在哪图、职业技能列表)用 SQLite/轻量图(SQLite 递归 CTE 或 NetworkX)查精确关系;
- 模糊常识("哪个图适合 30 级法师练级")用向量检索 + LLM 归纳;
- 结论: **结构化为主, 向量为辅, 混合检索(hybrid)**, 具体选型见第 5 章调研。

### 6.4 迭代学习闭环
```
玩游戏 ──失败/成功──> 反思(LLM: 为什么失败/有什么新知识)
                         │
                         ▼
              知识提案(结构化条目 + 证据截图)
                         │
              人工/自动审核(规则校验 + 阈值) ──通过──> 入库 & 重建索引
                         │
              失败 ──> 丢弃或标记待人工处理
```

---

## 7. 执行层与拟人化(含 GM 应对) —— 调研结论

### 7.1 输入注入方式对比(调研核实)

| 方式 | 检测原理与难度 | 输入延迟 | 复杂度 | 成本 |
|---|---|---|---|---|
| pyautogui / SendInput | 事件带 `LLKHF_INJECTED` 标志, 游戏可用 `GetMessageExtraInfo()` 识别"软件来源", **极易被检测** | ≈0ms | 极低 | 0 |
| Interception 驱动 | 内核态驱动, 无注入标志, **中低**; 但驱动本身可被反作弊扫出并拦截(Fortnite/Rust/Apex 直接弹 "Please Close Interception"), **中高** | ≈0ms | 中 | 0 |
| 硬件 HID(Arduino Leonardo/Teensy 串口转发) | 真实 USB HID 设备, 客户端无软件痕迹, **难检测**; 仅剩"节奏太机械"类服务端行为特征 | 1–15ms | 中 | 30–100 元 |
| 双机 KVM(采集卡 + 硬件键鼠模拟器) | 游戏机 100% 纯净, **最难检测** | 采集 30–80ms + 输入数 ms | 高 | 300–1000 元 + 第二台主机 |

> 关键事实: Windows 能区分真假输入(`KBDLLHOOKSTRUCT.flags` 注入位、`GetMessageExtraInfo` 元数据), SendInput 系对反挂是"明牌"; 硬件 HID 与双机方案从物理层消除该特征。

### 7.2 屏幕采集的检测风险(重要补充)
- 单机截屏本身通常不会被"检测到", 但: ①客户端可能用 `SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE)` 使窗口对截图变黑; ②抓窗口句柄/前台 hook 会被日志化; ③与游戏同目录的工具、调试器、可疑进程名是登录器扫描对象。
- **单机降险要点**: 游戏窗口模式 + DXGI Desktop Duplication 捕获整个桌面(无 hook、不要目标窗口句柄) + AI 进程独立命名/独立目录 + 不做任何注入。
- **双机更稳的原因**: 画面走 HDMI 物理分路进采集卡, 游戏机内不存在任何截屏 API 调用/hook/AI 软件 → 检测面从"软件痕迹"降为纯"服务器侧行为数据"。

### 7.3 拟人化细节(按重要性排序)
1. **鼠标轨迹**: 贝塞尔曲线 + 随机控制点 + 过冲回摆 + 加减速(Fitts 定律), 杜绝直线瞬移; 参考 [bezmouse](https://github.com/vincentbavitz/bezmouse)。
2. **按键节奏**: 高斯抖动(基准 ±5–15%)、随机事件用泊松过程; 按键时长方差 20–50ms, 间隔勿 <10ms。
3. **反应时间**: 视觉刺激 250–500ms、选择反应 400–800ms; 对数正态/截断正态 + 下限 150ms 钳位, 绝不零延迟。
4. **点击位置偏移**: 目标中心高斯偏移 ±2–3px("<±1px 恒定"即机器特征)。
5. **错误注入**: 2–5% 概率点错/走错/提前收招(熟练玩家也有 1–3% 错误率)。
6. **时段与休息**: 随机 AFK、休息 30–120s、会话疲劳模型(越久越慢、错误越多); **每日在线 ≤8 小时**, 避开凌晨整段无缝挂机。
7. **决策噪声**: 概率状态机替代确定循环, 同一局面偶尔换打法(换图/换技能顺序)。

### 7.4 GM 验证应对(标准剧本)
1. **检测层**: 聊天区 OCR + 关键词(GM/管理员/系统提示样式/私聊颜色), 可加声音提醒转人工。
2. **收到 GM 消息**: ①立即暂停一切游戏输入; ②LLM 生成简短、口语化、带个人习惯的中文应答(禁止模板化, 允许语气词/错别字); ③按真人打字速度输出(字符间隔 80–150ms、偶发停顿); ④GM 持续追问/跟随/要求做动作 → 逐级降级: 发呆 → 回城 → 下线, 绝不"边答边刷怪"。
3. **反面教材**: 不回应私聊 = 脚本铁证; "收到消息立刻下线"也是经典机器人行为。私服常用"随机 5% 概率弹验证 + 60 秒内回话"机制 → 必须内建**验证应答 + 失败即停看门狗(Emergency Mode)**。

### 7.5 A/B/C 三档方案(决策项 #1)

| 方案 | 构成 | 成本 | 被检测风险 | 复杂度 | 延迟 |
|---|---|---|---|---|---|
| **A 单机软件** | 截屏 + LLM + pyautogui/SendInput | ≈0 | **高**(注入标志+行为特征双暴露) | 低 | ≈0ms |
| **B 单机硬件 HID** | 截屏 + LLM + Leonardo/Teensy 串口注入 | 30–100 元 | 中低(仅剩行为特征) | 中 | 1–15ms |
| **C 双机硬件隔离** | 游戏机纯净 + HDMI 采集卡 + 控制机 AI + 硬件键鼠模拟器 | 300–1000 元 + 主机 | **最低**(客户端零痕迹) | 高 | 30–80ms |

> **推荐**: 长期稳定 → **C**; 快速验证原型 → **B**(性价比拐点); **不建议任何长期使用 A**。
> 注意 B/C 共同前提: 拟人化仍必须做 —— 输入再"真"也救不了"24小时打怪、固定按键间隔、零偏差路径"这类行为特征。

### 7.6 执行层设计(自研补充)
- 执行层对外只暴露高层原语: `move(x,y)`, `jump()`, `attack()`, `skill(n)`, `use_item(slot)`, `teleport(map)`, `chat(text)`, `stop()`(最高优先级, 硬中断当前行为)。
- GM 事件进入**全局最高优先级中断通道**: 触发 → 立即 `stop()` → 应答状态机(观察→拟人打字回复→等待→恢复或下线)。
- 拟人参数(反应时分布、轨迹参数、休息策略)全部集中在 `configs/` 配置, 不散落各处。

---

## 8. 任务派发与学习闭环(自研设计)

### 8.1 任务入口(三层)
1. **指令式**: "去勇士部落打野猪 30 分钟" —— 日常刷怪。
2. **目标式**: "把等级练到 50 级" —— LLM 自行分解子目标。
3. **副本/Boss 式**: "去打扎昆" —— 走任务模板状态机(组队准备→进图→阶段应对→拾取)。

### 8.2 任务模板(Task Template)
```yaml
id: grind.monster
name: 定点刷怪
params:
  target_map: 蚂蚁洞
  monster: 僵尸蘑菇
  duration_min: 30
  max_risk: 允许死亡 0 次
fsm: [前往地图, 找刷新点, 输出循环, 拾取, 补给判定, 撤离判定]
success_criteria: [持续时间达标, 或背包满]
failure_criteria: [死亡次数超限, 卡图超时, 被GM约谈]
```

### 8.3 执行循环(每任务)
`派发(解析参数) → 匹配模板 → 实例化状态机 → 慢环规划(路线/技能循环) → 快环执行 → 事件中断(死亡/GM/掉线) → 反思(产出: 经验摘要 + 知识提案)`

### 8.4 学习沉淀(从"做过"到"会做")
- 任务成功后自动产出: 路线记录(可入 routes/)、效率数据(每分钟经验, 入 monsters/)、技能循环表现(入 skills/)。
- 新任务类型: 第一次由人带/人工观察 → LLM 总结 SOP → 提案为新任务模板 → 第二次尝试 → 稳定后正式入库。
- 知识版本化 + 人工审核闸门(避免学坏: 例如学成"回城卖垃圾每小时一趟"的低效习惯)。

---

## 9. 落地路线图(Phases)

| 阶段 | 目标 | 关键交付 | 验收标准 | 预估 |
|---|---|---|---|---|
| **P0 基建** | 仓库/环境/选型定稿 | 目录骨架、依赖锁定、知识库脚手架、截图与标注工具 | 能半自动采集并标注截图; 知识库 YAML 可检索 | 1~2 周 |
| **P1 感知 MVP** | 看得懂 | 截屏→WorldState JSON; OCR(地图名/血量/聊天); 怪物检测 | 延迟达标(见 4.1); 地图名识别 ≥95%; 怪物漏检 ≤10% | 2~3 周 |
| **P2 执行 MVP** | 动得了 | 移动/跳跃/攻击/技能/吃药工具; 快环(掉血吃药/停止) | 手动指令可靠执行; 快环反应 ≤100ms | 2~4 周 |
| **P3 单任务闭环** | 玩得转 | "去X图刷Y怪N分钟"端到端; 小地图+传送门寻路; 反思入库 | 无人工干预完成 1 小时刷怪; 产出路线/经验记录 | 3~6 周 |
| **P4 任务扩展** | 会得多 | Boss 任务、跑图任务、任务系统模板扩展、技能循环优化 | 完成 2~3 类任务; 效率达到"真人躺平水平" | 4~8 周 |
| **P5 拟人与安全** | 像真人 | 轨迹/节奏/作息拟人、GM 应答、监控台、回放审计 | 30 分钟录屏人工盲测难辨脚本(操作层面); GM 场景演练通过 | 持续 |
| **P6 学习迭代** | 越玩越强 | 知识提案自动审核、多职业支持、效率调优 | 知识库覆盖主要练级路线; 新职业接入成本 ≤1 天 | 持续 |

> 总投入预估: 核心可用(到 P3)约 2~3 个月(单人业余)~1 个月(全职)。

### 9.1 与现有项目进度对齐(截至 2026-12)
- **已完成**: 蓝皮书 v0.1、bot 骨架(planner/executor + predicates + safety/guard + control/keys + perception bars/capture + world/graph)、inbox 指挥通道、任务 DSL(已实现 check/wait/rest/use/buff/kill)、单元测试, dry-run 跑通。
- **当前卡点**: 阶段 0 等待你提供服务器/角色信息与截图(见 [docs/阶段0信息清单.md](docs/阶段0信息清单.md))。
- **阶段映射**: 原 v0.1 阶段 0→本 P0; 阶段 1→P1+P2; 阶段 2(导航, 全项目最难)→P3; 阶段 3→P3; 阶段 4→P4; 阶段 5→P5+P6。
- **本蓝皮书 = v2.0**: 在 v0.1 基础上补齐感知层/Agent 框架/拟人化/合规四路调研; 原 [docs/蓝皮书.md](docs/蓝皮书.md) 保留为立项记录。

### 9.2 当前阶段基建优先级(2026-12-03 修订: 只做"必须有", 不做"以后优化")
已完成(本日):
1. **Git/GitHub 移植化** —— git 初始化、.gitignore(客户端/生成物/私密配置不入库)、`scripts/setup.ps1` 一键引导、[docs/开发环境.md](docs/开发环境.md) 多机约定。*多机迭代是本项目的硬需求, 成本极低, 优先级最高。*
2. **WZ 数据管线** —— `tools/wz_import/`(schema.sql + NDJSON 导入器 + 查询 CLI `py -m bot.world.cli` + 样例自测)。
3. **常识知识库地基** —— `wz_data/maple.sqlite` 分层表; **GMS v83 基线已入库: 4411 地图 / 1597 怪物 / 1733 NPC**(TaleryMS 为"大巨变之前"版本, 基线吻合)。
4. **客户端逆向记录** —— TaleryMS 客户端位于 `TaleryMS/`(不进 git), img 保护格式逆向结论与后继路线见 [docs/知识库/客户端数据解析.md](docs/知识库/客户端数据解析.md)。

立即做(不阻塞, 登录后):
5. 游戏内核对私服差异(倍率/传送门/刷怪点改动) → 记入 docs/知识库/, 不覆盖基线。
6. 客户端 img 解密(后台任务)或改用移动端资源包(若可提供 APK)。

**明确推迟(等"阶段 1 原地打怪闭环"跑通后再做)**: LangGraph 常驻决策、Redis Streams、Qdrant 向量库、bge-m3 嵌入、VLM 部署、检测模型训练 —— 全部属于"有了循环再优化"的件, 现在做只会让基建周期失控。

**导航方案已定稿(2026-12-04)**: 单图/跨图寻路均走"几何数据驱动"(foothold 平台几何 + 传送门图 + 跳跃物理标定), **不需要训练模型、不需要每张图人工标线**; 数据源优先开源 v83 服务端 wz.xml dump(HeavenMS 等)。详见 [docs/导航方案设计.md](docs/导航方案设计.md)。

### 9.3 新玩法需求登记(2026-12-04)
- **云端部署 + Web 控制台**(优先做): 家里高配机长期开机作私有云, 任意电脑浏览器安排任务(跑环/Boss/刷怪), 远程监控由用户自备软件负责。方案见 [docs/云端部署与Web控制台.md](docs/云端部署与Web控制台.md)。
- **每周跑环任务链**(私服特色, 每天20环, 6类任务+跳过/市场购买策略) 与 **每日 Boss 双开**(主号打+副号加BUFF, 双客户端) 已登记为长期常识需求。
- 设计分析见 [docs/玩法设计_跑环与每日Boss.md](docs/玩法设计_跑环与每日Boss.md); 知识模板见 [docs/知识库/跑环任务.md](docs/知识库/跑环任务.md) 与 [docs/知识库/Boss档案模板.md](docs/知识库/Boss档案模板.md)。
- 影响: 阶段 4(任务/Boss)升级为两玩法主线; 新增模块: 任务引擎扩展、多实例双开架构、协调器、市场/组队 UI 自动化、Boss 引擎(骨架均可离线先行)。

---

## 10. 风险与合规 —— 调研结论

### 10.1 ToS 与账号风险
- 官服与私服均禁止第三方自动化; 私服封号普遍"封机器码/IP 段 + 踢群", 申诉无门。**账号损失是必然存在的风险 → 只用测试账号, 不投入真金。**

### 10.2 中国法律边界(刑法 285 条)
- 第 285 条第 3 款"提供侵入、非法控制计算机信息系统程序、工具罪"打击**制作/销售**环节; 司法鉴定将"自动执行任务/自动移动/自动攻击"类程序定性为"破坏性"程序。
- 真实判例: 吉林辽源中院案例 —— 销售此类外挂 83 万元, 两名被告均获刑(三年缓三年 + 罚金 + 追缴违法所得); 司法解释: 违法所得 **5000 元**即达"情节严重"。
- **灰区判断**: 个人自用、不传播、纯视觉+硬件输入(不改内存、不截包、不影响服务器)通常不落入该罪要件。
- **红线**(跨过去就从灰区进刑事区): 制作后**出售/代部署**、与**充值/打金/交易牟利**挂钩、附加任何**破坏性功能**(改内存、封包、加速)。

### 10.3 结论与定位
本项目定位必须是 **个人研究 + 测试账号 + 零商业化**; 任何涉及交易获利或传播的动作前咨询律师, 且立即停止。

### 10.4 必须避免的事项清单
1. ❌ PostMessage/SendInput 直发 + 固定间隔死循环(双重机器特征)。
2. ❌ 24 小时无缝挂机、恒定按键节奏、像素级零偏差路径。
3. ❌ 在游戏机安装驱动/钩子/调试器, 或把工具放游戏目录。
4. ❌ CE/WPE/封包工具、修改客户端文件(触发内存校验/封包检测)。
5. ❌ 无视 GM 消息、模板式应答、被跟踪时继续刷怪。
6. ❌ 销售、代装、与打金/交易绑定(触发刑法 285 条第 3 款)。
7. ❌ 把脚本运行录像/截图发到公开平台(自证材料 + 隐私泄露)。
8. ❌ 在官服运行(NGS 检测强度远高于私服, 处罚更重)。

### 10.5 风险底线原则
> 不读内存、不改封包、不注入进程; 输入只走硬件层; 画面只来自显示器输出; 自用、测试号、不牟利、不传播。

---

## 11. 待你拍板的决策项(A/B 选项)

> ✅ = 已定项(沿用 2026-11-27 立项决定); ⭐ = 本次调研后的推荐。

### 11.1 已定(沿用立项决定)
- ✅ 技术路线: 纯视觉 + 模拟按键(不读内存)。
- ✅ 起步形态: 半自动 —— AI 下指令、机器人执行、异常停下等人工(inbox 任务 DSL 指挥通道)。
- ✅ 语言栈: Python 3.11+ 为主, 现有 bot/ 骨架继续演进。
- ✅ 远程接入: Tailscale(2026-12-04 定, 云端部署方案见 docs/云端部署与Web控制台.md)。

### 11.2 本次新增决策(按优先级)
1. **输入注入升级** ✅已拍板(2026-12-03): **B 硬件 HID —— Arduino Leonardo 串口注入**(30–100 元)。落地时机: 开发验证期可继续用软件级模拟按键, 正式挂机前切换硬件 HID; 若日后追求长期无人值守, 再升级 C 双机隔离。
2. **LLM 接入方式** ✅已拍板(2026-12-03): **A→B 渐进** —— 现阶段沿用 DSH 会话做"大脑"(人机协同、零成本), 阶段 2 引入常驻决策时接 API(deepseek/glm 等), 稳定后视需求评估全本地(Qwen3-32B AWQ)。
3. **VLM 视觉问答** ⭐: **本地 Qwen3-VL-4B/8B(vLLM, AWQ)** —— 4090 可跑、免费、离线; 云端 GPT-4o/Gemini 仅做离线对比(长期挂机成本不可接受)。
4. **知识存储**: SQLite(结构化) + **Qdrant(Docker)或 Chroma(嵌入式起步)** + bge-m3; Neo4j 图谱推迟。
5. **Agent 框架**: **LangGraph**(阶段 2 引入) / smolagents(快速原型)。
6. **游戏窗口** ⭐: 窗口模式 + 固定分辨率 + (可选)虚拟显示器防最小化 —— 强烈建议。
7. **WZ 数据资产**: ✅ 基线已入库(maplestory.io GMS v83: 4411 地图/1597 怪物/1733 NPC, 2026-12-03); 客户端 img 解密逆向进行中, 结论与路线见 [docs/知识库/客户端数据解析.md](docs/知识库/客户端数据解析.md)。

---

## 12. 参考资料

### 12.1 拟人化 / 反检测 / 合规(已核实)
- [Appuals: 反作弊拦截 Interception 驱动(Fortnite/Rust/Apex 案例)](https://appuals.com/close-interception-before-starting-the-game/)
- [火山引擎问答: 程序如何区分真实按键与 pyautogui 模拟按键(GetMessageExtraInfo/注入标志)](https://www.volcengine.com/article/193286)
- [oblitum/Interception(内核输入驱动)](https://github.com/oblitum/Interception)
- [kennyhml/pyinterception(含"反作弊可能拒绝启动"警告)](https://github.com/kennyhml/pyinterception)
- [charlescao460/SerialKeyboardMouseController(串口控制硬件 HID 键鼠)](https://github.com/charlescao460/SerialKeyboardMouseController)
- [vincentbavitz/bezmouse(贝塞尔拟人鼠标)](https://github.com/vincentbavitz/bezmouse)
- [MineWright HUMANIZATION_TECHNIQUES(拟人化完整清单: 时序/轨迹/错误率/检测阈值表)](https://raw.githubusercontent.com/SuperInstance/MineWright/refs/heads/main/docs/research/HUMANIZATION_TECHNIQUES.md)
- [996 引擎教程: 防挂机"随机 5% 概率 + 60 秒应答"验证机制](https://www.chuan2.cn/a/art260926cd55a3.html)
- [17173 冒险岛私服专题: 私服反挂四机制(内存校验+行为识别等)](https://www.17173.hl.cn/mxd-faq/mxdsfkggfgzdkx2026xfbbbkscqj/)
- [吉林辽源中院: "破坏性"外挂销售案判例与刑法 285 条](http://jllyzy.e-court.gov.cn/article/detail/2025/04/id/8812502.shtml)

### 12.2 开源项目与视频(已核实)
- [Voyager](https://github.com/MineDojo/Voyager) · [Cradle](https://github.com/BAAI-Agents/Cradle) · [Cradle 论文](https://ar5iv.labs.arxiv.org/html/2403.03186) · [PokéAgent](https://github.com/sethkarten/continual-harness) · [JARVIS-1](https://github.com/CraftJarvis/JARVIS-1) · [VARP](https://varp-agent.github.io/) · [VARP 论文](https://arxiv.org/html/2409.12889) · [Agent S](https://github.com/simular-ai/Agent-S) · [GITM](https://github.com/OpenGVLab/GITM)
- [OmniParser](https://github.com/microsoft/OmniParser) · [UI-TARS](https://github.com/bytedance/UI-TARS) · [ShowUI](https://github.com/showlab/ShowUI) · [OS-Atlas](https://github.com/OS-Copilot/OS-Atlas) · [GroundingDINO](https://github.com/IDEA-Research/GroundingDINO)
- 冒险岛相关: [KenYu910645/MapleStoryAutoLevelUp](https://github.com/KenYu910645/MapleStoryAutoLevelUp) · [Kisnnnnn/maplestory-auto-ds](https://github.com/Kisnnnnn/maplestory-auto-ds) · [foreveryuim/MapleStoryAutoLevelUp-Optimized](https://github.com/foreveryuim/MapleStoryAutoLevelUp-Optimized) · [Aynamuk/MapleStoryAutoLevelUp-CN](https://github.com/Aynamuk/MapleStoryAutoLevelUp-CN) · [TinForge/MS-ML-Bot](https://github.com/TinForge/MS-ML-Bot) · [TerraBlind](https://github.com/Reisenbug/TerraBlind)
- 拟人化: [MineWright HUMANIZATION_TECHNIQUES](https://github.com/SuperInstance/MineWright/blob/main/docs/research/HUMANIZATION_TECHNIQUES.md) · [MMORPG Bot Detection 论文](https://browse-export.arxiv.org/pdf/2508.20578)
- 视频: [冒险岛大地图A星寻路 BV148C4BfEcc](https://www.bilibili.com/video/BV148C4BfEcc) · [Voyager 中文解说 BV1wo4y1N7Zk](https://www.bilibili.com/video/BV1wo4y1N7Zk) · [Lumine 2 BV1eh1oz7E8a](https://www.bilibili.com/video/BV1eh1oz7E8a) · [TerraBlind boss 战 BV1Boe26JEh4](https://www.bilibili.com/video/BV1Boe26JEh4) · [TerraBlind 速通 BV1PmbP6ZEJc](https://www.bilibili.com/video/BV1PmbP6ZEJc)
- 国服公告/案例: [官方监测公告](https://mxdc.web.sdo.com/web2/newsContent.html?id=396049&CategoryID=8469) · [验证码投诉案例](https://www.xfb365.com/tousu/collective/378596) · [GameScaling 报道](https://m.163.com/dy/article/LAVSQNOT0511AQHO.html)

### 12.3 感知层技术(已核实)
- [DXcam](https://github.com/ra1nty/DXcam) · [PP-OCRv5 官方指标](https://www.paddleocr.ai/latest/version3.x/algorithm/PP-OCRv5/PP-OCRv5.html) · [RapidAI 模型对比](https://raw.githubusercontent.com/RapidAI/RapidOCRDocs/refs/heads/main/docs/blog/posts/about_model/model_summary.md) · [OCR 延迟基准(RTX4090)](https://imagetotable.ai/references/ocr-latency-benchmark) · [YOLO11 文档](https://docs.ultralytics.com/models/yolo11/) · [YOLOv10 文档](https://github.com/ultralytics/ultralytics/blob/main/docs/en/models/yolov10.md) · [ByteTrack](https://github.com/FoundationVision/ByteTrack) · [BoT-SORT](https://github.com/NirAharon/BoT-SORT) · [UI-TARS](https://github.com/bytedance/UI-TARS) · [Qwen2.5-VL/Qwen3-VL](https://github.com/QwenLM/Qwen2.5-VL) · [vLLM Qwen2.5-VL 延迟讨论](https://discuss.vllm.ai/t/speeding-up-vllm-inference-for-qwen2-5-vl/615) · [DDA vs WGC 分析](https://www.volcengine.com/article/2492799) · [auto-maple-plus](https://github.com/ckwon10/auto-maple-plus) · [tachyon-ipc 基准](https://pypi.org/project/tachyon-ipc/0.4.1/) · [GPT-4o 图 token 成本](https://theneuralbase.com/model-selection/learn/advanced/multimodal-requirements/)

### 12.4 Agent 框架 / 记忆 / 知识库(已核实)
- [Voyager](https://github.com/MineDojo/Voyager) · [Reflexion 论文](https://arxiv.org/abs/2303.11366) · [LangGraph Interrupts 文档](https://docs.langchain.com/oss/python/langgraph/interrupts) · [OpenAI Agents SDK(含中文)](https://openai.github.io/openai-agents-python/) · [smolagents](https://huggingface.co/docs/smolagents/en/guided_tour) · [Letta(MemGPT)](https://docs.letta.com/) · [mem0](https://github.com/mem0ai/mem0) · [LangMem](https://github.com/langchain-ai/langmem) · [CrewAI](https://docs.crewai.com/en/introduction) · [AG2(原 AutoGen)](https://github.com/ag2ai/ag2)
- [记忆系统行业对比深研报告(Mem0/Letta/Zep/LangMem)](https://raw.githubusercontent.com/kryptobaseddev/cleo/9452ec59fe67c75d62150b3becf92063d4de2c2c/.cleo/agent-outputs/T549-R2-industry-memory-research.md) · [向量库七系统实测](https://arxiv.org/html/2608.12812v1) · [中文 RAG Embedding 选型(BGE-M3/OpenAI/Qwen3 C-MTEB)](https://raw.githubusercontent.com/ForceInjection/AI-fundamentals/8b66c2da30490d7f2d7289c44c78b51f7ab6248b/07_rag_and_tools/rag_basics/chinese_rag_embedding_model_selection.md)
- 完整选型报告: [docs/框架选型.md](docs/框架选型.md)

---

## 附录 A: WorldState JSON schema(草案)

```json
{
  "ts": 1733224800.123,
  "map": {"name": "蚂蚁洞", "confidence": 0.98},
  "player": {"hp": 0.87, "mp": 0.62, "level": 30, "exp": 0.41,
             "pos_px": [512, 300], "facing": "left", "state": "stand|jump|attack|hit|dead"},
  "monsters": [{"class": "僵尸蘑菇", "bbox": [400, 250, 40, 60], "hp_ratio": null, "track_id": 3}],
  "portals": [{"bbox": [900, 260, 50, 80], "name_hint": "→ 下一层"}],
  "drops": [{"bbox": [410, 290, 12, 12], "text_hint": "金币"}],
  "minimap": {"bbox": [60, 40, 160, 120], "player_dot": [0.5, 0.3], "portals_px": [[0.6, 0.8]]},
  "chat": {"recent": [{"who": "GM_小明", "text": "在吗?", "is_gm": true, "ts": 1733224799.1}]},
  "events": ["gm_chat", "hp_low"]
}
```

## 附录 B: 提议的代码仓库结构(草案)

```
ai-maple/
├── docs/                 # 蓝皮书、会议记录、调研
├── data/knowledge/       # 见 6.2
├── data/screenshots/     # 回放与数据集(标注)
├── src/
│   ├── perception/       # capture/ ocr/ detect/ world_state/
│   ├── decision/         # agent/ planner/ critic/ responder/
│   ├── memory/           # working/ episodic/ semantic/ procedural(skills)/
│   ├── execution/        # action_primitives/ state_machines/ tasks/
│   ├── humanize/         # trajectory/ rhythm/ gm_guard/
│   ├── input/            # 注入后端 A/B/C 可插拔
│   └── monitor/          # web 控制台、日志、回放
├── skills/               # 程序记忆(参数化技能, 自动沉淀)
├── configs/              # 拟人参数、模型地址、键位表
└── tests/
```

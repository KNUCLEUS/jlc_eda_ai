# 共用规则：读取与写入契约

规则编号：`SH-RW-xx`。任何软件适配器都必须满足；软件特定的对象名在各自的 `rules/` 里补充。

## 一、读取（Read）

| ID | 规则 | 可检验条件 |
|---|---|---|
| SH-RW-R01 | 只读原件，先留证据 | 读取路径的 hash/大小/修改时间记录在案；无写句柄 |
| SH-RW-R02 | 输入分为“布局”“目标关系”“参考成功件” | 报告能分别定位三者；没有把旧走线几何当目标网表 |
| SH-RW-R03 | 每个对象有稳定 ID 和来源 | 关键对象可按 ID 唯一定位；重复显示名用补充键 |
| SH-RW-R04 | 只采用有成文规则的字段 | 推断值（如引脚方向）写明依据；未知则停下 |
| SH-RW-R05 | 写完清缓存重读 | 验证用的是磁盘新字节反序列化对象，不是内存原对象 |

### 只读检查的推荐顺序

1. 文件/压缩是否完整，hash 与来源；
2. 主设计图、元件/引脚/网络等原始字段；
3. 几何/布局；电气网络分组；对象引用计数；
4. 对目标而言“哪些是原有、哪些将被重建、哪些保持不动”。

## 二、写入（Write）

| ID | 规则 | 可检验条件 |
|---|---|---|
| SH-RW-W01 | 永不覆盖已验证版本 | 输出路径为新文件；原件 hash 前后一致 |
| SH-RW-W02 | 失败候选不能用完成版名字 | 验证未过只留在 `out/` 或历史，不进入交付目录 |
| SH-RW-W03 | 用语义写入器，不用“线段粘贴器” | 引用的对象关系全部生成并登记到正确容器 |
| SH-RW-W04 | 所有新对象双向引用 | 逐类检查正向/反向引用；无孤立、无多对一错误 |
| SH-RW-W05 | 端点/资源唯一 | 一个资源被几根线消费、每个端点属于哪类，都可枚举；除非规范明确允许多重 |
| SH-RW-W06 | 只改任务需要的层 | 器件坐标、名称、模型、隐藏脚等若非目标必须保持不变并可对照 |
| SH-RW-W07 | 模型不完整就不写成品 | 预检失败不保存完成版；可保存诊断报告 |
| SH-RW-W08 | 保留 warning | 最终报告原样列出 warning、数量、已知原因与影响 |
| SH-RW-W09 | 先整证、再写成品 | 写出后立即独立重读；报告大小+hash+验证结果 |
| SH-RW-W10 | 不泄露凭据 | 任何提交/日志/脚本不含 token/password/私密路径信息 |

## 三、最小模型（软件适配器要提供）

```text
Project
 ├─ Assets / Components / Symbols
 │   └─ Pin → Connector (native ID, coordinate, direction)
 ├─ Electrical circuit
 │   ├─ Net → members(visible, hidden, NC)
 │   └─ Native net nodes and Ports back-links
 └─ Graphical circuit
     ├─ Wires (polyline, source endpoint, target endpoint, style)
     ├─ Pin anchors (attached to connectors, one per wired pin)
     ├─ Junctions (owner + one member per incident branch)
     └─ Labels (one per net; Links to all wire IDs)
```

规则：**“电气网络成立的成员集合”与“图形对象能否可靠编辑”是两个维度，必须两者都验证。**

## 四、写入的 5 个常见假成功

1. **坐标碰上了**：线端点坐标等于引脚坐标，但没有绑定到 connector。
2. **连接件被改成指向某物**：反向 `ConnectList` 没有指回来；或一个 extpin 被多根线共用。
3. **线在对象里，但没进父容器/索引**：Orphan object，程序能读文本，原生编辑器撤销时崩。
4. **网络文字每线一个**：`NodeText` 与文字 `Links` 不成组，或者每根线孤立复制一个 text。
5. **只检查裸导线**：连完之后 re-open 与操作期间由软件动态维护的关系没有重建。

对治：写后审计的检查项必须覆盖上面五类，而不是只看 `problems`。

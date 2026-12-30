# 交通灯控制板录屏重建复盘（2026-12-30）

## 目标与范围

用户要求在可见 `lceda-pro` 会话中直接新建在线工程，从头重做交通灯原理图和 PCB 用于录屏演示；只走 CLI，不切桌面自动化、不开无头会话、不关闭用户会话。旧板 `交通灯控制板max` 只作为网表基线，不再重复实物打样验证。

## 结果

- 工程：`交通灯控制板_录屏演示`；原理图 38 器件 / 50 网络 / 152 有效连接引脚，与旧板网表逐脚 diff 0，0 `$1N`，DRC 0 error（1 条 `ATTRMATCHCODE` + 13 个 NC/DP 脚 `CHECKFLOATPIN` 提示）。
- PCB：板框 3900×3800mil，导出 bbox `[0,99.0602,-96.5202,0]`mm；38 器件 / 165 焊盘；写入后实际 270 段走线（顶层 138 / 底层 132；10mil 240、20mil 30）、20 过孔，无过孔落在焊盘内。
- 双面 GND 实心铺铜：顶层 60 / 底层 62 个填充区，两个 Pour 源均与板框同范围；铺铜后在线 DRC 0 项。
- 走线几何回读：全部线段方向 0/45°/90°，2 度连接点最大转弯 45°，三岔分支最小夹角 45°。
- 当前未做：用户界面最终验收、新一轮实物打样；J1 电源接口保留默认朝向。

## 关键失败与修正

1. **原理图重复 NET / ONENETNAME 与 `$1N` 碎裂**
   - 每段线都传同一个 `net` 会生成同名重复 NET；完全不传 `net` 的源层折线又不能在共享端点/T 点合并成命名网络，碎成 `$1N`。
   - 正确做法：按网生成折线，每个网络仅第一条折线传 `net`，后续折线不传；按共享端点 BFS 顺序调用 `sch_PrimitiveWire.create(segs, net)`，由画布在 T 点自动打散合并。写后 `waitForAllDocsConsistent` 再导出 Protel2 网表，逐脚 diff 0。

2. **PCB 同步不导入新器件**
   - 打开 PCB 后调用 `importChanges(projectId, true)`，第二个参数必须 `force=true` 才会实际导入 38 个器件；只看返回成功不可靠，必须回读器件/焊盘数量。

3. **板框层创建方式**
   - `pcb_PrimitiveLine.create` 不能用于板框层；改用 `pcb_PrimitivePolyline.create('', 11, polygon, 10, false)`。板框和铺铜都用同一组矩形坐标，并用 `getAutoRouteJsonFile().boardOutline.bbox` 验证毫米包围盒。

4. **OVAL 焊盘按 OBB 建模导致假铜皮角点**
   - 第一版把 OVAL 用外接矩形 OBB 处理，走线端点落到圆角外的四个缺角，铺铜前 DRC 报 P00~P07、S1~S4 共 12 个网络连接错误。
   - 改为真实跑道形距离函数后连接错误清零：`r=min(hx,hy)`，`dx=max(|lx|-(hx-r),0)`，`dy=max(|ly|-(hy-r),0)`，距离 `hypot(dx,dy)-r`，接入格用 `<=r` 判定。

5. **同排总线顺序堵死最后一条边**
   - 按 SEG0→SEG6 顺序布线时，排阻顶排前 6~7 条水平主干在引脚外侧形成屏障，SEG6 无法逃逸；改为 SEG6→SEG0 后 87 条连接边 0 失败。

6. **A* 起点未过滤异网禁布导致 Clearance Error**
   - 修正 OVAL 后剩余 1 条 VCC 20mil 走线到 Q2_2 焊盘间距 0.125mm<0.152mm。根因是源焊盘接入格被无条件注入初始队列，未经过 `cell_free` 过滤；对源节点也执行 `cell_free` 后清零。

7. **最终布线计划与画布拆分**
   - 最终计划 264 段轨道 / 20 过孔；写入后画布在汇合点自动拆分为 270 段，属正常现象。验收按归一化坐标、端点连通、方向/线宽/层别和 DRC 回读，不按段数直接判错。

## 布局规则

- 录屏板沿用分区手工布局，按 10mil 网格调用 `pcb_PrimitiveComponent.modify(id,{x,y,rotation})` 写入；旋转 90 的局部坐标变换为 `(dx,dy)->(-dy,dx)`，180 为取反；写入后回读所有封装焊盘 bbox 均在板内。
- 用户补充并固化为长期规则：2P-VH 等电源接口放板框边缘、接口朝外，前端面与板框平行，不朝板内或斜放；后续新项目在布局阶段直接落实。

## 可复用脚本与证据

本地工作副本 `jlc_模数电/projects/traffic-light-rebuild/` 保留：`sch/sch_plan.py`、`sch/plan_signal_first.json`、`sch/jlc_sch.png`、`meta/nl_final_raw.json`、`pcb/pcb_router.py`、`pcb/routing_plan.json`、`pcb/apply_routing.js`、`pcb/create_pour.js`、`pcb/state_final.json`、`pcb/audit_final.json`、`pcb/drc_after_pour_raw.txt`、`pcb/final_pcb_preview.png`，以及三次失败计划备份 `routing_plan_seg_fail.json`、`routing_plan_oval_corner_fail.json`、`routing_plan_vcc_src_fail.json`。

通用机制已收敛到 `agents/easyeda/rules/pcb-self-layout-routing.md` 第 1、10、11、12 条；本文只保留单次项目的具体数字和证据。
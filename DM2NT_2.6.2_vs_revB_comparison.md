# DM2NT PSDR V2.6.2 资料核查与 rev-B 方案对比报告

- **核查日期**：2026-12-27
- **核查对象**（共享目录 `/home/trae/psdr_dm2nt/`，只读未改）：
  - `PSDR_V2.6.2_KiCad.zip`（4,116,965 B）：DM2NT `Revision 2.6.2`（2026-12），基于 Michael Colton（KE7HIA）PSDR `V2.6.1`。
  - `PSDR_Anleitung_EN.pdf`（3,374,324 B，A4 共 30 页）：DM2NT 固件 `0.16.19` 的英文用户手册（详见第 6 节）。
- **对比基线**：PSDR 仓库 `origin/next`（已 fetch 到本地只读引用 `refs/remotes/origin/next`），提交 `cdcfd4402c71363c77bff2217162e73b5b1f4e20`（2026-11-23）。关键文件：
  - `docs/PSDR-revB-workorder.md` §8（2026-11-12 敲定版，D1–D10、WP0–WP5、§8.4 施工表、§8.5 验收表）；
  - `docs/PSDR-revB-edit-sheet.md`（改动 A：VDDBG 并网与拉铜；改动 B：线距；改动 D：EARPHONE 1 脚内移）；
  - `docs/PSDR-revB-local-plan.md`（H-1 VDDBG、H-2 线距、H-3 板厚叠层下单口径）；
  - `docs/PSDR-open-data-gaps.md` §2.1b/c 与 `Hardware/BOMs/PSDR_2.6.1/value_threeway_sch_asc_bom.csv`（11 个三方阻值冲突）；
  - `dist/netlist/PSDR_2.6.1_netlist.json`（391 器件、278 网、1132 有网引脚）、`dist/fab/PSDR_2.6.1_placement.csv`、`tools/revB_zone_closure.py`、`tools/kicad_netlist_compare.py`；
  - `datasheets/ZDH5438_v1.2.0.pdf`（ZDH5438 原厂手册 V1.2.0）。

### 证据等级与核查方法

沿用仓库工单口径，本文数字分四类标注：
- **读得**：用 Python 3 标准库直接解析 `.kicad_sch` / `.kicad_pcb` / `.kicad_sym` / `.kicad_pro` / `.kicad_dru` / `.pretty/*.kicad_mod` / Gerber / `.drl` / CSV / PDF 文本读出的文件事实。
- **算得**：由文件几何坐标、网络分区或电路公式推得（原理图连网用自写的几何求解器从导线/节点/标签/电源符号重算，与 PCB 焊盘网络独立对拍）。
- **自述**：DM2NT `LIESMICH.md` 声称、本次未在 KiCad 里复跑的结果（主要是官方 ERC/DRC 计数）。**本环境未安装 KiCad（无 `kicad-cli`、无 `pcbnew` Python 模块）**，因此凡涉及官方 DRC/ERC 之处均给出文件内 `.kicad_pro`/`.kicad_dru` 规则与几何实测交叉证据，不作“官方 DRC 已复核”的伪承诺。
- **待测**：必须上实板或仪器测量才能确认的项（G1/G2/G3 全部属于此类）。

所有解包与中间脚本放在沙箱 `/tmp`（`/tmp/dm2nt_262`、`/tmp/psdr_next`、`/tmp/dm2nt_pdf`），未触碰 `psdr-archive`，未在仓库工作区产生构建产物或改动 `dist/`；仓库当前分支仍为 `trae/agent-b82b7e66f6b31736`，本报告是工作区唯一新增文件。

---

> **增补提示（2026-12-27 第二轮核查）**：拿到 DM2NT 网页原文后，已基于原厂数据手册与几何/网络复算完成 5 项增补核查，见文末 **[第 8 章《增补核查与结论》](#8-增补核查与结论第二轮dm2nt-网页原文ad8656-转接板灵敏度口径i2c2-与麦克风复核)**。第 8 章对前文三处做了升级或细化，引用时以第 8 章为准：
> 1. `R167` 的 MCP73871 `PROG3` 公式与 `5–100 kΩ` 推荐阻值范围已用原厂 `DS20002090E` 核实成立（§8.4.2），不再是“待核手册”；
> 2. `AMM-3742-T-R` 的**物理焊盘位置**与 `U32` 焊盘兼容，但 PUI 原厂引脚编号（pin 1=OUT、pin 4=VDD）与 Knowles 相反差一角，DM2NT 写的“Pin 1 VDD, Pin 4 Ausgang”说的是板子焊盘号而非器件脚号——直接按 pin 1 对 pad 1 贴装会导致错焊短路（§8.4.3，修正 §5.2/§7.2 中的“脚位兼容”简写）；
> 3. rev-B in-amp 路线选型在 §8.5.1 给出“退回 2.6.1 / MCP6N11-100 / AD8656 转接板”的三方案正式决策结论（比 §7.3 的简要建议更完整），独立 TX/RX 路径对 D6 与 U30 的影响见 §8.5.2。

## 1. 执行摘要（先给结论）

1. **是完整原生可编辑的 KiCad 10 工程，不是仅导出件**（读得）：
   - 含 `.kicad_pro` + 层次化 `.kicad_sch`（1 根图 + 9 子图）+ 已走线、已铺铜的 `.kicad_pcb`（4 层信号层）+ 工程内闭环库（`PSDR.kicad_sym` 58 符号、`PSDR.pretty` 53 封装，`sym-lib-table`/`fp-lib-table` 只指 `${KIPRJMOD}` 本地库）+ 自定义规则 `.kicad_dru` + `Fertigung/`（4 层 Gerber + PTH/NPTH 钻孔 + `.gbrjob`）+ BOM（`Stueckliste.csv`）+ `PSDR_Schaltplan.pdf`（10 页 A3）+ MCU 引脚表（CSV/XLSX）+ 预览图 + MIT 许可文件。
   - 原理图↔PCB 真实绑定且一致：391/391 PCB 封装的末段 UUID 等于对应位号原理图符号自身的 UUID；自写连网求解器算出的原理图连通分区与 PCB 焊盘网络在 **1132/1132 个有网引脚上 100% 一致（0 处不符）**。封装 `Footprint` 与 PCB `fpid` 391/391 一致。
2. **MCU 不是 STM32F756，是 STM32F746VGT6**（读得）：位号 `U121`，`Value = STM32F746VGT6`，符号 `PSDR:STM32F746VGTx`，封装名 `PSDR:STM32F429_LQFP100`（只是沿用 PADS 历史 decal 组名，实物是 LQFP-100，仓库 `WO-psdr-takeover.md` 已专门提醒过这一点）。手册封面、`Source_F7/.cproject`（`STM32F746VG`）也都是 F746。主晶振 26 MHz（Y182），32.768 kHz RTC 晶振（Y183）。
3. **页数与器件数**（读得）：
   - 原理图 **10 页 A3**：第 1 页为纯框图总览（9 个图纸框、0 器件），第 2–10 页为 9 张子图；配套 PDF 也是 10 页 A3。注意页划分与 `origin/next` 的 `p02–p10` **顺序和命名不同**，不能按页号文件名硬套。
   - 实物器件 **391 件**：原理图非电源符号 391 个不同位号 = PCB 封装数 391 = `Stueckliste.csv` 数量合计 391 = PADS `netlist.json` `part_count` 391。这 391 里含 **7 个安装孔 M1–M7、6 个基准点 F1–F6、以及数十个测试点/单针焊盘**，不等于采购贴片元件数。
   - 电源/接地/标志符号实例共 343 个（含 11 个 `PWR_FLAG`），不计入 391；子图 `(symbol)` 标签总数 734（U121 为单单元 100 脚符号，无多单元重复）。
4. **U304 与 U16/U24/U30 都是原 2.6.1 料，rev-B 的替代料一样没换**（读得）：
   - `U304` = **`HMC482ST89`**（符号/值），封装 `PSDR:MMIC-AMP-HMC482ST`，`dnp=no`，装 Bottom（`B.Cu`）。既不是 ZDH3020，也不是 BOM 采购栏写的 `SXB-2089Z`。
   - `U16`、`U24`、`U30` = **`MASWSS0129`**（Value 字符串不带 `TR` 后缀，PADS part_type 为 `RF_DPDT_MASWSS0129TR`），封装 `PSDR:RF_DPDT_MASWSS0129TR`（**13 焊盘**：7 个 GND + 2 个控制 V1/V2 + 4 个 RF 脚 4/6/10/12），全部 Top（`F.Cu`），`dnp=no`。
5. **DM2NT 2.6.2 相对 2.6.1 的全部实质改动**（读得，与 `LIESMICH` 基本吻合）：
   - ① **VDDBG（U287.28）+ C292.1 并入 `LPF_5V` 且已拉铜**：网络合并（`LPF_5V` 由 13 脚变 15 脚，私有网 `$$$15137` 消失）+ 新 B.Cu 短线（0.25 mm）+ 1 个新过孔（0.6/0.3 mm）+ In1.Cu 内层走线（0.3 mm）接到既有 LPF_5V 内层线；Gerber 内层铜与钻孔已包含该改动。器件位置全未动。
   - ② `U255, U272` Value 改 `MCP6N11-100E/SN`，③ `R254, R266` 改 `100R`（配合项，封装/网络不动）。
   - ④ 麦克风 `U32` Value 改 `AMM-3742-T-R`（封装名换为 `..._SPU0410HR5H-PB_ALT`，焊盘与网络不变）。
   - ⑤ 充电 IC `U161`（MCP73871）PROG3 电阻 `R167` 在 12-20 由 `1K` 改 `10K`（仅原理图/BOM，R162=1K 不动，Gerber 无需变）。
   - ⑥ 背面丝印版本字标改为 `HW V2.6.2 DM2NT 12/2026` / `dm2nt.goip.de`（保留 KE7HIA 署名）。
   - **未做**：ZDH3020、ZDH5438、R6/L11（/R14）DNP、L19 22µH 与 1µF+1nF、高功率 TX 按波段滤波器组与波段跳线/旋钮。且 DM2NT 明确自述 **`Stand: nicht getestet`（本版尚未打板、未经实测）**——它不能替代 G1/G2/G3 任何一道门。
6. **对 rev-B 最核心的判断**：
   - **最能直接拿来用的**：把 DM2NT 2.6.2 当作**高保真 2.6.1 原生 KiCad 底座**，并且**直接继承它已画好铜的 VDDBG→LPF_5V 方案**（满足 D7/WP4/edit-sheet A1+A2，不需要再画 edit-sheet 的 B.Cu 直连线）；另外它的 9 颗隔直电容实测全是 100 nF（满足 D4 复用条件），手册中的供电保护注意与频率/S 表/IQ 校准步骤可直接写入 bring-up SOP。
   - **主要冲突**：
     a) **DM2NT 的非 §8 改动混进了底版**：MCP6N11-100 + 100Ω 依赖 DM2NT 固件的 `In-amp = -100` 菜单（本仓 `Source_F7` 无此功能，撞 §0.1/D9 固件冻结）；R167、U32 在 **圈外 262 件冻结区**内被改了值/型号。
     b) **BOM/Value 有严重地雷（自己实测发现，LIESMICH 未提）**：DM2NT 的 `Value` 取自 `.asc` 布局数据，导致 **10 个已被仓库判定为“布局少数派错误”的阻值全部写错**，包括把 LO 通路串联的 `R68/R69/R75/R76`（原理图+BOM = **0R**）写成 **`1k0`**、把 LO 并接的 `R72/R79`（原理图+BOM = **`DNS` 不贴**）写成 **`1k0` 且贴装**（全部 `dnp=no` 并进了 BOM）——**直接按 2.6.2 BOM 投板会把 1kΩ 串进混频器本振链路！**
     c) **§8.5 验收项有未达标点**：`edit-sheet` 的紧线距未修（实测 GND 线到 U253.7 仍为 **0.1174 mm**、+3V3 线到 U260.4 为 **0.1248 mm**，低于 §8.5 要求的 ≥0.15 mm）；EARPHONE 1 脚未内移（被 `.kicad_dru` 的 `edge_clearance=0` 豁免掩盖）；`LIESMICH` 的“DRC 0 错误”与 `.kicad_pro` 中 `clearance=error, min=0.2032` 的现存几何冲突待官方 KiCad 10 DRC 复跑核实。
     d) **制造下单口径**：`.gbrjob` 写 `BoardThickness: 0.9192`、`Finish: "None"`，下单页必须按 H-3 手动指定 1.0 mm（或 0.9 mm）+ 沉金 ENIG，并确认半孔（Castellated）；一旦做 rev-B 改动，zip 里的 `Fertigung/` Gerber 立即作废。

---

## 2. 2.6.2 KiCad 工程完整性与可编辑性核查（读得 / 算得）

### 2.1 文件清单与角色

解压目录 `PSDR_V2.6.2_KiCad/`，顶层共 **27 个条目**（25 个文件 + `PSDR.pretty/`、`Fertigung/` 两个目录）；其中 `PSDR.pretty/` 有 53 个 `.kicad_mod`，`Fertigung/` 有 14 个文件（11 个 Gerber 层文件 + PTH/NPTH 两个钻孔文件 + 1 个 `.gbrjob`）：

| 类别 | 文件 | 大小（B） | 核查结果（读得） |
|---|---|---|---|
| 项目与规则 | `PSDR.kicad_pro` | 9,847 | KiCad 10 工程配置，含设计规则、默认网络类、DRC 严重度设置（`drc_exclusions` = 0） |
| 自定义规则 | `PSDR.kicad_dru` | 1,689 | 5 条自定义规则（NPTH 阻焊间距、板边器件 edge_clearance=0、PADDLE 走线 edge_clearance=0、J170/J153 孔距=0 等，详见 §5.5） |
| 根原理图 | `PSDR.kicad_sch` | 17,673 | `version 20250114`、`generator_version 10.0`；9 个 `sheet` 子图框链接到 9 个子图文件，0 器件符号，纯总览框图 |
| 9 张原理图子图 | `prozessor` / `takt` / `mischer` / `aa_filter` / `audio` / `bedienung` / `stromversorgung` / `hf_schaltung` / `hf_filter`（均 `.kicad_sch`） | 41k–293k | 每个子图均嵌入 `(lib_symbols ...)` 缓存；内部有真实 `(wire ...)`、`(junction ...)`、`label`、`global_label`、`no_connect` |
| 符号库 | `PSDR.kicad_sym` | 215,553 | **58 个符号**，与全工程用到的 58 个 `lib_id`（去掉 `PSDR:` 前缀后）**58/58 完全对应（0 缺失、0 多余）**；`sym-lib-table` 只声明 `PSDR → ${KIPRJMOD}/PSDR.kicad_sym` |
| 封装库 | `PSDR.pretty/`（53 个 `.kicad_mod`） | — | PCB 391 个封装共引用 **53 种** `PSDR:...` 封装，**53/53 在 `PSDR.pretty` 中存在（0 缺失、0 未用）**；`fp-lib-table` 只声明 `${KIPRJMOD}/PSDR.pretty` |
| PCB | `PSDR.kicad_pcb` | 5,234,939 | `version 20260206`、`generator_version 10.0`；4 层铜、完整走线/过孔/铺铜填充、器件坐标、焊盘网络全部在文件内（不是空壳） |
| 制造包 | `Fertigung/`（11 个 Gerber + PTH/NPTH `.drl`×2 + `.gbrjob`，共 14 个文件） | 共 4,009,464 B（≈3.82 MiB） | 4 层铜（F/In1/In2/B）+ 阻焊×2 + 锡膏×2 + 丝印×2 + 板框 = 11 个 Gerber 层文件，外加钻孔×2 与 job 文件；由 KiCad 10.0.9 于 2026-12-19 13:36 导出 |
| BOM | `Stueckliste.csv` | 7,322 | 96 个分组行 + 表头，`Anzahl` 合计 391；有机器可读性瑕疵（§5.6） |
| 原理图 PDF | `PSDR_Schaltplan.pdf` | 1,035,889 | KiCad Eeschema 原生导出，**10 页 A3**（1190.52×841.896 pt），带跨页链接（`Intersheetrefs`） |
| MCU 引脚表 | `STM32_Pinbelegung.csv`（`;` 分隔）/ `.xlsx` | 14,071 / 13,690 | 表头 + **100 行**，对应 LQFP100 全部 100 脚 |
| 说明/许可/图片 | `LIESMICH.md`、`LIZENZ.md`、`Ansicht_oben.png`、`Ansicht_unten.png`、`V2.6.2_VDDBG_Korrektur.png` | — | `LIZENZ.md` 为 **MIT**，双版权行：`Copyright (c) 2014-2026 Michael R. Colton and PortableSDR contributors` + `Copyright (c) 2026 DM2NT (KiCad conversion and revision 2.6.2)` |

### 2.2 原理图 ↔ PCB 链接与连通性独立复核

- **符号 UUID 绑定（读得）**：PCB 每个封装的 `(path "/<sheet块UUID>/<symbol UUID>")` 的末段 UUID，与 PCB 上 `Reference` 相同的原理图符号的 `(uuid ...)` **391/391 完全相等**；`path` 首段 UUID 的集合正好是根原理图 9 个 `sheet` 块 UUID（9/9 对应）。原理图 `Footprint` 属性与 PCB 封装 `fpid` **391/391 完全一致**（0 偏差）。
- **无外部库依赖（读得）**：所有 391 个器件的 `lib_id` 前缀均为 `PSDR:`，且全部存在于各子图内嵌的 `lib_symbols` 和外部 `PSDR.kicad_sym` 中；所有 `fpid` 前缀均为 `PSDR:`。PCB 中 3D 模型引用 **0 个**，`(embedded_fonts no)`（只用 KiCad 内置笔画字体），不会弹“缺 3D 模型/缺第三方封装库”错误。
- **独立连网核对（算得，本次最强一致性证据）**：
  - 用自写的几何解析器读取导线、交叉点（区分端点 T 接与无节点十字跨线）、`junction`、`label`（本页局部网）、`global_label`（跨页全局网）、电源符号（按 `lib_id` 后缀并网，排除 `PWR_FLAG` 短路假网）与库符号引脚坐标（含旋转镜像变换），重建原理图全部连通分量。
  - 结果：原理图非电源器件引脚 **1162 个**，PCB 带网络焊盘 **1162 个**，两者键集合 **完全相同（互差 0）**；其中非 `unconnected-(...)` 的连接引脚 **1132 个**（与 PADS `netlist.json` 的 `connected_pin_count = 1132` 一致），**1132/1132 的“同网引脚集合”完全一致，0 处冲突**。
  - 结论：原理图不仅“看起来有图”，而且**真的把线连好了，并且与 PCB 网络 1:1 对应**，满足在 Eeschema/Pcbnew 里继续做改图、标注、网络表同步的前提。
- **原理图形态上的注意点（读得 + 渲染页目视确认）**：
  - `LIESMICH` 自述“原理图由 PCB 数据反推生成，按原 PDF 排布，部分连接用标签而非连线”。我们渲染了 `PSDR_Schaltplan.pdf` 第 9、10 页核对：主干连接为绿色实线，跨模块信号用带箭头的标签短桩，所有跨页信号用 `global_label`（右侧带 KiCad 10 原生 `${INTERSHEET_REFS}` 页码提示，网名本身干净不带 `[x,y]`）。可编辑性正常，但**改局部网络时要注意标签同名即连网**，删除一根短线不等于断开标签连接。
  - PADS 转换来的部分 IC 引脚名是 `~` 或空（例如 U16/U24/U30 的 4 个 RF 脚 4/6/10/12 在符号里都叫 `~`），**没有原厂功能脚名**；MCU 的引脚名来自 KiCad 标准库（`STM32F746VGTx`）。所以给新换的 ZDH3020/ZDH5438 画符号时，引脚功能与脚号要按新器件手册重画，不能沿用旧符号的脚号语义。
  - 小瑕疵：根图 `title_block` 的 `comment 3` 红色修订说明框只写了三项改动（VDDBG、MCP6N11-100+R254/R266、麦克风），**没有补写 12-20 新增的 R167=10K**，且该长行超出 A3 右侧图框边界被 PDF 页边裁断。原理图标题栏 `Rev = V2.6.2`，`Date = 2026-12-19`，`Company = PSDR nach Michael Colton (KE7HIA) – Rev. 2.6.2 DM2NT`。

### 2.3 PCB 布线与原厂 2.6.1 的几何/制造一致性

- **层与叠层（读得）**：4 层信号层 `F.Cu`、`In1.Cu`、`In2.Cu`、`B.Cu`（板内 `layers` 层号依次是 0/4/6/2）。叠层参数：FR4，εr = 4.3，介质 `0.254 + 0.254 + 0.254 mm`（core/prepreg/core），铜厚 4×0.03429 mm（1 oz），上下阻焊各 0.01 mm，总厚 `(thickness 0.91916)` mm；不含阻焊为 **0.89916 mm**——正好等于仓库 `PSDR-revB-local-plan.md` H-3 算出的源叠层 **0.899 mm**。对比 `origin/next` 脚本生成的 `.kicad_pcb` 板厚还停在默认 `1.6 mm`。
- **布线/铺铜/过孔规模（读得）**：
  - 走线 `segment` **4637 段**（B.Cu 1910、F.Cu 1769、In1.Cu 633、In2.Cu 325）+ 走线圆弧 `arc` **22 段**；过孔 `via` **420 个**（比 2.6.1 基线的 419 个恰多 1 个，就是新增的 VDDBG 过孔）。
  - 铺铜 `zone` **14 个轮廓**，均写在 4 个铜层上（不是 keepout）：其中 **12 个 zone 带有 `filled_polygon` 填充铜多边形（共 447 块填充多边形）**，另外 **2 个 B.Cu 的 GND zone 轮廓 `filled_polygon` 数为 0**（空轮廓）。各层铺铜分配：
    - `F.Cu`：7 个 zone（`+3V3`、`GND` 174 块、`+3V3_CPU`×2、`V_SUPPLY`、`+5V_BOOST`、`BOOST_LOOP`），全部非空；
    - `B.Cu`：3 个 `GND` zone（1 个有 183 块填充、2 个为 0 块）；
    - `In1.Cu`：3 个分割电源平面 zone（`+3V3` 44 块、`+3V3_CPU` 27 块、`+3V3_FLIP_FLOP` 6 块），全部非空；
    - `In2.Cu`：1 个 `GND` zone（3 块填充），非空。
  - 这与 `next` 的 `PSDR_2.6.1_revB.kicad_pcb`（12 个 zone 轮廓、文件内 `filled_polygon` 全为 0，需在 EDA 里按铺铜）不同：**DM2NT 的铺铜已经在文件里填好并导出到了 Gerber**。但它的 zone 总数是 14（非 12），rev-B §8.5 “重铺铜 12/12、12/12 非空”的验收口径若按“zone 总数”写会误判（§5.5 详述）。
- **坐标系与贴装一致性（算得 + 读得）**：
  - DM2NT PCB 放在负坐标象限附近（原点在板内），与仓库贴装表（`MidX_mm, MidY_mm`，左下角原点、Y 向上）的精确换算为：
    `MidX_mm = X_pcb + 50.0`，`MidY_mm = -Y_pcb + 32.499299`（与 `next` 板坐标关系：`X_dm = X_next - 50.0`，`Y_dm = Y_next + 32.499299`，其中 `Y_next = -MidY_mm`）。
  - 391/391 器件按上式换算后与 `PSDR_2.6.1_placement.csv` 的位置差 **≤ 0.0005 mm**（CSV 三位小数舍入量级，最大一项是 M6 差 0.0005 mm），**Top/Bottom 面别 0 不一致**。
  - 板框 `Edge.Cuts` 为 42 段 `gr_line` + 25 段 `gr_arc`，外框尺寸 **100.0 × 65.0 mm**，与 `next` 复现板板框（42 line + 25 arc）逐项同构。
  - 焊盘：排除无焊盘号的纯机械孔（`padnum=''`）后，DM2NT 焊盘中心与 `next` 板全部匹配（仅 EARPHONE 1 脚因 `next` 已做内移而不同，见 §5.5）；DM2NT 保留了真实的 1.0 mm Fiducial 铜盘（F1–F6），而 `next` 脚本板写的是 0.1 mm 占位尺寸。
- **Gerber 确为 2.6.2 版生产数据（读得）**：
  - `PSDR-job.gbrjob`：`GenerationSoftware = KiCad Pcbnew 10.0.9`，`CreationDate = 2026-12-19T13:36:32+01:00`，`LayerNumber = 4`，`Size = 100.0253 × 65.0242 mm`，`BoardThickness = 0.9192`，`Finish = "None"`，`Castellated = true`（明确标了半孔！）。
  - `PSDR-In1_Cu.g1` 第 666 行有 `X-14900000Y-21950000D03*`（过孔铜盘闪光），第 2005–2006 行 `X-14900000Y-21950000D02*` → `X-14900000Y-17666000D01*`——正是 PCB 里新增的 In1.Cu VDDBG 内层走线（格式 4.6，单位 mm）。
  - `PSDR-PTH.drl` 新增独立刀具 **`T1C0.300`**（0.3 mm 钻孔，原有过孔是 `T2C0.356`），`T1` 下第一个孔就是 **`X-14.9Y-21.95`**，与 PCB 里新增 VDDBG 过孔坐标一字不差。
  - 时间线自洽：铜/钻孔 Gerber 于 **12-19** 导出；`R167` 改 10 kΩ 是 **12-20** 改的，只改阻值（0603 封装焊盘不变），所以不改 Gerber 是正确行为（`LIESMICH` 该句属实）。PCB 背面丝印若做 rev-B 换字标则 `B_Silkscreen` Gerber 必须重出。

---

## 3. MCU、页数与器件数

### 3.1 MCU 核对：STM32F746VGT6（不是 STM32F756）

| 字段 | 实测值（读得） |
|---|---|
| 位号 / 所在页 | `U121` / 第 2 页 `prozessor.kicad_sch`（`Prozessor, GPS, USB, microSD`） |
| 原理图 `Value` / PCB `Value` | **`STM32F746VGT6`**（原理图与 PCB 一致） |
| 符号 `lib_id` | `PSDR:STM32F746VGTx`（单单元，原理图内实例含全部 100 个引脚） |
| 封装 `Footprint` / PCB `fpid` | `PSDR:STM32F429_LQFP100`（对应 `PSDR.pretty/STM32F429_LQFP100.kicad_mod`） |
| PADS part_type（`Bauteiltyp (PADS)`） | `STM32F746_LQFP100` |
| 贴装位置 / 面别 | 板坐标 `at = (11.645898, -8.318501, -90°)`，`F.Cu`（Top）；折合贴装表口径 `Top (61.646, 40.818)` |
| 2.6.1 采购 BOM 佐证 | `PSDR2.6.1_BOM_flat.csv` 行 82：`U121, 1, STM32F746_LQFP100, Digikey 497-15819-ND`（单价约 $16.75） |

**为什么不是 STM32F756 / F429**：
- `VG` 后缀代表 LQFP-100、1 MB Flash，具体型号字段在原理图、PCB、引脚表和 PDF 手册封面（`Firmware for PSDR V2.6.1 (STM32F746)`）全部写 **F746**。本仓 `Source_F7/.cproject` 的 `cmsis.device.name` 也是 `STM32F746VG`、宏为 `STM32F746xx`。
- 仓库早期文档或 `STM32F756_Config.ioc` / `TestingMakeFile` 链接脚本里出现过 `STM32F756` 字样，但 `origin/next` 的 `docs/WO-psdr-takeover.md` §K-1 与 `docs/PSDR-firmware-survey.md` 已明确勘误：**“2.6.1 硬件这颗芯片正是 F746”**（`TestingMakeFile2` 带 `STM32F746VGTx_FLASH.ld`）。本次 2.6.2 工程再次从硬件资料侧印证了这一点。
- 封装名 `STM32F429_LQFP100` 只是 PADS 的 `*PARTDECAL*` 组名沿用了 F429 画法的 100 脚 decal，**不代表贴 F429**（`WO-psdr-takeover.md` 已专门警告“判哪只脚属于哪颗芯片只能走索引，不许从封装名反推”）。LQFP-100 脚位兼容（F756VG 与 F746VG 同封装同引脚，F756 多硬件加密模块），但本设计与资料标称装的是 **STM32F746VGT6**。

**时钟与引脚表可用性（读得）**：
- 主晶振：`Y182`（Value `26 MHz`，3 脚晶振）接 `U121.12`（`PH0/OSC_IN`）与 `U121.13`（`PH1/OSC_OUT`），配 `C184=6P`、`C179=6P`；RTC 晶振 `Y183`（`32,768 kHz`）接 `U121.8/9`（`PC14/PC15`），配 `C180/C181 = 8P`。本仓 `Source_F7/include/stm32f7xx_hal_conf.h` 第 102 行 `HSE_VALUE = 26000000`，与 26 MHz 晶振一致。
- 下载/调试接口测试点（从网表直接读出，调试 SWD 可直接用）：
  - SWDIO：`IO.1` ↔ `U121.72`（`JTMS_SWDIO`）；SWCLK：`CLK.1` ↔ `U121.76`（`JTCK_SWCLK`）；
  - 复位：`NRST.1` 与按键 `RST.1`、`C193.1` 共接 `U121.14`（`NRST`）；
  - 电源与地：测试点 `+`（及 `3V3D`）在 `+3V3_CPU`（对应 MCU `+`），测试点 `-` 在 `GND`。
- `STM32_Pinbelegung.csv` 核对：100 行脚号与网络连接关系全部与 PCB/原理图一致（例如 pin 16 `PC1` = `IMP_BRIDGE_SWITCH_A` 接 `U24.3`，与工单 §4 控制表一致）。**唯一注意**：第 4 列 `Signal (Schaltplan)` 有 14 行不是纯网络名——12 行带了 `(über R… an …)` 德文说明（如 pin 2 `'AMP_POWER (über R2 an Q5_G)'`、pin 68 `'(über R169 an +5V)'`），pin 20/23/68/71 是纯连接说明，**pin 73（VCAP_2）该列留空**（实际接 `C125.1` 的 VCAP 电容网络）。给软件写映射脚本时**按第 1 列 `Pin`（脚号）锚定**，不要把第 4 列当合法 C 标识符。

### 3.2 原理图页数与页面清单（10 页 A3）

页码读自根图 `sheet` 块 `(instances ... (page "N"))`（读得）：

| 页码 | 文件 | Sheetname（德文） | 中文含义 | 本页物理器件数 |
|---|---|---|---|---|
| 1 | `PSDR.kicad_sch`（根图） | `PSDR V2.6.2 – Übersicht` | 系统总览框图（9 个图纸块，无器件） | 0 |
| 2 | `prozessor.kicad_sch` | `Prozessor, GPS, USB, microSD` | MCU、GPS、USB、microSD | 54 |
| 3 | `takt.kicad_sch` | `Takterzeugung Si5338 und LO-Teiler` | Si5338 时钟与 LO 分配/分频 | 44 |
| 4 | `mischer.kicad_sch` | `I/Q-Mischer` | I/Q 混频器、IF 低噪放（U255/U272 在此页） | 33 |
| 5 | `aa_filter.kicad_sch` | `Antialiasing-Filter RX/TX` | RX/TX 抗混叠滤波器 | 48 |
| 6 | `audio.kicad_sch` | `Audio: Mikrofon, Lautsprecher, Kopfhörer` | 麦克风（U32）、喇叭、耳机音频 | 51 |
| 7 | `bedienung.kicad_sch` | `Bedienelemente und Display` | 按键/电键、编码器、显示屏接口 | 13 |
| 8 | `stromversorgung.kicad_sch` | `Stromversorgung und Laden` | 电源与充电（U161、R162、R167 在此页） | 60 |
| 9 | `hf_schaltung.kicad_sch` | `HF-Umschaltung, Verstärker, VNA` | 射频切换、U304 放大器、VNA（U304/U16/U24/U30 都在此页） | 58 |
| 10 | `hf_filter.kicad_sch` | `HF-Filter HMC1023 und Bandumschaltung` | HMC1023（U287）可变滤波与波段 mux | 30 |
| **合计** | **10 页** | — | — | **391** |

**与 `origin/next` 2.6.1 KiCad 页面划分的差异（读得）**：`next` 也是根图 + 9 个子图（`PSDR_2.6.1-p02..p10.kicad_sch`）共 10 页，但分法是：p04 `Analog switches / drivers`、p05 `RX/TX baseband`、p06 `Audio / microphone`、p07 `UI: paddles / LEDs / LCD`、p08 `Power`、p09 `RF front end`、p10 `Variable filter`；而 DM2NT 把 I/Q 混频放在 p04、抗混叠放在 p05、HF 切换/VNA 放在 p09、控制/显示只有 13 个器件的 p07。**两套原理图位号集合相同（391/391），但页码/页文件名映射不同**，跨仓引用器件页码时必须注明是哪一套。

### 3.3 器件数口径与分类

| 统计口径 | 数量 | 说明（读得） |
|---|---|---|
| 原理图非电源物理器件（按位号去重） | **391** | 每个器件在原理图中只出现一次（U121 也是单个 `unit=1` 符号，100 脚全在一个符号上），无多单元重复 |
| PCB 封装 `footprint` 数 | **391** | 位号集合与原理图 100% 相同 |
| `Stueckliste.csv` 的 `Anzahl` 列总和 | **391** | 96 个分组行（按 Value 和 Footprint 大小写敏感分组） |
| PADS `PSDR_2.6.1_netlist.json` 的 `part_count` | **391** | `parts` 字典 391 项，`Bauteiltyp (PADS)` 与其 `part_type` **391/391 完全一致** |
| 电源/接地/`PWR_FLAG` 符号实例（不在 391 内） | 343 | GND 194、+3V3 46、+3V3_CPU 29、PWR_FLAG 11、V_SUPPLY 11、LIPO 10、+5V_BOOST 10、+5V 8、LPF_5V 7、+5V_AMP 6 等 12 种 |

391 件按位号前缀分类（读得）：

| 类别 | 数量 | 备注 |
|---|---|---|
| `C` 电容 | 157 | 含 C307/C320（Value `OPEN`，`dnp=no`） |
| `R` 电阻 | 107 | — |
| `U` IC/模块 | 34 | 含 U121 MCU、U287 HMC1023、U185 GPS 模块、U241 Si5338A、U304 增益块等 |
| `L` 电感/磁珠/巴伦位号 | 11 | 注意 L39 是巴伦 `WBC2-1TL`、L41/L81 是混频器 `ADE-2ASK`（PADS 用了 L 前缀，不是纯电感！） |
| `Q` 晶体管 | 5 | `IRLML6401` PMOS 等 |
| `D` 二极管/LED | 4 | — |
| `Y` 晶振 | 3 | Y182（26 MHz）、Y183（32.768 kHz）、Y237（26 MHz） |
| `M1–M7` 安装孔 | 7 | Value `Montageloch` |
| `F1–F6` 光学基准点 | 6 | Value `Passermarke`（Fiducial） |
| 连接器/开关/测试盘/单针焊盘等 | 57 | 含 `+`、`-`、`GND`、`LIPO` 等测试焊盘（`PAD_1MM` 共 33 个）、`0.1" 1PIN` 9 个（`+`、`-`、`CLK` 等）、`ANT/VNA-IN`、`VNA-OUT`、`USB`、`EARPHONE`、`MICROSD`、`J153`、`J170`、`BOOT`、`RST`、`CW1/CW2`、`X1/X2` 等 |
| **合计** | **391** | — |

> **采购口径提醒**：391 把测试焊盘、单针插针位、安装孔（7 个）、Fiducial（6 个）都算了进去。仓库 `WO-psdr-takeover.md` 记录 2.6.1 正式采购 BOM（`PSDR2.6.1_BOM.xls`）展开去重后只有 **322 个唯一电子件位号**（89 个合并项行 / 324 个展开位号），差值正是测试点、结构件、Fiducial、不贴装等。因此对外说“板上有 391 个物理封装/原理图器件”是对的，**说“要采购贴装 391 个元件”是错的**。

---

## 4. U304 与 U16/U24/U30 详细核查（装什么料、什么封装、引脚怎么接）

以下全部直接取自 2.6.2 `.kicad_sch` 属性 + `.kicad_pcb` 焊盘网络，并用自写原理图连网结果交叉确认一致（读得 / 算得）。所在原理图页均为 **第 9 页 `hf_schaltung.kicad_sch`（`HF-Umschaltung, Verstärker, VNA`）**。

### 4.1 U304（增益块）

| 项目 | 实测值 |
|---|---|
| 型号（`Value` / `lib_id`） | **`HMC482ST89`** / `PSDR:HMC482ST89` |
| PADS 元件类型 | `MMIC-AMP_HMC482ST`（`Bauteiltyp (PADS)` 属性） |
| 封装（原理图 `Footprint` = PCB `fpid`） | **`PSDR:MMIC-AMP-HMC482ST`**（`PSDR.pretty/MMIC-AMP-HMC482ST.kicad_mod`，SOT-89 类 3 逻辑脚焊盘，带 pin 2 的 tab/定制铜形） |
| 装配状态 / 面别 / 位置 | `dnp = no`（贴装）；`B.Cu`（Bottom 底层）；PCB `(-39.839902, -13.474701, -90°)`，折合贴装表 `(10.160, 45.974) mm` |
| 身份备注 | 2.6.1 BOM（`PSDR2.6.1_BOM_flat.csv` 行 77）这一行的 Digikey 号写 `599-1068-1-ND`、MPN 栏写 **`SXB-2089Z`**，并带作者原注 `"Name mismatch is okay, The Digikey part # is the correct part"`。这正是仓库 G1 争论（`SXB-2089Z` vs `HMC482` 族）的来源。**DM2NT 2.6.2 原理图与 BOM 的 `Wert`（Value）栏采用的是 `HMC482ST89`（按封装/part_type 名取的型号），没有换成 ZDH3020，也没有采用 SXB-2089Z 字样。** |

**U304 逐脚连接表**（pin number → 符号脚名 → 网络名 → 同网其它器件引脚 → 物理去向）：

| 脚号 | 符号脚名 | 网络（板内网名） | 同网连接的其它器件（去掉本器件） | 说明 |
|---|---|---|---|---|
| 1 | `RFIN` | `.../RF_AMP_IN`（PCB 全名 `/HF-Umschaltung, Verstärker, VNA/RF_AMP_IN`） | `C13.2`、`L11.1`、`BIAS.1` | 射频输入脚。经 `C13`（100N 隔直）通向 `C13.1`→`U16.12`；直流偏置从 `L11` 输入侧馈入（`L11.2` 节点还挂着 `R6` 与 `R14`）；测试盘 `BIAS` 直接挂在此输入节点上 |
| 2 | `GND` | `GND` | GND 全网（261 脚网络的一部分） | 接地 |
| 3 | `RFOUT` | `.../RF_AMP_OUT`（全名 `/HF-Umschaltung, Verstärker, VNA/RF_AMP_OUT`） | `C305.2`、`L19.1` | 射频输出兼直流供电注入脚：一路经 `L19`（220 µH 偏置电感）从 `+5V_AMP` 馈电（`L19.2` 在 `+5V_AMP`），一路经 `C305`（100N 隔直）到 `C305.1`→`U16.4` |

**U304 周边偏置/去耦电路现状（与 2.6.1 完全相同，未按 rev-B 改）**：
- 输入偏置支路：`+5V_AMP` → **`R6`（Value `100R`，封装 `0603_BORDERLESS`，`dnp=no`）** → 节点 `Net-(L11-Pad2)` → **`L11`（Value `220u`，封装 `IND_SMT_220UH_SRN4018-221M`，`dnp=no`）** → `RF_AMP_IN`（U304.1）。
- 并联泄放/分压支路：上述 `Net-(L11-Pad2)`（含 `R6.1`、`L11.2`）还挂着 **`R14.2`（`R14` Value `100R`，`dnp=no`）**，而 **`R14.1` 接 `GND`**。即原设计在输入侧用 `R6`（上偏置到 +5V_AMP）和 `R14`（下拉至 GND）构成分压，再经 `L11` 扼流送进 `RFIN`——这正是现代“输出侧偏置”增益块（ZDH3020）必须拆掉 `R6` 和 `L11`（以及清理 `R14` 支路）的原因。
- 输出侧供电路径：`+5V_AMP` → **`L19`（`220u` = 220 µH，`dnp=no`）** → `RF_AMP_OUT`（U304.3）→ 经 `C305` 隔直输出到 U16。`L19` 封装 `IND_SMT_220UH_SRN4018-221M` 是 SRN4018（约 4×4 mm 级）220 µH 功率电感封装，与 22 µH 射频扼流圈的常规小封装不同。
- `+5V_AMP` 现有去耦：`C7 = 2U2`（2.2 µF，距 L19 约 4.06 mm）、`C8 = 1N`（1 nF，距 L19 约 4.34 mm）、`C9 = 100P`（距 L19 约 5.08 mm），另有 `R12 = 10R` 接 `Q5_D` 供电开关支路。**没有 rev-B §8.4.1 要求新增的专用 `1 µF + 1 nF` 组合（也没有把 1 nF 移到 L19 近旁）**。
- 邻件贴装坐标（贴装表 mm，Y 向上）：`U304` (10.160, 45.974, Bottom)；`L19` (9.398, 42.418, Top)；`C305` (11.430, 42.164, Bottom)；`R6` (7.874, 46.482, Top)；`C7` (9.398, 46.482, Top)；`C8` (10.922, 46.482, Top)；`R14` (12.954, 48.514, Top)；`L11` (9.398, 50.546, Top)；`C13` (13.208, 50.546, Top)；`U16` (16.002, 44.958, Top)。

### 4.2 U16 / U24 / U30（三片射频开关）

**三片共同的料号、封装、脚位结构**（读得）：

| 项目 | 实测值 |
|---|---|
| 型号 `Value` / `lib_id` | **`MASWSS0129`** / `PSDR:MASWSS0129`（注意 Value 本身无 `TR`；`Bauteiltyp (PADS)` 列是 `RF_DPDT_MASWSS0129TR`，`Stueckliste.csv` 里这三片合并一行 `U16,U24,U30`，`Anzahl=3`） |
| 封装（原理图 `Footprint` = PCB `fpid`） | **`PSDR:RF_DPDT_MASWSS0129TR`**（`PSDR.pretty/RF_DPDT_MASWSS0129TR.kicad_mod`） |
| 封装焊盘数与分组 | **13 个焊盘**：7 个接地脚（1、2、5、8、9、11、13）+ 2 个控制脚（3=`V1`、7=`V2`）+ 4 个射频脚（4、6、10、12） |
| 符号 RF 脚名 | 脚 4、6、10、12 在符号里的脚名全部是 **`~`**（未命名）；7 个接地脚里只有 5 和 11 分别标了 `G1`、`G2`，其余为 `~` |
| 装配状态 / 面别 / 位置 | 全部 `dnp = no`、`F.Cu`（Top）、旋转 `0°`；贴装表位置：**U16 `(16.002, 44.958)`、U24 `(16.002, 36.830)`、U30 `(16.002, 28.702)`**（同一列 x=16.002 mm 竖排） |

**13 脚通用接法表（三片相同的部分）**：

| 焊盘号 | 符号脚名 | 接的网络 | 作用 |
|---|---|---|---|
| 1, 2 | `~` | `GND` | 接地端子/机械地焊盘 |
| 3 | `V1` | 各片控制网 A（见下表） | 控制输入 1（对应 ZDH5438 的 V1 逻辑功能，但脚号不同！） |
| 5 | `G1` | `GND` | 地 |
| 7 | `V2` | 各片控制网 B（见下表） | 控制输入 2 |
| 8, 9 | `~` | `GND` | 地 |
| 11 | `G2` | `GND` | 地 |
| 13 | `~` | `GND` | 地 |
| 4, 6, 10, 12 | `~` | 每脚各接**唯一一颗**串联电容（均为 `100N`） | 4 个射频端口 |

**每片引脚逐脚接线与远端去向表**（网络连接 + 经串联电容两跳追踪到的远端；与仓库 `docs/PSDR-switch-maps.md` §1 一致，本次用 2.6.2 文件重新逐脚验证）：

- **U16**（控制：pin 3 `V1` = `AMP_SWITCH_A` ↔ `U121.22`（PA0）；pin 7 `V2` = `AMP_SWITCH_B` ↔ `U121.5`（PE6））：

| U16 脚号 | 直连网络 | 经串联件后到达的远端（读得） |
|---|---|---|
| 1, 2, 5, 8, 9, 11, 13 | `GND` | 地网络 |
| 3 (`V1`) | `AMP_SWITCH_A` | `U121.22`（MCU 直接驱动） |
| 4 | `Net-(C305-Pad1)` | 经 `C305`（100N）→ `RF_AMP_OUT`（连接 `U304.3`、`L19.1`）—— **U304 放大输出侧** |
| 6 | `.../U16_6` | 经 `C21`（100N）→ `U24.10`（级联到 U24 第 10 脚） |
| 7 (`V2`) | `AMP_SWITCH_B` | `U121.5`（MCU 直接驱动） |
| 10 | `.../U16_10` | 经 `C303`（100N）→ `Net-(ANT/VNA-IN-RF)` → **`ANT/VNA-IN.1`（天线/SMA 输入口）** |
| 12 | `Net-(C13-Pad1)` | 经 `C13`（100N）→ `RF_AMP_IN`（连接 `U304.1`、`L11.1`、`BIAS.1`）—— **U304 输入侧** |

- **U24**（控制：pin 3 `V1` = `IMP_BRIDGE_SWITCH_A` ↔ `U121.16`（PC1）；pin 7 `V2` = `IMP_BRIDGE_SWITCH_B` ↔ `U121.30`（PA6））：

| U24 脚号 | 直连网络 | 经串联件后到达的远端（读得） |
|---|---|---|
| 1, 2, 5, 8, 9, 11, 13 | `GND` | 地网络 |
| 3 (`V1`) | `IMP_BRIDGE_SWITCH_A` | `U121.16` |
| 4 | `Net-(C26-Pad1)` | 经 `C26`（100N）→ `IMP_BRIDGE_OUT`（连接 `R23.1`、`R29.2`）—— 阻抗桥输出臂 |
| 6 | `.../U24_6` | 经 `C27`（100N）→ `U30.10`（级联到 U30 第 10 脚） |
| 7 (`V2`) | `IMP_BRIDGE_SWITCH_B` | `U121.30` |
| 10 | `.../U24_10` | 经 `C21`（100N）→ `U16.6`（级联回 U16 第 6 脚） |
| 12 | `Net-(C20-Pad1)` | 经 `C20`（100N）→ `IMP_BRIDGE_IN`（连接 `R22.2`、`R23.2`）—— 阻抗桥输入臂 |

- **U30**（控制：pin 3 `V1` = `TX_RF_SWITCH_A` ↔ `U121.36`（PB2）；pin 7 `V2` = `TX_RF_SWITCH_B` ↔ `U121.31`（PA7））：

| U30 脚号 | 直连网络 | 经串联件后到达的远端（读得） |
|---|---|---|
| 1, 2, 5, 8, 9, 11, 13 | `GND` | 地网络 |
| 3 (`V1`) | `TX_RF_SWITCH_A` | `U121.36` |
| 4 | `.../U30_4` | 经 `C35`（100N）→ `Net-(C35-Pad1)` → **`L39.6`**（`L39` 是 `WBC2-1TL` 巴伦，去混频器方向） |
| 6 | `unconnected-(U30-Pad6)` | **空掷位**：无任何其它器件脚连接（原理图也是单脚独立网络），与仓库“U30 pin 6 = 空掷位”记录完全一致 |
| 7 (`V2`) | `TX_RF_SWITCH_B` | `U121.31` |
| 10 | `.../U30_10` | 经 `C27`（100N）→ `U24.6`（级联回 U24 第 6 脚） |
| 12 | `Net-(C306-Pad2)` | 经 `C306`（100N）→ `RF_REF`（同时连接 `VNA-OUT.1`、`REF.1`、`C322.1`、`R28.1`、`R321.2`）—— **VNA 输出/参考口** |

**对 rev-B 直接有用的两点事实**：
1. 工单 §8.4.2 点名的 **9 颗现有串联隔直电容 `C13, C20, C21, C26, C27, C303, C305, C306, C35` 在 2.6.2 里实测 Value 全部是 `100N`（100 nF）**——满足 D4 “四 RF 口各串 ≥10 nF，够值就复用”的条件，WP2 换开关时可原位复用这 9 颗电容。
2. 由于 4/6/10/12 脚在符号里只有 `~`（无 ANT1/ANT2/RX/TX 功能名），**仅凭 2.6.2 原理图仍然无法知道旧芯片这 4 个焊盘哪两个是一对极公共端、哪两个是 RX/TX 掷向**——仓库 `PSDR-switch-maps.md` 指出的“原厂 PDF 404、缺物理引脚图”缺口在 2.6.2 里**并没有被补上**。

---

## 5. 与 `origin/next` 2.6.1 KiCad 及 rev-B 工单 §8 逐项对比

### 5.1 与 `origin/next` 2.6.1 KiCad 工程的整体关系（两套 2.6.1 文件不可混着读）

先交代两个基线的本质差异，避免后面数字被误读：

- `origin/next` `dist/kicad/` 里的 2.6.1 是**团队用脚本从 `Hardware/PSDR.asc` 重建**的版本：原理图 `Value` 写的是 PADS `part_type`（如 `CAP_0603`）而不是元件值，封装引用写作 `PSDR_PADS:...`（如 `PSDR_PADS:CAP_0603`），`dist/kicad` 目录里**没有配套的 `.pretty` 封装库目录**；PCB 方面：
  - `PSDR_2.6.1.kicad_pcb` 是早期板（0 条走线段、0 个铺铜 zone、419 过孔）；
  - `PSDR_2.6.1_pcb_spike_full.kicad_pcb` 与 `PSDR_2.6.1_revB.kicad_pcb` 是后续带走线复现板（5034 段 `segment` + 22 段 `arc`、12 个 zone 轮廓、419 过孔），其中 `revB` **只做了网络合并与 EARPHONE 焊盘内移，还没画 VDDBG 连接铜皮**（`edit-sheet` 末尾明写“还没做的：这条连线”），且文件内铺铜多边形为空（未填充）。
- DM2NT 2.6.2 是从 **PADS 原始数据高精度转换成完整 KiCad 10 工程**，封装名取自板级 footprint（如 `PSDR:0603_BORDERLESS`），Value 取自 PADS 布局 `Value`（如 `100N`、`HMC482ST89`），PCB 走线/铺铜均已填充并与原理图闭环。

| 对比维度 | `next` `PSDR_2.6.1.kicad_pcb`（旧板） | `next` `PSDR_2.6.1_revB.kicad_pcb`（工单 revB 底版） | DM2NT 2.6.2 `PSDR.kicad_pcb` |
|---|---|---|---|
| 位号集合 | 391（与另两者完全一致） | 391（完全一致） | 391（完全一致） |
| 走线 `segment` / `arc` / `via` | 0 / 0 / 419 | 5034 / 22 / 419 | **4637 / 22 / 420**（较原走线合并了部分共线段；多出的 1 个过孔即 VDDBG 过孔） |
| `zone` 轮廓 / 已填充非空 zone | 0 / 0 | 12 / **0（未铺铜填充）** | **14 / 12**（12 个有 `filled_polygon`，2 个 B.Cu GND 为空） |
| 板厚设置 | 默认 1.6 mm | 默认 1.6 mm | **0.91916 mm**（真实 4 层 3×0.254 叠层，含阻焊） |
| VDDBG 网络（U287.28、C292.1） | 原 `$$$` 网 | **已并入 `LPF_5V`**（edit-sheet A1 已做） | **已并入 `LPF_5V`** |
| VDDBG 连接铜皮（A2） | 无 | **未画**（留待人工在 EDA 画） | **已画**（B.Cu 0.25mm 短线 + 0.6/0.3mm 过孔 + In1.Cu 0.3mm 走内层） |
| EARPHONE pad 1 | 原位 `(1.0, -2.825)` | **已内移 `(1.3, -2.825)`、1.1×1.1** | **原位未内移**（`x=1.0` 板坐标，`custom` 多边形焊盘） |
| 封装/符号库自包含 | 无本地 `.pretty` | 同左 | **完整自带（53 封装 + 58 符号）** |

**网络对拍结论（按 `kicad_netlist_compare.py` 同一“引脚集合分区”算法，用 2.6.2 PCB 焊盘网络计算）**：
- `origin/next` `tools/kicad_netlist_compare.py` 的输入是 KiCad 导出的 XML 网表，本机无 `kicad-cli` 不能直接生成 XML，因此我们把它第 18–91 行的分区比较逻辑原样应用到 2.6.2 PCB 的 `(refdes, pin)` 焊盘网络上：
  - PADS `netlist.json` 网络数 **278**（单焊盘以上的网）；DM2NT KiCad 网络数 **277**；
  - **逐集合完全相同的网络 = 276 个**；`missing pins`（丢脚）= **0**；`pins in >1 net`（一脚进两网）= **0**；
  - 差异只有 2 组：`only in pads` = 旧 `LPF_5V`（13 脚集合）与 `$$$15137`（2 脚集合）；`only in KiCad` = 新 `LPF_5V`（15 脚集合，= 旧 LPF_5V 13 脚 + U287.28 + C292.1）。
  - 结论：**DM2NT 2.6.2 的电气连接相对 PADS 2.6.1 的唯一拓扑改动，就是把 `$$$15137`（VDDBG）并入 `LPF_5V`。** 其它网上未命名网从 `$$$xxxxx` 改名为 `Net-(C13-Pad1)` 或 `/页名/信号名` 只是**网名变了、成员没变**（按名字比会误报几百处差异，按分区比则 276/278 完全一致）。

### 5.2 DM2NT 2.6.2 相对 2.6.1 的改动逐项对照（验证 `LIESMICH.md` 自述）

| # | 改动项 | V2.6.1 基线（读得） | DM2NT V2.6.2 实测（读得/算得） | 是否与 `LIESMICH` 一致 |
|---|---|---|---|---|
| 1 | U287（HMC1023）pin 28 `VDDBG` | 与 `C292.1` 在私有网 `$$$15137` 上，只接电容不供电（缺陷 D-02） | `U287.28` 与 `C292.1` 均在 **`LPF_5V`**（15 脚网）；原理图第 10 页可直接看到 pin 28 经 `C292` 并连到 `LPF_5V` 电源符号；PCB 已画新铜（详见 §5.3 D7 行） | 一致，且比 2.6.1 的 `next revB` 文件多做完了拉铜 |
| 2 | IF In-Amp `U255`、`U272` | `MCP6N11`（BOM Digikey `MCP6N11-010E/SN-ND`；手册把原版称为 `-010`） | `Value = MCP6N11-100E/SN`（封装仍 `PSDR:MCP6N11`，引脚网络完全不变：`U255` 脚 1 接 `R254.1`+`U15.4` VFG，`U272` 脚 1 接 `R266.1`+`U15.9`，VREF 接 `HALF_VCC`，`EN/CAL` 接 `INAMP_ENABLE`） | 一致 |
| 3 | `R254`、`R266` | `1K`（1 kΩ） | `100R`（100 Ω），`dnp=no`（封装仍 `0603_BORDERLESS`，另一端接 `HALF_VCC`） | 一致 |
| 4 | 麦克风 `U32` | `SPU0410HR5H`（BOM `MICROPHONE_MEMS_SPU0410HR5H-PB`） | `Value = AMM-3742-T-R`，`Footprint = PSDR:MICROPHONE_MEMS_SPU0410HR5H-PB_ALT`（原理图、PCB 一致），`dnp=no`；脚 1=`+3V3`（VDD）、脚 2=`GND`、脚 3=`GND`、脚 4=`Net-(C33-Pad1)`（经 `C33` 100N 输出） | **物理焊盘位置/网络与板子相容，但 PUI 原厂 pin 编号不同**（封装 pad 1=+3V3、pad 4=输出在 PUI 手册里对应的是它的 pin 4=VDD 和 pin 1=Output，DM2NT 说的“pin 1 VDD”指封装 pad 号，详勘与贴装陷阱见 §8.4.3）；封装名带 `_ALT`（`Stueckliste.csv` 的 Footprint 列也是 `_ALT`，只有第 5 列 `Bauteiltyp (PADS)` 还写不带 `_ALT` 的原 part_type） |
| 5 | `R167`（`U161` MCP73871 充电器 `PROG3` 脚） | `1K` | `10K`（10 kΩ），`dnp=no`；`R167.1=GND`、`R167.2` 接 `U161.12 (PROG3)`；PCB `Value` 也已同步为 `10K`，`Stueckliste.csv` 也归入 `10K` 行 | 一致（12-20 后改，Gerber 是 12-19 出的，0603 焊盘不变所以 Gerber 无需变）。旁边的 `R162`（`PROG1`，接 `U161.13`）保持 **`1K`（充电电流设定）未动** |
| 6 | 背面丝印 | `HW V2.6.1 - 6/29/2016`、`portablesdr.com` | `HW V2.6.2 DM2NT 12/2026`、`dm2nt.goip.de`，保留 `Michael Colton - KE7HIA` | 一致（丝印层文字改动需重出 B.Silkscreen） |
| 7 | 其余器件拓扑/封装/位置 | 391 件 | 除上面 5 处 Value/型号外，**所有 391 件 PADS part_type 不变、391 件位置/面别不变、除 VDDBG 外全部 276 个网络分区不变** | 在“连线/封装/位置”意义上成立；**但 `Value` 字段里有 11 个从 `.asc` 继承的历史阻值错误，与 2.6.1 原理图 PDF + BOM 不一致（见 §5.6）** |

> **2026-12-27 手册核实更新**：已取得 Microchip MCP73871 原厂手册 `DS20002090E` 核对，下述公式（`I_REG=1000/R_PROG1`、`I_TERM=1000/R_PROG3`）和 `PROG3` 推荐阻值范围 **5–100 kΩ** 均与原厂原文一致（原文用词为 *recommended PROG3 resistor values are between 5 kΩ and 100 kΩ*）；补充容差：10 kΩ 对应 I_TERM 规格为 **75 / 100 / 125 mA**（typ 100 mA，±25%），1 kΩ 低于推荐下限 5 倍（`算得` 等效阈值约 1 A），详见 §8.4.2。

关于第 5 项 R167 的技术点评（原第一轮记录，`DS20002090E` 现已核实）：`LIESMICH` 给出的理由是 1 kΩ 使 `PROG3`（充电截止电流编程）对应的截止电流约 1 A，超出数据手册规定的 5–100 kΩ 电阻编程区间，导致电池电压刚到 4.2 V（实际只充到约 70–80%）就报“充满”；改成 10 kΩ 对应约 100 mA 截止，匹配原装 604561（约 1500–1800 mAh）电池。工程方向合理，**属于真实的充电器设计缺陷修复**，但：① Microchip MCP73871 原厂数据手册不在本仓 `datasheets/` 里，上述 5–100 kΩ 与截止电流数值引用的是 DM2NT 的计算口径（`算得` 级），正式采纳前建议对照 Microchip 手册公式复核；② 这是**独立于 rev-B §8 的方案外改动**。

### 5.3 与 rev-B 工单 §8（2026-11-12 敲定版）逐项对比

下表按 D1–D10 / WP1–WP5 / §8.4 与 §8.5 逐条核对（用户点名的 ZDH3020 / ZDH5438、R6/L11/R14 DNP、L19 22 µH、VDDBG 并入 LPF_5V 重点展开）。

#### （A）U304 换 ZDH3020 / GALI-4+（D2、D3、WP1、§8.4.1）——❌ 冲突：完全未实施

| 要求（§8.4.1） | DM2NT 2.6.2 现状（读得） | 差异与影响 |
|---|---|---|
| 拆 U304，放 **ZDH3020**（SOT-89，pin1=RFIN、pin2=GND、pin3=RFOUT/VDD）；备选 GALI-4+（BOM 二选一，GALI-4+ 需在 L19 供电串 `Rbias≈6.2Ω`） | 仍是 **`HMC482ST89`**，`Footprint = PSDR:MMIC-AMP-HMC482ST`（3 脚逻辑封装，B.Cu） | **未换料**。虽然两者都是 3 脚 SOT-89 外形且 pin1/pin3 射频功能顺序相近，但原焊盘封装是否匹配 ZDH3020 手册推荐 land（含热焊盘/散热铜皮、引脚间距）未核；更关键的是**偏置方式不同**：现 U304 从输入侧经 L11 馈直流，而 ZDH3020 必须改为**输出侧经 L19 注入偏置**。不能直接沿用 2.6.2 的 `RFIN/L11/BIAS` 铜路。另按 §8.2 顺序纪律“不要在 G1 之前定 U304 的具体料号”以及 §8.2 G1 分支“无论 SXB-2089Z 还是 HMC482 族都按 D2/D3 换 5 V 件”——2.6.2 的 `HMC482ST89` 标法属于“HMC482 族”这一支，结论仍是换，而不是保留它 |
| 验收：2–3 GHz 全驱动全负载无自激；7 MHz 增益 ≥18 dB；P1dB ≥+15 dBm（§8.5） | DM2NT 整版“未打板未实测” | 无法提供任何 rev-B 性能背书 |

#### （B）R6 / L11（/ R14）DNP（D2、§8.4.1）——❌ 冲突：一个都没 DNP

| 元件 | DM2NT 2.6.2 Value / `dnp` / 封装 | 现有引脚网络（读得） | rev-B 要求与施工提示 |
|---|---|---|---|
| `R6` | `100R` / `dnp=no` / `0603_BORDERLESS` | pin1 接 `Net-(L11-Pad2)`（与 L11.2、R14.2 同网）；pin2 接 `+5V_AMP` | §8 明确 **DNP**。2.6.2 未做任何 DNP |
| `L11` | `220u` / `dnp=no` / `IND_SMT_220UH_SRN4018-221M` | pin1 接 `RF_AMP_IN`（与 U304.1、C13.2、BIAS.1 同网）；pin2 接 `Net-(L11-Pad2)` | §8 明确 **DNP**。2.6.2 未做任何 DNP |
| `R14` | `100R` / `dnp=no` / `0603_BORDERLESS` | pin1 接 **`GND`**；pin2 接 **`Net-(L11-Pad2)`**（与 R6.1、L11.2 同节点） | **用户点名要求 R14 也 DNP；工单 §8 字面只写了 R6+L11 DNP（未点名 R14）**。R14 就是输入偏置分压网络里从 `L11.2` 下拉到 GND 的那只电阻（且它本身在 11 个阻值冲突名单里：原理图+BOM=`68R`、`.asc`=`100R`）。**把 R6/L11/R14 一起设为 DNP 最干净**：三者移除后 `RF_AMP_IN` 只保留 `C13.2`（隔直后信号）与 `U304.1`、`BIAS.1`（测试盘本身仍挂在该信号节点上、无直流馈入即满足 §8.4.1“`BIAS` 测试盘悬空”的本意），L11.2 侧也不会留下悬空的 R14 电阻与死铜。三者都不会触碰 `+5V_AMP`→L19 的新输出偏置路径 |
| `C13`、`C305` | 均 `100N`，`dnp=no` | C13.1 接 U16.12、C13.2 接 RF_AMP_IN；C305.1 接 U16.4、C305.2 接 RF_AMP_OUT | 按 §8.4.1 两者都**保留**（C13 若 1.8–3 MHz 插损偏大才换 1 µF；现值均为 100 nF ≥10 nF） |

> **DNP 的工程写法要求**：rev-B §5 要重出 BOM，DNP 必须在 KiCad 里勾 **`dnp=yes`（Do Not Populate）** 并在 BOM 工具里勾选排除 DNP（或单列 DNP 清单），**不能只改 Value 文字**（2.6.2 的 `R6/L11/R14` 目前连 DNP 标记都没有；C307/C320 也只是 Value 写 `OPEN` 而 `dnp=no`）。

#### （C）L19 改 22 µH + 1 µF/1 nF 去耦（§8.4.1）——❌ 冲突：感量、封装、去耦均未改

- `L19` 在 2.6.2 里仍是 **`220u`（220 µH）**，`Footprint = PSDR:IND_SMT_220UH_SRN4018-221M`（SRN4018 功率电感大封装）。
- §8.4.1 要求改为 **`22 µH`**（按 ZDH3020 5–300 MHz 应用电路，感量相差 10 倍），并建议核封装适配；同时**在 `+5V_AMP` 侧加 `1 µF + 1 nF` 去耦（1 nF 靠近 L19）**。
- 2.6.2 在 `+5V_AMP` 上只有原有的 `C7=2U2`（2.2 µF）、`C8=1N`（1 nF，但距 L19 4.34 mm，并不是紧邻 L19 的新近端去耦）和 `C9=100P`，**没有新增 1 µF，也没有为 L19 新增/挪近 1 nF**。若走备选 GALI-4+（D3），还要串 `Rbias≈6.2 Ω`，2.6.2 里同样没有这个电阻位。

#### （D）三片 T/R 换 ZDH5438（D4、D8、D9、WP2、§8.4.2）——❌ 冲突：料与封装均未换；且 WP2 真值表映射前提仍未闭合

1. **封装与焊盘不可直接互换（读得 `ZDH5438_v1.2.0.pdf` 原件 + 2.6.2 PCB）**：
   - DM2NT 2.6.2：3× `MASWSS0129`，**13 焊盘**封装 `PSDR:RF_DPDT_MASWSS0129TR`（7 个 GND + pin3 V1 + pin7 V2 + pin 4/6/10/12 四个 RF 口）。
   - ZDH5438：**DFN 1.5×1.5-6（6 脚）**，原厂脚位：
     - **pin 1 = `ANT1`**，**pin 2 = `V2`**（控制 2），**pin 3 = `ANT2`**，**pin 4 = `RX`**，**pin 5 = `V1`**（控制 1），**pin 6 = `TX`**。
     - 控制电平：高 `+1.8…+5 V`、低 `0…+1.0 V`（极限控制电压 6 V）→ 满足 **D8**（换 ZDH5438 后 3V3 轨够用，`R113` 默认不动）。
     - 原厂真值表（`ZDH5438_v1.2.0.pdf` 第 1 页）：
       - `V1=1, V2=0` → `ANT1–RX` 通（`ANT1-TX` 断）、`ANT2–TX` 通（`ANT2-RX` 断）；
       - `V1=0, V2=1` → `ANT1–TX` 通（`ANT1-RX` 断）、`ANT2–RX` 通（`ANT2-TX` 断）。
     - 即 `ANT1`（pin1）和 `ANT2`（pin3）是两个 pole 的公共端，`RX`（pin4）和 `TX`（pin6）是两个掷向（交叉/转换式 DPDT）。手册应用要求**四个 RF 口各串 10 nF 隔直**（与 D4 一致）。
   - **严禁按旧焊盘号硬接 ZDH5438**：旧封装 pin 2、pin 3、pin 5 在 2.6.2 上是 GND/V1/GND，而在 ZDH5438 上 pin 2 是 `V2`、pin 3 是 `ANT2`、pin 5 是 `V1`；旧 RF 脚是 4/6/10/12，而 ZDH5438 的 pin 6 是 `TX`、pin 4 是 `RX`（pin 10、12 在 ZDH5438 上根本不存在）。换封装必须重画封装映射：
     - 原控制网 A（`*_A`，接旧 pin 3 `V1`）→ **ZDH5438 pin 5 (`V1`)**；
     - 原控制网 B（`*_B`，接旧 pin 7 `V2`）→ **ZDH5438 pin 2 (`V2`)**；
     - 原 4 个 RF 铜网（接在旧 4、6、10、12 上）→ 按正确极性映射到 **pin 1 (`ANT1`)、pin 3 (`ANT2`)、pin 4 (`RX`)、pin 6 (`TX`)**，每路串联电容复用现有 100 nF（均 ≥10 nF，符合 D4）。
2. **G1 / 真值表缺口 2.6.2 没有解决（冲突于 D4/D9“新开关引脚映射必须复刻现有 `signalPath()` 真值表”）**：
   - `docs/PSDR-switch-maps.md` 与 `signal_path_table.h` 头注释已写明：MASWSS0129 只有镜像级逻辑真值表，**13 个焊盘里哪四个对应 ANT1/ANT2/RX/TX、哪个控制组合对应哪一列，没有物理引脚图**（原厂 MACOM PDF 2026-11-10 复核 404 撤档）。
   - DM2NT 2.6.2 的 U16/U24/U30 符号只把 4、6、10、12 标成 `~`，**没有带来原厂物理引脚映射**，也无法从铜网反推出芯片内部导通关系（因为每个 RF 脚接的都是无源隔直电容，芯片不在原理图里表达内部开关拓扑）。
   - 因此在换 ZDH5438 之前，**必须先做 `PSDR-switch-maps.md` §4 的 M1–M3 万用表实测**（对 U24.3/7、U30.3/7、U16.3/7 分别写 1/0 和 0/1，量各 RF 电容端之间的两态通断），确认旧板每片在 `(A,B)` 两种驱动下的**实际导通脚对**，才能把 4 个 RF 网正确映射到 ZDH5438 的 `ANT1/ANT2/RX/TX`。2.6.2 让这件事变得好看、好查了（原理图第 9 页连线清楚），但**代替不了这一步实测**。
3. **固件侧配合现实（与 D9“不改固件/复刻真值表”直接相关）**：
   - 本仓 `origin/next` 当前 `Source_F7/src/signal_path_table.h`（7 态表）里：态 0/1/2 写 `amp_sw_a/b = 0/1`；态 3 `transmit_with_amp_no_filter` 虽然打开了 `amp_power`（0=开）和 `five_volt_en`（1=开），**`amp_sw_a/b` 仍然写的是 `0/1`**（即工单说的“态 3 加电但仍走旁路”/#16 现象；该行注释在 11-23 版里仍未把 amp_sw 改成放大接通值）；态 4/5/6 全部 `valid=0` 不写任何脚；`FILTER_S0/S1` 全部固定写 `(1,0)`。
   - 所以在**固件冻结**前提下，如果新 ZDH5438 的 `(V1,V2)` 导通表和原硬件期望不一致，**不能只靠原理图自己“反正 V1 接 A、V2 接 B”**——必须让 ZDH5438 在每个 `(V1,V2)` 组合下的导通结果复刻原系统期望的通路（或者按 D9 用硬件跳线/开关选路，而不是指望 `signalPath()` 自动切到放大通路）。这一点必须在 WP2 画线前逐片核对完。
4. **U30 空掷位（pin 6）用途受 ZDH5438 拓扑限制**：
   - 现在 U30 有 4 个 RF 焊盘，其中 3 个已接信号（pin 4→C35 去巴伦、pin 10→C27 级联、pin 12→C306 去 RF_REF），**pin 6 空着**，因此仓库 §3/§4 把它当作“6 段滤波选路预算里唯一现成的掷位资源”。
   - 换成 ZDH5438 后，4 个 RF 端子固定分成两对极（`ANT1` 切向 `RX` 或 `TX`，`ANT2` 同步切向另一边）——原本空着的第 4 个 RF 网映射到 ZDH5438 的某一个 RF 脚后，**它的通断也由同一组 V1/V2 决定，不再是独立可控的“自由掷位”**。§4 设想的“拿 U30 空掷位换一路滤波”若用 ZDH5438 实现必须重新论证；好消息是 **§8 D9 与 §8.4.3 第一版已经规定“波段切换用硬件跳线/旋钮”**，不依赖 U30 空掷位做软件选路，两者是自洽的。

#### （E）高功率 TX 按波段滤波（D5、D6、WP3、§8.4.3）——❌ 冲突：完全没有

- §8.4.1 明确要求：**保留 `C305`，在 `C305` 之后、`U16` 之前接入滤波组**（若 8×8 mm 的 U304 局部区放不下，须按 §2 重新开范围，允许动到 U16 区，不再叫“只动 U304 区”）。
- 在 2.6.2 里，`C305` 之后、`U16` 之前的物理位置极其明确：就是网络 **`Net-(C305-Pad1)`，它上面只有两个焊盘 `C305.1` 和 `U16.4`**（中间没有任何其它器件）。这是 2.6.2 高保真 PCB 给 WP3 提供的一个干净插入点（切断 `C305.1` 到 `U16.4` 的这段直连铜、串入滤波组即可），但**目前这段网络就是一根直连线，2.6.2 没有加任何滤波元件**。
- §8 WP3 要求的滤波组内容，在 2.6.2 中**一项都没有**：
  - **D6a（优先）**：6 段带通滤波组（`0.1–1.8 / 1.8–4 / 4–8 / 8–15 / 15–30 / 30–60 MHz`），兼作高功率 TX 滤波，需 G3 通过且空间允许；
  - **D6b（最少备选）**：专用 5 段 LPF（`0–4 / 4–8 / 8–15 / 15–30 / 30–60 MHz`，每段 7 阶 Chebyshev），压每个波段 3 次谐波到 **≤ −40 dBc**；
  - **D9 选路**：第一版用**板载跳线/旋钮**做波段切换（不改固件）。
- 2.6.2 器件总数仍是 391，没有任何新增的滤波电感/电容组、多段选择开关、波段跳线或旋钮位号。滤波器组若做在主板上需要明显超出原 U304 的 8×8 mm 范围（§8.4.1 已预告这一点），2.6.2 板框仍维持 100×65 mm 原样，没有为滤波组预留空地。
- 关于 **D5（低功率 TX 走 HMC1023 TX 方向 mux ch3 并保留其 LPF）**：2.6.2 完整保留了原 HMC1023（U287）及两片 mux `U211`/`U298`（2.6.2 里 `Value = SN74CBTLV3253`、封装 `PSDR:74CBTLV3253`），电路结构上 mux ch 选择位 `FILTER_S0/S1` 也原样保留。注意 **2.6.2 把 U211/U298 的 Value 写成 `SN74CBTLV3253`**，而仓库 G1/D-13 有 CB3Q vs CBTLV 网表/BOM 之争——2.6.2 的这个命名不代表解决了 G1，采购/真值表判断仍按 G1 实物丝印确认。
  - PDF 手册里只有 `HMC TX`（发射时 HMC1023 放大器 +20 dB，出厂默认开）和 `PRE`（HMC1023 amplifier）两个菜单说明，**没有提供作者实测的 ch3 谐波低 48–65 dB 或 <-45 dBc 数据**（D5 引用的实测背书来自仓库记录的作者测量/README `0967a7129`，不在本 PDF 内）。

#### （F）VDDBG 并入 LPF_5V（D7、WP4、§8.4.4 / edit-sheet 改动 A）——✅ 直接符合目标且已完成铜皮与 Gerber

| 验收点（§8.4.4 / edit-sheet A1–A3） | DM2NT 2.6.2 实测（读得 / 算得） | 判定 |
|---|---|---|
| A1 网络合并：`U287.28` 与 `C292.1` 所在网改名/合并到 `LPF_5V`，原私有网删除 | `$$$15137` 在原理图、PCB 焊盘、走线中均已消失；`U287.28` 与 `C292.1` 直接挂在 `LPF_5V`（与 `U287.2/4/16/21/22/23`、`C284.1`、`C290.1`、`C291.1`、`C284/290/291`、`C295.1`、`Q208.3`、`R286.2`、`R296.2` 同网，`LPF_5V` 共 15 个焊盘） | **通过**（不需要再在 EDA 里做 A1 网络改名） |
| A2 画连接铜（edit-sheet 参考方案：B.Cu 0.2032 mm 从 `C292.1` 直连到 `C291.1`） | **DM2NT 用了另一条更干净的路线（已在铜里画好）**：<br>① `B.Cu` 段：从 `C292` pad 1 中心 `(-15.7099, 21.9583)` 连到新过孔 `(-14.9000, 21.9500)`，线宽 **0.25 mm**（约 0.81 mm 长）；<br>② 过孔 1 个（整板 420 vs 原 419）：位置 `(-14.9, 21.95)`，尺寸 **0.6 mm / 钻孔 0.3 mm**，F.Cu↔B.Cu 金属化通孔（内层经 In1.Cu 连接、In2.Cu 地平面由铺铜自动让出隔离环）；<br>③ `In1.Cu` 段：从过孔 `(-14.9, 21.95)` 竖直到 `(-14.9, 17.666)`，线宽 **0.3 mm**，T 接在既有 `LPF_5V` 内层线 `(-18.4785, 17.6657)→(-10.4775, 17.6657)`（宽 0.508 mm）上 | **满足 D7/A1 目标且连铜已画完**，不用再画 edit-sheet 那条 B.Cu 到 C291 的线（叠加反而多余）。路线选择避开了 edit-sheet 实测出的 B.Cu 障碍走廊（那里有 F.Cu 线距直连线仅 0.037 mm 的问题），只用 **1 个** 过孔换到 In1.Cu 而非 edit-sheet 设想的“B.Cu→过孔→F.Cu→过孔→B.Cu”两个过孔 |
| 参数与 §8/edit-sheet 默认值的差异 | 线宽 0.25 / 0.3 mm（edit-sheet 参考值 0.2032 mm），过孔 0.6/0.3 mm（edit-sheet 参考值 0.8128/0.3556 mm）；走 In1.Cu 而非 F.Cu | **参数差异可接受**：DM2NT 工程规则 `min_track_width=0.2032`、`min_via_diameter=0.6`、`min_through_hole_diameter=0.3`，新铜宽度和过孔均满足其自身规则；0.6/0.3 孔径也在 PTH 钻孔文件里真实存在（`T1C0.300`），板厂按 0.3 mm 常规钻机可加工（下单时仍建议确认厂方最小成品孔径 ≥0.3 mm 工艺档） |
| A3 连通与间距验收：同网无断点，新增线距其它网 ≥0.15 mm（最好 ≥0.2 mm） | 几何自研测距（边到边，不含铺铜皮，铺铜皮会自动避让）：<br>• 新 B.Cu 段（w=0.25）距最近异网铜（`FILTER_IN_N` 走线）**0.603 mm**；<br>• 新 In1.Cu 段（w=0.3）距最近异物（GND 过孔）**0.2535 mm**；<br>• 新过孔铜盘（r=0.3）在各层距最近异网铜/焊盘：F.Cu **0.287 mm**（焊盘 `C78.2`）、In1.Cu **0.547 mm**、B.Cu **0.428 mm**、In2.Cu >1.2 mm；<br>• 钻孔边缘（r=0.15）距最近异网铜在 F.Cu 为 **0.437 mm** | **全部远大于 0.15 mm（也大于 0.2 mm）**，几何上满足 A3 |
| 参考插图 | 随包附 `V2.6.2_VDDBG_Korrektur.png`（左图“Unterseite (B.Cu): C292 → Via”，右图“Innenlage 1: Via → LPF_5V-Bahn”），与上面读出的坐标走向完全吻合 | 可直接作为改板说明插图复用 |

#### （G）R113（D8、G2、§8.4.5）——⚠️ 硬件网络未动，但 Value 取了 `.asc` 争议值

- §8 D8 决定：换 ZDH5438 后控制高电平 1.8–5 V，`+3V3_CPU`（约 3.0 V）够用，**`R113` 默认不动**，除非 G2 实测其它 3.3 V 负载需要 3.3 V（届时分支才考虑 `R113=450K` 改 3.3 V 档）。
- 2.6.2 中 `R113` 位置、网络未动（pin1=`+3V3_CPU`，pin2=`U114`（AP3417C）FB 节点，与 R112 共节点），`Value` 写的是 **`383K`**（来自 `.asc` 布局文件；而原理图 PDF 与 BOM 是 `402K`，属 11 个值冲突之一）。G2 若决定改 450K，2.6.2 未预置该改动。

#### （H）§8.5 验收清单逐条核查结果（以“拿 2.6.2 直接做 rev-B 底版”为前提）

| §8.5 判据 | 2.6.2 现状（读得 / 算得 / 自述） | 是否过关 |
|---|---|---|
| 圈外 **262 件**：坐标差=0、面别/角度差=0、位号集合差=空 | 位号集合差=空；面别差=0；按贴装表坐标口径位置差 ≤0.0005 mm（CSV 舍入级，物理坐标一致）；焊盘位置/角度与 PADS 2.6.1 原板一致（`next` 板上的 EARPHONE pad1 内移是团队手改，DM2NT 保持原板位置；`EARPHONE` 本身经复算在天线口 2 跳内、属于 **129 影响圈内**，不影响圈外 262 判据）。**但圈外 262 件里确有 `U32` 型号改了 `AMM-3742-T-R`、`R167` 阻值改了 `10K`，且有 9 个圈外电阻（`R68/R69/R75/R76/R72/R79/R268/R113/R164`）Value 口径与 2.6.1 原理图 PDF/BOM 三方表存在差异（前 8 个取了 `.asc` 少数派值）** | **坐标/面别/位号通过；贴装 BOM/Value 口径若要求“冻结不变”则不通过**（需按 WP 白名单回退或单列） |
| 影响圈外网络逐集合一致（`kicad_netlist_compare.py` 口径） | 四区并集按 `tools/revB_zone_closure.py` 原逻辑重算 = **129 件**（U304_gain 9 + DPDT 102 + HMC1023 99 + antenna_ports 19，去重后 129），圈外 **262 件**（复算数字与 `zones_summary.md` 完全吻合）。分区对拍：276/278 网络 pin 集合完全一致，唯一变更是 `LPF_5V` 增加的两个焊盘 `U287.28` 和 `C292.1`——**这两颗器件本身都在 129 影响圈内**（U287 是种子、C292 是一跳邻居）；`C292`/`U287` 旧私有网 `$$$15137` 也全在圈内。圈外器件自身没有任何一个引脚改接到别的网络 | **连接拓扑满足“变化只落在影响圈内”**；若脚本要求整板每个 `LPF_5V` 网名集合连成员都不变（把 `LPF_5V` 也当整体比较），需把 VDDBG 这一已批准变更列入白名单 |
| DRC：`clearance` 无 <0.15 mm；其它类别维持原样 | `.kicad_pro` 设定 `min_clearance=0.2032`、`min_track_width=0.2032`，Default 网络类 `clearance=0.2032`，`rule_severities.clearance='error'`，`drc_exclusions=0`。但 **edit-sheet 改动 B 的紧线距在 2.6.2 中原封不动保留**：<br>• 换算到 DM2NT 坐标后的斜线段 `(-26.4541,-26.6319)→(-25.7709,-25.9487)`（即 edit-sheet B1 那段）到 `U253.7` 焊盘（`unconnected-(U253-NC-Pad7)`，尺寸 1.5×0.4445 mm）实测边距 = **0.1174 mm**（与 `next` 官方 DRC 报告里的 `0.1174 mm` 精确一致）；<br>• B5a 段（`(-24.9301,-15.3797)→(-25.5449,-14.7649)`，w=0.3048）到 `U260.4` 焊盘实测边距 = **0.1248 mm**（对应 edit-sheet 报告的 0.1247 mm）；<br>• B3/B4 对应 GND 段坐标也在原处未动。<br>因此**至少存在 <0.15 mm 线距，不满足 §8.5**。同时，`LIESMICH` 声称“DRC **0 错误**、0 未连接”，与本文件中 clearance=error、min_clearance=0.2032 的现存几何存在**待核实矛盾**（可能 DRC 跑完后改过规则或导出时配置不同，或统计时排除了某些类别） | **不通过（<0.15 mm 明确存在）；官方 KiCad 10 DRC 计数须重跑核实，不可直接引用 LIESMICH 的 0 错误** |
| 重铺铜 **12/12** 非空 | 文件里有 **14 个 zone 轮廓**，其中 **12 个已填充非空**、**2 个 B.Cu GND zone 轮廓为空（0 块填充多边形）** | 非空铺铜数恰好是 12 个，但“12/12”的 zone 总数口径在 2.6.2 里对不上（14 个轮廓）；在 KiCad 重铺铜后应核实那 2 个空 zone 是否只是重叠冗余轮廓并清理或改写验收计数规则 |
| Gerber/钻孔与 `SHA256SUMS` | `Fertigung/` 是 **2.6.2 原样板**的完整可下单 Gerber（含 VDDBG 铜、0.3 mm 钻孔、半孔标记、更新后背面丝印），但**不是 rev-B 板**；`SHA256SUMS` zip 内未附 | 仅可作 2.6.2 对照件；rev-B 施工后按 §5 全新导出三件套并在独立目录生成新 `SHA256SUMS`（不覆盖 `dist/kicad` 历史清单） |

### 5.4 `.kicad_dru` 豁免规则与 EARPHONE 隐患（必须知情）

2.6.2 自带 `PSDR.kicad_dru` 共 5 条规则，其中 3 条实质是在**放宽 DRC 以容纳原 2.6.1 的物理瑕疵/结构特征**：

1. `Antipad NPTH (PADS: 12 mil)`：铺铜区（Zone）对 NPTH 机械孔的间距约束设为 `hole_clearance min 0.3048 mm`（12 mil，还原 PADS 原避让）。
2. `Randbauteile`：把 `CW1/CW2`（电键触点）、`ANT*`（SMA）、`VNA-OUT`、`USB`、`EARPHONE`、`SPEAKER`、`M1/M2/M3`（安装孔）这些器件与板框（Edge.Cuts）之间的 `edge_clearance` 最小值设为 **`0 mm`**（覆盖全局 `min_copper_edge_clearance = 0.5 mm`）：
   - 直接影响：**EARPHONE 1 脚伸出板框圆角的问题（仓库 edit-sheet 改动 D 实测外伸约 0.218 mm）在 DM2NT 里不做 DRC 报错**。
   - 我们核查 DM2NT 的 `EARPHONE` footprint 在 `(-49.999902, 25.499299)`（折合板坐标 fp 中心 x≈0），pad 1 局部锚点 `(1.0, 4.175)` 未内移（对应板坐标 pad1 中心仍是 `(1.0, -2.825)` 而不是 next `revB` 的 `(1.3, -2.825)`），焊盘是 `custom` 多边形（外框约 1.2×1.25 mm，顶点延伸到局部 x≈0.4 一侧）。
   - 结论：**edit-sheet 的改动 D（EARPHONE 1 脚内移）没有被 DM2NT 采用**，只是被 `.kicad_dru` 静默豁免了 DRC。原 2016 板就是这样生产的，如果 rev-B 想规避铣板切角风险，可按 edit-sheet D 内移（但它本身标注“未对照 SJ-42617 原厂 land pattern 核过”，内移前仍需核插座图纸）；若保留原样，要知情这是沿用原版未改，不是“已修复且无 DRC”。
3. `Bottom-Entry-Leisten`：`J170`（显示屏）和 `J153`（编码器）bottom-entry 排针的焊盘与通孔之间 `hole_clearance min 0 mm`——属 bottom-entry 连接器物理结构所致，但**板厂 CAM 预审可能仍会提示 pad-in-hole / 孔环不足**，下单前需和板厂确认按原设计接受。
4. 另外两条（PADDLE_* 走线到电键边缘 `edge_clearance=0`）也是照顾 CW1/CW2 板边半孔触点结构。除上述规则外，PCB 内还有若干局部间距设置（读得）：**14 个铺铜 zone 的 `connect_pads` 连接间距统一设为 `0.3048 mm`**（与 `.gbrjob` 里 `TrackToRegion: 0.3048` 一致），F1–F6 基准点焊盘设有 **`0.5 mm`** 的局部 `clearance` 覆盖。因此最终线距判定以 KiCad 10 实跑 DRC 的输出为准。

### 5.5 附：R6/L11/R14 与滤波组插入点在 2.6.2 上的精确修改落点

为了方便后续直接进 KiCad 10 动手，把 §8.4 要动的地方在 2.6.2 里的现成落点集中列出（单位 mm）：

- **WP1 U304 级（第 9 页原理图 + Bottom/Top 混合布局）**：
  - U304 在 **B.Cu**（`(-39.839902, -13.474701)`），而 L19、R6、L11、R14、C13 都在 **F.Cu**（围绕 x≈-42…-36、y≈-18…-10 的同一小区域，8×8 mm 内），C305 在 **B.Cu**。双面混合布局是原板本来就这样，换 SOT-89 的 ZDH3020 时可保持原位换封装或整体翻同面，但翻面和挪件会影响局部布线（注意圈外约束）。
  - 偏置改法在原理图上的断点：`R6.2`（从 `+5V_AMP` 断开）、`R6`/`L11`/`R14` 设 `dnp=yes`；`L19.1` 保持在 `RF_AMP_OUT`（接 U304.3 / C305.2）、`L19.2` 保持在 `+5V_AMP`——**`L19` 本来就已经是从 `+5V_AMP` 连到 `RF_AMP_OUT`（U304 输出脚 3）的电感！** 这一点很关键：2.6.2 的输出侧偏置路径 `+5V_AMP → L19 → U304.3` **天然存在且已连通**，ZDH3020 改输出偏置不需要把 L19 换网络，**只需要把 L19 感量从 220 µH 改成 22 µH（换合适封装）并处理掉输入侧的 R6/L11（/R14）直流注入、补上 `+5V_AMP` 侧近端 1 µF+1 nF 去耦**。这比重新拉一条偏置线简单得多。
- **WP3 滤波组串联插入点**：`C305.1` 到 `U16.4` 之间的 `Net-(C305-Pad1)`（两焊盘点对点网络）。在 PCB 上 `C305` pad 1 在 `B.Cu`，`U16` pin 4 在 `F.Cu`，两者之间原靠过孔/铜连接（`C305` fp 在 `(-38.569902, -9.664701)`，`U16` fp 在 `(-33.997902, -12.458701)`，相距约 5.1 mm）——在这个走廊及其周边寻找滤波组位置需要按 §2 重新核算影响圈（滤波组一旦占地超 U304 的 8×8 mm 子图，就会动到 U16 区，按 §8.4.1 必须正式扩范围、更新 262 判据）。

### 5.6 两个不在 LIESMICH 改动表里的严重“暗礁”（rev-B 绝不能直接继承）

#### 暗礁 1：11 个三方阻值冲突全部取了 `.asc` 布局少数派值，且全部标成要贴装

仓库 `value_threeway_sch_asc_bom.csv` 与 `docs/PSDR-open-data-gaps.md` §2.1b/c 已做过全量三方比对（2016-07-25 原理图 PDF × `.asc` 布局 `PART Value` × 2.6.1 BOM），结论是：
- **10 个位号 `layout-alone`**：原理图 + BOM 两票一致，**`.asc` 布局文件是错的少数派**；
- **1 个位号 `bom-alone`（R164）**：布局 + 原理图 = `270K`，只有 2.6.1 BOM（最后修改）写 `240K`；
- 工单 §0.3 硬性规定：“在实测前**两个值都写**，不许挑一个”。

而 DM2NT 2.6.2 **直接从 PCB 布局数据生成原理图与 BOM 的 `Value` 字段**（`LIESMICH` 明写“Bauteilwerte stammen aus den PADS-Daten”），结果把这 11 个位号**原封不动写成了 `.asc` 布局值**，全部 `dnp=no`，且没有任何“值有争议/待实测”提示：

| 位号 | 2.6.2 写入的 Value（=`.asc` 值，`dnp=no`） | 原理图 PDF | 2.6.1 BOM | 仓库多数票结论 | 2.6.2 电路位置（本次从网络追出，读得） | 若按 2.6.2 BOM 贴装的后果 |
|---|---|---|---|---|---|---|
| **`R68`** | **`1k0`** | `0R` | `0R` | **`0R`（layout-alone）** | LO2N 分频输出节点（接 `U279.1`/`U280.6`/`R67.2`/`LO2N` 测试点）→ **`R68` 串联** → `C71.1` → `C71(100n)` → 混频器 `L41` LO 口 `MIXER_LO2N` | **1 kΩ 被串进混频器本振驱动链路**（与 100 nF 耦合电容构成约 1.6 MHz RC 拐点，并对 50 Ω 级负载产生约 25 dB 以上衰减），**本振幅度崩塌、二极管环形混频器欠激励** |
| **`R69`** | **`1k0`** | `0R` | `0R` | **`0R`（layout-alone）** | 同上，LO2P 一路（`R69` 串联在 LO2P 输出与 `C73` 之间，去 `MIXER_LO2P`） | 同上（LO2P 正相支路被串 1 kΩ） |
| **`R75`** | **`1k0`** | `0R` | `0R` | **`0R`（layout-alone）** | 同上，LO1N 一路（`R75` 串联在 LO1N 输出与 `C78` 之间，去 `MIXER_LO1N`） | 同上（LO1 本振一路被串 1 kΩ） |
| **`R76`** | **`1k0`** | `0R` | `0R` | **`0R`（layout-alone）** | 同上，LO1P 一路（`R76` 串联在 LO1P 输出与 `C80` 之间，去 `MIXER_LO1P`） | 同上（LO1 本振另一路被串 1 kΩ） |
| **`R72`** | **`1k0`（且要求贴）** | **`DNS`（不贴）** | **`DNS`（不贴）** | **`DNS`（layout-alone）** | 直接跨接在混频器差分本振输入两端：`pin1 = MIXER_LO2N`（`L41.1`、`C71.2`），`pin2 = MIXER_LO2P`（`L41.6`、`C73.2`） | 原本**不贴**的跨接位被贴上 1 kΩ 并联电阻，改变本振端口匹配/负载 |
| **`R79`** | **`1k0`（且要求贴）** | **`DNS`（不贴）** | **`DNS`（不贴）** | **`DNS`（layout-alone）** | 直接跨接在 `MIXER_LO1N`（`L81.1`、`C78.2`）与 `MIXER_LO1P`（`L81.6`、`C80.2`）两端 | 同上，另一混频器 LO 口被额外并 1 kΩ |
| `R268` | `1k0` | `100R` | `100R` | `100R`（layout-alone） | 跨接在分频器 `U279_CLK`/`U280_CLK` 两个时钟节点之间（连接 `U279.4`、`U279.3` 及 `C267/C265`） | 时钟端接/跨接电阻由 100 Ω 变 1 kΩ（10 倍） |
| `R113` | `383K` | `402K` | `402K` | `402K`（layout-alone） | `U114`（AP3417C 降压）FB 分压（pin1=`+3V3_CPU`，pin2=FB 节点） | 影响 `+3V3_CPU` 轨压口径（工单 G2/D8 正是拿 383K/402K 算 2.898/3.012 V 分歧的来源） |
| `R6` | `100R` | `180R` | `180R` | `180R`（layout-alone） | U304 输入偏置上电阻（`+5V_AMP` → R6 → L11） | rev-B WP1 做 DNP 后无关紧要；若不做 DNP 直接按 2.6.2 贴则是 100R 而非 180R |
| `R14` | `100R` | `68R` | `68R` | `68R`（layout-alone） | U304 输入偏置下电阻（`L11.2` 节点 → R14 → GND） | 同上，WP1 做 DNP（含 R14）后无影响 |
| `R164` | `270K` | `270K` | **`240K`** | **两值并存**（`bom-alone`：BOM 最后改但两份设计文件未跟上） | `U161`（MCP73871）`VPCC`（pin 2）分压：`R164` 在 `+5V` 与 `VPCC` 之间，与 `R165`（`R165.2`）串联分压 | 2.6.2 取了 270K（与原理图/布局一致），按仓库规则实测前仍应写 `270K / 240K` 两值待测 |

- **分区归属核对**：`R68/R69/R72/R75/R76/R79/R268/R113` 全部位于 **圈外 262 件**（rev-B 明确冻结区域）。把这些错值带进 rev-B，等于在“必须逐件不变”的圈外区域引入了严重贴装错误。
- **怎么用才安全**：只要采用 DM2NT 的原理图/PCB 做底版，**第一步就必须把这 11 个位号的 Value 从 `.asc` 值改回仓库三方表的正确口径**（10 个 `layout-alone` 按 BOM/原理图多数票写：`R68/R69/R75/R76=0R`、`R72/R79` 设为 **DNP（`dnp=yes`，对应 DNS）**、`R268=100R`、`R113` 按 G2 决策（默认 402K/待测双值）、`R6=180R`（或按 WP1 DNP）、`R14=68R`（或按 WP1 DNP）；`R164` 保留 `270K` 并在 BOM 备注注明 BOM 为 `240K` 待 G2 实测）。改完再跑 `origin/next` 的 `tools/bom_refdes_crosscheck.py` 复核。

#### 暗礁 2：`Stueckliste.csv` 位号带 `?` 后缀、值大小写分组、缺 DNP 列

直接解析 `Stueckliste.csv`（UTF-8，逗号分隔，字段带双引号）核查结果（读得）：

- **49 个位号字符串带尾随 `?`（与原理图/PCB 位号不完全相等）**：CSV 的 `Bauteile` 列中，共 49 个非 `R/C/L` 常规数字编号位号在末尾多了一个 `?`，包括：
  `+?`、`-?`、`1/2VCC?`、`1PPS?`、`3V3A?`、`3V3D?`、`5VBST?`、`ANT/VNA-IN?`、`BIAS?`、`BOOT?`、`CLK?`、`CLKA?`、`CLKB?`、`DUT?`、`EAR?`、`EARPHONE?`、`E_FILT_IF_N?`、`E_FILT_IF_P?`、`E_FILT_RF_N?`、`E_FILT_RF_P?`、`GND?`、`GPSR?`、`GPSRX?`、`GPSTX?`、`GPS_ANTENNA?`、`IO?`、`LIPO?`、`LO1N?`、`LO1P?`、`LO2N?`、`LO2P?`、`MAG?`、`MIC?`、`MICROSD?`、`NRST?`、`PHSE?`、`REF?`、`RST?`、`RXI?`、`RXQ?`、`SCL?`、`SDA?`、`SPEAKER?`、`TXI?`、`TXQ?`、`USB?`、`VNA-OUT?`、`VSPLY?`、`VUSB?`。
  - 其余 **342 个位号**（全部 R/C/L/U/D/Q/Y/M/F 编号件以及 `J170`、`J153`）与原理图/PCB 位号**逐字相同**；这 342 个匹配位号的 `Wert` 与 `Footprint` 列与原理图属性 **0 不一致**。
  - 原因判断（`算得`）：DM2NT 的 BOM 脚本对部分非标准位号取了带 `?` 通配符的 PADS 封装/前缀标签字符串，而不是原理图 `Reference` 值。
  - **后果**：任何按位号把 `Stueckliste.csv` join 到原理图/网表/坐标表的脚本，都会在这 **49 个连接器/开关/测试点上失配**（合计正好涉及 49 个物理件，391−49=342 对得上）。使用前必须对 CSV 位号做 `ref.strip().rstrip('?')` 归一化，并断言归一化后与原理图 391 个位号集合完全相等。
- **分组过碎与阻值写法未归一**：`100n`（30 颗）与 `100N`（38 颗）因大小写不同被拆成两行；`10u0`、`10u`、`1u0`、`1U`、`4u7`、`4U7`、`2U2` 等写法并存（沿用 PADS 字符串），共 96 行。贴装前需按容值/阻值归一化合并。
- **无 DNP 列**：表头只有 `Bauteile, Wert, Footprint, Anzahl, Bauteiltyp (PADS)` 五列，**没有 `DNP`/`Populate` 列**；不贴件只能靠人工识别 `Wert == OPEN`（当前只有 `C307,C320` 标 `OPEN`，而它们在原理图里 `dnp=no`），像 `R72/R79` 这种本应 `DNS` 的因为取了 `.asc` 值反而以 `1k0` 正常行出现在表里。
- **第 5 列 `Bauteiltyp (PADS)` 不是封装名**：例如 U32 行的 `Footprint` 列是 `PSDR:MICROPHONE_MEMS_SPU0410HR5H-PB_ALT`，而第 5 列写的是 `MICROPHONE_MEMS_SPU0410HR5H-PB`（无 `_ALT`）。查封装文件请只用 `Footprint` 列去掉 `PSDR:` 后的名字。
- **结论**：`Stueckliste.csv` 适合人工快速浏览分组和数量，**不能直接作为 rev-B 的生产贴片 BOM**；rev-B 应从修正后的 KiCad 原理图导出原生 BOM，并做位号交叉核验与 DNP 过滤。

---

## 6. `PSDR_Anleitung_EN.pdf`（30 页英文手册）核查与可用内容摘录

### 6.1 这份 PDF 是什么、里面没有什么

- **真实身份（读得）**：PDF 第 1 页标题原文：
  `Firmware for PSDR V2.6.1 (STM32F746)`
  `Firmware 0.16.19 · DM2NT`
  生成工具 `WeasyPrint 70.0`，A4 纵向共 **30 页**。它是 **DM2NT 编写的整机固件 `0.16.19` 的用户使用手册**，面向操作者，不是硬件设计手册。
- 用户点名的四类内容核对：

| 内容类别 | 该 PDF 中有没有 | 说明与替代来源 |
|---|---|---|
| 电路原理图 | **没有** | 30 页内无电路原理图、无硬件框图，插图均为 TFT 屏幕界面截图与操作状态示意。电路原理图在 zip 内的 `PSDR_Schaltplan.pdf`（10 页 A3）与 `.kicad_sch` 里 |
| BOM 物料清单 | **没有** | 无元件型号清单/BOM 表（只有菜单项名称和个别功耗电流数字）。BOM 参考 `Stueckliste.csv`（注意 §5.6 瑕疵）与仓库 `Hardware/BOMs/PSDR_2.6.1/` |
| 装配说明（焊接/结构/贴片） | **没有** | 没有装配步骤、焊装顺序、结构安装或来料检验说明。 zip 里只有 2 张正反面预览图 `Ansicht_oben.png` / `Ansicht_unten.png` 和 `LIESMICH` 的 2 条制造提示（半孔、bottom-entry 排针） |
| 调试 / 校准 / 电源与系统使用说明 | **有，且质量较高** | 集中在第 8 章 Calibration（p.24–27）、第 2 章 IF 设置（p.6–7）、第 7 章 Clock（p.20–23）、第 9 章 Battery, power, system（p.28–30）以及 SETUP → TX（p.26–27） |

- **关键边界（决定哪些能直接用到我们项目）**：
  手册描述的 `0.16.19` 是 **DM2NT 自己的固件分支**，与本仓 `origin/next` 的 `Source_F7`（`PSDR_F7` 系）**不是同一套代码**：
  - 本仓 `Source_F7/src/` 只有 `main.c`、`adc.c`、`dds.c`、`spi.c`、`hal.c`、`i2c.c`、`TinyGPS.c` 等基础文件，**没有任何 FT8 / FT4 / JS8 / WSPR / RTTY / PSK / SSTV / FAX 实现文件**（按文件名与源码字符串检索命中 0）；手册里这些数字模式、SSTV 传图、RTTY/PSK 解码、自动 CQ、ADIF 日志写 SD 卡（`LOG/PSDR.ADI`）、CW 文本从 SD 卡 `CW/TEXTE.TXT` 加载等，**在本仓冻结固件里都不存在**。
  - 本仓 `Source_F7` 也**没有**手册里的 `SETUP → System → In-amp`（`-100` / `-010`）选项、没有 `SETUP → TX → Amplifier`（U304 功放手动开关，本仓只有 `signalPath()` 表里的 `amp_power` 位控制 `AMP_POWER` 引脚）、没有 `SETUP → Calibrate` 那套图形化频率/S 表自动校准菜单。
  - 因此：**手册里所有 `SETUP → …` 菜单路径只能用于“烧录了 DM2NT 0.16.19 固件的整机操作”，不能直接写进本仓冻结固件的验收判据或当作本仓固件已支持的功能规格。** 真正能直接拿来用的是**不依赖固件菜单的物理供电事实、射频校准方法学、测试点电气关系**。

### 6.2 可直接摘录使用的硬件/调试/校准内容（标页码与适用边界）

#### A. 供电、电池与上电约束（p.28–29，纯硬件物理约束，对 rev-B 台架 bring-up 最有价值，可直接写入 bring-up checklist）

原文要点摘录（附物理原因说明）：

1. **PC USB 供电能力不足**（p.28 警告框）：
   - 原文：A PC USB port supplies at most 500 mA. That is not enough as soon as the PSDR is charging, transmitting or the filter (LPF) is on — **with the filter alone it needs about 560 mA**. The rest comes from the battery, which then does not charge despite the cable or even runs down.
   - 中文摘录：**PC USB 口最多提供约 500 mA；只要设备在充电、发射或打开 LPF 滤波器就不够用——仅打开 LPF 一项电流就约需 560 mA**。缺口由电池补足，表现为“插着 USB 线也不充电、甚至电量越用越少”。（与本仓 HMC1023 LPF 耗电大的记录一致；测 HMC1023/LPF 时电源必须留足电流余量。）
2. **无电池不能开机**（p.28 警告框，台架测试极其关键）：
   - 原文：At the moment the device does not start without a battery: when switching on it briefly draws more current than USB supplies. Always use it with the battery fitted.
   - 中文摘录：**当前设备不装电池无法开机**——开机瞬间冲击电流大于 USB 供电能力，必须装上电池使用。
   - 台架推论（给嵌入式/硬件工程师的实操提示）：在实验室用可调直流稳压电源替代电池（接电池连接器 `LIPO` 端，注意 `LIPO` 测试焊盘位置）供电时，电源必须设在电池等效电压并允许足够的开机瞬态峰值电流（或并联足够储能电容/串并限流保护要核算），**不要只拿一根 USB 线给裸板供电就判断“板子坏了不开机”**。
3. **推荐充电方式与电池图标判读**（p.28）：
   - 推荐用充电器（充电指示为**闪两下**）或**关机状态**充电；LPF 只在需要时开启。
   - 电池图标：闪一下 = 从 PC（500 mA）充电；闪两下 = 用充电器充电；打勾 = 已满；红色 `!` = 故障；打叉 = 未检测到电池。
4. **USB-C 充电头线缆要求**（p.28）：
   - 原文：USB-C chargers need a cable with the 5.1 kΩ resistor in the plug.
   - 中文摘录：**用 USB-C 充电头给设备充电时，必须使用插头内带 5.1 kΩ 电阻（CC 下拉）的充电线**。（板子是 Micro-USB 母座，现代 USB-C PD/快充头没有 CC 5.1 kΩ 识别时不会输出 5 V，表现为“换了好几个充电头都没反应”。）
5. **低电保护阈值**（p.28）：
   - 电量低于 **10%** 不开机；低于 **5%** 先警告然后关机。
6. **电源管理菜单项**（p.28，`SETUP → Display → Power`，菜单名属 0.16.19 固件）：`Mode`（背光/GPS/LPF/瀑布图联动）、`Auto off`（闲置自动关机，信标/SOS 模式除外）、`USB charge`（设 adapter 仅用于充电器供电，“never on a PC port!”）。

#### B. 频率校准与 S 表校准步骤（p.24–26，第 8 章 Calibration；校准方法可直接抄进 SOP，菜单名对应 0.16.19 固件）

**1）频率校准（修正 Si5338 参考晶振）**（p.24–25，`SETUP → Calibrate`）：

| 步骤 | 手册操作与参数（原文事实） | 工程注意点 |
|---|---|---|
| 1 选参考源 | `Reference` 可选：RWM `4.996 / 9.996 / 14.996 MHz`、WWV `2.5 … 20 MHz`、自备信号发生器（`dial`，打表针频率）、或 `GPS`（带 PPS 比对 Si5338） | 没有信号发生器时优先 GPS（带 PPS，30 s）或短波标准时号台 |
| 2 等待时号窗口 | 若选 RWM：RWM 只在每分钟 **0–7 分和 30–37 分**发射载波，设备会**自己等到窗口再测** | 手动用频率计时也注意避开非载波分钟 |
| 3 测量 | 按 `Measure` 后**测量 30 s，期间不要碰机器** | 保持环境/温度稳定，别按旋钮 |
| 4 读结果并应用 | 屏幕显示 `Offset`（测得的载波偏差 Hz）和 `Result`（误差 ppm）；按 **`Apply`** 把结果**累加**到已存的修正值 `Freq. corr.` 上 | 是**累加**修正，不是覆盖成单次测量值，按完要复测 |
| 5 复测确认 | 再测一次，确认 `Offset` 接近 **0** | 若偏差过大（**超过 ±1 kHz**），**先在低频校准**（WWV 2.5 MHz 或 RWM 4.996 MHz），校好后再往高频校 |
| 附：CPU 晶振 | `CPU crystal`：由机器自动测量（有 GPS 用 GPS，否则用 Si5338 比对）；按该行可重新测量 | 主晶振是板上 26 MHz 晶振 Y182 |

**2）S-meter（S 表）校准（p.25–26）——需要信号发生器；任何时刻长按旋钮可中止**：

| 步骤 | 手册参数与动作（可直接照做） |
|---|---|
| 1 选校准范围 | 进入 `SETUP → Calibrate → S-meter cal.`，选择校准对象：`both`（全部）/ `S9 only` / `noise only` / `defaults`（恢复默认） |
| 2 测底噪准备 | 在**天线插座上接 50 Ω 假负载**，按 `MEASURE` |
| 3 自动测本底噪声 | 机器自动分 **8 个步进**测量噪声，耗时约 **13 s** |
| 4 校准 S9 点 | 信号发生器设为 **7.101 MHz、−73 dBm（即标准 S9 电平）**，按 `CALIBRATE` |
| 5 验证完成 | 把信号源改为 **−53 dBm**（比 S9 高 20 dB，用于验证线性/斜率），确认后按 `DONE` |

**3）发射（TX）与 I/Q 镜像抑制校准（p.25–27）**：

- 相关页面：`SETUP → Calibrate` 的 TX 部分与 `SETUP → TX`（p.26）。
- `SETUP → TX` 各行含义（原文）：
  - `Power`：**0–100 % = DAC 驱动幅度**（DAC 满摆幅对应 100 %），**立即生效**（即使正在 `Tune` 中也立即生效）；原文强调“Always set the power with a dummy load and a meter”（**必须用假负载加功率计调功率**）。
  - `Tune`：发出比表针频率**高 1 kHz** 的载波，**最长 20 s** 自动停。
  - `Band lock`：**只能对假负载**设为 `off`（关闭波段锁只允许接假负载！原文 `off only for dummy load!`）。
  - `11m CB TX`：原文注明 `not legal with this device`（此设备上用于 11m CB 发射不合法，不要启用）。
  - `Amplifier`：**`U304 power amp on TX`**（发射时打开 U304 功放——这是 0.16.19 固件提供的 U304 手动开关菜单，再次证明 DM2NT 固件本身有独立控制 U304 的逻辑；本仓 `Source_F7` 只有 `signalPath()` 表里的 `amp_power` 位）。
- **I/Q 镜像校准法（p.25，纯射频方法，任何固件通用）**：
  - 按 `TX test` 让机器发射 **1 kHz 音调的 USB**（向右转旋钮 = 发 1 kHz USB，向左转 = 关）；
  - 用**第二台接收机**守在比显示频率**低 1 kHz** 的频点收听**镜像边带（opposite sideband）**；
  - 交替调节 **`I/Q gain`**（I/Q 增益平衡）和 **`I/Q phase`**（I/Q 相位平衡），直到镜像边带幅度降到最小。
- **HMC1023 相关校准项（p.25–26）**：
  - `HMC TX`：**发射时在 HMC1023 中加 +20 dB 增益（`+20 dB in the HMC1023 when transmitting`，出厂默认 = on）**——说明 DM2NT 固件在 TX 路径上确实使用了 HMC1023 放大（与 D5 提到的“HMC1023 TX 方向 / HMC482 在滤波器之后”结构背景相呼应，但手册没给 ch3 谐波测试数据）。
  - WFM 补偿（仅与 DM2NT 固件 WFM 接收有关，记录备查）：`Comp. RC`（RC 低通拐角补偿，默认 **16 kHz**）、`Comp. IF`（in-amp 带宽补偿，默认 **20 kHz**）、`Comp. fine`（第二拐点微调，默认 **32 kHz**），`Peak` 显示补偿前载波电平；手册强调**出厂值已适配，只能用无调制载波信号发生器改**。

#### C. In-Amp `-100` 与 `-010` 的设置与行为（p.6、8–9、29——直接用于判定 2.6.2 MCP6N11-100 改动能否用于 rev-B）

- 设置入口：`SETUP → System → In-amp`（p.29），手册对该行说明为 **`sets IF gain and PRE`**（设定中频增益和 PRE 前置放大行为）；`SETUP → Info` 第 5 项会显示当前识别/设定的 **`in-amp type`**（p.30，装机后可用 Info 页核对当前生效的是 `-100` 还是 `-010`）。
- 两种硬件配置的行为差异（p.6 原文 + p.9 `IF auto` 行）：
  - **`-100`（配 MCP6N11-100）**：WFM 下支持按电台自动设定中频增益 `IF auto`（目标电平约 **−10 dBFS**）。
  - **`-010`（原版 in-amp）**：没有 IF auto，**固定保持在 32**（原文：`With -010 it stays at 32`；p.9 表格也写明 `IF auto` 是 `WFM: set the IF per station by itself (in-amp -100 only)`）。
- 手动调 IF 的通用判据（p.6，若做 IF 链调试可参考）：
  - 每个模式独立记忆自己的 IF gain（其中 SSB 的 LSB 与 USB 共用一套）；`IF gain` 只对正在运行的模式生效。
  - 手动转动调节 IF 会自动关闭 `IF auto`。
  - 观察 IF 电平表颜色：向左“`deaf`”表示天线噪声还没有高于机器自身噪声；向右过强（变红）门限为 **−3 dBFS**（模数转换器过载区）；绿色区间为好。
  - `PRE` 就是 HMC1023 放大器（p.8 表：`PRE = HMC1023 amplifier`）；主界面第 8 项快捷切换 `AGC – PRE (+20 dB) – LPF`，其中 `LPF (RX)` 标注“需要很大电流”（与 p.28 约 560 mA 的说法互证）。

**这一节对 rev-B 的直接结论**：DM2NT 之所以同时改 `U255/U272 = MCP6N11-100E/SN` 和 `R254/R266 = 100R`，是因为它的 **0.16.19 固件里有专门的 `-100` in-amp 配置档**（增益表、IF 默认值、WFM IF auto 全套逻辑都按 `-100` 写好了）。本仓 `Source_F7` 既没有 `-100` 选项也没有按 `-100` 标定的 IF 增益表，**在 §0.1/D9“不改固件”约束下，这套 -100 硬件改动不能直接混进 rev-B**（否则 IF 增益档位偏移且 WFM 逻辑不匹配）。

#### D. 固件升级、SWD/DFU 刷机与状态页（p.29–30）

- **DFU/USB 刷机流程（p.30，`SETUP → System → Firmware update`）**（对任何兼容固件升级流程都有参考价值）：
  1. 进入 `Firmware update` 按下确认：设备会**关掉其它所有功能并等待 PC**（进入 USB 引导/DFU 态）。
  2. 用 USB 线连接电脑，**不要经过 USB hub**（直连电脑 USB 口）。
  3. 打开 **STM32CubeProgrammer**，连接方式选 **`USB`**，点 `Connect`。
  4. 把固件文件 `PSDR_Firmware_<version>.bin` 烧写到地址 **`0x08000000`**，然后按板上的 **`RST`** 键复位运行。
  - 交叉印证（读得）：本仓网表确认板上实体按键 `RST`（位号 `RST`）与 `NRST` 测试盘一起接在 MCU `U121.14 (NRST)` 上；按 RST 即硬件复位。若刷机变砖或程序跑飞，可用 §3.1 列出的板上 **SWD 测试焊盘（`IO`=SWDIO、`CLK`=SWCLK、`NRST`、`+`(+3V3_CPU)、`-`(GND)）** 接 ST-Link/J-Link 用 OpenOCD 救砖。
- **开机/关机手势（p.2，0.16.19 固件）**：开机 = **按住旋钮 3 秒**；关机 = 选状态栏 ⏻ 图标后**长按 3 秒**（旋钮长按在编辑时是取消、在 SETUP 里是返回上一级）。
- **系统信息页 `SETUP → Info`（p.30）显示字段**：固件版本与日期、硬件版本、处理器型号、信号处理负载、Flash/RAM/解码内存用量与余量、SD 卡剩余空间与文件系统、**in-amp 类型**、GPS、电池状态、开机运行时长、芯片编号。装机验收核对硬件配置时实用。

#### E. 时钟源与 GPS 功耗（p.20–23，辅助参考）

- GPS 开启耗电约 **45 mA**（p.21 `GPS on: approx. 45 mA`）；带 PPS 校时可精确到几毫秒，不带 PPS 约 0.2 s；闰秒信息未知前（最长 15 分钟）UTC 显示白色、之后才变绿。
- 状态栏 UTC 颜色含义（p.20）：绿 = GPS 或时号台 1 小时内对时；蓝 = FT8 微调过；白 = 手动/RDS 对时或 GPS 超 1 小时未更新；橙 = 时钟晶振未起振；红叉 = 从未设置过时间。

### 6.3 手册与许可边界

- `PSDR_Anleitung_EN.pdf` 文件内部**没有附版权声明或许可证条款**；zip 里的 `LIZENZ.md` 明确声明的是“KiCad 转换与 V2.6.2 修改”（即 PCB/原理图工程）按 MIT 授权，**并未把 PDF 手册或 DM2NT 0.16.19 固件二进制/源码一并声明为 MIT**。
- 建议：在内部工单/SOP 中引用上述**参数、阈值和操作步骤**（事实性技术参数）并注明出处（`PSDR_Anleitung_EN.pdf` p.X，DM2NT）没有问题；若要整页截图或整段翻译放进对外发布文档，建议先向 DM2NT 确认手册文字与截图的再分发许可。**DM2NT 0.16.19 固件本身的源码与许可证不能假定是 MIT**，与 PSDR 本仓 MIT 许可边界要分开核查。

---

## 7. 最终结论：哪些能直接用于 rev-B、哪些冲突，以及推荐落地路线

### 7.1 可以直接用于 rev-B 的部分（绿灯）

1. **高保真 2.6.1 原生 KiCad 10 工程底座（经清洗后使用）**
   - 原理图（10 页层次图）与 PCB（4 层已走线、已铺铜、封装/符号库 100% 项目内自包含）真正连网绑定（1132/1132 连接引脚分区一致），391/391 UUID 路径匹配，封装/位置/铜路忠实还原 2.6.1（含 0.899 mm 源介质叠层、1.0 mm fiducial、真实 100×65 mm 板框）。
   - 相比 `origin/next` 的脚本复现板（无本地 `.pretty`、板厚默认 1.6 mm、fiducial 0.1 mm 占位、revB 文件未铺铜填充），DM2NT 这套工程在 KiCad 10 里直接打开继续施工的基础好得多。许可为 **MIT**（`LIZENZ.md` 明确覆盖 KiCad 转换与 2.6.2 修改），保留 Michael R. Colton 与 DM2NT 双版权及原丝印署名即可合规用于 PSDR rev-B。
2. **VDDBG 并入 `LPF_5V` 的完整实现（网络 + 铜皮 + 过孔 + 已导出的对应 Gerber）——对应 §8 D7 / WP4 / edit-sheet A1+A2**
   - 直接满足 D7“在 layout 上并入 LPF_5V（不再靠飞线）”和 A1 网络合并，并且**已经把铜画完了**（C292.1 → B.Cu 0.25 mm → 0.6/0.3 mm 过孔 → In1.Cu 0.3 mm → 既有 LPF_5V 线），新铜几何间距 ≥0.2535 mm（过孔焊环最小 ≥0.287 mm），远超 §8.5 的 0.15 mm 要求。
   - **不要再重复画 edit-sheet A2 那条从 C292.1 到 C291.1 的 B.Cu 线。** 若把 DM2NT 工程作为 rev-B 底版，这一项原样保留即可（重铺铜后跑一次官方 DRC 复核）。若 rev-B 继续用 `next` 的板子改，则 DM2NT 这条“单过孔走 In1.Cu”的路线可以直接作为 edit-sheet A2 的更优替代画法参考（附带的 `V2.6.2_VDDBG_Korrektur.png` 可直接放进施工说明）。
3. **WP2 可直接复用的现有器件与明确插入点**
   - 9 颗串联隔直电容（`C13, C20, C21, C26, C27, C303, C305, C306, C35`）实测全是 **100 nF**，满足 D4 “四 RF 口各串 ≥10 nF，够值就复用”。
   - **L19 的天然输出偏置路径已经存在**（`+5V_AMP → L19 → RF_AMP_OUT/U304.3`），WP1 改输出偏置时**不需要重新拉偏置网络**，只需换 L19 感量/封装、去掉输入侧 R6/L11(/R14) 直流注入、补近端去耦。
   - **滤波组串联插入点现成且干净**：`C305` 之后、`U16` 之前就是 `C305.1`—`U16.4` 两焊盘点对点网络 `Net-(C305-Pad1)`，切断/接入滤波组位置明确。
   - `STM32_Pinbelegung.csv/.xlsx` 可作软件 GPIO 速查（按 `Pin` 脚号锚定，忽略第 4 列 14 处描述性文字）；板上 SWD 测试点映射（`IO`=SWDIO、`CLK`=SWCLK、`NRST`、`+`、`-`）已核实，可直接写进调试 SOP。
4. **手册中可直接摘录进 bring-up / 校准 SOP 的硬件方法与约束**
   - 电源硬约束（LPF 单独约 560 mA、PC USB 500 mA 不够、**不装电池无法开机**、USB-C 线必须带 5.1 kΩ CC 电阻、电量 <10% 不开机/<5% 关机）；
   - 频率校准流程（GPS PPS 或 RWM/WWV，30 s 测量，结果累加 Apply，偏差 >±1 kHz 先低频后高频，RWM 载波窗口为每分钟 0–7 与 30–37 分）；
   - S 表校准（天线口 50 Ω、底噪 8 步约 13 s、**7.101 MHz / −73 dBm 校 S9**、**−53 dBm 复核**）；
   - I/Q 镜像校准方法（TX test 发 1 kHz USB，第二台接收机听低 1 kHz 镜像边带，调 I/Q gain 与 phase 至最小）以及假负载/功率计/波段锁安全规则。
   - （以上菜单路径标注“适用于 DM2NT 0.16.19 固件”，校准物理步骤与电气阈值本身通用。）

### 7.2 与现有 rev-B 方案冲突或未被覆盖的部分（红灯，不能直接采用）

1. **WP1 增益级未做且偏置结构相反（D2/D3/§8.4.1）**：2.6.2 仍是 `HMC482ST89` + 输入侧 R6/L11/R14 偏置；没有 ZDH3020（也没有 GALI-4+ 和 Rbias 6.2 Ω 位）。虽然 ZDH3020 与 U304 都是 3 脚 SOT-89 类外形，但封装 land、热设计和直流偏置拓扑都要按 D2 重改，不能把 2.6.2 原样当 rev-B 放大级。
2. **DNP 一项没做（D2/§8.4.1 与用户要求）**：`R6`（100R）、`L11`（220 µH）、`R14`（100R）全部 `dnp=no` 原样贴装。按用户点名（R6/L11/R14 全 DNP）施工时在 2.6.2 上全部设为 `dnp=yes` 最干净，且不影响 L19 输出偏置；`C13`、`C305` 保留；`BIAS` 测试盘不供直流即符合“悬空”本意（不要把它从 `RF_AMP_IN` 信号网里删掉）。
3. **L19 与去耦未改（§8.4.1）**：`L19` 仍是 220 µH 和 SRN4018 大电感封装（要改 **22 µH** 并核适合 5–300 MHz 的扼流圈封装）；`+5V_AMP` 侧未加专用 **1 µF + 1 nF**（1 nF 靠近 L19；现有 `C8=1N` 距 L19 4.34 mm）。
4. **WP2 开关替代未做且存在接线陷阱（D4/D8/D9/§8.4.2）**：三片仍是 13 焊盘 `MASWSS0129`（V1=pin3、V2=pin7），不是 DFN1.5×1.5-6 的 ZDH5438。换 ZDH5438 时必须换封装并记住 **V1 接 ZDH 的 pin 5、V2 接 ZDH 的 pin 2**（绝不能照旧脚号或把 ZDH pin1/pin3 当 V1/V2 接），4 个 RF 网映射到 `ANT1(1)/ANT2(3)/RX(4)/TX(6)`。而且 **2.6.2 没有提供旧芯片 4/6/10/12 焊盘的物理 ANT1/ANT2/RX/TX 定义**，D9“复刻 `signalPath()` 真值表”仍须先做 `switch-maps` 的 **M1–M3 两态万用表实测**才能闭合；另注意 `origin/next` 当前 `signal_path_table.h` 态 3 仍写 `amp_sw_a/b = 0/1`（加电不切放大通路）且 4/5/6 态不写脚，固件冻结下必须靠正确硬件映射或跳线配合。ZDH5438 的四 RF 端子受 V1/V2 固定配对约束，原 U30.6 空掷位不再是独立自由开关（D9 用跳线/旋钮选波段正好避开这一点）。
5. **WP3 高功率 TX 按波段滤波完全空白（D5/D6/D9/§8.4.3）**：2.6.2 没有任何新增滤波器组、选择开关或波段跳线/旋钮（器件数仍 391，板框仍 100×65 mm），C305 到 U16 之间仍是直通。按 §8 D6 高功率 TX 滤波是**强制项**（每波段 3 次谐波 ≤ −40 dBc），最低也得做 D6b 的 5 段 7 阶 LPF 组 + 跳线/旋钮；8×8 mm 的 U304 区放不下就必须按 §2/§8.4.1 **正式扩大影响范围并重算 262 不变判据**。
6. **MCP6N11-100 / R254 / R266 改动与本仓“固件冻结”直接冲突（§0.1 / D9）**：
   - 2.6.2 把 `U255/U272` 改为 `MCP6N11-100E/SN`、`R254/R266` 改为 `100R`（从 1K 改来）。这套改动是围绕 DM2NT **0.16.19 固件**的 `In-amp = -100` 档位设计的（手册 p.6 证明 `-100` 与 `-010` 的 IF 增益/auto 策略不同）。
   - 本仓 `Source_F7` 没有 `-100` 档位逻辑（只有写 MAX5388 数字电位器的固定逻辑和 `INAMP_ENABLE` 开关）。**若 rev-B 遵守不改固件，就不能把这套 -100 硬件改动带进来**（应退回 2.6.1 的 `MCP6N11`（BOM 为 `MCP6N11-010E/SN`）与 `R254/R266 = 1K`，或者退回原版配套阻值网络后再议）。
   - 同理，PDF 手册里 95% 的菜单/数字模式功能不属于本仓冻结固件，**不可拿手册菜单写本仓固件的验收标准**。
7. **圈外 262 件内的非 §8 改动（R167、U32）与 BOM 清洗问题**：
   - **`R167`（1K→10K）**：是独立且合理的充电器 bug 修复（PROG3 截止电流编程），但它**不在 §8 白名单里，且位于圈外 262 件冻结区**。处理办法二选一并写进工单：要么严格按 §8 白名单先退回 `1K`（后续单开充电修正工单评审，核对 MCP73871 手册 PROG3 公式）；要么正式把它增列为 rev-B 的独立 WP（例如 WP4b），把圈外不变数判据从 **262 显式改为 261** 并写明坐标/网络不变、仅阻值变 10K。**不能既不写进白名单又悄悄带进 rev-B。**
   - **`U32`（换 `AMM-3742-T-R`）**：在圈外 262 件内，§8 没有这项需求（§8.6 还把 ALC/麦克风 SSB 列为本版不改项）。其**物理焊盘位置与声孔方向兼容**（详见 §8.4.3 原厂图纸核对），**但 PUI 器件引脚编号与封装 pad 编号错开一角（有贴片旋转错位短路风险）**，且本身仍属圈外方案外改动。**建议 rev-B 主线退回 `SPU0410HR5H` 原型号保持 BOM 冻结**；若因采购不到原麦而要用 AMM-3742-T-R，也应单列为采购替代项，并按 §8.4.3 重做符号/封装脚号对应（不可沿用“pin 1 VDD”的说法直接贴装），不与电路改版混算。
   - **必须强制回写的 11 个阻值（§5.6 暗礁 1）**：`R68/R69/R75/R76`（必须 **`0R`** 而不是 2.6.2 写的 `1k0`）、`R72/R79`（必须 **`DNS` 不贴 / `dnp=yes`** 而不是贴 `1k0`）、`R268`（`100R`）、`R113`（多数票 `402K` 或按 G2 双值/决策）、`R6/R14`（WP1 DNP）、`R164`（`270K` 并注 `240K` 待实测）。**这是整个 2.6.2 工程里最危险的一处隐患，不洗 BOM 就投板会直接毁掉两路本振 LO 链路。**
   - `Stueckliste.csv` 不可直接当生产 BOM（49 个位号带 `?`、无 DNP 列、值大小写未归一）；从修正后的 KiCad 工程原生导出 BOM，并用 `bom_refdes_crosscheck.py` 做交叉核对。
   - `U211/U298` 在 2.6.2 里写 `SN74CBTLV3253` 只是沿用了 `.asc` 命名，**不能据此认为 G1（CBTLV vs CB3Q）已过**。
8. **DRC/线距/铺铜/制造下单口径未达标或需重核（§5.3 H、§5.4）**：
   - 紧线距未修（实测 0.1174 mm 与 0.1248 mm < 0.15 mm），不满足 §8.5；须按 edit-sheet B 改到 ≥0.15 mm（建议按 H-2 源规则冲 0.2 mm）并在 **KiCad 10 实跑官方 DRC** 复核（不要引用 `LIESMICH` 的“0 错误”，它与 `.kicad_pro` 的 `clearance=error, min_clearance=0.2032` 存在未解释矛盾）。
   - EARPHONE pad1 未内移且被 `.kicad_dru` `edge_clearance=0` 豁免掩盖（edit-sheet 改动 D 未并入）：决定内移（先核 SJ-42617 land）或知情保留。
   - 14 个 zone 轮廓只有 12 个非空（2 个 B.Cu GND 空轮廓）：重铺铜核实并清理冗余空 zone，验收脚本按实际非空区核对，别死数“12 个轮廓”。
   - **下单参数**：`gbrjob` 标 `BoardThickness: 0.9192`、`Finish: "None"`。按 H-3 在下单页手动指定 **4 层 FR4、1 oz、板厚 1.0 mm（或向厂确认 0.9 mm）、沉金 ENIG**（不要默认按 `Finish: None` 做喷锡/无表面处理）；**勾选半孔（Castellated Holes）**（CW1/CW2 板边触点，`gbrjob` 已标 `Castellated: true`）；确认厂方接受 0.3 mm 钻孔/0.6 mm 过孔（新 VDDBG 过孔）以及 `J170/J153` bottom-entry 焊盘贴孔结构。
   - **G1/G2/G3 三门均未因 2.6.2 而过**：DM2NT 自述 2.6.2 **尚未打板、未经实测**；所有 V2.6.2 改动都属于文件级/计算级。§8 规定的顺序（WP0 测量与桥接 → G3 子板不改主板 A/B → G1/G2 结果落值 → WP1/WP2/WP4 定稿 → WP3 滤波组 → EDA 画线放件 → WP5 验收）**不能因为拿到了 2.6.2 就跳过**（§8 里 U304 的 G1 分支虽给了默认换 ZDH3020 的方向，但 G2 轨压、U30 控制真值表映射与 G3 滤波路线仍受门控；特别是 §8.3 写了“不要在 G1 之前定 U304 的具体料号、不要在 G3 之前动 HMC1023 的 1 跳邻居”——VDDBG 并网是 §8 已敲定的 D7/WP4 项不受 HMC1023 去留影响，可以保留）。
   - 一旦实施任何 rev-B 改动，zip 内的 `Fertigung/` Gerber **立即作废**，必须在 rev-B 独立目录重出 Gerber/钻孔/贴装表/BOM 并新建 `SHA256SUMS`，同时按 §5 写明旧 `dist/kicad/SHA256SUMS` 只对应 2.6.1 复现板。

### 7.3 推荐落地路线（给后续执行同事的具体步骤）

**推荐路线 A：以清洗后的 DM2NT 2.6.2 工程作为 rev-B 的 KiCad 原生底版（工作量最小、起点最干净）**

1. **建独立目录、立许可与版本边界**：
   - 把 `PSDR_V2.6.2_KiCad/` 完整复制到 rev-B 专用目录（如 `dist/revB/dm2nt-base/` 或仓库商定的独立 rev-B 目录），**不改** `dist/kicad/` 下的 2.6.1 历史文件和旧 `SHA256SUMS`；保留 `LIZENZ.md`（含 KE7HIA 与 DM2NT 的 MIT 版权行）；把工程名、标题栏 `Rev` 和背面丝印改为 rev-B 标识（丝印一改就记得重出 `B_Silkscreen` Gerber）。
2. **先做“纯净基线化”（回退所有非 §8 私货 + 洗掉 `.asc` 错值）**：
   - 若严格执行 §8 白名单与固件冻结，把 DM2NT 的非 §8 改动退回 2.6.1：
     - `U255/U272` Value 退回 `MCP6N11`（采购 BOM 口径 `MCP6N11-010E/SN`），`R254/R266` 退回 `1K`；
     - `R167` 退回 `1K`（或正式单开白名单保留 `10K` 并把圈外不变数改为 261）；
     - `U32` Value 退回 `SPU0410HR5H`（Footprint 用回与 pad 一致的封装名或保留 `_ALT` 但核焊盘与 2.6.1 一致后统一名称）；
     - 重刷回写 §5.6 的 11 个三方阻值（`R68/R69/R75/R76=0R`、`R72/R79` `dnp=yes`、其余按多数票/双值）。
   - 这样处理后，你会得到一块**与 2.6.1 唯一的电气差异恰好就是 VDDBG 并入 LPF_5V（且铜已画好）**的干净原生 KiCad 板——正好是 rev-B 想要的起跑线，后续所有网表 delta 验收都不会混入无关噪声。可把这一版存为独立基线快照并记录 hash。
3. **先跑 KiCad 10 官方 ERC/DRC 摸底并补掉历史板级小项**：
   - 在 KiCad 10 里打开副本工程，先跑一次 **“Update PCB from Schematic” 干跑核对**（确认按 UUID/位号 0 新增、0 删除、0 重连异常）和官方 **ERC / DRC**，把真实违规数与 `LIESMICH` 对照清楚。
   - 修 edit-sheet 改动 B 的紧线距到 ≥0.15 mm（推荐冲 0.2032 mm 源规则），处理 EARPHONE pad1（内移或记录保留依据），重铺铜（KiCad 里按 `B`），清理 2 个空的 B.Cu GND zone 轮廓，确认 VDDBG 在 In1.Cu 走线无误、无跨网短路。
4. **按 §8 顺序过门并执行 WP1–WP4**（严格保留三道门纪律）：
   - WP0/G1：测 `U304` 丝印、`U211/U298` 丝印与 CB3Q/CBTLV 归属；**实测 U16/U24/U30 的 M1–M3 两态导通对**（万用表），得到旧 4/6/10/12 脚的真实 ANT1/ANT2/RX/TX 对应。
   - G2：量 U304 `BIAS`/pin3/`+5V_AMP`、R6 压降、`+3V3_CPU` 轨压与控制高电平、R6/R113 实测阻值，决定 R113 是否改 450K（默认不动）。
   - WP1（U304 级）：换 **ZDH3020**（SOT-89 合适封装，`pin1=RFIN, pin2=GND, pin3=RFOUT/VDD`；若选 GALI-4+ 则在 L19 路径串 `Rbias≈6.2Ω`）；`R6`、`L11`（以及用户点名的 `R14`）设 **`dnp=yes`**；保留 `C13`（100 nF）与 `C305`（100 nF）；`L19` 由 `220 µH` 改 **`22 µH`**（选适配 5–300 MHz 的封装）；在 `+5V_AMP` 侧加 **`1 µF + 1 nF`**（1 nF 紧靠 L19 摆放布线）。
   - WP2（三片 T/R）：3× **ZDH5438**（新建 DFN 1.5×1.5-6 封装与符号）；控制线接 `*_A → ZDH pin 5 (V1)`、`*_B → ZDH pin 2 (V2)`；按 M1–M3 实测导通对把 4 个 RF 网映射到 `pin1 ANT1 / pin3 ANT2 / pin4 RX / pin6 TX`；四 RF 口复用现有 9 颗 100 nF 隔直电容（每个 RF 口一颗 100 nF ≥10 nF）；在本地核对每片 V1/V2 极性与固件 `signal_path_table.h` 各态导通结果一致。
   - WP3（高功率 TX 滤波，放在 WP1/WP2/WP4 定稿之后）：按 G3 与空间选 D6a（与 6 段 BPF 共用滤波组）或 D6b（专用 5 段 7 阶 LPF：`0–4/4–8/8–15/15–30/30–60 MHz`），插入 `C305.1`—`U16.4`（`RF_AMP_OUT` 经 C305 后）与 `U16` 之间；波段切换用板载跳线/旋钮（D9，不改固件）；若超出 U304 的 8×8 mm 局部区，**正式在工单里开范围、更新 129/262 数字与验收脚本**。
   - WP4：VDDBG 已并网完成（保留 DM2NT 的 In1.Cu 走线即可）；R113 按 G2 落值；制造规则按 H-3 落 1.0 mm（或 0.9 mm）板厚/沉金口径。
5. **WP5 验收与交付（可判定）**：
   - 圈外不变件：坐标差=0（或容差 <0.001 mm）、面别/角度差=0、位号集合差=空、Value/DNP 与冻结白名单一致；
   - KiCad 10 官方 DRC：`clearance` 无 <0.15 mm（目标 ≥0.2 mm）、0 未连接；铺铜填充非空区数量与报告一致；ERC 无未解释错误；
   - 用 KiCad 导出 XML 网表跑 `tools/kicad_netlist_compare.py`（或同一分区脚本）核对赛区外网络 pin 集合一致；
   - 按 §8.5 上板测 U304 无自振、7 MHz 增益 ≥18 dB、P1dB ≥+15 dBm、每波段 TX 3 次谐波 ≤ −40 dBc、RX 加电噪底不抬高、3V3 与控制高电平实测达标（使用 §6 的电源与校准规程）；
   - 重出 Gerber/钻孔/贴装表/BOM，存独立目录并生成新 `SHA256SUMS`，在 `docs/README.md` 写明旧 `dist/kicad/SHA256SUMS` 只对应 2.6.1 复现板。

**备选路线 B：不替换 `next` 现有底版，只借用 2.6.2 的两项成果**
- 如果团队决定继续在 `next` 的 `PSDR_2.6.1_revB.kicad_pcb` / 嘉立创 EDA SOP（`docs/SOP-eda-import-2.6.1.md`）上推进 rev-B，不想换底版，那么 DM2NT 2.6.2 依然提供两件现成价值：
  1. **VDDBG 走线方案的直接参照**：放弃 edit-sheet 那条容易顶到 F.Cu 线（间距仅 0.037 mm）的 B.Cu 直连 C291 方案，改用 DM2NT 已验证的 **C292.1 → 1 个 0.6/0.3 mm 过孔 → In1.Cu 0.3 mm 线到 LPF_5V 内层干线**的画法（把过孔坐标 `(-14.9, 21.95)` 按坐标换算 `X_next = X_dm + 50.0 = 35.1`、`Y_next = Y_dm - 32.4993 = -10.5493` 平移回去即可，或直接在 KiCad 里按 `C292.1` 锚点放孔）——这样 WP4 就不用自己摸障碍绕线了。
  2. **引脚连接速查与 bring-up/校准参数**：用本报告 §4 的逐脚连接表和 §6.2 的校准/供电参数辅助画线和写测试单。
- 走路线 B 时切记**不要把 `Stueckliste.csv` 或 2.6.2 的 `Value` 合并进仓库 BOM**，避开 §5.6 的 `.asc` 少数派值地雷。

---

## 附：本次核查复算方法摘要（便于复核）

1. **S 表达式与几何解析**：仅用 Python 3 标准库解析所有 KiCad 10 文件（`version 20250114` / `20260206`），不依赖第三方库。
2. **原理图连网自证**：按子图内 `(wire)`、`(junction)`、`label`（本页）与 `global_label`（全局）及电源符号（排除 `PWR_FLAG` 全局并网）建立并查集（DSU），变换库符号各单元引脚到图纸绝对坐标，再比较非电源器件引脚分组与 PCB 焊盘 `(net ...)` 分组：1162 引脚键集合相等，1132 个有网引脚分组 100% 相等。
3. **网表分区对拍**：复用 `tools/kicad_netlist_compare.py` 的 `frozenset(refdes, pin)` 分区算法，以 2.6.2 PCB 焊盘网络代替未能在本机生成的 KiCad XML 网表，与 `dist/netlist/PSDR_2.6.1_netlist.json` 比较，得 276 网相同、仅 `LPF_5V` 扩容与 `$$$15137` 消失两处变化。
4. **影响圈与坐标换算**：直接调用 `origin/next` `tools/revB_zone_closure.py` 的 `closure()`（max_fanout=12，含 4 个种子区）复算出 129/262；坐标映射 `MidX = X_pcb + 50.0`、`MidY = -Y_pcb + 32.499299` 全板 391 件最大残差 0.0005 mm（对应 placement CSV 三位小数舍入）。
5. **间距与 Gerber 核对**：对 edit-sheet 指定坐标线段做点到多边形/线段边距几何计算（矩形焊盘按实际角度定向），复现 `next` DRC 报告的 `0.1174 mm` 与 edit-sheet 的 `0.1247 mm`（实测 0.1248 mm）；对 DM2NT 新增 VDDBG 铜皮/过孔测最近异网间距：In1.Cu 新线最小 **0.2535 mm**，B.Cu 新线最小 **0.6033 mm**，新过孔焊环最小 **0.2871 mm**（F.Cu 对 `C78.2`），均明显大于 0.15 mm。Gerber 侧直接在 `PSDR-In1_Cu.g1` 与 `PSDR-PTH.drl` 文本中匹配到对应的 VDDBG 坐标图元。

---

## 8. 增补核查与结论（第二轮：DM2NT 网页原文、AD8656 转接板、灵敏度口径、I2C2 与麦克风复核）

核查日期：2026-12-27。用户提供了 DM2NT 网页自述原文（含“状态：未经测试，尚未生产”），并提出 5 项问题。本章所有结论均以已解包的 2.6.2 工程文件为几何/网络基准，并补充下载/核对了下列**原厂数据手册与上游原始测试记录**：

| 证据 | 来源与版本 | 本轮用它核实了什么 |
|---|---|---|
| AD8655 / AD8656 数据手册 | Analog Devices **Rev. E**（`AD8655_8656.pdf`，20 页，本地 `/tmp/ds/`） | AD8656 供电 2.7–5.5 V、噪声 4.0 nV/√Hz@1 kHz / 2.7 nV/√Hz@10 kHz、输出摆幅、GBWP 27–28 MHz、静态电流 3.7 mA/单元、封装脚位、无 EN 脚 |
| MCP6N11 数据手册 | Microchip **DS25073A**（26 页，表 1、表 1-2、表 1-5/1-6、第 3 章引脚说明） | `-010`（G_MIN=10）与 `-100`（G_MIN=100）的噪声（95 vs 35 nV/√Hz）、GBWP（5.0 vs 35 MHz）、VDMH 线性差分电压上限（0.27 vs 0.027 V）、`G=1+RF/RG` 与 RF/RG 接法、`RG=100Ω` 为 GMIN=100 推荐值 |
| MAX5386 / MAX5388 数据手册 | Maxim/ADI **19-4599 Rev 3** | `U15` 脚位（µMAX-10 无 HA 引脚、A 路仅 LA/WA、B 路 LB/HB/WB）、滑臂电阻 `RW`（VDD≥2.6 V 时 250–600 Ω）、端到端电阻容差 **±25%**、上电滑臂中点 |
| MCP73871 数据手册 | Microchip **DS20002090E**（2019 版） | Eq 4-1 `I_REG=1000/R_PROG1`、Eq 4-2 `I_TERM=1000/R_PROG3`、**推荐 `R_PROG3` 5–100 kΩ**、10 kΩ 时 I_TERM 75/100/125 mA、1 kΩ 对应 I_REG 900/1000/1100 mA、PROG2 逻辑高对应 USB 500 mA 限流 |
| SPU0410HR5H-PB 数据手册 | Knowles SiSonic（`SPU0410HR5H` 系列机械页与规格表） | 顶声孔（top port），1=VDD/2,3=GND/4=OUT，Ø0.80 mm 焊盘 @ `1.70 × 2.46 mm`，3.76×2.95×1.10 mm，VDD 1.5–3.6 V，灵敏度 −42 dBV/Pa，SNR 59 dB |
| AMM-3742-T-R 数据手册（非 WP 原版） | PUI Audio 官网 `https://catalog.shoppui.com/Asset/AMM-3742-T-R.pdf`（第 1 页参数表、第 6 页 Dimensions 与 Bottom View 脚号图、第 7 页推荐焊盘图） | **PUI 引脚编号：1=Output、2=GND、3=GND、4=VDD**；Bottom View 下 VDD 在左上（标 4）、OUT 在右上（标 1）；Ø0.80 mm @ `1.70 × 2.46 mm`；3.76×2.95×1.10 mm；VDD 1.5–3.6 V、灵敏度 −42 dB、电流 90 µA@2 V / 200 µA@3.6 V、SNR 58 dB |
| 上游作者 Michael Colton 的原始灵敏度记录 | GitHub `MichaelRColton/PSDR` 提交 `0967a7129` 的 `docs/WISHLIST.md`（2026-11-10 测试记录）与 `README.md` | **−106 dBm 实测来源、−85 dBm Bypass 基线、−130 dBm 理论目标、95 nV/√Hz 出处、MCP6N11-100 估算与“Not tried”状态、电位器扫描实测比值** |

> **为什么上一轮在仓库里没搜到 −106 / −130 dBm**：这两个数字不在我们 fork 的 `origin/next`（`cdcfd44`）里，而在 GitHub 上游 `MichaelRColton/PSDR`（`0967a7129`）新增的 `docs/WISHLIST.md` 中（上游 README `0967a7129` 引用了它，但 fork 的 `origin/next` 未包含该文件）。本轮已从上游原仓库直接取回原文核对。**它们不是我本轮在实验室测的，是原作者 Michael 在 2026-11-10 用改装机测的台架记录**（`MichaelRColton/PSDR` 原厂作者自测记录）。

---

### 8.1 问题 1：网页说 VDDBG 是“C292 到 C291 的线”——查 C291、确认铜皮路径、排除另一根线

**结论先说**：**`C291` 的 1 号脚就在 `LPF_5V` 上；我们在 2.6.2 PCB 里找到的 `B.Cu → 过孔 → In1.Cu` 那段铜就是网页说的这条 VDDBG 修复线——没有另外一根飞线或第二条未画铜，而且它经纯走线/过孔/焊盘（完全不靠铺铜皮）就能一路连到 `C291` 的 1 号焊盘。** 网页写“从 C292 到 C291 的线”描述的是两端连接关系，不是“在底层从 C292.1 笔直拉一根线到 C291.1”的几何形状。

1. **`C291` 是否在 `LPF_5V` 上（读得）**：
   - 在 2.6.2 PCB 中：`C291` pad 1 网络 = **`LPF_5V`**，pad 2 网络 = `GND`；`C291` 是 `100n`（100 nF）0603 电容，`B.Cu`（底层）。
   - 在 2.6.1 原始 PADS 网表（`PSDR_2.6.1_netlist.json`）中：**`C291.1` 本来就在 `LPF_5V` 上**（属于原来的 13 脚 `LPF_5V` 网成员之一）。VDDBG 修复前的问题只是 `U287.28` 和 `C292.1` 被隔在私有网 `$$$15137` 上没并进来，不是 C291 不在 LPF_5V 上。
   - 坐标（DM2NT PCB 坐标 mm）：`C291.1` 焊盘中心在 **`(-12.9159, 18.6563)`**，`C292.1` 焊盘中心在 **`(-15.7099, 21.9583)`**——两点直线距离仅约 **4.5 mm**（都在 B.Cu），所以网页才把这条供电连线简称为“C292 到 C291 的线”（C291.1 是离 C292.1 最近的现成 LPF_5V 电容端点，`edit-sheet` 也测过 C291 距 C292 4.3 mm）。
2. **铜皮差集：到底新加了什么（读得，与 `origin/next` `PSDR_2.6.1_pcb_spike_full.kicad_pcb` 的 LPF_5V 走线几何逐一比对）**：
   - 原板（SP）`LPF_5V` 走线 48 段，2.6.2（DM）为 50 段；其中 **44 段坐标完全一致**，另外 4 对“差异”只是同一根线端点坐标小数舍入差 **0.001 mm**（例如 `17.971` vs `17.970`）造成的字符串不同，物理上是原有的老线。
   - **真正新增的物理走线/过孔只有 2 段线 + 1 个过孔，全部在网络 `LPF_5V` 上**：
     1. `B.Cu` 新段：`(-15.710, 21.958) → (-14.900, 21.950)`，宽 **0.25 mm**（从 `C292.1` 焊盘中心出发到新过孔）；
     2. `In1.Cu` 新段：`(-14.900, 21.950) → (-14.900, 17.666)`，宽 **0.3 mm**（从新过孔走到内层 1 既有 LPF_5V 干线）；
     3. 新过孔：**`(-14.900, 21.950)`**，盘径 **0.6 mm**、钻孔 **0.3 mm**（金属化通孔）。
   - **不存在另一条独立飞线/第二路新走线**；`Fertigung/` Gerber 中 `PSDR-In1_Cu.g1` 的对应闪光和拉线、以及 `PSDR-PTH.drl` 的 `T1C0.300` 首孔 `X-14.9Y-21.95` 与 PCB 文件一致（见 §2.3），Gerber 里也没有额外飞线铜。
3. **从 `C292.1` 沿纯铜皮到底能不能走到 `C291.1`（算得，建图追踪所有 LPF_5V 走线、过孔、焊盘接触，不把铺铜 zone 算进去）**：
   - **可以，而且有不含任何断点的连续走线路径**。最短器件跳数路径为：
     ```
     C292.1 焊盘 (-15.710, 21.958)
       └─[新 B.Cu 线 w=0.25]→ 新过孔 (-14.900, 21.950)
       └─[新 In1.Cu 线 w=0.30]→ 接在既有 In1.Cu LPF_5V 干线 (-18.479, 17.666)—(-10.478, 17.666)（w=0.508）上
       └─沿既有 In1.Cu 干线到既有过孔 (-10.478, 17.666)（0.8128/0.3556 mm）
       └─下到底层既有 B.Cu LPF_5V 走线（经 (-10.757,18.656)—(-11.392,18.656)—(-12.916,18.656) 等原有段）
       └─C291.1 焊盘 (-12.916, 18.656)
     ```
   - 并且，以新过孔为起点做纯走线连通扩展，**不借助任何铺铜填充**就能到达全部 15 个 `LPF_5V` 焊盘（`C284/C290/C291/C292/C295` 的非地端、`Q208.3`、`R286.2`、`R296.2`、`U287` 的 2/4/16/21/22/23/28 脚）——即这条新走线既把 VDDBG 接进了 LPF_5V 主干，也确实与 `C291.1` 连通。
   - 和 `edit-sheet` 的关系：`edit-sheet` A2 设想的“B.Cu 直连 C292.1—C291.1（0.2032 mm）”是一条**画在底层直走廊**的备选画法（且 `edit-sheet` 当时没画铜）；DM2NT 选的是**绕开底层障碍、走 1 个过孔换到内层 1 搭接 LPF_5V 干线（该干线往下连着 C291.1）**的实现。两者电气目的相同（把 C292.1 接到最近的 LPF_5V 节点群），DM2NT 的实现避开了 `edit-sheet` 实测到的 0.037 mm 危险间距，**直接用 DM2NT 这份即可，不要再叠画第二条线**。
4. **网页文字为什么看着自相矛盾（“已知故障未被修复：VDDBG 未供电——修复：从 C292 到 C291 的线” vs 结尾“VDDBG 已修复”）**：
   - 网页前半段是**以“1:1 转换会保留原设计已知缺陷”为引子，列出原版的已知故障清单并顺带写对应的修复办法**（第 1 条后半句自己就已经写了“修复：从 C292 到 C291 的线”，第 2/3/4/5 条也是“原版缺陷 + 替代/改进方向”）；结尾一段才是**明确汇总这版 2.6.2 实际已经落进去的修改**（“VDDBG 已修复，MCP6N11-100 in-amp，R254/R266=100Ω，AMM-3742 麦克风，R167=10kΩ。固件里选 … -100”）。
   - 我们的文件核查结果与**结尾汇总句 5 项 100% 对上**（VDDBG 已连 LPF_5V、U255/U272=MCP6N11-100E/SN、R254/R266=100R、U32=AMM-3742-T-R、R167=10K 全在文件里）；而**没进结尾汇总句的项目——I2C2 外部上拉、独立 TX/RX 大改版——文件里确实都没做**（详见 §8.4、§8.5）。所以以文件为准，不存在“VDDBG 没修”的情况，**真正没修的是 I2C2 外部上拉与射频链大改版**。网页反复强调的 **“未经测试，尚未生产”** 也适用于已落进去的这 5 项改动（它们的电路合理性我们可以按手册算，但整机联调效果没人上过板）。

---

### 8.2 问题 2：AD8656 转接板评估（16.5×26.5 mm 平焊两颗 SOIC、两片 AD8656、一级 ×10 加电位器二级）

DM2NT 设想：用一块 **16.5×26.5 mm 小板平焊在底部旧 SOIC 焊盘上**替掉两颗内置放大器（U255/U272），载 **两片 AD8656**（每通道一片双运放：一级固定 **×10 差分放大**，加一级由主板电位器设定增益的二级），噪声从 95 降到约 5 nV/√Hz，**理论最高 20 dB、通常 15–20 dB**，**主板和固件不变**。

下面分几何/结构、供电、增益控制、噪声/摆幅、外围接口五个维度给核实结果。

#### 8.2.1 U255/U272 封装与焊盘实测：确实是 SOIC-8（1.27 mm 间距）

从 `PSDR.pretty/MCP6N11.kicad_mod` 与 2.6.2 PCB 直接读取（读得）：

| 项目 | 实测值 |
|---|---|
| 封装名（`fpid`） | `PSDR:MCP6N11`（对应 MCP6N11 订货号后缀 `E/SN` 中的 `SN` = SOIC-8 封装） |
| 焊盘数量与类型 | 8 个 SMD `roundrect` 焊盘，**每个 1.55 × 0.60 mm** |
| 引脚间距（pitch） | **1.27 mm（50 mil）**，同排 4 个焊盘中心坐标 `-1.905 / -0.635 / +0.635 / +1.905 mm` |
| 两排焊盘中心距（row spacing） | **5.40 mm**（局部坐标 ±2.7 mm） |
| 单个 SOIC 的焊盘铜皮外包络 | **6.95 mm × 4.41 mm**（沿排距方向跨 5.40+1.55 = 6.95 mm，沿引脚方向跨 3.81+0.60 = 4.41 mm） |
| 丝印体框 | 约 4.9 × 3.5 mm（器件本体标称 SOIC-8 窄体 3.9 mm 级，焊盘长度偏大手焊友好） |

**U255 与 U272 在底层（`B.Cu`）的相对位置（读得 + 换算）**：
- 两者旋转角均为 `90°`（焊盘两排在左右两侧，每排 4 个焊盘沿 Y 方向排布）：
  - `U255`：中心 `(-26.8859, -20.8407)`（DM 坐标），折合贴装表 `MidX=23.114 mm, MidY=53.340 mm`；焊盘包络 X `[-30.361, -23.411]`、Y `[-23.046, -18.636]`。
  - `U272`：中心 `(-26.8859, -5.6007)`（DM 坐标），折合贴装表 `MidX=23.114 mm, MidY=38.100 mm`；焊盘包络 X `[-30.361, -23.411]`、Y `[-7.806, -3.396]`。
- **两颗芯片中心沿 Y 方向间距 = `15.240 mm`**（X 完全对齐在同一根线上）。
- **两颗芯片全部焊盘的联合外接矩形 = `6.95 mm（宽） × 19.65 mm（长）`**。

#### 8.2.2 16.5×26.5 mm 外框能不能装下焊盘、能不能“平焊”：装得下焊盘，但“平焊”被中间的其它器件挡住（关键否定结论）

把 **宽 16.5 mm（沿 X）× 长 26.5 mm（沿 Y）** 的矩形居中放在两颗芯片中点（DM 坐标中点 `(-26.8859, -13.2207)`，对应贴装坐标 `(23.114, 45.720) mm`），转接板覆盖范围为：
- DM 坐标：`x ∈ [-35.136, -18.636]`，`y ∈ [-26.471, +0.029]`；
- 折合贴装表坐标（mm）：`X ∈ [14.864, 31.364]`，`Y ∈ [32.470, 58.970]`。

**面积本身够不够？够装两组焊盘，且余量不小（算得）**：
- 沿 X：板宽 16.5 mm − 焊盘总宽 6.95 mm = **9.55 mm 余量**（两侧各约 4.77 mm）；
- 沿 Y：板长 26.5 mm − 焊盘纵向跨度 19.65 mm = **6.85 mm 余量**（两端各约 3.43 mm 越过最外侧焊盘边缘）。
- 方向必须 **长边 26.5 mm 沿 Y**（平行于 U255→U272 连线），不能把 26.5 mm 横在 X 方向。若只覆盖单颗芯片（例如把同一块 26.5 mm 长的板子只贴 U255），另一端会伸到 `y=-34.09` 或越过另一颗芯片区域，更不合适。

**但“平焊在旧 SOIC 焊盘上”物理上做不到——两颗芯片正中间压着另一颗 IC 和一堆阻容（读得，最大发现）**：

我们在转接板这个外框内枚举了所有底层（B.Cu）元件的焊盘包络（读得，非猜测）：

| 位置 | 冲突器件（B.Cu） | 焊盘包络（DM 坐标 mm） | 与转接板的位置关系 |
|---|---|---|---|
| **两颗 SOIC 正中间**（转接板几何中心 `y=-13.22` 附近） | **`U260`（`AD8131` 差分驱动 IC）** | `x=[-27.07, -24.67]`，`y=[-14.80, -9.10]` | **U260 正好卡在 U255 与 U272 中间的空白区里！** 它到 U255 上排焊盘（`y=-18.64`）和到 U272 下排焊盘（`y=-7.81`）的间隔只有约 4.8–5.8 mm，而 U260 自己就占了 5.7 mm 高度（包络） |
| 中间空档及紧邻两颗 SOIC 内排处 | 13 颗阻容：**`C256`、`C257`、`C258`、`C259`、`C262`、`C263`、`C275`、`C276`、`R261`、`R264`** 等（其中 C258 是 0805 `10u0`、C262/C263 是 22 µF 电容） | 分布在 `y ∈ [-17.67, -1.66]` 连续带状区 | 贴得极近：**`C256`/`C257` 距 U255 内排焊盘边缘只有 `0.97 mm`**；**`C275`/`C276` 距 U272 内排焊盘边缘只有 `0.97 mm`**！这些 0603/0805 器件本身高约 0.8–1.0 mm |
| **转接板下边缘外沿（`y=-26.47`）** | **`U253`（另一颗 `AD8131` 差分驱动 IC）** | `x=[-27.07, -24.67]`，`y=[-30.04, -24.34]` | 转接板下边缘 **`y=-26.47` 会切进 U253 焊盘区约 `2.1 mm`**（压在 U253 的焊盘上/本体边缘） |

补充核查以免误判：
- 这些器件都位于 **U255/U272 所在的同一面（Bottom，`B.Cu`）**——不是说它们在正面不影响（正面器件只影响外壳，不影响背面贴小板）。
- **封装为 J170（LCD 接口）是否压板**：J170 的**编号信号焊盘**落入该 16.5×26.5 矩形的数量为 **0**（J170 旋转 90° 位于 `x≈27` 等位置，矩形内没有 J170 焊盘，也没有无编号机械焊盘落入——`Non-numbered pads inside rect = 0`）。所以它不在机械干涉名单里，真正的机械障碍是 **U260（AD8131）+ U253（AD8131）+ 周围 13 颗阻容**。
- 转接板矩形下方有 **47 个过孔**：过孔封在阻焊下、被转接板玻纤板盖住本身**不构成机械高度问题**（只要转接板底面绝缘良好，铜皮/过孔不会与转接板短路），不用为过孔数量担心；**真正的障碍是高出板面约 0.8–1.5 mm 的贴片元件本体（尤其 SOIC 封装的 U260 和 U253）**。

**机械结论与可行改法**：
- **原样一块 16.5×26.5 mm 平板“平焊”在 U255+U272 两组 SOIC 焊盘上 = 做不成**。它会直接压在中间的 `U260`（AD8131）和十余颗电容电阻上，既焊不平（元件本体把转接板顶起来 1 mm 多高，SOIC 焊点拉不住），又会把锡/短路风险带到 `C256/C257`（就在 0.97 mm 外）和 `U253`。
- 若要做转接板，只能改成以下三种结构之一（都不再是简单的“一块平板平焊”）：
  1. **分成两块独立的小转接子板**（每块只贴一颗 SOIC-8，各自对应一颗 AD8656）：单颗周围最近器件距离为 `0.65–1.22 mm`（U272 旁 R266 仅 0.65 mm、U255 旁 C256/C257 0.97 mm）——所以每块子板轮廓必须**紧贴 6.95×4.41 mm 焊盘外框并朝空旷侧伸出焊盘**（例如向 U255/U272 左侧无遮挡区域伸出焊盘耳片来焊接电源和信号飞线/测试盘），不能做成外扩到 ±8 mm 的矩形；
  2. **定制异形/开窗转接板**：在 16.5×26.5 外框内铣掉 U260、C256–C263、R261 及 U253 所在区域，只保留 U255 和 U272 焊盘正下方的“焊盘舌片”加跨接走廊（走廊要绕开元件顶面并保证结构刚性）——机械设计较繁琐，焊接时需专用治具；
  3. **架高安装（飞线/排针支撑离开主板底面）**：把转接板用引线架在离板面约 3–5 mm 高度，用漆包线/短引线下拉到 U255/U272 焊盘——电气上可行、不怕中间 U260，但这属于“飞线子板”而非“平焊在 SOIC 焊盘上”，焊接一致性、寄生参数和可靠性都下降。

#### 8.2.3 与背面元件外壳的间隙（结构 keepout DXF 核对）

- 仓库 `Hardware/Enclosure/` 里有 `PSDR2_MainBoard-Backside Housing Keepouts.DXF`（背面外壳让位图，ASCII DXF 可直接解析）。虽然文件名写着 `PSDR2`，我们把其中的安装孔圆（R=1.5 mm 的 7 个圆心）与 2.6.1 的 `PSDR_2.6.1_placement.csv` 的 `M1–M7` 坐标逐一比对：**7 个圆心与 `MidX_mm/MidY_mm` 全部在 0.001 mm 内完全重合**（如 `(75.5,62.0)`、`(3.0,45.75)`、`(16.0,2.5)`），证明这份 DXF 的平面坐标系与 2.6.1 贴装坐标系 **(`MidX`, `MidY`) 完全同轴同向**（读得）。
- 把 16.5×26.5 转接板外框（贴装坐标 `X ∈ [14.864, 31.364]`、`Y ∈ [32.470, 58.970]`）与该 DXF 全部 88 个实体（42 线、34 弧、12 圆）做几何对拍（算得）：
  - 外框内**没有任何外壳 keepout 轮廓或螺丝孔落入**；
  - 距最近的**板外轮廓（顶边 `Y=65`）还有 `6.03 mm`**（外框 `Y_max=58.97`）；
  - 距最近的**内部非板边 keepout 图形**（左侧 `X ∈ [0.05, 6.0]`、`Y ∈ [40.17, 51.33]` 的结构让位区）有 **`8.86 mm`** 间隙；距最近的螺丝安装孔中心 >10 mm。
- **结论**：就 2D 平面让位图而言，**16.5×26.5 mm 外框的平面位置远离外壳壁与安装柱，结构 keepout 不干涉**；外壳间隙真正需要确认的是**“立体净高”**——如果采用平焊/薄板贴装，小板本身（板厚 ~1.0–1.6 mm + 顶部 AD8656 封装高度）叠在主板 SOIC 焊盘平面上会往底壳方向凸出，而 `Hardware/Enclosure` 里的底壳模型是二进制 SolidWorks `.sldprt/.SLDASM`（本环境无 CAD 解析器，未做 3D 内腔高度读取），**需要结构同事在 `PSDR2.SLDASM`（或对应底壳模型）里量一下该处到底壳内壁的剩余净高**，尤其确认底壳有没有加强筋/凸台正好压到 `(X≈23, Y≈46)` 这块区域。若为了躲 U260 采用架高 3–5 mm 安装，这个净高检查就是硬门，过不了就会顶底壳。

#### 8.2.4 供电轨电压、参考中点与电流负担（实测电路 + 手册参数）

U255/U272 各电源/参考脚在 2.6.2 网表中的实际网络（读得）：

| 原引脚 | 脚名 | 实际连接的网络 | 该网络的真实来源与电压（算得/读得） |
|---|---|---|---|
| pin 7 | `VDD` | **`+3V3`**（不是 `+3V3_CPU`，两者不同网） | **`+3V3` 不是独立 LDO 输出**：追查全板网络，`+3V3` 是通过电感 **`L105`（10 µH）** 从 **`+3V3_CPU`** 滤波分支出来的（`L105.1=+3V3`，`L105.2=+3V3_CPU`）。`+3V3_CPU` 由 **`U114`（`AP3417C` 降压转换器）** 产生（`LX` → `L109` → `+3V3_CPU`），反馈分压上电阻 **`R113`**（DM 写 383K，BOM/PDF 为 402K）接 `+3V3_CPU` 到 FB，下电阻 **`R112 = 100K`** 接 FB 到 GND；按 `Vref=0.6 V`（与仓库 dossier 计算一致）算得：`0.6×(1+383/100)=2.898 V`、`0.6×(1+402/100)=3.012 V`。电感 L105 直流压降很小 → **`+3V3` ≈ 2.90–3.01 V**（不是标称 3.30 V！且取决于 R113 是 383K 还是 402K，属于 G2 待测项） |
| pin 4 | `VSS` | `GND` | 0 V → **U255/U272（以及未来 AD8656）的正负电源轨电压差 `V_S = VDD − VSS` ≈ 2.90–3.01 V** |
| pin 5 | `VREF` | **`HALF_VCC`** | 由 **`R299`（10K，上端接 `+3V3`）和 `R300`（10K，下端接 GND）** 对 `+3V3` 二分压，配 `C301(47 µF)` + `C302(100 nF)` 滤波 → **`VREF = HALF_VCC ≈ (+3V3)/2 ≈ 1.45–1.51 V`** |
| pin 8 | `EN/CAL` | `INAMP_ENABLE` | 连到 MCU `U121.17`（控制使能/失调校准） |
| pin 1 / 6 | `VFG` / `VOUT` | 见 §8.2.5 | 兼作电位器反馈节点与输出节点 |

对照 AD8656 数据手册（Rev E）核算“在当前电压下是否工作、电流多大”：

1. **供电范围合规但下限余量不大**：
   - AD8656 规定供电范围 **`2.7 V to 5.5 V`**（数据手册第 1 页 Features 与 AC/DC 表：`VS = 2.7 V` 和 `VS = 5.0 V` 两组规格）。板上 `+3V3` 约 **2.90–3.01 V**，落在规定范围内（高于下限 2.7 V 约 **0.2–0.3 V**）。
   - **注意余量来源**：这 0.2–0.3 V 余量建立在 `R113` 为 383K/402K 的前提下；如果实测 `+3V3` 因元件偏差掉到 2.75 V 以下，AD8656 的 GBWP/摆幅/压摆率就会滑出手册保证区。所以贴转接板前**必须先实测 `+3V3` 轨压**（可顺手并入 G2 电压测量清单）。
2. **静态电流增加约 13 mA，而且这块电源同时是 ADC 的基准**：
   - AD8656 手册 `Supply Current/Amplifier`：**典型 3.7 mA、最大 4.5 mA（每个运放单元）**（5 V 和 2.7 V 表下相同）。
   - 转接板方案是 **两片 AD8656**（每片含 2 个运放单元，负责一个通道的一级 + 二级）→ 每片典型 **7.4 mA**（最大 9 mA），**两片合计典型 `14.8 mA`、最大 `18 mA`**。
   - 原来的两颗 MCP6N11 各约 `0.8 mA`（手册 800 µA 级），合计约 `1.6 mA`——换转接板后 **`+3V3` 轨负载增加约 `13 mA`**。
   - **为什么这 13 mA 不只是电源容量问题（电气风险点）**：查网表，`+3V3` 同时连着 **MCU 的 `VDDA`（`U121.21`）**，并且经 **`R117`（实测 Value = `0R0`，0 Ω 跳线）** 直连 MCU 的 **`VREF+`（`U121.20`）**——也就是说 **ADC 的供电和基准参考电压就是这根 `+3V3`（约 2.9–3.0 V）**！上游作者 Michael 在 `WISHLIST.md` 里已经实测/指出 **DAC/ADC 参考轨上的噪声会直接变成宽带发射/接收噪声底**。把两片 15 mA、28 MHz 带宽的高速运放挂到这根参考轨上，**必须在转接板本地做电源滤波（例如串联小电阻/磁珠 + 10 µF 并联 100 nF 到干净参考/地，或者 LDO 局部稳压——AD8656 最低只需 2.7 V，在 2.95 V 输入上做不了标准 LDO 降压，只能用 RC/π 型无源滤波）**，否则 op-amp 的电流尖峰会调制 ADC 参考、反而抬高噪底。若把滤波做进转接板，转接板“主板完全不动”仍能成立，但 `+3V3` 走线入口处的空间又得在转接板上预留焊盘/引线。

#### 8.2.5 MAX5388 电位器二级增益是否仍成立：接法成立，但有严格的 R254 前提与“最小增益抬高 20 dB”代价

先把主板上 MAX5388 的真实电路关系读清楚（我们逐脚追过网表，并用 BOM 订货号确认了阻值规格）：

1. **`U15` 的准确型号与内部结构（读得 BOM + 原厂手册）**：
   - 2.6.1 采购 BOM（`PSDR2.6.1_BOM_flat.csv` 第 73 行）`U15` 的 DigiKey 料号是 **`MAX5388NAUB+-ND`** → 原厂完整型号 **`MAX5388NAUB+`** → 后缀 **`N` 对应端到端电阻 100 kΩ**（手册订货表：L=10k、M=50k、N=100k；与 Michael `WISHLIST` 里写的 “MAX5388 pot (100 k)” 完全一致）。
   - MAX5388 与 MAX5386 的区别（手册 General Description）：**MAX5388 内部一颗是电压分压型电位器、一颗是可变电阻型电位器**。在 10 脚 µMAX 封装上引脚为：`1 GND、2 LB、3 HB、4 WB、5 CS、6 DIN、7 SCLK、8 VDD、9 WA、10 LA`——**A 路根本没有引出 `HA` 脚**（`HA` 只存在于 16 脚 TQFN 的 MAX5386），因此 A 路天生只能作两端变阻器（L–W）用。
   - 板上接线（读得）：
     - **A 路**：`LA`（pin 10）接 **`U272.6 (VOUT)`**，`WA`（pin 9，滑臂）接 **`U272.1 (VFG)`**；
     - **B 路**：`LB`（pin 2）接 **`U255.6 (VOUT)`**，`HB`（pin 3）**主板悬空未接（unconnected）**，`WB`（pin 4，滑臂）接 **`U255.1 (VFG)`** → **B 路虽然引出了 H 脚，但 H 脚悬空，实际也只用了 L 到 W 这一段，同样作变阻器用**。
     - `U15` 供电：`VDD`（pin 8）接 **`+3V3_CPU`（约 2.9–3.0 V）**，`GND`（pin 1）接地；`CS` 接 `GAIN_POT_NSS`（`U121.4`），`SCLK`/`DIN` 与 HMC1023 共用 SPI 时钟/数据线（由不同片选区分）。
2. **原 MCP6N11 的增益公式（手册 §3.2/3.3/3.4 + Eq 1-1 核实）**：
   - 原厂手册明确写：`G_DM = 1 + R_F / R_G`；`RF`（反馈电阻）接在 **`VOUT` 与 `VFG`** 之间，`RG`（增益电阻）接在 **`VFG` 与 `VREF`** 之间（`VREF` 是第二级同相参考端）。
   - 对照我们板上的连线，完全吻合：
     - **`R_F` = 从 `VOUT`（旧 pin 6）经 MAX5388 L 端到滑臂 W 端的有效电阻** = `R_tap(code) + R_W`，其中标称 `R_tap = (code/255) × 100 kΩ`，滑臂接触电阻 **`R_W` 在 `VDD ≥ 2.6 V` 时为 250–600 Ω**（手册 DC 表，本板 `VDD≈2.95 V > 2.6 V` 适用该档）；
     - **`R_G` = `R254`（B 路，或 `R266` A 路）从旧 pin 1（VFG 节点）连到 `HALF_VCC`（即 `VREF` pin 5）**！
   - 这解释了 Michael 实测数值为什么对得上：`G = 1 + (R_tap + R_W)/R_G`。原板 `R_G = 1 kΩ` 时，code 255 理论 `G = 1 + (100k + 0.25…0.6k)/1k ≈ 101.25–101.6`，code 200 理论 `G ≈ 79.4–79.8`——与 Michael 写的“gain runs 1 to 101 and default pot 200 is about 79”完全一致（`±25%` 的电位器端到端阻值容差 `∆RHL` 是另一层绝对增益误差来源，手册规格 `-25%…+25%`）。
3. **把 AD8656 接成“二级由电位器调增益”在电气上完全接得通（主板一根线都不用改）**：
   - 利用旧 SOIC 焊盘本来就引出来的节点：
     - 旧 **pin 6** 焊盘 = 节点 `N6`（原 `VOUT`，同时连着主板 `MAX5388` 的 L 端和去后级的串联输出电容 `C60/C49` 的焊盘侧 `C60.1`）；
     - 旧 **pin 1** 焊盘 = 节点 `N1`（原 `VFG`，同时连着主板 `MAX5388` 滑臂 W 端和 `R254.1`）；
     - 旧 **pin 5** 焊盘 = `HALF_VCC`（参考中点 ≈1.45–1.51 V，就在焊盘上现成的）；
     - 旧 **pin 7 / pin 4** = `+3V3` / `GND`（电源）；旧 **pin 3 / pin 2** = `VIP / VIM`（接混频器后的两路差分输入信号）。
   - **接法**：
     - **第一级（固定 ×10 差分级，用该片 AD8656 的运放 A）**：输入取自旧 pin 3（`VIP`）和旧 pin 2（`VIM`），用 4 电阻差分放大网络（`R1`、`RF1 = 10·R1`）并把参考电阻下端接到**旧 pin 5（`HALF_VCC`）**（单电源参考差分放大公式 `V_OUT_A = VREF + 10×(VIP − VIM)`），保证一级输出直流中点 = `HALF_VCC`（把一级输出直流偏置稳定在 1.45–1.51 V）。
     - **第二级（电位器调增益级，用同一片 AD8656 的运放 B）**：接成**同相放大器**——
       - `+IN_B` 接第一级输出（直流中点已是 `HALF_VCC`）；
       - `−IN_B` 通过转接板内部连线接到**旧 pin 1 焊盘（节点 `N1` = MAX5388 滑臂端）**；
       - 运放 B 的输出 `OUT_B` 接到**旧 pin 6 焊盘（节点 `N6` = 去 `C60/C49` 的输出 + MAX5388 L 端）**。
     - **此时二级反馈环自动变成**：反馈电阻 `R_F = MAX5388 的 L–W 电阻`（因为 L 端就在 `OUT_B` 节点 N6、W 端就在 `−IN_B` 节点 N1），增益电阻 `R_G = 主板上的 R254`（它本来就焊在 `N1` 与 `HALF_VCC` 之间）！
     - 于是二级增益 **`G_2 = 1 + R_F / R254`（严格成立）**，而且输出直流电压 `V_OUT2 = VREF + G_2×(V_in+ − VREF)`——只要一级输出直流在 `VREF = HALF_VCC`，**无论电位器怎么转，二级输出直流都稳稳停在 `HALF_VCC`（约 1.45–1.51 V）**，直流工作点不随增益变化（唯一的直流偏移来自 AD8656 自身失调电压 `VOS` 被增益放大，见下文量级估算）。
   - 评价：**这个电路构想本身非常巧，确实是利用了原板“VOUT 接电位器 L、滑臂 W 接 VFG 和 R254”的特殊走线，使二级同相放大级的 `RF` 和 `RG` 在主板不动一根铜线的情况下天然就位。** 但下面三个条件/副作用必须满足或接受，否则“主板和固件不变”会翻车：
4. **前提条件一：主板上的 `R254`/`R266` 必须保持（或恢复为）2.6.1 的 `1 kΩ`，不能带着 2.6.2 的 `100 Ω`！**
   - 主板上的 `R254`/`R266` 在 SOIC 封装外（物理位置紧邻 U255/U272 右外侧，距焊盘包络约 0.65–1.16 mm），**贴转接板时它们还在主板上、还连在旧 pin 1 节点 `N1` 上**——所以它们直接就充当二级 `R_G`：
     - **情况一：主板保持 2.6.1（`R254 = R266 = 1 kΩ`）**——此时 `G_2 = 1 + (R_tap + R_W)/1k`，`G_2` 随电位器码的变化规律与原来 MCP6N11-010 的增益公式**一模一样**（code 200 约 79、code 255 约 101）——**这一点是“固件不变”成立的必要条件**。但是因为前面串了一级固定 ×10 差分放大（`G_1 = 10`），**整条通道的总增益变成 `G_total = 10 × G_2`**：
       - 在默认码 `code = 200`：总增益从原来的 `~79 V/V`（38 dB）变成 **`~794 V/V`（约 58 dB）**——**正好多了 20 dB**！
       - 在最大码 `code = 255`：总增益约 **`1010` 倍（约 60 dB）**；在最小码 `code = 0`：由于 `R_W = 250–600 Ω`，`G_2(0) ≈ 1 + R_W/1k ≈ 1.25–1.6`，**最小总增益仍有 `10 × (1.25–1.6) ≈ 12.5–16 V/V`（约 22–24 dB）**，而原板最小总增益只有约 1.3–1.6 倍（2–4 dB）！
       - **这就是 DM2NT 说“理论最高 20 dB”的字面来源——一级固定 ×10 放大器本身带来的 20 dB 额外增益**（也压低了后级 ADC/噪声的相对权重，物理收益见 §8.3）。而副作用同样清楚：**固件把电位器调到最小（码值=0）时，总增益也比原来最小值高出 20 dB——接收机对强信号（强短波台、近场信号、WFM 广播、VHF）的抗过载余量凭空少了 20 dB**，AGC/手动 IF 增益拧到底也降不下来。
     - **情况二：主板用了 2.6.2 原样的 `R254 = R266 = 100 Ω`**——此时二级 `G_2 = 1 + (R_tap + R_W)/100` 直接变成约 **`4.5…1000` 倍**（码值 26 附近 G_2 就已是 ~105），再乘上固定一级 ×10 → **总增益变成约 `45…10000` 倍（33–80 dB）**；默认 code 200 下总增益高达 **`10 × 785 ≈ 7850` 倍（约 78 dB）**！而原固件以为自己只给了一个中等偏上的 IF 增益（~38 dB），输出必定**顶死 ADC 满量程甚至自激/削波**。
     - **结论：若 AD8656 转接板贴在基于 2.6.2 的板上，“R254=100Ω 与 AD8656 转接板同时保留 + 固件不变”是明确冲突的。** 要上 AD8656 转接板且不改固件，必须把主板 `R254/R266` 换回 **`1 kΩ`**（焊掉 100R 换回 1K 两颗电阻，这属于改主板贴片，但不是改主板铜皮/PCB）；更规范的做法是转接板与物料单明确绑定“主板 R254/R266 = 1 kΩ”这个 BOM 状态。
5. **其它与增益/外围相关的限制**：
   - **AD8656 没有 `EN/CAL`（使能/校准）脚**（手册脚位只有 OUT A、−IN A、+IN A、V−、+IN B、−IN B、OUT B、V+ 共 8 脚），所以旧 pin 8（`INAMP_ENABLE`）在转接板上只能悬空或留测试焊盘，**AD8656 会一直上电工作**。我们核查了本仓冻结固件 `Source_F7`：`IN_AMP_ENABLE` 在 `src/hal.c:846` 初始化时被写为高电平（`//high is on`），**全代码没有任何其它地方再写这个引脚**——因此在**固件冻结（`Source_F7`）下，“无 EN 脚”没有影响**（原来收/发切换也不是靠它，而是靠 `TRX_SWITCH` 切 `U4/U18`）。若改用 DM2NT 0.16.19 固件，它是否在某些校准/保护状态下拉低 `INAMP_ENABLE` 我们手上没有源码，标 **待核**。
   - **电位器阻值容差对二级增益的影响**：`MAX5388` 端到端电阻容差为 **±25%**（读得手册），滑臂电阻 `R_W` 250–600 Ω，使二级低端的实际最小增益有 ±25% 级偏差（这一点原 MCP6N11 电路也有，并非转接板新增，但一级 ×10 后绝对增益误差同步放大 10 倍 V/V）。
   - **失调电压与漂移**：AD8656 的输入失调电压 `VOS` 为典型 50 µV、最大 **250 µV**（5 V 表；2.7 V 表规格同为最大 250 µV），最大漂移 `2.3 µV/°C`。一级 ×10 会把一级的失调放大 10 倍传到输出（如 250 µV×10 = 2.5 mV，再被二级放大），所以在高总增益（如 ~800 V/V）下，若两级失调同向叠加，直流偏移可达几十到一百多 mV（原 MCP6N11 失调校准前最大 0.5 mV 级、且支持 EN/CAL 自校准——MCP6N11-010 的 VOS 校准后最大 0.50 mV、GMIN=100 最大 0.35 mV）。按二级输出中心 `HALF_VCC ≈ 1.45 V`、线性摆幅 ±1.2 V 估算，直流偏置漂移几十 mV 通常还能接受，但需要在转接板设计时核算最坏 `VOS` 叠加，不可默认零漂移。

#### 8.2.6 AD8656 在当前电压下的噪声与输出摆幅

**（1）噪声：手册给的是运放自身电压噪声，不是整机输入等效噪声**

从 `AD8655/AD8656` Rev E 数据手册表 1（`VS=5.0 V` 表）与表 2（`VS=2.7 V` 表）读得（两组电压下噪声规格相同）：

| 参数 | 条件 | 规格值（读得） |
|---|---|---|
| 输入电压噪声密度 `en` | `f = 1 kHz` | **`4.0 nV/√Hz`** |
| 输入电压噪声密度 `en` | `f = 10 kHz` | **`2.7 nV/√Hz`** |
| 输入偏置电流 `IB` / 失调电流 `IOS` | 25°C | `IB` typ 1 pA（max 10 pA）、`IOS` typ 10 pA（CMOS 输入，电流噪声极小，电阻噪声主导） |
| 输入电容 | 差模 / 共模 | 9.3 pF / 16.7 pF |

- **原 MCP6N11-010 的 95 nV/√Hz 是什么**（MCP6N11 手册 DS25073A 表 1 读得，Michael `WISHLIST` 引用同一表）：`G_MIN = 10` 档在 `f = 10 kHz` 的 `eni = **95 nV/√Hz**`（同族 `-100` 档是 **35 nV/√Hz**；手册里 `eni` 对 1–10 档公式写为 `950/GMIN`）。注意 95 是**仪表放大器整体输入等效噪声**，已经包含了内部第一级跨导/电阻链折算到输入的噪声；而 AD8656 的 `en` 是**单颗运放的输入噪声**，搭成差分放大器后还要叠加外部电阻网络的约翰逊热噪声和折合误差！
- **电阻网络热噪声能把 ~4 nV/√Hz 推到多少（`算得`，`4kT` 在 290 K ≈ `1.60×10⁻²⁰ V²/(Hz·Ω)`，对应 100 Ω 电阻热噪 `1.29 nV/√Hz`、1 kΩ 电阻热噪 `4.07 nV/√Hz`）**：
  - **第一级 ×10 差分级（4 电阻网络）**：差分放大器中 `R1`（输入电阻）和 `R2`（反馈电阻 `10·R1`）的热噪声都会按权重折算到输入端（同相支路与反相支路噪声不相关功率相加）。若取 `R1 ≈ 100–200 Ω`、`RF1 ≈ 1k–2kΩ`：4 颗电阻折算到差分输入的总热噪声约 **1.5–3 nV/√Hz**；此时第一级总输入电压噪声 ≈ `sqrt(en_op² + en_R²)` ≈ `sqrt(4² + 2²) ≈ **4.5 nV/√Hz`**（若取 kΩ 级 `R1=1k`，电阻热噪项可达 ~4–5 nV/√Hz，第一级总噪声升到 **~6 nV/√Hz**）。另外还要加上上游混频器/开关源电阻热噪（见下）。
  - **第二级折合到整链输入**：二级自身噪声（运放 `en` + `R_F`/`R_G` 热噪）要除以一级增益 `×10` 后再加到输入端——例如二级等效噪声 10 nV/√Hz 除以 10 只贡献 **~1 nV/√Hz** 到整链输入，**这就是固定 ×10 前级对压噪的真实贡献**。
  - **源电阻热噪（上游阻抗）**：从网表看，`U255/U272` 的输入脚 `VIM/VIP`（pin 2/3）直接连到 `U4/U18`（`MAX4525` 模拟开关）的引脚（`U4.7`/`U4.3`、`U18.7`/`U18.3`），网线上没有外加串联电阻；`MAX4525` 导通电阻典型在几十欧姆量级（CMOS 开关，具体受电压影响），混频器侧节点（`L41_2/L41_5`、`L81_2/L81_5`）也没有大阻值并联电阻挂在网表上（连接混频器绕组与开关，源阻抗为低阻绕组级）。因此源电阻热噪对 ~5 nV/√Hz 的贡献不大（不是主要矛盾，主要矛盾是转接板自己的反馈/差分电阻阻值选取）。
  - **结论**：DM2NT 说的“噪声降到约 **5 nV/√Hz**”**在低阻精密电阻反馈网络下是一个合理可达的目标值**（尤其对应 1–10 kHz 段）；但如果二级直接沿用主板 `R254=1 kΩ`（其约翰逊热噪本身 ~4.1 nV/√Hz，因非反相/差分反馈接入位置不同在输入的折算权重不同，需按拓扑细算，但 kΩ 级电阻热噪不可忽略），或者第一级差分电阻取了 kΩ 级阻值，整链输入等效噪声做到 **5–8 nV/√Hz** 比卡死 5.0 更现实。即便如此，相对 95 nV/√Hz 仍有 **`20·log10(95/6.5) ≈ 23 dB` 量级的第一级自身噪声改善**——瓶颈已不在运放本身，而在系统其余部分（见 §8.3）。

**（2）输出摆幅：在 `+3V3` ≈ 2.90–3.01 V 下单电源摆幅足够覆盖 ADC 满量程**

先从网表确定 ADC 满量程电压（读得）：MCU `VDDA`（`U121.21`）接 `+3V3`，`VREF+`（`U121.20`）经 `R117 = 0R0` 直连 `+3V3` → **ADC 参考电压 `VREF+ = +3V3` ≈ 2.90–3.01 V**，ADC 输入允许摆幅就是 **`0` 到约 `2.95 V`**，信号中点在 **`HALF_VCC` ≈ 1.45–1.50 V**（后级直流偏置网络里 `R53`/`R64` 100K 等也都把偏置拉到 `HALF_VCC`，读得）。

对照 AD8656 数据手册输出规格（原厂只给了 `VS=5.0 V` 和 `VS=2.7 V` 两组精确表格，本板 `VS≈2.90–3.01 V` 离 `2.7 V` 最近，以下以 `2.7 V` 表为锚向上小幅推算，`算得`）：

| 规格项（手册原值） | 在 `VS = 2.7 V` 下的手册值（读得） | 推到本板 `VS ≈ 2.90–3.01 V`（`算得`） |
|---|---|---|
| 输出高电平 `V_OH`（负载 `I_L = 1 mA`，全温区） | typ **2.688 V**（距正轨差 12 mV），min **2.67 V**（距正轨 30 mV） | 距正轨约 **12–30 mV**（典型到全温下限量级）→ `V_OH ≈ 2.87–2.99 V` |
| 输出低电平 `V_OL`（负载 `I_L = 1 mA`，全温区） | typ **10 mV**，max **30 mV** | 距地约 **10–30 mV** → `V_OL ≈ 0.01–0.03 V` |
| 大信号电压增益 `A_V_O` 线性测试区（`R_L = 10 kΩ`） | `VO = 0.2 V to 2.5 V`（即 `0.2 V` 到 `VDD − 0.2 V`） | **`VO ≈ 0.2 V` 到 `VDD − 0.2 V`（约 `2.70–2.81 V`）**——这是保证 `A_V_O ≥ 98 dB（min）` 大开环增益的保守线性区间 |

- **围绕信号中点 `HALF_VCC ≈ 1.45–1.50 V` 看**：
  - 按**保证大开环增益的保守线性区**（`0.2 V` 到 `VDD−0.2 V`）：可用输出摆幅约为 **`2.5 V p-p`（中点上下各约 `±1.25 V` 峰值）**；
  - 按 **1 mA 负载的轨到轨极限**（`0.03 V` 到 `VDD−0.03 V`）：摆幅可达约 **`2.85–2.95 V p-p`（中点上下约 `±1.42 V` 峰值）**。
- **够不够用？绰绰有余**。ADC 满量程参考才 `~2.95 V`，中点在 `~1.48 V`，要让 ADC 不削波，运放输出只需提供约 **±1.3 V 峰值（2.6 Vpp）** 摆幅——落在 AD8656 的 `0.2…(VDD−0.2) V` 高增益线性区之内（轻载下还有额外裕量）。
- **负载条件注意**：`U255/U272` 的 `VOUT` 节点（也就是未来 AD8656 二级输出所接的旧 pin 6 `N6`）上挂着 **`C60`/`C49`（100 nF 串联电容）**去后级滤波网络。我们追了 `C49`/`C60` 的另一端：节点上接有 **`R50`/`R61 = 10 kΩ`**（串联进后级 `FAN4174` 驱动网络）以及 **`R53`/`R64 = 100 kΩ` 到 `HALF_VCC`**。也就是说 `VOUT` 驱动的不是纯 100 nF 对地电容，而是经 C49/C60 隔直后带 **kΩ 级（10 kΩ 串联级）负载电阻**的网络——在音频/基带频率（1 kHz 时 100 nF 容抗约 1.6 kΩ，远小于 10 kΩ 量级电阻）下，负载电流需求在几百 µA 到 1–2 mA 量级，**正好落在上面引用的 1 mA 级摆幅规格和 10 kΩ 线性区条件内，输出电流和摆幅都没有问题**。
- **带宽与稳定性**：AD8656 在 5 V 下 GBWP **28 MHz**、2.7 V 下 **27 MHz**（2.9–3.0 V 供电接近 27–28 MHz）；×10 固定级闭环带宽约 **2.7 MHz**（二级增益为 10–100 时闭环带宽也在几十到几百 kHz 以上）。而实际信号是零中频基带 I/Q（SSB 0.3–2.7 kHz、FM 到 ~15–20 kHz），**带宽富余上百倍**，而且信号后面还有主板原有的模拟抗混叠低通滤波（Michael 在 `WISHLIST` 实测原板模拟基带低通在 8 kHz 附近已开始衰减——提醒若以后想加宽 WFM/宽带带宽，瓶颈是主板上 C49/C60 与后端电阻网络，不是 AD8656 带宽不够）。运放输出到 `C60` 之间距离很短、负载呈阻性为主，注意按手册给每片 AD8656 就近放 100 nF + 10 µF 电源旁路电容即可。

---

### 8.3 问题 3：灵敏度“只掉约 10 dB”与“实测 −106 dBm 对理论 −130 dBm（差 24 dB）”核对

这三个数字（10 dB、24 dB，以及转接板的“15–20 dB”）**来自三个不同的问题、三种不同的基准和三种证据状态**。先把它们的原始出处摆清楚，再用统一的热噪底和噪声系数（NF）把它们放到同一把尺上，矛盾就消除了。

#### 8.3.1 原始出处的准确还原（读得 `WISHLIST.md` 原文）

上游作者 Michael 在 `MichaelRColton/PSDR@0967a7129` 的 `docs/WISHLIST.md` 里有一节 **`RECEIVE SENSITIVITY MEASURED, AND WHY IT IS DEAF (2026-11-10)`**（记录的是 **2026-11-10 他用自己的改装机实测**：LibreVNA 信号源经 40 dB 衰减器加到天线口，LSB 模式滤波器 `0.3–2.7 kHz`（约 **2.4 kHz 带宽**），指标为“噪声等效输入”（noise-equivalent input，即使输出信噪比为 1 时折算到天线口的信号电平））：

| 频率 (MHz) | Bypass（旁路 HMC1023） | 经 HMC1023 +20 dB，滤波器关（filter off） | 同左，auto corner 档 |
|---|---|---|---|
| 2.6 | −84 dBm | −107 dBm | −110 dBm |
| 7.1 | −86 dBm | −109 dBm | **−106 dBm** |
| 10.1 | −84 | −109 | **−106** |
| 14.2 | −87 | −106 | −105 |
| 24.9 | −86 | −105 | **−106** |
| 50.1 | −85 | −110 | **−106** |
| 其它（18.1/21.3/28.5/35/70 MHz 等） | −83…−88（典型 **−85**） | −105…−109 | −103…−109 |

原文紧接着的结论（原文句子）：
- **“The HMC1023's +20 dB improves sensitivity by about 22 dB, i.e. by its whole gain.”**（旁路约 −85 dBm，经 HMC1023 +20 dB 后约 −105…−110 dBm——上游 `README.md` 与 `PSDR-upstream-threads.md` 收录的也是这两个汇总值；**−106 dBm 是 auto corner 列里多个频点的实测代表值之一**。）
- **−130 dBm 的出处**：同文件下面 “What would improve it” 的**第 3 条设想（Next board revision）**原文：
  > *“a genuinely low-noise first baseband stage (1 to 3 nV/rtHz, e.g. a low-noise op-amp or in-amp, or a step-up transformer ahead of it) and/or an RF preamp ahead of the mixers. That is the route to -125 dBm and beyond; **the limit then is mixer loss plus a few dB, around -130 dBm in an SSB bandwidth**.”*
  即 **−130 dBm 不是实测值，而是作者设想的“换 1–3 nV/√Hz 超低噪基带第一级、并配合混频前升压变压器/RF 低噪前放（RF preamp ahead of the mixers）之后的系统理论极限”**——他明确说这个极限由 **“混频器损耗再加几 dB”（mixer loss plus a few dB）** 决定。
- **“约 10 dB”的对应出处**：同文件第 2 条设想（Pin-compatible swap，换 **MCP6N11-100** + `R254/R266` 改 100 Ω）原文：
  > *“fit MCP6N11-100 in place of the -010 (same package and pinout, 35 nV/rtHz...) and change R254/R266 from 1 k to 100 ohms... **Expected about 9 dB lower noise in that stage: roughly -94 dBm in bypass, and perhaps -115 dBm through the chip if nothing else gets in the way. Not tried.**”*
  作者给的预期就是 **“该级噪声低约 9 dB”**（换算成灵敏度也就是“MCP6N11 噪声过大造成的那部分额外损失约为 **9–10 dB** 量级”），并明确标注 **`Not tried`（未试过、未实测）**。DM2NT 网页写“灵敏度降低约 10 dB”正是这个量级（把约 9 dB 约成 10 dB），**不是拿当前整机与 −130 dBm 的 24 dB 理论差来说事**。

#### 8.3.2 用同一把热噪底标尺换算：三个灵敏度对应的系统噪声系数 NF（`算得`）

- SSB 测量带宽 `BW = 2.4 kHz` 下的热噪声功率（290 K，`-173.98 dBm/Hz`）：
  **`N_thermal = −173.98 + 10·log10(2400) = −140.17 dBm`**。
- 由 `MDS ≈ N_thermal + NF`（噪声等效输入定义）反推三种状态下的**等效系统噪声系数 NF**：

| 状态 | 噪声等效输入（dBm） | 隐含的系统 NF（`算得`） | 物理含义 |
|---|---|---|---|
| 2.6.1 旁路（MCP6N11-010，95 nV/√Hz） | 实测典型 **−85 dBm** | **`NF ≈ 55.2 dB`** | 前端无源插损（开关+滤波）与混频器变频损耗（约 7 dB）把后端噪声放大，再叠加 95 nV/√Hz 的基带放大器噪声——整机有效 NF 高达约 55 dB |
| 2.6.1 经 HMC1023 +20 dB（现状实测） | 实测 **−105…−110 dBm**（典型取 **−106…−109**） | **`NF ≈ 30.2–35.2 dB`**（−106 对应 **34.2 dB**，−109 对应 **31.2 dB**） | 在混频/基带之前加了约 +20 dB 的 HMC1023 增益，把后级基带噪声折算回输入端时除以约 10 倍电压（100 倍功率），所以整机灵敏度一下拉回来约 21–22 dB |
| 低噪前端设想目标 | 理论目标 **约 −130 dBm** | **`NF ≈ 10.2 dB`** | **`NF ≈ 10 dB` 正好就是“混频器变频损耗约 7 dB + 开关/滤波损耗约 2–3 dB”的无源插损噪声系数下限**（无源器件在热平衡下的 NF 等于其插损）。完全对应 Michael 那句 “mixer loss plus a few dB” |

- 现在看那 **24 dB 差额（−106 dBm 到 −130 dBm）** 是什么：**它是“系统 NF 34.2 dB”到“无源损耗下限 NF 10.2 dB”之间的差额（34.2 − 10.2 ≈ 24 dB）**。也就是说：
  - **当前 −106 dBm 并不是“MCP6N11 噪声只造成了 24 dB 里的一小部分”那么简单，但 24 dB 也不能全记在 MCP6N11 一颗芯片头上**——因为 −106 dBm 已经是**在 HMC1023 加过 +20 dB 增益之后**测到的数，MCP6N11 的噪声经过这 20 dB 前置放大压缩后，残留的贡献和 HMC1023 自身噪声/前端损耗混在一起（见下面的 Friis 分解）。
  - **为什么不能把 −106 与 −130 的 24 dB 直接当成“换 MCP6N11-100 能收回的 dB”**：换 MCP6N11-100 并没有把第一级做到 1–3 nV/√Hz（它只是从 95 降到 35 nV/√Hz），也没有在混频器前加 RF 低噪前放（−130 dBm 的达成条件里 Michael 写了 `and/or an RF preamp ahead of the mixers` 或升压变压器）。用 −106 减 −130 得到的 24 dB 是“**现状 HMC 路径到理想低噪收发前端的总天花板距离**”；而“约 10 dB”只是“**只把 MCP6N11-010 换成 MCP6N11-100 这一个动作预计能挪动的距离**”。一个是“总天花板还剩多高”，一个是“踩一个小台阶能升几厘米”，两者量纲都是 dB 但对象不同，**不存在矛盾**。

#### 8.3.3 用链式噪声模型（Friis 思路 + Michael 自己的电位器扫描数据）定量交叉验证

我们做两步独立验证（均为 `算得` 模型，输入参数全部来自手册或 Michael 的实测，不编数字）：

**第一步：用 Michael 的电位器扫描实验反推“后级固定底噪”占比**
- Michael 原文记录（`WISHLIST.md` 第 63 行）：`R_G = R254 = 1 kΩ`，`R_F` 为 100 kΩ 电位器，增益 `G = 1 + R_F/R_G`，范围约 1–101，默认电位器码 200 时增益约 79；**把电位器从 20 步进调到 255，测得信号增大 11 倍、噪声增大 2.4 倍（读表从 135 到 326，326/135 ≈ 2.41）**；并指出低增益时底噪来自 ADC（约半格计数 135），默认档往上升主要是 in-amp 自身输入噪声被放大。
- 把增益公式代入检验：`G(20) = 1 + 100×(20/255) = 8.84`，`G(200) = 79.43`，`G(255) = 101.00` → **`G(255)/G(20) = 11.42 倍`，与实测信号放大 11 倍几乎严丝合缝**（这同时再次证实了我们 §8.2.5 的电路识别和 100 kΩ 电位器规格完全正确）。
- 把输出端噪声写成两部分不相关功率之和：`N_out²(G) = G²·V_amp_in² + N_post²`（其中 `V_amp_in²` 为放大器输入端噪声功率——含前端无源损耗/源电阻噪声折算到放大器输入的部分，`N_post²` 为不随电位器增益变化的后级噪声：C49/C60 之后网络、FAN4174、ADC 与参考噪声）。用 `N(255)/N(20) = 2.4`（功率比 `2.4² = 5.76`）解一元方程：
  - 算得在 `G(255)=101` 时后级/放大器输入噪声功率比 `r_255 ≈ 0.20`；
  - 折算到默认 `G(200)=79.43` 档：`r_200 = r_255 × (G_255/G_200)² ≈ 0.325` → **在默认档总噪声功率中，与输入噪声成正比的部分约占 `1/(1+0.325) ≈ 75.5%`，不随电位器增益变化的后级固定底噪约占 `24.5%`**。

**第二步：分别预测三条路线在 Bypass 与 HMC(+20 dB) 下的灵敏度区间**
模型规则（透明列出）：
- 更换第一级放大器为更低噪声型号时，**随第一级输入电压噪声密度平方缩放的项**只乘 `(e_new/95)²`；后级固定底噪在输入端的等效贡献，**只有当前面插入了额外电压增益 `G_ex` 时才会按 `1/G_ex²` 缩小**：
  - 仅换 MCP6N11-100（`e_new = 35 nV/√Hz`）：在相同 IF 总增益设定下，没有新增前级增益（`G_ex = 1`），后级固定底噪不缩小；
  - AD8656 转接板（固定 ×10 一级 `G_ex = 10`，二级仍由电位器控制、固件把总增益保持在使用区间）：一级固定 ×10 位于 ADC/后级滤波之前，因此后级固定底噪在输入端的权重额外再除以 `10² = 100`（压低 20 dB 功率）。
- HMC(+20 dB) 路径以 Michael 实测基线 **`−109 dBm`（filter off）与 `−106 dBm`（auto corner）** 为锚，基带噪声项已被 HMC 前置增益压低、HMC 自身噪声与前端损耗作为固定项保留。

模型算得结果（**属于估算区间，非实测承诺**）：

| 方案 | Bypass 灵敏度（基线实测 −85 dBm） | 经 HMC1023 +20 dB 灵敏度（相对实测 −109 / −106） | 与作者/DM2NT 数字的对照 |
|---|---|---|---|
| **基线 MCP6N11-010**（校准锚点） | **−85 dBm** | **−109 / −106 dBm** | 与实测表一致 |
| **换 MCP6N11-100**（35 nV/√Hz，`G_ex=1`） | `算得` 约 **−89.6…−93.7 dBm**（改善 **~4.6–8.7 dB**，取决于后级固定底噪占比取值） | `算得` 约 **−114 dBm** 量级（相对 −106 改善 **~6–8 dB**；相对 −109 改善 ~4–6 dB） | Michael 简算按纯噪声缩放给出 **“约 9 dB、Bypass 约 −94、HMC 或许 −115”**（他自注 `Not tried`）；考虑 25% 后级底噪后收益落到 **~5–9 dB**。DM2NT 网页写 **“约 10 dB”** 就是这个量级（单级噪声 95→35 nV/√Hz 的理论比为 `20·log10(95/35)=8.68 dB` ≈ 9–10 dB） |
| **AD8656 转接板**（一级固定 ×10 `G_ex=10`，输入等效噪声 `e1` 取 5–8 nV/√Hz） | `算得` 约 **−106.8…−108.4 dBm**（在 Bypass 上改善 **~22–23 dB**，理论放大级比值 `95→5 nV` 本身为 25.6 dB） | 在 −106 dBm（auto corner）锚点下 `算得` 约 **−121 dBm 量级**（改善 **~15 dB**）；在更偏后级底噪受限的占比假设下改善落在 **~15–20 dB** 区间 | **正好解释 DM2NT 的“理论最高 20 dB、通常 15–20 dB”**：运放/第一级噪声比（95→5 nV/√Hz = 25.6 dB）是器件层指标；整机灵敏度提升受到 **~−125…−130 dBm 的无源混频/开关损耗地板**和后级/参考源残余噪声限制，收敛到 **~15–20 dB（最高约 20 dB）** 是很自然的工程估计 |

> 模型边界提醒（不夸大精度）：上述模型用 2–3 个噪声集总项拟合有限个实测点，只能用来解释**量级和各数字的口径来源**（为什么 9–10 dB 与 15–20 dB 与 24 dB 不冲突），不能当定量验收承诺。尤其是有几点实测中已暴露的不确定性：
> - **`WISHLIST.md` 后文的反转观察（第 89 行）**：Michael 在窄带 FM（146.4 MHz，LPF +20 dB）下实测发现 **把增益电位器从 10 拉到 255（增益变了 26 dB），噪声表读数只变 1–5 dB**，但信号却能跟着电位器正常缩放（−100 dBm 信号随增益上升）。他据此明确修正了早期结论：**“at least at this frequency and setting, the noise floor does not come from the in-amps”（至少在该频率和设置下，噪底不是来自这些 in-amp）**，怀疑在 in-amp **之后**的 ADC、`FAN4174` 驱动器、`ADC reference / half-supply bias`，并指出 **“swapping the in-amp alone would not [help]”（这种状态下只换 in-amp 不会改善灵敏度）**。
> - **第 107 行参考轨噪声实测**：他还实测到发射宽带噪声来自 DAC 参考轨（`+3V3` 模拟 3.3 V 轨）噪声，换到接收端 ADC 共用同一参考轨，同样可能限制接收底噪。
> - **外部天线下的大气/人为噪声**：Michael 在同一文件列出乡村安静站点的典型频段噪声（作者凭 ITU 曲线记忆给的约数）：80 m 约 **−95…−100 dBm**、40 m 约 **−105 dBm**、20 m 约 **−115 dBm**、10 m 约 −125 dBm、2 m 约 −135 dBm。这意味着 **在 80 m/40 m 接真天线时，外部噪声底已经高于或接近 −105 dBm，接收机本身再降 10–20 dB 内噪，你在喇叭里听到的弱信号改善可能远小于 MDS 数字**；24 dB 或 15–20 dB 的差异主要体现在 **50 Ω 假负载端接测 MDS、或高频频段/弱信号干净频段**。这也是为什么评估这三条 in-amp 路线时，必须规定统一的 **50 Ω 端接 + 2.4 kHz SSB 带宽 MDS 对比测试**，并记录频段、滤波档位（HMC bypass 还是 +20 dB）和电位器码值。

**一句话总结问题 3**：
- **“约 10 dB”** 说的是 **MCP6N11 这颗芯片的噪声这一项造成的额外损失/换 `-100` 大约能挽回的灵敏度**（器件噪声密度比 8.7 dB、作者估 9 dB、经验取整约 10 dB，未实测）；
- **“−106 dBm 对 −130 dBm 差 24 dB”** 说的是 **当前已经开了 HMC1023 +20 dB 增益的改装机实测灵敏度，距离“换超低噪前端/加混频前 RF 增益后”的理论热噪+混频损耗极限（NF≈10 dB）还有多少差距**；
- 两者基准不同（一个是 Bypass/局部改进量，一个是已加 HMC 增益后的整机到理想前端极限的总差），**并不互相否定**；而且无论哪条路线，后级 ADC/`+3V3` 参考源底噪都可能成为新的天花板。

---

### 8.4 问题 4：I2C2 无上拉、R167/R162、AMM-3742 与 2.6.2 文件一致性核对

#### 8.4.1 I2C2 不带上拉（内置上拉可）——与 2.6.2 文件完全一致，2.6.2 未修这项

- **2.6.2 原理图/PCB 网络实测（读得）**：
  - `I2C_SCL` 网络全部成员（只有 3 个引脚）：**`U121.46`（`PB10`，在 `STM32_Pinbelegung.csv` 第 46 行明确列为 `I2C2_SCL`）**、**`U241.12`（`Si5338A` 的 `SCL`）**、测试焊盘 **`SCL.1`**（`PAD_1MM`，位于 **Top `F.Cu`**，贴装坐标 `(46.965, 38.405) mm`）。
  - `I2C_SDA` 网络全部成员（只有 3 个引脚）：**`U121.47`（`PB11`，CSV 第 47 行列 `I2C2_SDA`）**、**`U241.19`（Si5338 `SDA`）**、测试焊盘 **`SDA.1`**（Top `F.Cu`，贴装坐标 `(48.971, 42.570) mm`）。
  - **上拉电阻数量 = 0**：扫描这两条网络连接的 R 类元件结果为**空**（既无连接到 `+3V3` 的上拉，也无连接到 `+3V3_CPU` 的上拉）。总线上挂的芯片也只有 **Si5338（`U241`）一颗**（外加 MCU 和测试盘）。所以 **“I2C2 不带上拉”在 2.6.2 里原样存在、没有修复**，与网页把它列在已知故障项里一致（也再次验证它没进结尾“已修 5 项”清单）。
- **供电/电平参考轨核对（读得）**：Si5338（`U241`）的供电脚 `VDD1`（pin 7）及 `VDDO0–VDDO3`/`VDD2`（pin 20/11/15/16/24）**全部接在 `+3V3_CPU`**（约 2.9–3.0 V），MCU `PB10/PB11` 也是数字域供电 → **若补外部上拉，上拉目标电源应当是 `+3V3_CPU`**（与 I2C 器件电源一致）。
- **固件侧核查（读得 `origin/next` `Source_F7/src/i2c.c`）**：
  - 本仓冻结固件的 I2C 初始化 `i2c.c:50–62` 明确设置 **`gpioInitStructure.Pull = GPIO_PULLUP` 与 `Alternate = GPIO_AF4_I2C2`**（开漏复用 `GPIO_MODE_AF_OD` + **STM32 内置上拉使能**）；`clearStuckBusyFlag()`（`i2c.c:71–117`）在总线恢复时也用 `GPIO_NOPULL` 开漏输出手动打 9 个时钟脉冲，随后第 108、115 行恢复为 **`GPIO_PULLUP` + `GPIO_AF4_I2C2`**。
  - 也就是说 **本仓固件在工程设计上本来就是靠“MCU 内置上拉”在跑这条 I2C2 总线**——DM2NT 说“内置上拉可”与本仓代码实现相互印证。
- **工程余量点评与 rev-B 可选改进（`算得` + 建议）**：
  - STM32F7 内置上拉电阻典型为几十 kΩ 量级（通常约 40 kΩ 标称级），总线电容按 PCB 走线加一颗 Si5338 输入电容（约 20–50 pF）估算，`RC ≈ 40kΩ × 40pF ≈ 1.6 µs`，上升到逻辑高门限时间可达 **1–2 µs** 量级——**这对严格 I2C 100 kHz（标准上升时间上限 1 µs）规范来说偏慢**，之所以平时“能用”，是因为 I2C 主机同步采样有时序容忍，而且代码里还有专门的 `clearStuckBusyFlag` 恢复机制。
  - **如果 rev-B 决定顺手把 I2C2 外部上拉补上（推荐作为可选项评审）**：在 **`SCL` / `SDA` 测试焊盘**就近各放一颗 **4.7 kΩ**（范围 2.2–4.7 kΩ 都合理）0603 上拉电阻到 **`+3V3_CPU`**，能把上升时间压到几百 ns 级、并提高抗干扰性，**完全不需要改固件**。
  - **影响圈检查（读得复算）**：`U241`、`SCL`、`SDA` 经 `revB_zone_closure.py` 复算**全部属于 129 影响圈成员**（`U241`、`SCL`、`SDA` 的 `in129` 均为 `True`）——所以新增这两颗上拉件属于圈内/局部电源连接调整，**不会动到圈外 262 件的位置或网络**（只会给 `I2C_SCL`、`I2C_SDA` 各多加一个上拉焊盘节点，属于可列白名单的网表增量）。不过它不在 §8 已敲定 D1–D10 清单里，若要进 rev-B 应像 `R167` 一样**在工单里显式加一条可选 WP 并更新网表白名单**，不要顺手无记录地加。

#### 8.4.2 R167 / R162 —— 文件、位置、参数与 Microchip 手册全部一致（结论已升级为手册级实证）

- **文件一致性（读得，三项全部吻合网页描述）**：

| 位号 | 2.6.2 原理图 Value / PCB Value / BOM Value | 封装 | 所在层与坐标（DM 坐标 mm） | 引脚网络（读得） |
|---|---|---|---|---|
| `R167` | 三者均为 **`10K`**（10 kΩ） | `0603`（`0603_BORDERLESS`），`dnp=no` | **Bottom（`B.Cu`）**，中心 `(31.788, 2.527)` | pin 1 接 `GND`，pin 2 接 **`U161.12`**（`PROG3`） |
| `R162` | 三者均为 **`1K`**（1 kΩ，未变） | `0603`（`0603_BORDERLESS`），`dnp=no` | **Bottom（`B.Cu`）**，中心 `(31.788, -0.267)` | pin 1 接 `GND`，pin 2 接 **`U161.13`**（`PROG1`） |

  - 邻近关系实测：`R167` 与 `R162` 中心间距仅 **`2.794 mm`**（紧挨着 ✓）；充电器 `U161`（`MCP73871`，20 脚 QFN 带散热焊盘）在底层，中心 `(36.360, 0.495)`——`R167` 距 `U161` 中心约 **`5.00 mm`**、`R162` 距 `U161` 中心约 **`4.63 mm`**，两颗电阻都在底部紧挨充电器左侧（X 差 4.57 mm）。网页写的 **“0603，底部靠近 U161 充电器，紧挨着它的 R162”** 与文件几何逐项吻合 ✓。
- **Microchip MCP73871 原厂手册 `DS20002090E` 逐项核实（读得手册原件，此前标“待核手册”现在闭环）**：
  - `PROG1`（pin 13）——Eq 4-1：`I_REG = 1000 V / R_PROG1`（R 以 kΩ 代入，I 单位为 mA）。`R162 = 1 kΩ` → **`I_REG` 标称 `1000 mA`（1 A）**；电特性表给出的范围是 **900 / 1000 / 1100 mA（min/typ/max，±10%）**。与网页“R162 充电电流保持 1 kΩ = 1 A”完全一致 ✓。
  - `PROG3`（pin 12）——Eq 4-2：`I_TERMINATION = 1000 V / R_PROG3`（R 以 kΩ 代入，I 单位为 mA），用于 AC 适配器与 USB 两种供电模式下的充电终止阈值。手册紧接着的原文：**“The recommended PROG3 resistor values are between 5 kΩ and 100 kΩ.”**
    - `R167 = 10 kΩ` → **`I_TERMINATION` 标称 `100 mA`**；电特性表（第 7 页 Automatic Charge Termination Set Point）给出 **min 75 mA / typ 100 mA / max 125 mA**（条件 `-5°C…+55°C`，`PROG3 = 10 kΩ`）。即**典型 100 mA，实际容差范围 75–125 mA（±25%）**——“充电在约 100 mA 结束”准确（补充 ±25% 容差后更严谨）✓。
    - **为什么原 `1 kΩ` 只能充到约 80–85%（物理机制吻合）**：`1 kΩ` 只有推荐下限 `5 kΩ` 的 **1/5**，严重超出推荐范围；按公式外推，它要求的终止电流阈值高达 `1000/1 ≈ **1000 mA（1 A）**`——这已经等于甚至接近恒流快充电流本身（1 A）！正常锂电充电是 CC（恒流 1 A）转 CV（恒压 4.2 V）后电流指数/双曲衰减，电流降到终止阈值（通常取快充电流的 ~5–10%，即 50–100 mA）才判充满。把阈值设到接近 1 A，意味着**刚进入 CV 恒压阶段、充电电流才从峰值往下稍微一降就撞到终止门限**，终止比较器（1 ms 滤波后锁存关断）就触发“充电完成”停机——此时电池只经历了恒流充入的大部分容量（约 80% 上下），后面的恒压补足段几乎没充就被切掉了。这与网页“电池只能充到约 80–85% → 改 10 kΩ（约 100 mA 终止）”的因果链条在电路原理上**完全自洽**。
    - 换 10 kΩ 后的截止电流 **75–125 mA** 对原装 `604561` 电池（仓库选型容量约 1500–1800 mAh）相当于约 **0.04–0.08 C** 截止率，正落在常规锂电推荐的 0.05–0.1 C 截止窗口内——**工程参数选得合理**。
  - **附带交叉验证 `PROG2` 与 USB 500 mA 的说法（读得）**：网表里 `U161.4`（`PROG2`）接 **`+3V3_CPU`（逻辑高）**，手册引脚说明（Table / Section 5.2）写 `PROG2` 为 `SEL = Low`（USB 输入源）时的 USB 输入电流上限选择：逻辑高对应 **500 mA**（表列 400/450/500 mA 档），逻辑低对应 100 mA。所以硬件把 USB 输入电流限制在 500 mA 档——与英文 PDF 手册里“PC USB port supplies at most 500 mA”的说法也完全对得上 ✓。
- **rev-B 归口建议（不变，与第一轮一致但证据更足）**：`R167 = 10 kΩ` 现在已经是**有原厂手册公式和容差背书的可靠设计修正**，值得保留；唯一剩下的不是技术问题而是**工单流程归属**——它在圈外 262 件里、不在 §8 D1–D10 里，所以进 rev-B 时请显式在工单加一行（如 WP4b“充电器 PROG3 截止电阻 1K→10K 修正”，注明依据 DS20002090E 和预期效果待实测验证），把圈外不变数从 262 调整为 261，而不是混在 2.6.2 里默认带进来。另注意 `Stueckliste.csv` 中 R167 已归入 10K 行，但阻值改动不影响 Gerber（已验证封装 0603 未动）。

#### 8.4.3 AMM-3742 麦克风 —— 电气/焊盘尺寸与顶声孔兼容，但 DM2NT 把引脚号写反了（有实际贴装陷阱）

这是本轮核对出的**一个必须重视的细节修正**。

1. **2.6.2 文件里写的是什么（读得）**：
   - 原理图 `U32`：`Value = AMM-3742-T-R`，`lib_id` 仍是 **`PSDR:SPU0410HR5H`**（沿用原 Knowles 符号），`Footprint = PSDR:MICROPHONE_MEMS_SPU0410HR5H-PB_ALT`，`dnp = no`。
   - PCB `U32`：`Value = AMM-3742-T-R`，`fpid = PSDR:MICROPHONE_MEMS_SPU0410HR5H-PB_ALT`；4 个圆形 SMD 焊盘均为 **Ø0.8 mm**，局部坐标 `(±0.85, ±1.23)`（即焊盘间距 **1.70 mm × 2.46 mm**）：
     - 局部 `(+0.85, -1.23)`（封装 **pad `1`**）→ 网络 **`+3V3`**；
     - 局部 `(+0.85, +1.23)`（封装 **pad `2`**）→ `GND`；
     - 局部 `(-0.85, +1.23)`（封装 **pad `3`**）→ `GND`；
     - 局部 `(-0.85, -1.23)`（封装 **pad `4`**）→ **`C33.1`**（音频输出隔直电容，100 nF）。
   - 也就是说：**2.6.2 的封装 pad 1 连 +3V3、pad 4 连音频输出**（这是按 Knowles 脚位编的封装 pad 号）。
2. **原厂手册里的脚号真相（读得两份原厂 PDF 对照图与表格）**：
   - **Knowles `SPU0410HR5H` 原厂手册**（第 5 页 Mechanical Specifications）：**Pin 1 = `VDD`、Pin 2 = `GROUND`、Pin 3 = `GROUND`、Pin 4 = `OUTPUT`**。它的引脚图（焊盘侧视图）里：左上焊盘标 `①`、右上标 `④`、左下标 `②`、右下标 `③` → **物理左上 = VDD、物理右上 = OUTPUT、底部两颗 = GND**。
   - **PUI `AMM-3742-T-R` 原厂手册**（官网 `AMM-3742-T-R.pdf` 第 6 页 `Dimensions` 与 Pin 表）：**Pin 1 = `Output`、Pin 2 = `GND`、Pin 3 = `GND`、Pin 4 = `VDD`**！它的 **Bottom View** 图里：左上黄焊盘印的数字是 **`4`**、右上印 **`1`**、左下印 `3`、右下印 `2` → **物理左上 = VDD（它的 pin 4）、物理右上 = Output（它的 pin 1）、底部两颗 = GND**！
   - **把两者摆成一张位置对照表，真相一目了然**：

| 同一物理焊盘位置（从器件底部焊盘侧看） | Knowles `SPU0410HR5H` 脚号与功能 | PUI `AMM-3742-T-R` 脚号与功能 | 2.6.2 `U32` 封装 pad 号与所连网络 |
|---|---|---|---|
| **左上焊盘**（与 VDD/OUT 同排、左位） | **pin 1 = VDD** | **pin 4 = VDD** | **封装 pad `1` → `+3V3`** |
| **右上焊盘**（与 VDD 同排、右位） | **pin 4 = OUTPUT** | **pin 1 = Output** | **封装 pad `4` → `C33` 音频输出** |
| **左下焊盘** | pin 2 = GND | pin 3 = GND | 封装 pad `3` 或 `2` → `GND`（两 GND 对称） |
| **右下焊盘** | pin 3 = GND | pin 2 = GND | 另一 GND pad → `GND` |

   - **结论**：
     - **物理位置上是 pin-to-pin（drop-in）兼容的**：只要把 AMM 按与 Knowles **相同的物理朝向**贴上去（看两颗芯片的 Bottom View，VDD 都在左上、Output 都在右上、GND 都在下一排），那么 AMM 的 VDD 就落在板的 `+3V3` 焊盘上、AMM 的 Output 就落在 `C33` 输出焊盘上、GND 落在 GND 焊盘上——**不会把电源和信号接错**。
     - **但“脚号”并不相同**：两家厂商给这四个物理焊盘编脚号时起点差了一个角（Knowles 从左上开始编 1→2→3→4，PUI 从右上开始编 1→2→3→4）。**DM2NT 网页/`LIESMICH` 写的“Pin 1 VDD、Pin 4 Ausgang”对 AMM 这颗器件本身的 datasheet pin 号来说是写错了**——他说的是**板子封装上的 pad 号（pad 1 接 VDD、pad 4 接输出）**，误把它当成了 PUI 器件的 pin 号。
3. **这会造成什么实际风险（为什么不是文字小事）**：
   - **手工焊接陷阱**：如果焊接师傅看着 `AMM-3742-T-R` 原厂手册上的 pin 1（Output，通常也是芯片 pin-1 标记角），按常规“器件 pin 1 对准板子丝印 pin 1 / pad 1”去摆芯片（或者相信 DM2NT 说的“Pin 1 VDD”直接把标 1 的脚放到 `+3V3`），就会把 **AMM 的 Output（pin 1）焊到 `+3V3`、把 VDD（pin 4）焊到音频输出 `C33`**——麦克风 VDD 悬空不供电、输出脚被 3 V 电平直接顶死，**轻则无声、重则损坏麦克风输出级或拉坏前级偏置**。若摆错 90° 旋转方向，还可能把芯片的 **GND 脚摆到 `+3V3` 焊盘上**，造成电源对地短路。
   - **SMT 贴片机（CPL 坐标文件）陷阱**：KiCad 导出的贴装坐标/旋转文件默认规则是“**封装 pad 1 对应器件 pin 1（含器件 pin-1 倒角/标记方向）**”。2.6.2 工程只把 `Value` 改成了 `AMM-3742-T-R`、符号和封装 pad 号都没改，丝印 pin-1 标记也还是 Knowles 的位置——**如果直接把这份工程的贴装文件发给贴片厂贴 `AMM-3742-T-R`，贴片机有很大概率按 Knowles 的 pin-1 角度放 PUI 芯片，导致 VDD/OUT/GND 错位**（因为 PUI 的 pin 1 印标位置与 Knowles 的 pin 1 位置不在同一个角上，这正是两家 datasheet 脚号起点差一个角的含义）。因此“手工按 Bottom View 图能对上”**不等于**“拿去贴片不会错”。
4. **正确的工程处理办法（二选一）**：
   - **方案 a（rev-B 主线推荐）**：按 §7.2 / §8.5 主线建议，rev-B 本版**不动麦克风**，`U32` Value 退回 **`SPU0410HR5H`**、保持原 Knowles 封装和脚号不变（规避脚号争议，也符合 §8.6 不动麦克风范围）。
   - **方案 b（若确定采购 AMM-3742-T-R 作为替代件）**：在 KiCad 里做一次干净的脚号对齐（只改 pad 编号和符号引脚映射，不改铜皮位置）：
     1. 复制封装 `MICROPHONE_MEMS_SPU0410HR5H-PB_ALT` 为新封装（例如 `MICROPHONE_MEMS_AMM-3742-T-R`），**保持 4 个铜盘的位置和尺寸（Ø0.8 mm @ 1.70×2.46 mm）完全不动**，但把 **`+3V3` 所在物理位置的焊盘编号改为 `"4"`**（接 PUI pin 4 = VDD）、把 **`C33` 输出所在物理位置的焊盘编号改为 `"1"`**（接 PUI pin 1 = Output），两个 GND 位置按 Bottom View 编为 `"3"`（与 PUI pin 3 同位）和 `"2"`（与 PUI pin 2 同位）；
     2. 新建符号 `AMM-3742-T-R`（引脚 **4 = VDD、1 = Output、2 = GND、3 = GND**，按 PUI 原厂脚号），原理图上把 `VDD(pin 4)` 接 `+3V3`、`Output(pin 1)` 接原 `C33` 输出网络、GND 接地；
     3. 丝印 pin-1 圆点/标记改放到 **PUI 真正的 pin 1（物理右上）** 位置。
     - 这样改完之后：**符号引脚号 = 封装 pad 号 = PUI 原厂器件脚号 = 贴片机 CPL pin-1 方向**，四者完全统一，Update PCB from Schematic 后焊盘坐标不动（已连的 `+3V3` 与 `C33` 铜线依然焊在原物理焊盘上，因为改的是 pad 编号而不是位置；施工时仍在 KiCad 里跑一次“更新 PCB”预览确认无铜皮拉扯），手焊和机器贴都不会再贴反。
     - （也可以在新建符号时反过来保持原封装 pad 号、但把 symbol 里的 `pin 4` 定义为 VDD、`pin 1` 定义为 OUT 再接对网络——**注意那样只改了原理图网络到封装 pad 的映射，封装丝印 pin-1 点和 CPL 默认“器件 pin1 对 pad1”的物理假设依然是错的，所以不推荐；推荐上面“重编封装 pad 号 + 重画丝印 pin1 点”的方案 a/b-1 做法**。）

5. **电气与机械规格本身是否胜任替代（核对两份原厂参数表）**：
   - **焊盘与尺寸**：两者官方推荐焊盘都是 **4 × Ø0.80 mm，间距 1.70 × 2.46 mm**（已核对 PUI 第 7 页与 Knowles 第 5 页图形标注），封装尺寸均为 **`3.76 × 2.95 × 1.10 mm`**（PUI 第 6 页尺寸表 Height `1.1 mm`），**都是顶声孔（Top port，声孔 Ø0.50 mm 在封装顶部）**，高度一致（板子上方空间无新增干涉）。
   - **供电电压**：AMM 工作电压 **1.5–3.6 V**（最大绝对额定 4 V），SPU0410 也是 **1.5–3.6 V**；板上 `U32` pin 供的是 **`+3V3`（实际约 2.90–3.01 V）**——**完全在 AMM 工作范围内**，且高于 1.5 V 额定工作点很多，无需改偏置电路（原板 VDD 直接由 `+3V3` 供电，无外部偏置电阻）。注意在 `VDD > 3 VDC` 时 PUI 规定工作温度范围为 `-40 ~ +70 °C`（低于 3 V 时为 +100 °C）——本板 `+3V3` 若按 383K 算是 2.898 V（<3 V），按 402K 算是 3.012 V（>3 V），一般室内手持机内温远低于 70 °C，不构成问题但可作为冷知识记录。
   - **声学/电学参数对比表（原厂数据，读得）**：

| 参数 | Knowles `SPU0410HR5H`（原） | PUI `AMM-3742-T-R`（新） | 对比评价 |
|---|---|---|---|
| 灵敏度（94 dB SPL @ 1 kHz） | **−42 dBV/Pa**（−43…−41） | **−42 dB（0 dB=1V/Pa，±1 dB）** | **灵敏度一致**，对原增益/AGC 链路增益影响小 |
| 信噪比 SNR（94 dB，A 计权） | **59 dB(A)** | **58 dB** | 低 1 dB（麦克风本底噪声略高一点），语音应用几乎无感 |
| 供电电流 | typ **120 µA**（max 160 µA） | **90 µA @ 2 V；200 µA @ 3.6 V**（PUI 官网非 WP 参数表） | 同量级（µA 级），直供 `+3V3` 无压力 |
| 输出阻抗 @1 kHz | ≤400 Ω（typ 输出阻抗表） | **300 Ω** | 同级，隔直电容 `C33 = 100 nF` 下的高通拐角足够低 |
| 声学过载点 AOP（10% THD） | **122 dB SPL**（typ；min 120） | **125 dB SPL** | AMM 略好 |
| PSR（电源抑制比） | 按手册曲线（高 RF 免疫设计） | **−90 dB**（非 WP 表） | 同级 |
| 频响细节 | 标准平坦音频响应 | PUI 宣传页提及该型号 **100 Hz 以下有下凹**（为降低风噪/路噪调校） | SSB 语音主用 300 Hz–2.7 kHz 几乎不受影响；对要求极低频平直拾音的场景略有差别 |
   - 总结：**作为纯电气/声学替代件，AMM-3742-T-R 本身选得不错**（灵敏度、供电、阻抗、尺寸、声孔方向、焊盘尺寸都对得上）；唯一必须修正的是**贴装编号/旋转定义**，不能沿用 DM2NT 那句字面错误的“Pin 1 VDD”。

---

### 8.5 问题 5：rev-B 的 in-amp 路线选择与“独立 TX/RX 路径”对 D6 / U30 的影响

#### 8.5.1 rev-B 的 in-amp 走哪条路：三条路线系统对比与正式推荐

先把候选三条路摆在一起，按 rev-B 的硬约束（§0.1 不改固件、D9 控制真值表复刻、§8 局部改版与 129/262 影响圈纪律、G1–G3 门控、效果必须有实测支撑）逐项对比：

| 维度 | 路线 A：退回 / 保持 2.6.1 基线（`MCP6N11-010` + `R254/R266=1K`） | 路线 B：`MCP6N11-100E/SN` + `R254/R266=100R`（2.6.2 方案） | 路线 C：`AD8656` 转接板（×10 固定一级 + 电位器二级） |
|---|---|---|---|
| 电路改动量 | 最小（基带不动；复用 2.6.2 已做好的 VDDBG 铜皮启用 HMC1023） | pin 对 pin 同封装替换两颗 IC + 两颗 0603 电阻换值 | 换装外部转接子板，拆两颗 SOIC IC；子板带 2× AD8656 与精密电阻/去耦网络 |
| **固件冻结兼容性（§0.1 / D9）** | **完全兼容，不用改一行固件** | **不兼容**：必须改固件加 `-100` 档并把电位器码下限钳高（否则按旧码给出 ~10× 增益过载） | **基本兼容**（前提是主板 `R254/R266` 保持/恢复 `1 kΩ`，电位器码到二级增益 `G_2` 的公式不变）；代价是**整机最小增益整体抬高约 20 dB** |
| 增益范围与线性/抗过载 | 原设计（约 1–101 V/V 可调，覆盖低增益与高增益；VDMH 0.27 V） | **低增益档缺失**：`G_MIN=100` 要求闭环 `G ≥ 100`，加 100 Ω 后稳定区间只有约 **100–1000 V/V**（40–60 dB），原来 1–100 的低增益区没了；`VDMH` 差分线性电压上限从 0.27 V **缩到 0.027 V**（10 倍变小，大信号更容易过载/失真） | 最小总增益被固定 ×10 抬到约 **12–16 倍**（原最小约 1.3–1.6），强信号下电位器拧到底也降不到 ×1；一级固定 ×10 自身的输入过载阈值也较低（约百 mV 峰值差分输入量级，需实测压缩点）。灵活增益调节范围收窄 |
| 噪声与理论灵敏度收益（模型估算，非实测） | 自身不改善基带噪声，但 **VDDBG 修好后启用 HMC1023 +20 dB 是作者唯一实测验证过的路径**（−85 → 实测 −105…−110 dBm，改善约 21–22 dB） | 运放噪声 95→35 nV/√Hz（比值为 8.7 dB），作者估整机改善约 9 dB（原文明写 **`Not tried` 未实测**；计入后级底噪模型约 **5–9 dB** 区间），估算可到 Bypass ~−90…−94、HMC+20 ~−114/−115 | 一级 5 nV/√Hz 量级 + 固定 ×10 压低后级底噪：估算整机提升空间 **~15–20 dB**（“理论最高 20 dB”指固定 ×10 的 20 dB 增益），潜力高于 B，但**完全未经实测**，且受 ADC/`+3V3` 参考源残余底噪和前端无源损耗封顶 |
| 实现可行性与机械风险 | 无新增机械风险 | 无机械风险，电气风险是增益/线性档变窄 | **原样“16.5×26.5 mm 平焊两颗 SOIC”在几何上被 U260/U253 及中间阻容挡住（§8.2.2）**——必须改分体小板、开槽板或架高；`+3V3` 参考轨多耗 ~13 mA 需本地滤波 |
| 证据等级 | 实测基线 + 作者 HMC 实测记录 | 手册指标齐，但**整机效果未实测**，DM2NT 整版也未打板 | 运放指标有手册，**子板设计与整机效果均未打样未实测**，且网页方案描述未考虑中间 U260 |

**正式结论（明确给一个走法，不模棱两可）**：

1. **当前 rev-B 主线（遵守 §0.1 固件冻结与 §8 局部改版）——选 路线 A：in-amp 保持 / 退回 2.6.1 基线（`MCP6N11-010` + `R254/R266 = 1 kΩ`）。**
   - **理由**：
     - B（MCP6N11-100）在物理封装上能贴，但它的“可用前提”就是固件知道 `-100` 并把增益码卡在 G≥100 区；硬塞到冻结固件里不仅灵敏度收益预期只有约 5–9 dB（远小于 HMC +20 dB 已实测的 ~21 dB），还会让常规码值下的 IF 增益失控放大（约 10 倍）并永久失去低增益档和 10 倍输入过载余量。**投入（破固件冻结 + 损动态范围）远大于收益。**
     - C（AD8656 原样跨贴板）在本轮几何复核中已被证明**平焊物理干涉**，且挂在未实测状态上；把一块连物理固定都没验证过的手工小板绑进 rev-B 的投板验收，违背 §8.5 可判定验收与 G3/实测先行的原则。
     - rev-B 主板最实在的接收灵敏度改善来自**把 VDDBG 供电修复（已在 2.6.2 里做好铜皮）与 HMC1023 +20 dB 路径打通**——这是 Michael 实测提升约 21–22 dB 的路子。同时提醒：**开启 HMC1023 +20 dB 的实测收益要过台架 A/B**，因为 `LPF_5V` 来自开关升压 `+5V_BOOST`（ADP1613）经 `Q208`（Michael 在 `NEXT-REV-IDEAS.md` 专门点名开关电源噪声经 `LPF_5V` 串入 HMC1023 的问题），所以我们只把“VDDBG 已按设计供上电”作为硬件事实交付，具体灵敏度提升数字留给台架在 50 Ω 假负载下复测（呼应 §8.3 的测量口径纪律）。
2. **路线 B（MCP6N11-100）什么时候才值得用**：
   - 仅当项目管理层**明确决定为接收基带改动解冻固件**（例如移植/对齐 DM2NT 固件的 `-100` 支持，或在本仓固件里增加 in-amp 类型配置并把电位器码范围限制在安全区）时，作为**独立的接收灵敏度专项实验**上台架 A/B——不进本轮冻结版 rev-B。
   - 届时有一个**手册级细节比 DM2NT/Michael 的 `code 26` 更严，写固件前必须知道（`算得`）**：
     - 他们建议“电位器码保持在 **26** 以上”是按标称 100 kΩ 算的（code 26 标称 `G ≈ 103–108`）。
     - 但 **`MAX5388` 端到端电阻容差是 ±25%**（手册 `∆RHL = -25%…+25%`），滑臂电阻 `R_W` 在 3 V 电源下为 **250–600 Ω**。当某颗电位器实际阻值偏低 25%（75 kΩ）且 `R_W` 偏低（250 Ω）时，在 `code = 26` 下 `R_F ≈ (26/255)×75k + 0.25k ≈ 7.9 kΩ`，配 `R_G = 100 Ω` 算得 **`G ≈ 1 + 79 ≈ 80 V/V < G_MIN(100)`**——落进增益保证区之外！
     - 若要在 −25% 阻值下限、最小 `R_W` 和 `R_G` 1% 容差下仍保证 `G ≥ 100`，算得所需码值约为 **`code ≥ 33`**；工程上留余量建议**固件把 `-100` 档电位器码下限设在 `code ≥ 35`**（此时即使 −25% 阻值，标称增益仍约 `1 + (35/255×75k + 0.25k)/100 ≈ **105**`）。这一行可以直接给以后写固件的人引用。
     - 同时固件 UI 要提示该档低增益受限（不能低于 G≈100，强信号/WFM 需配合 HMC1023 增益旁路或前置衰减），不可只把芯片换了就算完事。
3. **路线 C（AD8656 转接板）怎么定位最合适**：
   - **不作为本轮 rev-B 默认路线，但作为“下一阶段基带降噪预研”它是三条里最有架构潜力的一条**——原因是它用固定 ×10 一级同时对付了“运放噪声”和“Michael 电位器扫描里那 ~25%（在部分频段/模式下甚至更大）不随电位器变、来自 ADC/参考源的固定底噪”，而且不需要固件提供 `-100` 菜单。
   - 若团队愿意投一块实验子板验证，**必须按我们核实出的工程前提修正后再做，别按网页字面直接平焊**：
     - **机械**：改为**两块各自只贴一颗 SOIC-8 的窄体小转接板**（紧贴 6.95×4.41 mm 焊盘外框、往左侧空旷方向伸焊接/走线耳，避开 0.97 mm 外的 C256/C257 与 R266），或定制开槽/开窗避开 `U260`/`U253` 的异形板，或架高 ~3–5 mm 引线连接（先过外壳 3D 净高确认）；**禁止不带开窗的一块 16.5×26.5 平板直接压上去**。
     - **BOM 前提**：**主板 `R254`/`R266` 必须是 `1 kΩ`**（2.6.2 底版要先拆下 100R 换回 1K，2.6.1 板则原生就是 1K），否则二级增益直接爆掉（见 §8.2.5）。
     - **电阻与参考设计**：一级 ×10 差分网络用 **0.05%–0.1% 精密配对电阻**保证 CMRR（普通 1% 电阻做差分放大器 CMRR 只有约 40–50 dB，比原 MCP6N11 的 81–115 dB 差一截，会把混频器共模本振泄漏放大进来）；反馈电阻取低阻值（百欧级优先，同时权衡一级输入阻抗匹配）以把整链噪声压到 ~5 nV/√Hz；每片 AD8656 本地做 `V+` 滤波去耦，避免 15 mA 电流波动污染共享的 ADC 参考 `+3V3`。
     - **验收**：在 **50 Ω 端接 + 同一台信号源/衰减链 + 2.4 kHz SSB 带宽**下，与 2.6.1 原版、MCP6N11-100（若做）同机 A/B 测 MDS，并测强信号压缩点（因为最小总增益抬了 20 dB）和开关机瞬态（MAX5388 上电自动回中点码 128 → 转接板上电默认总增益高达 `10 × (1 + 50k/1k) ≈ **510 倍**`，若固件上电后几秒才写电位器，开机会有一声明显冲击/过载，实验时要量上电时序）。只有实测收益扎实且动态范围可接受，才考虑在下一版 PCB（rev-C）里把它原生画进板子，而不是长期靠转接板叠焊。

#### 8.5.2 DM2NT“正在考虑独立的发射和接收路径”对 D6 和 U30 有什么影响

先把**本机真实的收发链路拓扑**摆出来（全部读得自 2.6.2 / 2.6.1 网表，本轮逐脚追踪核实）——这样才能说清“独立 TX/RX 路径”到底独立掉了什么：

- **基带 I/Q 侧（已经半独立，靠 `TRX_SWITCH` 切换）**：
  - 发射：MCU DAC → `DAC_MUX`（`U86` MAX4525）→ TX 驱动/抗混叠滤波（产生 `TX-I_FILTERED`、`TX-Q_FILTERED`）→ **`U260`/`U253`（`AD8131` 差分驱动器）** → `TX-I_DRIVER_N`/`TX-Q_DRIVER_N` → **`U4`/`U18`（`MAX4525` 开关，控制脚为 `TRX_SWITCH`）** → 送往混频器 `L41`/`L81`。
  - 接收：混频器 `L41`/`L81` → `U4`/`U18` 的另一档（受 `TRX_SWITCH` 控制，引脚接 `RX-I/Q_INAMP_P/N`）→ **`U255`/`U272`（MCP6N11 in-amp）** → `C49/C60` → 抗混叠滤波 → `FAN4174`（`U47/U58/U216/U227`）→ MCU ADC（`RX-I_FILTERED` / `RX-Q_FILTERED`）。
  - 所以 **`TRX_SWITCH`（MCU `PC3`，`U121.18`）已经把混频器基带端在“TX 驱动”和“RX 低噪放”之间倒换**（这也是发射时 RX in-amp 可以退出信号路的原因）。
- **混频与射频链路（收发严重共用）**：
  - **混频器与巴伦共用**：上变频（TX）和下变频（RX）共用一对二极管环形混频器 `L41`/`L81`（`ADE-2ASK`），混频器射频侧经巴伦 **`L82`**（接 `L41.3`、`L81.4`，另一边 `L82.4/6` 经电容到 `FILTER_IF` → **`U211` mux**）与 **`L39`**（`L39.1/3` 接 `FILTER_RF` → **`U298` mux**，`L39.6` 经 `C35` 接 **`U30.4`**）连到射频开关/滤波网络。
  - **HMC1023 与滤波槽是双向复用的**：`U211`（IF 侧）与 `U298`（RF 侧）两片双 4 选 1 mux（受 `FILTER_S0/S1` 控制）把信号在“HMC1023（`U287`）滤波/增益路径”、“交叉旁路（ch B3）”和“外部滤波插槽（`E_FILT_IF_P/N`、`E_FILT_RF_P/N` 四个单针焊盘——每个焊盘只挂一个 mux 引脚和测试针）”之间切换。TX 低功率时也可以反向穿 HMC1023 利用它的滤波器（这就是 **D5** 说的“低功率 TX 走 HMC1023 TX 方向 mux ch3”）。
  - **射频天线开关矩阵 `U16 / U24 / U30` 与 U304 回路共用**：从 `U30.4`（接 `L39.6` 混频巴伦）出发，经 `U30 ↔ U24 ↔ U16` 三片交叉 DPDT 组合，在“天线口 `ANT/VNA-IN`（U16.10 经 C303）”、“U304 放大器输入 `RF_AMP_IN`（U16.12 经 C13）/输出 `RF_AMP_OUT`（U16.4 经 C305）”、“阻抗桥 `IMP_BRIDGE_IN/OUT`（U24 的 C20/C26）”以及“VNA 参考口 `RF_REF` / `VNA-OUT`（U30.12 经 C306）”之间切换路由。高功率 TX 用 U304 时，TX 射频要送到 U16 的 `RF_AMP_IN` 侧进 U304、从 `RF_AMP_OUT` 回到 U16，再经 U16 切到天线口 `ANT/VNA-IN`。

DM2NT 设想的 **“独立的发射和接收路径（independent TX and RX paths）”**，意味着打破上面这种“混频器、巴伦、HMC1023/mux、U16/U24/U30 射频矩阵全部收发共用、靠开关切来切去”的结构，改成两条各自专用的信号链（例如：独立 RX 链“天线预选滤波 → 低噪 RF 前放 → RX 混频/下变频 → 低噪基带 → ADC”，独立 TX 链“DAC/调制 → TX 上变频/驱动 → 功率放大/增益级 → 按波段 TX 滤波 → 天线端收发隔离/末级切换”）。基于这个结构变化，对 **D6** 和 **U30** 的影响分析如下：

**（1）对 D6（高功率 TX 按波段强制滤波与 D6a/D6b 路线选择）的影响——方向上有利，能把 D6 从 G3 上“解耦”，但成本是变成大改版**

- **有利影响一：D6a 与 D6b 的优先级会发生反转，独立 TX 更倾向直接选 D6b（专用按波段 LPF 组）**：
  - 在现有收发共用拓扑里，D6 优先推 **D6a（TX 与 6 段 RX BPF 共用同一组带通滤波器组）** 是因为板上空间紧张、滤波器少放一套是一套；但代价是**双向共用必须加复杂的收发路由开关**，而且把 **TX 谐波滤波（D6 强制项）绑死在 G3（6 段 LC 子板与 HMC1023 对比、证明 RX 带通收益的门）上**——D10 原文专门写“6 段 BPF 的 RX 收益只在 G3 通过时采用，但 TX 谐波滤波不依赖 G3（D6 强制）”，其实 D6a 一旦采用共用组，TX 滤波实现又绕不开 G3 子板设计，这是现有方案内部的张力。
  - 一旦 **TX 路径独立**，TX 链末端可以**单向、专设一套按波段低通滤波器组（直接走 D6b：0–4 / 4–8 / 8–15 / 15–30 / 30–60 MHz 五段 7 阶 Chebyshev LPF）**，放在 PA/U304 之后、靠近天线输出口的位置。TX 滤波器只需为发射谐波指标和功率承受能力设计，**不再需要兼顾 RX 预选带宽/插损，也不再需要依赖 G3 子板来定义滤波器组拓扑**——**D6 的强制 TX 谐波滤波可以完全独立于 G3 推进**。HMC1023 也可以从“发射还要反向借用”里解放出来，专职 RX 低通预选（VDDBG 已修正好供电）。
- **有利影响二：高功率 TX 不再倒穿 U16 开关矩阵，功率承受与谐波指标更容易达标**：
  - 当前 D6 高功率 TX 输出要穿过 U16（拟换的 ZDH5438）的开关通道再到天线，开关插损和 P1dB/功率承受会直接吃掉输出功率、增加谐波失真，且滤波组插在 `C305` 与 `U16` 之间挤在 8×8 mm U304 区与开关区走廊。
  - 独立 TX 路径把滤波器直接放在功率输出级和天线输出端之间（路径最短，或在末级天线选择开关之前专设 TX 滤波），**D6 “每波段 3 次谐波 ≤−40 dBc”和“TX 大功率下滤波组无饱和”的达成条件比在共用链里好做得多**。
- **D6 不能被省掉的内核要求（独立路径 ≠ 不用滤波）**：
  - 独立 TX 链本身如果仍是宽带上变频直接输出，D6 强调过的物理事实依然成立：**固定宽带 LPF 压不住 7 MHz 信号的 21 MHz 三次谐波（21 MHz 还在滤波器通带内）**——所以**“按波段切换滤波”依然是强制项**，且每段滤波电感/电容的**电流额定值、Q 值和饱和磁通**必须按高功率 TX 的实际功率电平（若未来往更大功率走，比如数瓦级 PA）重新核算，不能照抄小信号 LPF 的元件参数。D5（低功率走 HMC1023、高功率走 U304+滤波）的两档分工在独立 TX 链里也可重新整合成一条连续的、带按波段 LPF 的 TX 输出链。
- **代价（与 rev-B 当前定位冲突）**：
  - **不再属于 rev-B §8 的“局部改版”**：独立 TX/RX 需要新增独立的 TX 变频/滤波/末级路由或独立的 RX 变频/预选链，射频部分器件数会明显增多（混频器、巴伦、滤波器 L/C 组、供电分配、开关控制都要重画），板上空间肯定要超出原局部范围、甚至要扩板/改板框——**§2 的“129 影响圈 / 圈外 262 件不变”判据和 §8.4 的局部坐标改动框架将整体失效**。
  - **供电预算冲突会放大**：手册实测已指出 LPF（滤波器供电 `LPF_5V`）单独开启就要约 560 mA（USB 500 mA 扛不住）；独立 TX/RX 若各自配滤波/前放电源且没做好电源域隔离或供电使能管理，板载电源和电池负担更重。
  - **结论**：DM2NT 自己也把“独立 TX/RX 路径”和“为停产射频件做更大规模重新设计”**并列放在未来构想里**，没有放进 2.6.2。这与我们的判断一致——**它应该作为 rev-C / 新硬件项目的架构方向立项评估，不应塞进当前 rev-B §8 工单执行**。但在做 rev-C 规划时，**“独立 TX 链配专用按波段 LPF 组（D6b 思路）+ 独立 RX 链前置低噪预选/LNA（同时解决基带灵敏度和混频前增益缺失）”在架构上确实比现在这套全共用开关矩阵干净得多**，值得作为下一轮路线图的优先候选架构。

**（2）对 U30（以及 U16/U24 三片开关与 WP2 ZDH5438 方案）的影响**

先看 U30 在当前网表里的确切位置（读得，§4.2 已逐脚列出）：
- 4 个 RF 脚中已接 3 个：**pin 4** 经 `C35` 接混频器巴伦 **`L39.6`**（混频链射频节点）；**pin 12** 经 `C306` 接 **`RF_REF`（同时连 `VNA-OUT.1` 和 `REF.1`）**（VNA 参考输出臂）；**pin 10** 经 `C27` 级联到 **`U24.6`**（去 U24 阻抗桥开关，再级联到 U16）；**pin 6 空着**。
- 2 个控制脚：pin 3 `V1` = `TX_RF_SWITCH_A`（MCU `U121.36` `PB2`）、pin 7 `V2` = `TX_RF_SWITCH_B`（MCU `U121.31` `PA7`）。
- 在固件 `signal_path_table.h` 当前所有已实现的行（态 0–3）里，**`tx_rf_a / tx_rf_b` 两列都固定写成 `1 / 0`**（不随 RX/TX 改变）——也就是说在当前冻结固件里，`TX_RF_SWITCH_A/B` 这组所谓“TX 射频开关”的 GPIO 实际上**一直输出同一个固定状态**！

基于这些事实，独立 TX/RX 对 U30 的影响分五点：

1. **U30 的“T/R 收发路由”职责消失或弱化，角色收缩为“RX/滤波选择或纯 VNA 分配开关”**：
   - 在共用链里，U30 位于混频巴伦（`L39.6`）与桥/VNA/级联链（通往 U24/U16 和天线）之间，是信号从混频器走向不同前端分支的枢纽。
   - 如果 TX 走全新的独立 TX 路径（不再从 `L39`/`U30` 这个混频器共享口出来走 U30→U24→U16），那么 U30 剩下的作用主要是：**RX 输入信号在“外部滤波/HMC1023 链、VNA 参考/桥路”之间的切换**。如果产品还保留 VNA（§8.6 目前把 VNA 固件搁置，但硬件保留），U30 仍可用于把参考源分到 `VNA-OUT`/`RF_REF`；如果连板载 VNA/阻抗桥也一并精简，**U30 的路由功能可以退化为固定铜直连，甚至 U30 不贴（DNP）**。
2. **对 WP2（3× ZDH5438）的直接冲击：换开关的数量与方案不再固定是“3 片”**：
   - 工单 §8 D4 / §8.4.2 写的是**三片 T/R 全换 ZDH5438、沿用 6 根控制线**。若独立 TX/RX 架构把 U30 固定化、或只需在少数位置保留开关，**WP2 就不一定是“3× ZDH5438”了**——可能变成 **U16 保留 1 片收发/天线末端切换（接新 TX 输出与 RX 输入到同一根天线），而 U30（以及 U24 的一部分桥路开关）被取消或简化**（若独立 TX/RX 一直独立到各自独立天线端口、彻底不要天线共用口，那才连末端天线切换都不用，但那对电台用户不现实——电台只有一根天线，所以**最末端仍然需要某种 T/R 天线选择开关或环形器/隔离器**；独立 TX/RX 把“内部多路混频与滤波切换”解耦了，但“天线口收发切换”不会凭空消失，只是可以集中放在干净的末级位置，比如只保留一片/一片合适的 T/R 开关放在天线口，而不再让 U16/U24/U30 三片串联叠在链路上！）。
   - 这一点对射频性能其实是个**额外利好**：当前链路上多级开关串联带来无源插损（MASWSS0129 0.7 dB 级 × 多级），若独立 TX/RX 把路由简化成“天线口一片末级切换 + 各自链内固定连接”，无源插损下降，**既改善 RX 灵敏度（直接降低混频前的 NF 损失，有助于逼近 D6/§8 的灵敏度目标），也降低 TX 输出链路损耗**。
3. **在固件冻结下处理 U30 控制引脚的安全规则（重要工程纪律）**：
   - 如果因为 U30 改固定路由/不贴，而让 `TX_RF_SWITCH_A/B`（MCU `PB2` / `PA7`）空出来，**绝对不能为了“固定电平”把 MCU 引脚焊死/飞线短接到 GND 或 +3V3**——因为固件冻结后 MCU 依然把这些脚配置成**推挽输出**并在某些状态下写 1 或 0，直接硬短到电源轨会造成 MCU 引脚过流损坏。工单 §4 台架纪律也专门警告过“不许拿信号顶 MCU 的推挽输出”。
   - 安全做法按优先级：
     - **首选（最稳）**：若 U30 保留在板上，**保留它原有的 V1/V2 控制走线不动**，让它继续接收固件固定写出的 `1/0` 电平——只要芯片真值表里 `1/0` 恰好对应我们需要的那个固定通路（在把 U30 用在固定路径前，**先确认它的 V1/V2 输入对应什么状态**，这仍需一次简单实测或把 U30 改用硬件跳线选择）；
     - **次选（U30 改本地固定状态）**：把 MCU 到 U30 `V1/V2` 的**铜线/跳线断开（让 MCU 引脚空载，无短路风险）**，然后在 U30 一侧就近用电阻把 `V1`/`V2` 拉到确定的电平（例如上拉到 `+3V3_CPU` 或下拉到 GND，或接板载跳线），给 ZDH5438 这类开关确定的逻辑输入。**注意顺序一定是“先断开与 MCU 的连接，再加本地电平”，不能带电并联硬顶**；
     - 空出来的 MCU 引脚（若断开连接后）在硬件上只是空走的网络，固件照样翻转电平也不影响任何外部电路。
4. **附带消掉两个现有痛点（对固件冻结有好处）**：
   - 一是 **`signalPath()` 固件老毛病（态 1 `recieve_with_filter` 落进发射分支、态 4–6 不写脚、`TX_RF` 固定值）对射频通路的误切换风险下降**：如果 RX 链有物理上独立、固定的直通路径（不靠 U30 在射频开关里切对档位才能收到信号），那么即使固件把 `TX_RF_SWITCH_A/B` 写成固定值或维持上次状态，**也不会把 RX 信号路切断或切到发射支路去**——这是“路径独立”在“固件冻结”前提下很实在的一个物理容错收益。
   - 二是 **G1 / M2 测量缺口缩小**：仓库 `switch-maps.md` 原本把“U30 的 pin 12（去 RF_REF）与 pin 4（去巴伦）哪个控制态导通”列为 VNA 和功能调试的未知项（M2 实测项）。如果 U30 在独立路径方案里被固定化或取消，**这个 U30 真值表未知项就不再是接收机工作的关键路径瓶颈**（只在保留 VNA 桥路时还需要核 U24/U30 的桥接状态）。
5. **对 rev-B 验收与影响圈的后果（流程结论）**：
   - U30（以及联动的 U16/U24）一旦改固定化或取消，§2 的 **DPDT 三区闭包（种子 `U16/U24/U30` 得出的 102 件闭包、总计 129 影响圈 / 262 圈外冻结）必须作废重算**，WP2 的“三片 ZDH5438 + 6 根控制线沿用”和 §8.5 的“U30 真值表/三赛区网表一致”验收也都要重写。
   - 所以结论与 D6 部分一致：**独立 TX/RX 是下一轮硬件架构重构（rev-C）的合理方向，会简化并重构 U30 与 WP2 开关清单、让 D6 的 TX 滤波与 RX 解耦（倾向直接做 D6b 专用 TX 按波段 LPF 组，并在混频前给 RX 配独立低噪前端），但它不属于本轮 rev-B 局部改版的范围，不能与 §8 的三片 ZDH5438 / 262 件冻结判据混在同一版里执行。**

---

### 8.6 本轮增补后的结论速查表（给决策者的一页纸）

| 问题 | 核查结论一句话 | 对 rev-B 的动作建议 |
|---|---|---|
| 1. VDDBG “C292 到 C291 的线” | **是同一个修复，没有另一根线**：`C291.1` 一直在 `LPF_5V` 上；2.6.2 只新增了 2 段线（B.Cu 0.25 mm + In1.Cu 0.3 mm）和 1 个 0.6/0.3 mm 过孔，沿纯走线/过孔可一路连通到 `C291.1` 焊盘与全部 LPF_5V 电容。网页开头是“原版缺陷+修复思路”清单，结尾“VDDBG 已修复”对应文件实况 | **直接保留 2.6.2 的 VDDBG 铜皮，不要再画 edit-sheet 的 B.Cu 直线**；重铺铜后用 KiCad 10 官方 DRC 复核 |
| 2. AD8656 转接板 | 封装确为 **SOIC-8（1.27 mm，焊盘 1.55×0.6）**；16.5×26.5 外框装得下焊盘包络（6.95×19.65 mm），**但两芯片正中间压着 `U260`（AD8131）和十余颗阻容、下沿切到 `U253`**——**原样平板平焊做不成**；外壳 keepout DXF 平面上不挡（离板边 6.03 mm），3D 底壳净高需 CAD 复核。供电 `+3V3` 实际为 **2.90–3.01 V**（在 2.7–5.5 V 内，余量约 0.2 V），参考中点 `HALF_VCC` 约 **1.45–1.51 V**；两片 AD8656 电流从 1.6 mA 涨到 **14.8 mA typ** 且共享 ADC 基准轨需本地滤波。二级电位器增益公式**成立**（MAX5388 L–W 作 RF、主板 R254 作 RG），但**前提是主板 R254=1 kΩ（不能是 2.6.2 的 100 Ω）**，且最小总增益被固定 ×10 抬高 20 dB。运放噪声 `4 nV/√Hz@1kHz / 2.7@10kHz`，加电阻热噪实际约 **5–8 nV/√Hz**；输出摆幅在 2.9–3 V 下距轨 ~10–30 mV、高增益线性区约 `0.2…(VDD−0.2) V`，驱动 ADC 够用 | **不并入本轮 rev-B 默认方案**。可作独立预研子板做台架实验（改分体/开槽避开 U260/U253、R254 恢复 1K、用精密配对电阻并本地滤波），实测有效再进下一版 PCB 原生设计 |
| 3. 灵敏度 10 dB vs 24 dB | 出处都来自上游 Michael 的 `WISHLIST.md`：**−106 dBm** 是 HMC1023 +20 dB 路径 auto corner 档实测值（Bypass 实测约 −85）；**−130 dBm** 是他设想“1–3 nV 超低噪基带 + 混频前 RF 前放/变压器”后的理论极限（对应 NF≈10 dB = 混频损耗 7 dB + 几 dB 损耗，热噪底 2.4 kHz 下为 −140.2 dBm）；**“约 10 dB”** 对应单换 MCP6N11-100（95→35 nV/√Hz，比值 8.7 dB，他自估 9 dB 并注明未实测）带来的局部改善。24 dB 是“现状到终极低噪前端的天花板距离”，两者口径不同、不矛盾。部分模式下 ADC/`+3V3` 参考底噪会主导，外部 80/40 m 波段大气噪声也高于 −108 dBm | 不用三个 dB 数互相加减或当承诺值；验收统一用 **50 Ω 端接 + 2.4 kHz 带宽 MDS**，分 Bypass / HMC +20 dB 两档记录实测 |
| 4. I2C2、R167/R162、AMM-3742 | **I2C2 无上拉**：2.6.2 确无外部上拉电阻（仅 U121 PB10/PB11 I2C2 + Si5338 + 测试盘），本仓 `i2c.c` 本来就用 `GPIO_PULLUP` 内置上拉在跑（“内置上拉可”与代码一致）。**R167/R162**：文件与网页、手册全吻合（R167=10K 在底部 U161.12 PROG3，推荐 5–100k、I_TERM 100 mA typ / 75–125 mA；R162=1K 不变在 U161.13 PROG1，I_REG 1 A typ）。**AMM-3742**：物理焊盘位置/尺寸/声孔/电气规格兼容，但 **PUI 原厂 pin 1=Output、pin 4=VDD**（与 Knowles 的 pin 编号错开一角），DM2NT 说的“Pin 1 VDD”是封装 pad 号不是器件脚号，按 pin1 对 pad1 贴会错位短路 | I2C2 若要加 4.7 kΩ 上拉到 `+3V3_CPU`（挂在 `SCL`/`SDA` 测试盘旁）属于圈内小改，可单列可选 WP；`R167=10K` 若采纳走显式 WP4b 并把 262 改 261；**麦克风 rev-B 主线建议退回 `SPU0410HR5H`**，若用 AMM 必须重编封装 pad 号匹配 PUI 脚号 |
| 5. in-amp 路线与独立 TX/RX | **rev-B 主线 in-amp 选“退回/保持 2.6.1”**（保持固件冻结，灵敏度靠 VDDBG 修好后启用 HMC1023 +20 dB 的已实测路径）；MCP6N11-100 必须改固件且牺牲低增益档与输入过载余量（若未来做固件支持，码值下限建议 ≥35 而非 26，防 ±25% 电位器容差跌破 GMIN=100）；AD8656 潜力优于 MCP6N11-100 但当前机械与 BOM 条件未过，留作预研。**独立 TX/RX 路径**让 D6 的 TX 滤波摆脱 G3/RX 滤波耦合（更宜走 D6b 专用按波段 LPF 放 PA 后，不必倒穿 U16），并削弱 U30 的 T/R 路由职责（可固定化/缩减开关数，少依赖 G1 真值表缺口，物理独立 RX 还能降低固件错误开关态误切 RX 的风险），但属于**架构重设计，超出 rev-B 局部范围** | 本轮 rev-B：in-amp 不动、U30 仍按现有 WP2 框架（待 M1–M3 实测映射后）处理，D6 按 §8 白名单推进；把“独立 TX/RX + 原生低噪基带/混频前 LNA + 原生 D6b 滤波”打包作为 **rev-C / 新板架构预研**立项 |

### 8.7 本轮引用来源（原厂手册与上游原始记录 URL）

- AD8655/AD8656 Data Sheet Rev. E（Analog Devices）：https://www.analog.com/media/en/technical-documentation/data-sheets/AD8655_8656.pdf
- MCP6N11 Data Sheet DS25073A（Microchip）：https://lv.mouser.com/datasheet/2/268/25073A-75155.pdf （本机实际下载核对镜像：https://datasheet.chipsmall.com/ARD00354_Microchip-Tech/106543.pdf ，正文页脚确认为 `DS25073A`）
- MAX5386/MAX5388 Data Sheet Rev 3（Maxim/ADI）：https://www.mouser.com/datasheet/2/609/maxim_integrated_products_max5386_max5388-3113442.pdf （本机实际下载自 Analog 官网：https://www.analog.com/media/en/technical-documentation/data-sheets/MAX5386-MAX5388.pdf ）
- MCP73871 Data Sheet DS20002090E（Microchip）：https://emariete.com/wp-content/uploads/2023/12/MCP73871-Data-Sheet-20002090E.pdf （另见 Mouser 条目 https://www.mouser.com/datasheet/2/268/MCHP_S_A0004195785_1-2520833.pdf ）
- Knowles SPU0410HR5H-PB Data Sheet：https://www.mouser.com/datasheet/2/218/know_s_a0010769161_1-2271807.pdf
- PUI Audio AMM-3742-T-R 官方产品页（含规格参数表与 `AMM-3742-T-R.pdf` 原厂 PDF 链接）：https://catalog.shoppui.com/item/microphones/mems-wide-band-microphones/amm-3742-t-r ；原厂 PDF：https://catalog.shoppui.com/Asset/AMM-3742-T-R.pdf
- 上游作者 MichaelRColton 的原始测试记录 `docs/WISHLIST.md`（提交 `0967a7129`）：https://raw.githubusercontent.com/MichaelRColton/PSDR/0967a7129/docs/WISHLIST.md
- 上游 `README.md`（同提交 `0967a7129`）：https://raw.githubusercontent.com/MichaelRColton/PSDR/0967a7129/README.md


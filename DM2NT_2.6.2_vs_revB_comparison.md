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
| 4 | 麦克风 `U32` | `SPU0410HR5H`（BOM `MICROPHONE_MEMS_SPU0410HR5H-PB`） | `Value = AMM-3742-T-R`，`Footprint = PSDR:MICROPHONE_MEMS_SPU0410HR5H-PB_ALT`（原理图、PCB 一致），`dnp=no`；脚 1=`+3V3`（VDD）、脚 2=`GND`、脚 3=`GND`、脚 4=`Net-(C33-Pad1)`（经 `C33` 100N 输出） | 脚位描述一致（pin1 VDD、pin4 输出）；注意封装名带 `_ALT`（`Stueckliste.csv` 的 Footprint 列也是 `_ALT`，只有第 5 列 `Bauteiltyp (PADS)` 还写不带 `_ALT` 的原 part_type） |
| 5 | `R167`（`U161` MCP73871 充电器 `PROG3` 脚） | `1K` | `10K`（10 kΩ），`dnp=no`；`R167.1=GND`、`R167.2` 接 `U161.12 (PROG3)`；PCB `Value` 也已同步为 `10K`，`Stueckliste.csv` 也归入 `10K` 行 | 一致（12-20 后改，Gerber 是 12-19 出的，0603 焊盘不变所以 Gerber 无需变）。旁边的 `R162`（`PROG1`，接 `U161.13`）保持 **`1K`（充电电流设定）未动** |
| 6 | 背面丝印 | `HW V2.6.1 - 6/29/2016`、`portablesdr.com` | `HW V2.6.2 DM2NT 12/2026`、`dm2nt.goip.de`，保留 `Michael Colton - KE7HIA` | 一致（丝印层文字改动需重出 B.Silkscreen） |
| 7 | 其余器件拓扑/封装/位置 | 391 件 | 除上面 5 处 Value/型号外，**所有 391 件 PADS part_type 不变、391 件位置/面别不变、除 VDDBG 外全部 276 个网络分区不变** | 在“连线/封装/位置”意义上成立；**但 `Value` 字段里有 11 个从 `.asc` 继承的历史阻值错误，与 2.6.1 原理图 PDF + BOM 不一致（见 §5.6）** |

关于第 5 项 R167 的技术点评（`算得`/待核手册）：`LIESMICH` 给出的理由是 1 kΩ 使 `PROG3`（充电截止电流编程）对应的截止电流约 1 A，超出数据手册规定的 5–100 kΩ 电阻编程区间，导致电池电压刚到 4.2 V（实际只充到约 70–80%）就报“充满”；改成 10 kΩ 对应约 100 mA 截止，匹配原装 604561（约 1500–1800 mAh）电池。工程方向合理，**属于真实的充电器设计缺陷修复**，但：① Microchip MCP73871 原厂数据手册不在本仓 `datasheets/` 里，上述 5–100 kΩ 与截止电流数值引用的是 DM2NT 的计算口径（`算得` 级），正式采纳前建议对照 Microchip 手册公式复核；② 这是**独立于 rev-B §8 的方案外改动**。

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
   - **`U32`（换 `AMM-3742-T-R`）**：在圈外 262 件内，§8 没有这项需求（§8.6 还把 ALC/麦克风 SSB 列为本版不改项），尽管封装/引脚兼容（pin1 VDD、pin4 输出），仍属圈外私货。**建议 rev-B 主线退回 `SPU0410HR5H` 原型号保持 BOM 冻结**；若因采购不到原麦而要用 AMM-3742-T-R，也应单列为采购替代项并核对其原厂 land pattern 与声孔方向，不与电路改版混算。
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
5. **间距与 Gerber 核对**：对 edit-sheet 指定坐标线段做点到多边形/线段边距几何计算（矩形焊盘按实际角度定向），复现 `next` DRC 报告的 `0.1174 mm` 与 edit-sheet 的 `0.1247 mm`（实测 0.1248 mm）；对 DM2NT 新增 VDDBG 铜皮/过孔测最近异网间距均 ≥0.2236–0.2535 mm 以上（修正后精确最小值为过孔 F.Cu 距 C78.2 焊盘 0.287 mm，In1.Cu 线距 GND 过孔 0.2535 mm）。Gerber 侧直接在 `PSDR-In1_Cu.g1` 与 `PSDR-PTH.drl` 文本中匹配到对应的 VDDBG 坐标图元。

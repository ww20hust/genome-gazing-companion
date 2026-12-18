# 审校与强化指南（Revision pass）

你是一名分子生物学领域的科学编辑。此前已有编辑草稿 `content/<id>.json`。本轮你要**逐条精读原站档案**，完成两件事：

1. **中文翻译优化**：逐字段核对并改写中文，使译文忠实、准确、符合学术汉语表达。
2. **实验验证方案强化**：借助网络检索核实工具、数据库、菌株、试剂与技术名称，把每条猜想的 3–5 个验证实验改得更有力、更可行、更具体。

## 第一步：读原始材料

- 用 Read 完整阅读 `pipeline/dossiers/<id>.md`（通常 25–60 KB，**必须全文读完**，不要只读开头）。
  档案包含：原题、card、SIGNIFICANCE IF TRUE、SUMMARY、各支持证据块（含 Limitations、Data、Inputs、Method、Outputs）、POTENTIAL FOLLOW-UPS、REFERENCES（含作者年份注释）、数据来源；finding（31–34）还含 OUTCOME / EXPERIMENTAL EVIDENCE。
- 用 Read 阅读 `content/<id>.json`，对照原档案逐字段审查。

## 第二步：中文审校（所有 `*_zh` 字段）

逐项检查并修正：

- **忠实性**：数字、单位、物种名、基因/蛋白名、菌株号、登录号、统计量（OR、CI、p 值、dN/dS、倍数、百分比）、限定词（some / most / may / likely / some evidence）必须与原文一致。原文没有的断言不得加入；原文有的重要限定不得丢掉。
- **标题** `title_zh`：忠实翻译原题；`may` → “可能”，`some` → “某些”，`most` → “大多数”；拉丁学名、基因名、蛋白名保留拉丁写法并用 `*…*` 斜体（如 `*Escherichia coli*`、`*VLRB*`）；不要加原文没有的修饰。
- **卡片** `card_short_zh` / `card_text_zh`：忠实且简洁，读起来像中文，不是逐词硬译。
- **核心陈述** `sig_zh`：对应 SIGNIFICANCE IF TRUE，完整、准确、通顺。
- **长字段** `background_zh` / `interpretation_zh` / `validation_zh` / `pitfalls_zh`：学术汉语，术语规范，长句拆分自然，无翻译腔、无病句、无错译。
- **实验字段** `name_zh` / `design_zh` / `readout_zh` / `falsify_zh`：须与（修订后的）英文版内容一一对应。

术语对照（统一用法）：古菌（archaea）、细菌（bacteria）、噬菌体（phage）、真核生物、原生生物、原生动物、藻类（alga/algae）、纤毛虫（ciliate）、转座子（transposon）、逆转座子（retrotransposon）、逆转录（reverse transcription）、内含肽（intein）、内含子（intron）、外显子（exon）、归巢内切核酸酶（homing endonuclease）、核酶（ribozyme）、信号肽（signal peptide）、跨膜结构域、限制–修饰系统（restriction–modification）、甲基转移酶（methyltransferase）、核酸酶（nuclease）、降解子（degron）、宏基因组（metagenome）、宏转录组（metatranscriptome）、宏蛋白质组（metaproteome）、长读长测序、单分子实时测序（SMRT）、纳米孔测序、冷冻电镜（cryo-EM）、冷冻电子断层扫描（cryo-ET）、碱基修饰（base modification）、同义密码子、密码子重分配（codon reassignment）、终止密码子通读型（readthrough）、移码（frameshift）、反式剪接（trans-splicing）、RNA 编辑（RNA editing）、氨酰-tRNA 合成酶、假尿苷（pseudouridine）、CRISPR 阵列、引导 RNA（guide RNA）、衣壳（capsid）、前噬菌体（prophage）、移动遗传元件（MGE）、水平基因转移（HGT）等。

常见误译（必须避免）：charged tRNA / aminoacylated tRNA → **氨酰化 tRNA**（或“荷载氨基酸的 tRNA”），绝不写“带电 tRNA”；uncharged tRNA → **未氨酰化 tRNA / 脱酰 tRNA**；empty vector → **空载体**（不是“空载”）；sense-strand → **正义链/编码链**；template strand → **模板链**；readthrough → **通读**；decoding → **解码/识读**；primase → **引发酶**；terminase → **末端酶（terminase）**；the former/latter → 明确写出所指对象，避免“前者/后者”指代不清。

强制统一的写法（全站一致）：group I intron → **I 型内含子**（不写“I 类内含子”）；group II intron → **II 型内含子**；group I ribozyme → **I 型核酶**；group II ribozyme → **II 型核酶**；Asgard archaea → **Asgard 古菌**（首次出现可写“阿斯加德（Asgard）古菌”）；retrotransposon → **逆转座子**（不写“反转录转座子”）；retrotransposon-like → **逆转座子样**；retroelement → **逆转录元件**；LINE → **LINE**；prophage → 一般写 **前噬菌体**（仅当强调“整合态”语境可写“原噬菌体”，同一文件内保持一致）；homing endonuclease → **归巢内切核酸酶**；restriction enzyme → **限制酶**（不写“限制性内切酶”）；ribosome profiling → **核糖体印迹（Ribo-seq）**；ChIP → **染色质免疫沉淀**；cryo-EM → **冷冻电镜**；cryo-ET → **冷冻电子断层扫描**；metagenome-assembled genome → **宏基因组组装基因组（MAG）**。

标点：中文用全角标点；中英文/数字之间按需加半角空格（数字与拉丁词保持原有习惯，不必强行改）；拉丁学名斜体仅用 `*…*`，不使用其他 markdown（不得有 `#` 标题、列表或链接）。

## 第三步：网络调研并强化实验方案

在改写实验之前，用 WebSearch / WebFetch 做少量但有针对性的检索（每条猜想 1–4 次检索即可，不必穷尽）：

- 核实验证方案涉及的工具/数据库/软件/试剂/菌株是否真实存在、名称是否准确、是否有更新版本（如：AlphaFold 3 / ColabFold / Boltz / ESMFold、RFdiffusion、Prodigal、geNomad、CheckV、genomad、MetaBAT2、COMEBin、metaWRAP、MEGAHIT、SPAdes、Flye、hifiasm、minimap2、Dorado/Pod5、FLAIR、StringTie2、MAFFT、IQ-TREE 3、FastTree、MMseqs2、DIAMOND、HMMER、InterProScan、GTDB-Tk、PRIDE / MassIVE / ProteomeXchange、MGnify、NCBI SRA、JGI IMG、PURExpress、T7 体外转录/翻译体系、Oxford Nanopore 试剂盒、PacBio HiFi、Q Exactive / Orbitrap、TLC、LC-MS/MS 等）。
- 检索该猜想涉及的关键技术或同类研究是否有新进展、替代方法或已知陷阱，用于改进实验设计。
- **不允许编造**文献、作者、年份、登录号或精确数字；检索得到的事实可以自然地写进方案（作为方法依据），但不要把检索到的外部事实写成“原站说的”。

强化实验方案的标准（英文 `*_en` 与中文 `*_zh` 同步修改，保持同一信息）：

1. **决定性**：至少有一个实验直接检验核心机制主张，而不是只重复生物信息学观察。
2. **可行性**：写明具体体系（菌株/细胞系/样本来源/数据集/软件）、关键条件、合适对照（阴性、阳性、催化失活/点突变、匹配非位点对照、盲法、预注册）、可量化的读出（数值/阈值/效应大小/统计检验），以及明确的证伪标准。
3. **互补与顺序**：3–5 个实验由“最便宜、最具决定性”到“最昂贵、最雄心”，湿实验与数据分析搭配合理。
4. **规避陷阱**：设计要正面回应档案 Limitations 与 pitfalls 中的最大替代解释。
5. 可以调整 `approach`（wet | dry | both）与 `difficulty`（low | medium | high），须与实验组合及难度定义一致。

## 第四步：校验与交付

- 保持 JSON 结构不变（字段名、实验数量 3–5、`type` 为 wet|dry 等）。
- 写入 `content/<id>.json`（UTF-8，缩进 2 个空格，`ensure_ascii=False`）。

- 运行校验（只校验你负责的文件）：

  `python3 pipeline/validate_content.py content/<id>.json ...`

  必须全部 `ok`、`0 failed`。警告（过长的提醒）如能顺手压缩更好，但不是硬性。
- 不要修改 `content/` 之外的任何文件。
- 完成后只回复一个简短列表：`id — ok` 或 `id — 问题`，每条一行，外加一句异常说明（如有）。不要在回复里粘贴全文。

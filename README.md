# 基因组凝望 · Claude 猜想研读档案 / Genome Gazing · Reader’s Companion

对 Anthropic **Claude Conjectures · Catalog I · Genome Gazing**（《基因组凝望》，2026 年 12 月）全部 **270 条猜想**的独立、中英双语研读网站。

> 在线访问：<https://ww20hust.github.io/genome-gazing-companion/>

原站（<https://conjectures.claude.com/genome-gazing/>）是英文的，每条猜想以证据摘要为主。本档案在保留原站完整英文记录（摘要、支持证据、局限、方法、参考文献、数据来源、披露）的基础上，为每一条猜想增加了：

| 部分 | 内容 |
|---|---|
| **背景综述**（中/英） | 把猜想放回学科脉络：教科书事实、此前的已知与未知、数据中的异常、若成立意味着什么。 |
| **证据解读**（中/英） | 逐类拆解原站证据的方向与量级，结合原作者自陈的局限，给出有理由的强弱评估并指出最大的替代解释。 |
| **验证方案**（中/英） | 4–5 个按“最具决定性 / 最低成本”排序的实验，湿实验与数据分析并举；每个实验写明设计、阳性读出与证伪标准，并标注验证路径（湿/干/兼有）与难度（低/中/高）。 |
| **注意事项** | 针对该猜想特有的陷阱。 |
| **原文记录** | 原站英文全文，保留引用编号并可点击跳转。 |
| 中文译介 | 标题、摘要卡片与“若成立意味着什么”的中文翻译。 |

全站支持 **中文 / English 一键切换**、深色模式、移动端布局，目录页支持按章节、状态（已获实验支持 / 正在验证中 / 待验证）、验证路径筛选及中英文关键词搜索。

## 数据一览

- **270 条猜想**，8 章：新的核苷酸与遗传密码（44）、自然界的基因编辑器（60）、剪接的新奇与异例（43）、中心法则的延伸（3）、基因组重排与染色体生物学（33）、移动 DNA 与基因转移（33）、细胞复杂性的起源（33）、动物与人类生物学（21）。
- 状态：**4 条已获实验支持（finding）**（FRIDGE 噬菌体核酸酶、珊瑚类限制酶、动物内含肽、大肠杆菌 Ebg 底物），**18 条标注“正在验证中”**，248 条待验证。
- 原站记录约 720 万字符、1,070 段支持证据、1,036 幅 SVG 矢量图（270 张总览图 + 766 张证据图）、6 张实验验证凝胶图，全部本地化打包，无外部运行时依赖。
- 本档案新增 **1,183 个验证实验设计**（湿实验 741、数据分析 442；每条猜想 4–5 个），以及 270 篇中英双语编辑文章（2026-12-18 完成逐条对照原文的中文审校与实验方案加强：其难度分布为高 141、中 129；验证路径为湿干兼有 266、纯湿实验 4）。
- 数据快照：2026-12-18（原站数据修订号 `1797526935`）。

## 站点结构

静态站点全部由 `pipeline/` 下的脚本从 `_research/mirror`（原站公开数据镜像）与 `content/*.json`（编辑内容）生成，输出到 `site/`，可直接部署到 GitHub Pages 或任意静态托管。

```
site/
  index.html              首页：八章色带一览 270 条猜想
  catalog/index.html      全部猜想（筛选 + 搜索）
  c/<id>/index.html       ×270 条猜想研读页
  methods/index.html      方法与发布（数据、编辑方法、统计、局限、许可）
  about/index.html        关于本档案
  assets/                 样式、脚本、字体（拉丁 + 中文子集）、图片
```

## 目录结构

```
content/                  编辑内容（每条猜想一个 JSON：中英双语字段 + 实验设计）
_research/mirror/         原站公开数据镜像（index.json、每条猜想的 page.json 与图版）
pipeline/
  build_dossiers.py       把镜像数据整理为可读的研究档案（dossiers/<id>.md）
  build_site.py           生成整个静态站点到 site/
  strings.py              界面文案与章节元数据
  validate_content.py     校验编辑内容 JSON 的字段、篇幅与结构
  subset_fonts.py         把中文字体裁剪为仅含站内字符的 woff2 子集
  qa_site.py              站内链接、资源与渲染瑕疵的静态检查
  assets/site.css|js      设计系统与交互（零依赖）
  fonts/                  自托管字体（Fraunces / Newsreader / JetBrains Mono / 思源宋体 / 霞鹜文楷 Lite）
  EDITORIAL_GUIDE.md      编辑规范
site/                     构建产物（即发布内容）
```

## 本地构建

需要 Python 3.10+（`markdown`、`fonttools`、`brotli`）与 Node（仅镜像脚本用到 `playwright-core`）。

```bash
pip install markdown fonttools brotli
python3 pipeline/validate_content.py      # 校验全部 270 份编辑内容
python3 pipeline/subset_fonts.py           # 生成中文字体子集
python3 pipeline/build_site.py             # 生成 site/
python3 pipeline/qa_site.py                # 静态检查
python3 -m http.server 8791 --directory site   # 本地预览 http://127.0.0.1:8791/
```

## 许可与免责声明

- 本站代码以 [MIT](LICENSE) 许可发布。
- **原创编辑内容**（背景综述、证据解读、验证方案、注意事项、中文译介）以 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 发布。
- **原始猜想文本、图表与数据**版权归 Anthropic PBC 所有，取自 <https://conjectures.claude.com/genome-gazing/> 的公开目录并保持原样引用；技术论文为 Yoon et al. 2026, *Scaling agentic discovery reveals anomalous biological phenomena*, Anthropic。
- 本档案为独立项目，**与 Anthropic 无隶属或合作关系**。编辑内容由 AI 辅助起草并经自动化校验与人工抽查，可能存在错误；所有实验方案、难度评级与强弱判断均为编者的独立提议，不代表 Anthropic，也未经过同行评审。引用前请以原站记录为准。

## 引用

> Anthropic. (2026). *Claude Conjectures: Genome Gazing* (Catalog I). https://conjectures.claude.com/genome-gazing/
>
> Yoon, P. H., et al. (2026). Scaling agentic discovery reveals anomalous biological phenomena. Anthropic.
>
> 基因组凝望 · Claude 猜想研读档案（2026）。Genome Gazing · Reader’s Companion. https://ww20hust.github.io/genome-gazing-companion/

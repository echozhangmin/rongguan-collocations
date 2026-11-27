# rongguan-collocations

**「冗官」的搭配词研究：北宋士人如何诊断与医治官冗**

Collocation study of 冗官 ("superfluous offices") in Li Tao's *Xu Zizhi
tongjian changbian* (續資治通鑑長編, 960–1127) and the *Songshi*
(宋史, the Yuan-compiled official history of the Song).

研究问题：① "冗官"周边的词是否在统计意义上是真正的强搭配词（Fisher
精确检验 + FDR 校正；logDice）；② 宋人把官冗归因于什么（恩荫、入仕
无定数、磨勘不黜陟、机构叠构）；③ 朝廷实际采用了什么对策（庆历抑侥幸、
熙宁省官、元祐裁汰吏额）；④ 后世正史《宋史》如何收纳、改写这段话语
（分库对比、跨库比较）。

## 仓库结构

```
├── README.md                 本文件
├── proposal/                 项目计划书（中英文，docx + md）
├── changbian/                分析项目一：《长编》（自包含，可独立运行）
│   ├── download.py             维基文库 API 下载 513 卷 wikitext
│   ├── clean.py                清洗：模板处理、正文/李焘自注分离
│   ├── analyze.py              分词 + find_collocates（4 个运行）+ 密度表 + KWIC
│   ├── user_dict.txt           jieba 用户词典（冗词族 + 制度词）
│   ├── data/                   语料（正文 4,149,461 字；自注 730,404 字）
│   └── results/                搭配词 CSV ×4、关键词密度表、KWIC 检索行
├── songshi/                  分析项目二：《宋史》（496 卷全，有标点，以句为单位）
│   ├── download.py             维基文库 API 下载 496 卷 wikitext
│   ├── clean.py                清洗：header2/转换标记处理、卷类别元数据
│   ├── analyze.py              密度表 + 冗官搭配 + 与《长编》跨库比较
│   ├── data/                   语料（正文 5,658,593 字）+ 卷类别（志/列传标注）
│   └── results/                冗官搭配 ×2、跨库比较 ×2、密度表、KWIC
├── make_overview.py          生成 冗官搭配词.html（结果总览页）
├── top10_passages.py         提取前十名搭配词的原文段落并注入总览页
├── tokenization_robustness.py  分词稳健性检验（jiayan / 字符 n-gram 对照运行）
├── 冗官搭配词.html            结果总览页（含 48 段原文检索行）
└── requirements.txt
```

## 复现步骤

```bash
pip install -r requirements.txt

cd changbian
python download.py     # 从中文维基文库下载 513 卷（约 1 分钟）
python clean.py        # 清洗并分离李焘自注
python analyze.py      # 4 个搭配运行 + 密度表 + KWIC（约 2 分钟）
cd ..

cd songshi
python download.py     # 下载《宋史》496 卷（约 1 分钟）
python clean.py        # 清洗，提取卷类别元数据
python analyze.py      # 冗官搭配 + 与《长编》跨库比较（约 3 分钟）
cd ..

python make_overview.py     # 重建总览页
python top10_passages.py    # 注入前十名搭配词的原文段落

# 分词稳健性检验（需 jiayan + kenlm，及 jiayan.klm 语言模型）
python tokenization_robustness.py   # jiayan 与字符 n-gram 对照运行
```

## 语料与权利

- **《续资治通鉴长编》**：中文维基文库"四庫全書本"，公有领域。原书 520 卷，
  该本存 513 卷。正文共 4,149,461 字；李焘自注已单独切分。"冗官"正文
  31 次。
- **《宋史》**：中文维基文库本（元修正史），496 卷全，正文 5,658,593 字，
  有标点（以句为分词单位）。"冗官"28 次，族词：冗員 16、冗兵 19、
  冗費 26、濫賞 14、省官 126、任子 74、僥倖 53、磨勘 176。
- 两库**分库统计、不合并**（内容互有引抄，合并会重复计数）；
  跨库对比用 qhchina `compare_collocates`。

## 两库对比（初步发现）

- **处置动词群两库共有**：省、减、汰、罢、并在《宋史》中全部较《长编》
  "增强"（ratio 更高）——元修史书把冗官话语进一步浓缩为处置动词。
- **《长编》居首的"去"在《宋史》中消失**：富弼"去冗官"六事的标志性
  措辞未被《宋史》保留，改写为泛化的省/减/汰——编纂偏差的量化证据。
- **文体的分布差异**：《宋史》28 次命中集中于**本纪的省冗诏令**
  （减河北冗官、省内外冗官、裁省四川冗官浮费、大省淮西冗官……）与
  **志**（选举志"孝宗即位，思革冗官"；职官志讲议司以"冗官"列为一事；
  食货志包拯议罢省冗官）；《长编》则集中在臣僚奏议——档案语域 vs
  议论语域的分工清晰可辨。
- **时段互补**：《宋史》含南宋（孝宗朝革冗官、高宗朝"赡二万四千余员
  之冗官"的量化诊断），恰补《长编》止于 1127 之缺。

## 方法摘要

- 分词：繁转简（OpenCC）→ jieba（**关闭 HMM**，文言文新词发现会凭空
  造词）→ 用户词典。四库本无标点，以卷为窗口单位（不跨卷）。
- 搭配：qhchina `find_collocates`，对称窗口 ±5 与 ±10；目标词 冗官 及
  合并目标 冗官＋冗員。
- 显著性：Fisher 精确检验（单侧 greater）+ Benjamini–Hochberg FDR 校正
  ——目标词仅 31 次，大样本近似不可靠。
- 强度：logDice（区分"罕见而紧密"与"高频而松散"）。

## 分词稳健性

jieba 词典以现代汉语为本，是这条方法链上最脆弱的一环。为此，同一语料
在两种替代分词方案下重跑了全部统计（`tokenization_robustness.py`）：

- **jiayan（甲言）**：古汉语专用分词器，字符级 HMM＋kenlm 语言模型；
- **字符 n-gram**：不做分词，以全部 1、2、3 字序列为词元
  （重叠 n-gram 违背试验独立性，其 p 值仅作参考；"冗/官"单字的自 echoing
  已从结果中剔除）。

**核心结论在三套方案、两个窗口下全部稳定**：`去` 在所有方案中均居
p 值首位（jieba 11–12 次、jiayan 10–11 次、n-gram 8–10 次），处置动词
`汰/裁/省/减` 均通过 FDR 校正；n-gram 的碎片（去冗、省冗、汰冗、
四色冗）直接印证动词—目标词的邻接关系；jiayan 反而**额外**浮现出
改革奏议中的罕见复合词——良吏、清简、敛手（皆出自富弼六事与相关奏议），
强化了"处方词汇"的解读。完整对照见
`changbian/results/robustness/tokenization_robustness.csv`。

## 主要发现

- "冗官"的最强搭配几乎全部是处置动词：**去**（11–12 次共现，
  FDR 后 p < 10⁻⁶）居首，汰、裁、省、减紧随——该词在《长编》中首先
  是一个**等待裁除的对象**。
- 31 次中 14 次集中于卷 143（仁宗庆历三年九月）：范仲淹《答手诏条陈
  十事》"抑侥幸"条 + 富弼《冗官利害六事》——庆历新政前夜的核心文献。
- 原因词汇（奏荐、任子、磨勘、侥幸）与对策词汇（去、汰、裁、省、减）
  在数据上可分；"三冗"（冗官·冗兵·冗费）的词汇耦合在族词统计中
  已见雏形。

## 工具版本

Python 3.14 · jieba 0.42.1 · qhchina 0.2.7 · opencc-python-reimplemented
0.1.7 · pandas 3.0.6 · scipy 1.18.1

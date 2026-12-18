# Editorial guide — bilingual dossier for each Claude Conjecture

## Context you must understand first

Anthropic's molecular-biology team and swarms of Claude agents searched public biological data and published **270 conjectures** ("Genome Gazing", Catalog I, Dec 2026). Each conjecture page (mirrored as a dossier in `pipeline/dossiers/<id>.md`) has: a title, a one-paragraph "significance if true", a summary, a figure caption, 1–6 "supporting evidence" blocks (each ending in **Limitations**, *Data*, *Inputs*, *Method*, *Outputs*), "potential follow-ups" (the original authors' own suggestions), references, and data sources. Four conjectures have already been upgraded to **findings** (experimentally supported, with `OUTCOME` and `EXPERIMENTAL EVIDENCE` blocks). 18 have `is_work_active: true` ("Being tested", possibly by a named lab).

The original site is English-only and written tersely. **Your job**: for each assigned conjecture, read the dossier carefully and produce an *editorial dossier* in Simplified Chinese + English that is (a) an accurate translation/summary, (b) a genuinely useful **background briefing** for a biologist, and (c) an **original, thoughtful research proposal** for how to test the conjecture — wet-lab and/or further data analysis — with concrete designs, readouts, controls and falsification criteria.

You are a scientist-editor, not a summariser. Accuracy beats fluency; specificity beats generality. **Never invent facts, numbers, species, papers or database accessions.** Everything factual must come from the dossier. Anything you propose (experiments, expected outcomes, plausibility judgements) must be clearly framed as *your proposal/assessment*, not as something the original authors said. If the dossier does not support a statement, leave it out or hedge explicitly.

## Output

One JSON file per conjecture: `content/<id>.json` (UTF-8, no markdown code fences, valid JSON). Exact schema:

```json
{
  "id": "4",
  "title_zh": "中文标题（译者式，忠实原文，用“可能”对应 may）",
  "card_short_zh": "短标签（名词短语，≤12 字优先）",
  "card_text_zh": "卡片一句话（忠实 card text，但用中文重组，不必逐词）",
  "sig_zh": "「若成立意味着什么」段落的中文翻译（对应原文 SIGNIFICANCE IF TRUE，忠实、完整）",
  "background_en": "Background & significance — ORIGINAL English prose (not a copy of the dossier)",
  "background_zh": "同上，中文版（不是逐句翻译，而是同样信息量的中文写作；二者内容对应）",
  "interpretation_en": "Reading the evidence — ORIGINAL English prose",
  "interpretation_zh": "同上，中文",
  "validation_en": "How to validate — strategy overview, ORIGINAL English prose",
  "validation_zh": "同上，中文",
  "pitfalls_en": "Caveats & pitfalls for anyone testing this — ORIGINAL English, 2–4 sentences",
  "pitfalls_zh": "同上，中文",
  "approach": "wet | dry | both",
  "difficulty": "low | medium | high",
  "experiments": [
    {
      "type": "wet | dry",
      "name_en": "short experiment name",
      "name_zh": "短实验名",
      "design_en": "concrete design paragraph (what, which system/sample/strain/data, conditions, controls)",
      "design_zh": "中文",
      "readout_en": "what you measure / expected observation if the conjecture is TRUE",
      "readout_zh": "中文",
      "falsify_en": "observation that would REFUTE the conjecture (decisive negative)",
      "falsify_zh": "中文"
    }
  ]
}
```

`experiments`: **3 to 5 items**, ordered from most decisive / cheapest to most ambitious. At least one must directly test the *core mechanistic claim* (not merely "replicate the bioinformatic observation"). `approach` describes the overall recipe: `wet` = mainly bench experiments needed, `dry` = mainly further computational/data analysis can decide it, `both` = both needed. `difficulty` = your honest estimate of technical/financial/logistical difficulty (low: a grad student in weeks with public data or a standard kit; medium: several months, specialised skills, moderate cost; high: new model organism/unculturable symbiont/cryo-EM/de novo chemistry, costly or long). Most conjectures about uncultured organisms need a clever route (metagenomics, FISH, single-cell, heterologous expression, cell-free, synthetic gene synthesis, metaproteomics, etc.) — be concrete about how to get around non-culturability.

For `findings` (id 31, 32, 33, 34): the "validation" fields should explain what was already tested, what remains open, and experiments should focus on the next questions (mechanism, generality, application) while still including at least one independent replication-type test of the core claim.

## Length targets (hard limits are enforced by `pipeline/validate_content.py`)

| field | EN words | ZH CJK chars | notes |
|---|---|---|---|
| title_zh | — | 10–45 | faithful translation, keep species/gene names in Latin |
| card_short_zh / card_text_zh | — | 4–16 / 20–80 | card text is a one-sentence hook |
| sig_zh | — | 120–260 | translation of significance |
| background_en / background_zh | 220–480 / 380–820 | | Why the question matters: established knowledge, what is puzzling/anomalous, what was known before the conjecture, the conceptual stakes if true. Written as plain flowing paragraphs (2–3 paragraphs separated by a blank line `\n\n`; no headings, no bullets, no markdown lists). |
| interpretation_en / interpretation_zh | 220–480 / 380–820 | | Close reading of the evidence: what each line of evidence shows in plain terms, how the lines converge (or not), how strong the inference is, what the biggest weakness/alternative explanation is. Plain paragraphs. |
| validation_en / validation_zh | 140–360 / 240–620 | | The logic of the testing strategy: why these experiments, in what order, which single result would move the needle most, what is feasible without new tech. Plain paragraphs. |
| pitfalls_en / pitfalls_zh | 35–110 / 55–190 | | 2–4 sentences: the traps specific to THIS conjecture. |
| experiments[i].name_en / name_zh | 3–14 words / 6–24 CJK | | e.g. "Cell-free translation of the long tRNA with purified enzymes" |
| experiments[i].design_en / design_zh | 55–130 words / 95–220 CJK | | Concrete: names, numbers, conditions, controls. |
| experiments[i].readout_en / readout_zh | 15–50 words / 24–85 CJK | | |
| experiments[i].falsify_en / falsify_zh | 12–40 words / 20–65 CJK | | what result would kill it |

Stay within targets; being concise and dense is better than verbose. Do not exceed the "long" soft warnings in the validator.

## Quality bar (this is what distinguishes a great dossier)

1. **Background**: Do NOT merely re-translate the summary. Explain the biology a reader needs: what the textbook fact is (e.g. "the genetic code is read in triplets"; "TnpB is the ancestral RNA-guided nuclease of Cas12"), why exceptions are remarkable, what earlier attempts/known cases exist (use the references listed in the dossier — cite them by author/year in the prose where useful, e.g. "Shulgina & Eddy 2021"), and what specific anomaly in the data prompted the conjecture. Include the key numbers that make the puzzle vivid (e.g. "97% of genomes with both enzymes lack the usual tRNA-GAA, versus 15% of relatives"). The dossier's refs include short annotations of each cited paper — mine them.
2. **Interpretation of the evidence**: walk through the evidence types in the dossier (e.g. metaproteomic mass spectra → codon usage → gene content). State what each shows and the *direction* and *magnitude* of the signal. Then give a calibrated assessment: what would a sceptical reviewer say? Which limitation in the dossier is most serious (the dossier's "Limitations." lines are gold — read every one)? What is the single strongest piece of evidence? Do not use numeric "confidence scores" — use words like 强/中等/初步 (strong/moderate/preliminary) with reasons.
3. **Validation**: Show real experimental-design thinking. Choose the most informative, decisive assay given the organism's accessibility (cultured? uncultured? metagenome-only? vertebrate? human data?). Name concrete technologies, controls, expected magnitudes. For dry experiments, name the dataset/database type, the model/statistic, the null model, and the decision threshold logic. Make the experiments complementary and ordered by cost/decision power. Do not propose vague things like "perform more bioinformatic analysis" or "do a Western blot" without saying of what and why.
4. **Pitfalls**: the specific traps — e.g. modification vs. reassignment; assembly artefacts; contamination; pseudogenes; circularity (training on the same data); paralogy; statistical detection limits; codon usage bias confounding; host/symbiont attribution; over-fitting a code; etc. Tailor to the conjecture.
5. **Language**: 
   - Chinese: natural academic Chinese (简体), field-standard terminology (e.g. 密码子重分配、tRNA、氨酰-tRNA 合成酶、移码、内含肽/intein、逆转座子、宏蛋白质组、纳米孔测序、冷冻电镜、质粒、噬菌体、古菌、后生动物…). Retain Latin binomials and gene/protein names in Latin (e.g. *Solirubrobacterales*, tRNA^Glu(UUC), RF1, Cas9). Use full-width Chinese punctuation. Avoid machine-translationese and English-style long clauses; split sentences. Grep for stray English sentences (a whole sentence in English inside *_zh is an error unless it is a quoted technical term).
   - English: crisp scientific prose, British or American spelling consistent within a file. Do not reuse long sentences verbatim from the dossier; paraphrase and synthesise.
   - Markdown: only plain text with paragraphs separated by `\n\n`. You may use *italics* sparingly for species names or key terms, but NO headings (#), NO bullet lists, NO URLs, NO tables, NO HTML. Avoid emoji.
6. **Consistency across the three language versions**: background_en/background_zh, interpretation_en/interpretation_zh, validation_en/validation_zh should carry the same information and same judgement; they need not be sentence-aligned translations.

## Self-check before finishing each file

Run: `python3 pipeline/validate_content.py content/<id>.json` from the project root; fix until it prints `1 ok, 0 failed` (warnings are acceptable but try to clear them). Then re-read your JSON for factual consistency with the dossier: every number, species name, gene name, count and claim must be traceable.

## Workflow

Work only on the ids assigned to you. Read the dossier with the Read tool (it is often 25–60 KB — read it fully, do not skim from the head only). Write `content/<id>.json` directly. After the batch, reply with a short plain list: `id — ok` or `id — problem`, plus one line on anything unusual. Do not write any other files.

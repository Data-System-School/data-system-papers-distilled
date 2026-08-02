# Paper distillation brief

You are producing a **distilled study guide** for one classic data-systems paper, in
**English and Traditional Chinese (zh-Hant, Taiwan usage)**, for the Data System School
"Papers Distilled" site. Output is a single JSON file — no HTML, no prose reply.

## Inputs (all under `/tmp/claude-0/-home-user/969affcd-6ce7-5bdb-a9a7-46467cf6831b/scratchpad/`)

- `txt/<slug>.txt`  — **full extracted text of the paper PDF. READ THIS COMPLETELY.**
  Use Read with offset/limit to page through the whole file if it is long. Do not skim
  the abstract and stop — read the body: the mechanism sections, the evaluation, the
  discussion, the related-work framing, the limitations.
- `pdfs/<slug>.pdf` — the original PDF, if you want to look at a figure/table directly.
- `registry.json`  — timeline metadata for this paper (era, category, the milestone
  framing already used on the Data System Timeline site). Use it for orientation only;
  **your content must come from the paper itself.**

## Hard rules

1. **Everything factual must come from the paper you read.** Numbers, system names,
   algorithm steps, experiment results, stated limitations — all from the text. If you
   assert a benchmark number, it must appear in the paper.
2. **No invented quotes.** `quotes[].q` must be verbatim from the extracted text
   (you may fix obvious PDF-extraction artefacts: broken ligatures, stray hyphenation,
   collapsed whitespace). If you cannot find a good verbatim line, return fewer quotes.
   `quotes[].cite` should be the section/figure the line came from, e.g. "§3.2" or
   "Abstract" — never a page number you are guessing.
3. **Legacy/impact may go beyond the paper** (that is the one place hindsight is
   allowed), but keep it accurate and specific — name the systems that inherited the
   idea, not vague praise.
4. **Traditional Chinese, not Simplified.** Taiwan technical vocabulary:
   資料庫 (not 数据库), 資料 (not 数据), 索引, 交易 (for transaction), 一致性, 可用性,
   分割容錯 / 網路分割 (partition), 節點, 查詢最佳化 (not 优化), 效能 (not 性能),
   複本 / 副本 (replica), 磁碟, 記憶體, 快取, 執行緒, 分散式 (not 分布式), 串流,
   資料倉儲, 演算法 (not 算法), 伺服器, 叢集 (cluster), 分片 (shard), 提交 (commit),
   復原 / 復原機制 (recovery), 日誌 (log), 壓縮合併 (compaction), 吞吐量, 延遲.
   Keep well-known technical terms and all proper nouns in English:
   B-tree, LSM-tree, MapReduce, Paxos, Raft, SQL, ACID, MVCC, WAL, CAP, RDD…
   Style: write it as a Chinese-speaking systems engineer would — natural Chinese
   sentence rhythm, not a word-for-word gloss of the English. It is a **parallel
   version, not a literal translation**: same facts, same structure, same section
   count and ordering, but idiomatic on its own.
5. **Depth over decoration.** A reader who finishes your page should be able to explain
   the paper's mechanism to someone else. Aim for the level of a strong graduate
   seminar summary. Every `body` field should be substantive — 2 to 5 full sentences,
   not a caption.
6. Plain text only in every string. **No markdown, no HTML tags, no backticks, no `**`.**
   Use straight quotes. Em dashes are fine.

## Output

Write **exactly one file**: `/tmp/claude-0/-home-user/969affcd-6ce7-5bdb-a9a7-46467cf6831b/scratchpad/distilled/<slug>.json`
(create the directory if needed), valid UTF-8 JSON matching this schema exactly.
Both `en` and `zh` objects have **identical shape and identical array lengths**.

```json
{
  "slug": "<slug>",
  "en": {
    "title":    "Exact paper title as printed on the paper",
    "authors":  "Author list, abbreviated with 'et al.' past 4 names, plus affiliation",
    "venue":    "Venue and year, e.g. 'SOSP 2003' / 'CACM 13(6), 1970' / 'Acta Informatica 33, 1996'",
    "oneLiner": "One sentence, max 22 words: what this paper gave the world.",
    "tldr":     "3-5 sentences. The whole paper compressed: the problem, the central mechanism, and the result. Must stand alone.",
    "context":  "3-5 sentences on the world immediately before this paper — what people actually did, and why it was breaking down. Concrete, not 'systems were limited'.",
    "problem":  ["4-6 items. Each is one specific difficulty the paper names, phrased as a full sentence."],
    "ideas":    [{"name": "Short name of the contribution (2-6 words)",
                  "body":  "3-5 sentences explaining the idea and, critically, WHY it works."}],
    "mechanics":[{"h": "Step or component name",
                  "body": "3-5 sentences of concrete mechanism — data structures, message flows, invariants, failure handling. This is the section a reader implements from."}],
    "evidence": ["4-6 items. Concrete findings the paper reports: measured numbers with units and the setup, or a proved property with its assumptions."],
    "limits":   ["3-5 items. Honest trade-offs — ones the paper itself concedes, plus ones later work exposed. Say which is which."],
    "legacy":   "4-6 sentences. What this paper became. Name the descendant systems and what each took from it.",
    "terms":    [{"t": "Term as the paper uses it", "d": "1-2 sentence definition grounded in this paper's usage."}],
    "quotes":   [{"q": "Verbatim line from the paper.", "cite": "Abstract / §4.1 / Fig. 3"}]
  },
  "zh": { ...identical keys, Traditional Chinese, same array lengths... }
}
```

### Array-length targets
`ideas` 4-7 · `mechanics` 4-7 · `problem` 4-6 · `evidence` 4-6 · `limits` 3-5 ·
`terms` 6-9 · `quotes` 2-3.
Keep `en` and `zh` arrays exactly the same length, element for element.

When the file is written and parses as JSON, reply with only: `OK <slug> <n bytes>`.

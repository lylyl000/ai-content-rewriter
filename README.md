# AI Content Rewriter

## Live Demo
[Streamlit App]https://ai-content-rewriter-lyl.streamlit.app/

## Project Overview
**AI Content Rewriter** is a lightweight Streamlit prototype for **Chinese content rewriting** with **platform-aware** and **format-aware** outputs. It is designed as a portfolio-ready demonstration of writing assistance workflows (summarization, key point extraction, rewriting, title suggestions, and export), implemented with **rule-based and template-based** methods.

## Motivation
Many early-stage content tools are either overly “chatbot-like” or depend on external LLM APIs. This project intentionally focuses on a **clear, explainable, offline prototype** that can be demonstrated reliably in a graduate application portfolio: the emphasis is on **workflow design** and **platform adaptation logic**, not on model quality.

## Features
- **Chinese rewriting prototype** (rule/template-driven, no external APIs)
- **Platform adaptation**: Xiaohongshu (小红书), Weibo (微博), Douyin (抖音)
- **Output formats**: 图文文案 / 发布配文 / 短视频脚本
- **Writing assistance modules**
  - One-line summary
  - 3 key points extraction
  - Title suggestions (information / viral / concise)
  - Optimization suggestions (practical writing tips)
- **Content bundle export**: download a TXT package containing all inputs and outputs

## Input and Output
**Input**
- A Chinese text (optionally includes a line like `标题：...`)
- Parameter selections: platform, output format, style, length, and audience

**Output**
1. One-line summary
2. 3 key points (bullets)
3. Rewritten content (platform & format dependent)
4. 3–5 title suggestions
5. 3 optimization suggestions
6. Downloadable TXT bundle (for saving, sharing, or presenting in demos)

## Tech Stack
- **Python**
- **Streamlit**

## How to Run
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Demo Text
The project includes two original Chinese sample texts:
- `sample_beauty.txt` (beauty / daily makeup)
- `sample_growth.txt` (personal growth / self-discipline)

In the app, click the “load sample” buttons to populate the input area automatically.

## Limitations
- This is a **rule-based + template-based prototype** (not a true LLM system).
- **No external APIs** are used; outputs are generated locally for stable demo purposes.
- Rewriting quality is meant to demonstrate **writing assistance ideas and adaptation logic**, not to match real large-model generation.

## Future Improvements
- Add richer rhetorical templates per platform and format (more granular structures and tone controls)
- Improve key point extraction with stronger heuristics (or optional local NLP, still offline)
- Add evaluation utilities (e.g., readability checks, length constraints, platform rule checks)
- Export to more formats (Markdown / DOCX) and add simple “content blocks” packaging

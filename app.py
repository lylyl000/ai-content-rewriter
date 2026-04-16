from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

import streamlit as st


APP_DIR = Path(__file__).resolve().parent
SAMPLE_BEAUTY_PATH = APP_DIR / "sample_beauty.txt"
SAMPLE_GROWTH_PATH = APP_DIR / "sample_growth.txt"


@dataclass(frozen=True)
class RewriteParams:
    platform: str
    output_format: str
    style: str
    length: str
    audience: str


def _clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text


def _split_sentences(text: str) -> List[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    parts = re.split(r"(?<=[。！？!?；;])\s*", text)
    sentences = [p.strip() for p in parts if p and p.strip()]
    return sentences


def _extract_title_and_body(text: str) -> Tuple[str | None, str]:
    m = re.search(r"^\s*标题[:：]\s*(.+?)\s*$", text, flags=re.MULTILINE)
    if not m:
        return None, text
    title = m.group(1).strip()
    body = re.sub(r"^\s*标题[:：]\s*.+?\s*$", "", text, flags=re.MULTILINE).strip()
    return title, body


def _top_keywords(text: str, k: int = 6) -> List[str]:
    title, body = _extract_title_and_body(text)
    base = _clean_text(body)
    if title:
        base = (re.sub(r"^\s*标题[:：]\s*", "", title).strip() + "\n" + base).strip()

    chunks = re.findall(r"[\u4e00-\u9fff]{2,6}", base)
    stop = {
        "觉得",
        "这样",
        "自己",
        "时候",
        "一个",
        "可以",
        "比较",
        "不是",
        "现在",
        "最近",
        "如果",
        "因为",
        "所以",
        "之后",
        "一直",
        "这段时间",
        "有点",
        "特别",
        "很多",
        "一种",
        "可能",
        "标题",
        "围绕",
        "核心",
        "结果",
        "方法",
        "思路",
        "做法",
        "重点",
        "参数",
        "表达",
        "框架",
        "结构",
        "建议",
        "总结",
        "整理",
        "版本",
        "内容",
        "平台",
        "输出",
        "形式",
        "受众",
        "风格",
    }
    filtered: List[str] = []
    for c in chunks:
        if c.isdigit():
            continue
        if c in stop:
            continue
        if "标题" in c:
            continue
        if any(m in c for m in {"围绕", "参数", "框架", "结构"}):
            continue
        filtered.append(c)
    if not filtered:
        return []
    cnt = Counter(filtered)
    return [w for w, _ in cnt.most_common(k)]


def analyze_reference_style(reference_text: str) -> Dict[str, str | float | int | bool]:
    ref = _clean_text(reference_text or "")
    sents = _split_sentences(ref)
    if not sents:
        return {
            "avg_sentence_len": 0.0,
            "sentence_len_band": "中等句长",
            "tone": "中性",
            "more_colloquial": False,
            "more_share_like": False,
            "more_conclusion_first": False,
            "paragraph_density": "中等",
            "opening_type": "轻分享开头",
            "ending_type": "经验收束",
            "paragraph_preference": "中等段落",
        }

    lens = [max(1, len(re.sub(r"\s+", "", s))) for s in sents]
    avg_len = sum(lens) / max(1, len(lens))
    if avg_len <= 14:
        band = "短句"
    elif avg_len <= 22:
        band = "中等句长"
    else:
        band = "长句"

    lower = ref
    colloquial_markers = ["真的", "有点", "超", "太", "挺", "就", "吧", "啊", "嘛", "我觉得", "我跟你说", "说真的", "直接"]
    share_markers = ["我最近", "以前我", "后来我", "如果你也", "分享", "整理", "这段时间", "经验", "踩坑", "通勤", "清单"]
    conclusion_markers = ["结论", "先说", "一句话", "核心", "重点", "直接说", "先把"]

    colloquial_score = sum(1 for m in colloquial_markers if m in lower)
    share_score = sum(1 for m in share_markers if m in lower)
    conclusion_score = sum(1 for m in conclusion_markers if m in lower)

    more_colloquial = colloquial_score >= 2
    more_share_like = share_score >= 2
    more_conclusion_first = conclusion_score >= 2

    if more_conclusion_first and not more_share_like:
        tone = "直接结论型"
    elif more_share_like:
        tone = "分享体"
    elif more_colloquial:
        tone = "口语化"
    else:
        tone = "中性"

    paras = [p.strip() for p in ref.split("\n\n") if p.strip()]
    if len(paras) >= 5:
        density = "高"
    elif len(paras) >= 3:
        density = "中等"
    else:
        density = "低"

    head = "".join(sents[:2]).strip()
    tail = "".join(sents[-2:]).strip()

    opening_type = "轻分享开头"
    if re.search(r"^(结论|一句话|先说|直接说|核心)", head):
        opening_type = "结论前置开头"
    elif re.search(r"(崩溃|卡住|困扰|来不及|没精力|太难|总是|容易|反复)", head):
        opening_type = "痛点场景开头"
    elif re.search(r"(我最近|以前我|后来我|我现在|我终于|我发现)", head):
        opening_type = "个人经历开头"
    elif re.search(r"(分享|整理|给你|这篇|这条|记录一下)", head):
        opening_type = "轻分享开头"

    ending_type = "经验收束"
    if re.search(r"(评论|你觉得|你有没有|你更|要不要|一起|你呢)\s*[？?]?$", tail) or re.search(r"[？?]$", tail):
        ending_type = "轻互动"
    if re.search(r"(下次|之后|后面|回头|再整理|再补|再写|继续更新)", tail):
        ending_type = "留钩子"
    if re.search(r"^(总之|所以|一句话|结论)", tail) or re.search(r"(总结|归纳)$", tail):
        ending_type = "直接总结"

    paragraph_preference = "中等段落"
    if density == "高":
        paragraph_preference = "更适合短段"
    elif density == "低":
        paragraph_preference = "更适合连续表达"

    return {
        "avg_sentence_len": float(round(avg_len, 2)),
        "sentence_len_band": band,
        "tone": tone,
        "more_colloquial": bool(more_colloquial),
        "more_share_like": bool(more_share_like),
        "more_conclusion_first": bool(more_conclusion_first),
        "paragraph_density": density,
        "opening_type": opening_type,
        "ending_type": ending_type,
        "paragraph_preference": paragraph_preference,
    }


def generate_one_line_summary(text: str) -> str:
    title, body = _extract_title_and_body(text)
    body = _clean_text(body)
    sents = _split_sentences(body)
    if not sents:
        return "（未检测到可用内容，请补充原文后再生成）"

    keywords = _top_keywords(text, k=8)
    kw_set = set(keywords)

    def strip_fillers(s: str) -> str:
        s = re.sub(r"\s+", " ", s).strip()
        s = re.sub(r"^(以前|后来|最近|其实|真的|我觉得|我发现|我现在|这段时间)\s*", "", s)
        s = s.rstrip("。；;！!")
        return s

    def score(i: int, s: str) -> float:
        s2 = strip_fillers(s)
        if not s2:
            return -1e9
        L = len(s2)
        if L < 8:
            return -1e9
        x = 0.0
        if 12 <= L <= 55:
            x += 2.0
        elif 8 <= L <= 80:
            x += 1.0
        if i <= 1:
            x += 0.5
        if i >= max(0, len(sents) - 2):
            x += 0.3
        if kw_set:
            overlap = sum(1 for w in keywords[:6] if w and w in s2)
            x += 0.6 * overlap
        cues = ["不再", "开始", "调整", "发现", "更", "最", "适合", "关键", "方法", "思路", "做法", "结果", "坚持", "稳定", "省力"]
        x += 0.15 * sum(1 for c in cues if c in s2)
        x += 0.1 * len(re.findall(r"\d+", s2))
        return x

    ranked = sorted(((score(i, s), i, strip_fillers(s)) for i, s in enumerate(sents)), reverse=True)
    top = [s for sc, _, s in ranked if sc > -1e8][:3]
    if not top:
        top = [strip_fillers(sents[0])]

    topic = ""
    if title:
        t = re.sub(r"[“”\"「」『』（）()【】\[\]]", "", title).strip()
        t = re.sub(r"\s+", " ", t)
        if 4 <= len(t) <= 18:
            topic = t
    if not topic and keywords:
        topic = keywords[0]

    step_m = re.search(r"先(.{2,18}?)(?:，|,|再)(?:再)?(.{2,18}?)(?:，|,|最后|并|然后)(.{2,18}?)$", "，".join(top))
    method = ""
    if step_m:
        a, b, c = step_m.group(1).strip(), step_m.group(2).strip(), step_m.group(3).strip()
        method = f"先{a}，再{b}，最后{c}"

    core_a = top[0]
    core_b = top[1] if len(top) >= 2 else ""
    core_a = re.sub(r"[：:]\s*.*$", "", core_a).strip() if len(core_a) > 18 else core_a
    core_b = re.sub(r"[：:]\s*.*$", "", core_b).strip() if len(core_b) > 18 else core_b

    if method:
        base = f"{topic}这段内容想说明：用“{method}”把动作做轻，反而更稳、更好坚持。"
    else:
        if core_b and len(core_a) + len(core_b) <= 42:
            base = f"{topic}这段内容的要点是：{core_a}，并且{core_b}。"
        else:
            base = f"{topic}这段内容强调把动作做轻、节奏做稳，让事情更容易持续推进。"

    base = re.sub(r"\s+", " ", base).strip().rstrip("。；;") + "。"
    if len(base) > 45:
        base = base.replace("，，", "，").strip()
        if len(base) > 45:
            base = base[:45].rstrip("，。；;") + "…"
    if len(base) < 25:
        base = (base.rstrip("。") + "，更适合作为内容预览导语。").strip()
        if len(base) > 45:
            base = base[:45].rstrip("，。；;") + "…"
    return base


def extract_key_points(text: str, n: int = 3) -> List[str]:
    _, body = _extract_title_and_body(text)
    body = _clean_text(body)
    sents = _split_sentences(body)
    if not sents:
        return ["（未检测到信息点）"]

    def score(s: str) -> float:
        base = 0.0
        L = len(s)
        if 14 <= L <= 55:
            base += 2.0
        elif 8 <= L <= 80:
            base += 1.0
        boosters = ["最", "尤其", "适合", "建议", "可以", "先", "再", "最后", "因为", "所以", "这样", "反而", "更"]
        base += sum(0.4 for b in boosters if b in s)
        base += 0.2 * len(re.findall(r"\d+", s))
        return base

    scored = sorted(((score(s), s) for s in sents), key=lambda x: x[0], reverse=True)
    picked: List[str] = []
    for _, s in scored:
        s = s.strip()
        if not s:
            continue
        if any(s == p for p in picked):
            continue
        if len(s) > 90:
            s = s[:90].rstrip("，。；;") + "…"
        picked.append(s)
        if len(picked) >= n:
            break

    while len(picked) < n:
        picked.append("（可补充更多细节点：场景、步骤、收获）")
    return picked


def _tone_pack(style: str) -> Dict[str, List[str]]:
    if style == "正式":
        return {
            "hook": ["", ""],
            "cta": ["", ""],
            "connector": ["此外", "同时", "因此", "最后"],
        }
    if style == "活泼":
        return {
            "hook": ["直接上干货。", "这份内容我给你整理好了。"],
            "cta": ["如果你也遇到类似情况，先试一版再说。", "想要更细的清单/模板，我也可以继续整理。"],
            "connector": ["然后", "接着", "再来", "最后"],
        }
    if style == "简洁":
        return {
            "hook": ["要点如下。", "浓缩版如下："],
            "cta": ["可直接按此执行。", "后续按反馈微调即可。"],
            "connector": ["并且", "同时", "最后"],
        }
    return {
        "hook": ["结论先说：", "你可能也遇到过："],
        "cta": ["把这条存下来，下一次直接照着用。", "如果有用，记得收藏/转发给需要的人。"],
        "connector": ["重点是", "更关键的是", "最后"],
    }


def _audience_tips(audience: str) -> Dict[str, str]:
    if audience == "学生":
        return {
            "focus": "更强调可执行步骤与低门槛",
            "tone": "更轻松直接",
        }
    if audience == "职场人":
        return {
            "focus": "更强调效率、稳定与可复用",
            "tone": "更克制、信息密度更高",
        }
    return {
        "focus": "更强调易懂与场景共鸣",
        "tone": "更自然中性",
    }


def _length_config(length: str) -> Dict[str, int]:
    if length == "短版":
        return {"bullets": 3, "paras": 2}
    if length == "扩展版":
        return {"bullets": 6, "paras": 5}
    return {"bullets": 4, "paras": 3}


def _hashtags(keywords: List[str], max_n: int = 4) -> str:
    kws = [k for k in keywords if len(k) <= 6]
    kws = kws[:max_n]
    if not kws:
        return ""
    return " ".join(f"#{k}" for k in kws)


def rewrite_content(
    text: str,
    params: RewriteParams,
    reference_style: Dict[str, str | float | int | bool] | None = None,
) -> str:
    src_title, body = _extract_title_and_body(text)
    body = _clean_text(body)

    keywords = _top_keywords(text, k=8)
    points = extract_key_points(text, n=3)
    aud = _audience_tips(params.audience)
    lc = _length_config(params.length)

    def compress_point(s: str) -> str:
        s = re.sub(r"\s+", " ", s).strip()
        s = s.rstrip("。；;！!")
        if len(s) > 40:
            s = s[:40].rstrip("，、") + "…"
        return s

    p1, p2, p3 = [compress_point(p) for p in points[:3]]
    hashtags = _hashtags(keywords)
    summary = generate_one_line_summary(text).rstrip("。…")
    ref = reference_style or {}

    def style_profile() -> Dict[str, str | int | bool]:
        if params.style == "正式":
            return {"mode": "formal", "short": False, "punchy": False}
        if params.style == "活泼":
            return {"mode": "playful", "short": False, "punchy": False}
        if params.style == "简洁":
            return {"mode": "concise", "short": True, "punchy": True}
        return {"mode": "viral", "short": True, "punchy": True}

    sp = style_profile()

    def audience_profile() -> Dict[str, str | bool]:
        if params.audience == "学生":
            return {"focus": "低门槛可执行", "tone": "轻松", "need_logic": False}
        if params.audience == "职场人":
            return {"focus": "效率与稳定复用", "tone": "克制", "need_logic": True}
        return {"focus": "共鸣与易懂", "tone": "自然", "need_logic": False}

    ap = audience_profile()

    def emoji_once() -> str:
        if params.style != "活泼":
            return ""
        if params.platform in {"小红书", "抖音"}:
            seed = abs(hash(f"{params.platform}|{params.output_format}|{params.audience}|{summary}")) % 3
            return ["😭", "🥹", "✨"][seed]
        return ""

    def playful_filler() -> str:
        if params.style != "活泼":
            return ""
        seed = abs(hash(f"{params.platform}|{params.output_format}|{params.audience}|{p2}")) % 4
        return ["说真的", "其实", "说白了", "直接"][seed]

    def tune_sentence(s: str) -> str:
        s = re.sub(r"\s+", " ", s).strip()
        if sp.get("short") or ref.get("sentence_len_band") == "短句":
            s = re.sub(r"[，,；;]", "，", s)
            parts = [p.strip() for p in s.split("，") if p.strip()]
            if len(parts) >= 3:
                s = "，".join(parts[:2]) + "。"
        elif (not sp.get("short")) and ref.get("sentence_len_band") == "长句":
            if "，" not in s and len(s) <= 18:
                s = s.rstrip("。") + "，节奏会更顺。"
        return s

    def clamp_sentence(s: str, max_len: int) -> str:
        s2 = re.sub(r"\s+", " ", s).strip()
        if len(s2) <= max_len:
            return s2
        return s2[:max_len].rstrip("，。；;") + "…"

    def to_style(s: str) -> str:
        s = re.sub(r"\s+", " ", s).strip()
        if sp["mode"] == "formal":
            s = s.replace("真的", "").replace("超", "很").replace("太", "很")
            s = s.replace("说真的", "坦白说")
            s = s.replace("别", "不要")
        elif sp["mode"] == "playful":
            if not re.search(r"[！!？?]$", s):
                if "吗" in s or "？" in s or "?" in s:
                    pass
                else:
                    s = s.rstrip("。") + "。"
        elif sp["mode"] == "concise":
            s = re.sub(r"[，,；;]", "，", s)
            s = clamp_sentence(s, 32)
        else:
            s = re.sub(r"[，,；;]", "，", s)
            s = clamp_sentence(s, 30)
            if not re.search(r"[！!？?。]$", s):
                s += "！"
        return s

    def add_audience_signal(paragraph: str) -> str:
        if params.audience == "学生":
            return paragraph.replace("先把最关键的一步做稳", "先从最小的一步开始做稳").replace("再慢慢加量", "再一点点加")
        if params.audience == "职场人":
            return paragraph.replace("更稳", "更稳定").replace("更好坚持", "更可持续")
        return paragraph

    def pick_opening(platform: str) -> str:
        opening_pref = ref.get("opening_type") if ref else None
        if platform == "小红书":
            starters = [
                "我最近发现，很多时候不是不努力，而是负担太重。",
                "以前我总觉得要做得很满才算认真，反而更容易断。",
                "如果你也有这种情况：越用力越不稳定，可能可以换个方式。",
            ]
            if opening_pref == "结论前置开头":
                starters = ["结论先说：把关键做轻，反而更稳。"]
            elif opening_pref == "痛点场景开头":
                starters = ["最难受的是：越想做得好，越容易在中途崩。"]
            elif opening_pref == "轻分享开头":
                starters = ["这条我就轻轻分享一下：把动作做轻，真的更稳。"]
            elif opening_pref == "个人经历开头":
                starters = ["我最近真的被这个问题折腾过一阵子。"]
            if sp["mode"] in {"concise", "viral"} or ref.get("tone") == "直接结论型":
                starters = ["结论先说：把关键做轻，反而更稳。"]
            if ref.get("more_colloquial"):
                starters = ["说真的，做轻一点反而更稳。"]
            return starters[0]
        if platform == "微博":
            starters = [
                "结论：把关键做轻，反而更稳。",
                "别用力过猛，先把一步做稳。",
                "少一点，反而更好坚持。",
            ]
            if ref.get("more_share_like"):
                starters = ["我最近的体会：少一点，反而更稳。"]
            return starters[0]
        starters = [
            "别硬扛了，先把这一步做轻。",
            "你越用力，越容易断；把动作做轻，反而更稳。",
            "别划走，这个真的省力。",
        ]
        if sp["mode"] == "formal" or ref.get("tone") == "中性":
            starters = ["把关键做轻，执行反而更稳。"]
        return starters[0]

    def xhs_article() -> str:
        title_line = src_title or "分享｜一份更轻、更稳的写法"
        opener = pick_opening("小红书")
        if sp["mode"] == "viral":
            opener = "我把一个动作做轻之后，反而更稳、更好坚持。"
        if sp["mode"] == "formal":
            opener = "我把原来的流程做了简化，整体更稳定。"
        if sp["mode"] == "playful":
            opener = opener.rstrip("。") + emoji_once()

        def student_ctx() -> str:
            return "早八、赶课、自习、备考、宿舍作息"

        def office_ctx() -> str:
            return "通勤、上班前、会议、工作日节奏、下班后没精力"

        ctx = ""
        if params.audience == "学生":
            ctx = student_ctx()
        elif params.audience == "职场人":
            ctx = office_ctx()

        ending_pref = ref.get("ending_type") if ref else None
        if ending_pref == "轻互动":
            ending_line = "你更容易卡在哪一步？我看看能不能给你一个更顺的写法。"
        elif ending_pref == "留钩子":
            ending_line = "后面我再把更细的清单补一版，方便直接照抄。"
        elif ending_pref == "直接总结":
            ending_line = "一句话总结：先做稳，再加量。"
        else:
            ending_line = "如果你也在找更省力的方式，可以先从这一步开始。"

        if params.style == "正式":
            ending_line = ending_line.replace("照抄", "复用").replace("帮你", "协助你").replace("我看能不能", "可以")

        def join_paras(items: List[str]) -> str:
            pref = ref.get("paragraph_preference") if ref else "中等段落"
            if pref == "更适合连续表达":
                return "\n\n".join(["".join(items[:2]), *items[2:]]).strip()
            if pref == "更适合短段":
                return "\n\n".join(items).strip()
            return "\n\n".join(items).strip()

        opening_type = ref.get("opening_type") if ref else None
        skeleton = "方法分享型"
        if opening_type == "个人经历开头":
            skeleton = "个人体验型"
        elif opening_type == "结论前置开头":
            skeleton = "轻结论型"
        elif opening_type == "痛点场景开头":
            skeleton = "个人体验型"
        elif opening_type == "轻分享开头":
            skeleton = "方法分享型"

        if not reference_style:
            skeleton = "个人体验型"

        if skeleton == "个人体验型":
            p_a = add_audience_signal(to_style(tune_sentence(f"{opener}{summary}。")))
            p_b = add_audience_signal(to_style(tune_sentence(f"{playful_filler()}我踩过的坑是：{p1}。一忙起来（{ctx or '日常节奏'}）就更容易出问题。")))
            p_c = add_audience_signal(to_style(tune_sentence(f"后来我把重点改成：{p2}。先把一步做稳，再慢慢加细节。")))
            p_d = add_audience_signal(to_style(tune_sentence(f"变化最明显的是：{p3}。")))
            paras = [p_a, p_b, p_c, p_d, to_style(ending_line)]
        elif skeleton == "方法分享型":
            p_a = add_audience_signal(to_style(tune_sentence(f"{opener}{summary}。")))
            p_b = add_audience_signal(to_style(tune_sentence(f"我现在会这样写：{p2}。")))
            p_c = add_audience_signal(to_style(tune_sentence("我更喜欢先把影响因素减下来：节奏稳了，后面再加细节也不迟。")))
            p_d = add_audience_signal(to_style(tune_sentence(f"在{ctx or '日常节奏'}里，这样写更不容易跑偏：先做最小版本，再慢慢加。")))
            p_e = "后面我也可以继续整理一版更具体的清单，方便直接复用。"
            if params.style == "活泼":
                p_e = p_e.rstrip("。") + emoji_once()
            paras = [p_a, p_b, p_c, p_d, to_style(p_e)]
        else:
            p_a = add_audience_signal(to_style(tune_sentence(f"{opener}{summary}。")))
            p_b = add_audience_signal(to_style(tune_sentence("很多时候不是不努力，而是一上来把动作压得太重。")))
            p_c = add_audience_signal(to_style(tune_sentence(f"举个场景：在（{ctx or '日常节奏'}）里，最容易掉链子的是细节堆太多。")))
            p_d = add_audience_signal(to_style(tune_sentence(f"你可以先这样做：{p2}。先做稳，再加量。")))
            paras = [p_a, p_b, p_c, p_d, to_style(ending_line)]

        if params.length == "短版":
            paras = paras[:4]
        elif params.length == "扩展版":
            extra = add_audience_signal(to_style(tune_sentence("我后来才明白：稳定不是靠狠，而是靠能重复的节奏。")))
            paras = paras[:2] + [extra] + paras[2:]

        out = join_paras([p for p in paras if p and p.strip()])
        if hashtags:
            out = out + "\n\n" + hashtags
        return out

    def xhs_caption() -> str:
        head = pick_opening("小红书")
        if sp["mode"] == "viral":
            head = "我终于找到一个更稳的写法。"
        body_line = to_style(tune_sentence(f"{p2}。{p3}。"))
        tail = "如果你也有同样困扰，可以先从这一步开始。"
        if params.length == "短版":
            tail = "先从这一步开始。"
        if sp["mode"] == "playful":
            tail = tail.replace("可以", "不妨")
        out = "\n".join([to_style(head), body_line, to_style(tail)]).strip()
        if hashtags:
            out = out + "\n" + hashtags
        return out

    def xhs_script() -> str:
        lines: List[str] = []
        opener = "如果你也总是越用力越不稳，听我一句。"
        if sp["mode"] == "formal":
            opener = "如果你也在执行上反复，可以试试这个更轻的版本。"
        if sp["mode"] == "viral":
            opener = "别再用力过猛了，真的会更容易断。"
        lines.append(to_style(opener))
        lines.append(to_style(tune_sentence(f"问题通常出在：{p1}。")))
        lines.append(to_style(tune_sentence(f"我做的调整是：{p2}。")))
        lines.append(to_style("很简单："))
        if params.audience == "学生":
            lines.append(to_style("先从最小的一步开始。"))
            lines.append(to_style("只要做到 20 分钟也算完成。"))
        elif params.audience == "职场人":
            lines.append(to_style("先固定一个最小可复用流程。"))
            lines.append(to_style("把变量压到最少，稳定产出。"))
        else:
            lines.append(to_style("先把最关键的一步做稳。"))
            lines.append(to_style("再慢慢加细节。"))
        if params.length != "短版":
            lines.append(to_style("最后把内容写成一条可复用清单。"))
        lines.append(to_style(tune_sentence(f"你会发现：{p3}。")))
        end = "想要更完整的一版，我下次再整理出来。"
        if sp["mode"] == "concise":
            end = "先做稳，再加量。"
        lines.append(to_style(end))
        if hashtags:
            lines.append(hashtags)
        return "\n".join([l for l in lines if l.strip()]).strip()

    def weibo_caption() -> str:
        lead = pick_opening("微博")
        if sp["mode"] == "playful":
            lead = "一句话：少一点，反而更稳。"
        if sp["mode"] == "formal":
            lead = "结论：降低复杂度，稳定性会更高。"
        if sp["mode"] == "viral":
            lead = "越用力越崩，真的不是你不够努力。"

        if params.output_format == "图文文案":
            main = to_style(tune_sentence(f"{p1}。{p2}。{p3}。"))
            if params.length == "扩展版":
                main = "\n".join(
                    [
                        to_style(tune_sentence(f"{p1}。")),
                        to_style(tune_sentence(f"{p2}。")),
                        to_style(tune_sentence(f"{p3}。")),
                    ]
                )
        else:
            main = to_style(tune_sentence(f"{p2}。{p3}。"))
            if params.length == "短版":
                main = to_style(tune_sentence(f"{p2}。"))

        if params.audience == "职场人":
            tail = "你最想先优化哪个环节？"
        else:
            tail = "你现在最想先改哪一步？"
        tags = hashtags or "#内容改写 #写作辅助"
        return "\n".join([to_style(f"{lead}{main}".strip()), to_style(tail), tags]).strip()

    def douyin_caption() -> str:
        head = pick_opening("抖音")
        if sp["mode"] == "playful":
            head = "来，给你一条更省力的版本🙂"
        if sp["mode"] == "formal":
            head = "把关键做轻，执行反而更稳。"
        if sp["mode"] == "viral":
            head = "别再硬撑了，先把这一步做轻。"

        if params.length == "短版":
            core = to_style(tune_sentence(f"{p2}。"))
        else:
            core = to_style(tune_sentence(f"{p2}。{p3}。"))

        if params.audience == "学生":
            cta2 = "先做 20 分钟版本，别逼太狠。"
        elif params.audience == "职场人":
            cta2 = "把流程做轻，稳定输出更重要。"
        else:
            cta2 = "先把一步做稳，后面再加。"

        if sp["mode"] == "viral":
            cta2 = "收藏一下，下次照着做。"
        tags = hashtags or "#写作 #效率"
        return "\n".join([to_style(head), core, to_style(cta2), tags]).strip()

    def douyin_script() -> str:
        opener = "你先别划走，我用 10 秒讲清楚。"
        if sp["mode"] == "formal":
            opener = "我用更清晰的方式讲一遍。"
        if sp["mode"] == "playful":
            opener = "听我一句，这个真的省力🙂"
        if sp["mode"] == "viral":
            opener = "别硬扛了，照这个做会更稳。"

        lines: List[str] = []
        lines.append(to_style(opener))
        lines.append(to_style(tune_sentence(f"很多人卡住，是因为：{p1}。")))
        lines.append(to_style(tune_sentence(f"我后来换成这样做：{p2}。")))
        lines.append(to_style("怎么落地？"))
        if params.audience == "学生":
            lines.append(to_style("先从最小的一步开始。"))
            lines.append(to_style("能坚持 20 分钟就算完成。"))
        elif params.audience == "职场人":
            lines.append(to_style("先固定一个最小流程。"))
            lines.append(to_style("把变量压到最少，稳定产出。"))
        else:
            lines.append(to_style("先把最关键的一步做稳。"))
            lines.append(to_style("再把动作拆小，别一次加太多。"))
        if params.length != "短版":
            lines.append(to_style("最后把内容写成一条可复用清单，下次直接照着做。"))
        if params.length == "扩展版":
            lines.append(to_style("加一句前后对比：变化会更直观。"))
        lines.append(to_style(tune_sentence(f"做下来你会发现：{p3}。")))
        end = "如果你也卡在这里，先把一步做稳。"
        if sp["mode"] == "viral":
            end = "别硬扛了，先做稳再加量。"
        if sp["mode"] == "concise":
            end = "先做稳。再加量。"
        lines.append(to_style(end))
        if hashtags:
            lines.append(hashtags)
        if sp.get("short") or ref.get("sentence_len_band") == "短句":
            lines = [re.sub(r"[，,；;]", "，", l).replace("，，", "，").strip() for l in lines]
        return "\n".join([l for l in lines if l.strip()]).strip()

    if params.platform == "小红书":
        if params.output_format == "图文文案":
            return xhs_article()
        if params.output_format == "发布配文":
            return xhs_caption()
        if params.output_format == "短视频脚本":
            return xhs_script()

    if params.platform == "微博":
        if params.output_format == "发布配文":
            return weibo_caption()
        if params.output_format == "图文文案":
            return weibo_caption()

    if params.platform == "抖音":
        if params.output_format == "发布配文":
            return douyin_caption()
        if params.output_format == "短视频脚本":
            return douyin_script()
        if params.output_format == "图文文案":
            return douyin_caption()

    title_line = src_title or "改写稿"
    if params.output_format == "短视频脚本":
        return douyin_script()
    if params.output_format == "发布配文":
        return weibo_caption()
    return xhs_article()


def generate_title_suggestions(text: str, params: RewriteParams, n: int = 5) -> List[str]:
    src_title, body = _extract_title_and_body(text)
    keywords = _top_keywords(text, k=10)
    kws = [k for k in keywords if k and k not in {"标题", "围绕", "核心", "结果", "方法", "思路", "做法", "重点"}]
    kw1 = kws[0] if len(kws) >= 1 else "这件事"
    kw2 = kws[1] if len(kws) >= 2 else "节奏"
    kw3 = kws[2] if len(kws) >= 3 else "清单"

    title_hint = ""
    if src_title:
        t = re.sub(r"[“”\"「」『』（）()【】\[\]]", "", src_title).strip()
        t = re.sub(r"^标题[:：]\s*", "", t).strip()
        t = re.sub(r"\s+", " ", t)
        if "标题" not in t and 4 <= len(t) <= 18:
            title_hint = t

    def audience_tag() -> str:
        if params.audience == "学生":
            return "学生"
        if params.audience == "职场人":
            return "上班族"
        return "普通人"

    def style_tag() -> str:
        if params.style == "正式":
            return "更稳"
        if params.style == "活泼":
            return "更轻松"
        if params.style == "简洁":
            return "更省事"
        return "更好传播"

    def format_tag() -> str:
        if params.output_format == "短视频脚本":
            return "口播"
        if params.output_format == "发布配文":
            return "配文"
        return "图文"

    base_pool: List[str] = []
    if params.platform == "小红书":
        base_pool = [
            f"我把{kw1}做轻之后，真的更稳了",
            f"以前我也总是越用力越乱，后来我改成这样",
            f"{audience_tag()}也能用的{kw1}写法：先把一步做稳",
            f"{kw1}别硬扛：把{kw2}调顺就好",
            f"一份更省力的{kw3}：照着做就不容易跑偏",
            f"如果你也卡在{kw1}上，可以先从这一点开始",
        ]
        if params.style == "传播感更强":
            base_pool += [
                f"别再用力过猛了：{kw1}做轻反而更稳",
                f"我踩过的坑：{kw1}越做越乱，其实只要改这一点",
            ]
    elif params.platform == "微博":
        base_pool = [
            f"结论：{kw1}做轻，反而更稳",
            f"{kw1}别太用力：把{kw2}调顺就行",
            f"少一点，反而更容易坚持",
            f"{audience_tag()}也适用：先把一步做稳",
            f"今天的提醒：别硬撑，先做稳再加",
            f"{kw1}卡住时，先删掉一个变量",
        ]
        if params.style == "传播感更强":
            base_pool += [
                "越用力越崩？不是你不行，是节奏不对",
                "别卷了：先做稳，才有后面的提升",
            ]
    else:
        if params.output_format == "短视频脚本":
            base_pool = [
                f"口播开场：{kw1}总坚持不了？先把这一步做稳",
                f"视频选题：为什么{kw1}越用力越容易断",
                f"一句话讲清：{kw1}做轻，反而更稳",
                f"10 秒讲完：把{kw2}调顺，你就能坚持下去",
                f"口播提纲：{audience_tag()}也能用的省力节奏",
                f"你先别划走：{kw1}卡住的人一定要看",
            ]
        else:
            base_pool = [
                f"别划走：{kw1}做轻，反而更稳",
                f"你以为要很狠？其实{kw1}可以更省事",
                f"{kw1}总坚持不了？先把这一步做稳",
                f"视频配文：{audience_tag()}也能用的省力节奏",
                f"把{kw2}调顺，很多事就不那么难了",
                f"收藏：一条更稳的{kw1}写法",
            ]

    if title_hint:
        base_pool.append(f"{title_hint}：我后来这样改，反而更稳")

    seed = abs(hash(f"{params.platform}|{params.output_format}|{params.style}|{params.audience}|{kw1}|{kw2}|{kw3}|{title_hint}"))
    shift = seed % max(1, len(base_pool))
    rotated = base_pool[shift:] + base_pool[:shift]

    def post_process(t: str) -> str:
        t = re.sub(r"\s+", " ", t).strip()
        t = t.replace("标题", "")
        t = t.replace("围绕", "")
        t = t.replace("核心", "")
        t = t.replace("结果", "")
        t = t.replace("方法", "")
        t = t.replace("思路", "")
        t = t.replace("做法", "")
        t = t.replace("重点", "")
        t = re.sub(r"[：:]\s*$", "", t).strip()
        if params.style == "正式":
            t = t.replace("真的", "").replace("别", "不要")
        if params.style == "活泼" and params.platform in {"小红书", "抖音"}:
            if not re.search(r"[！!？?]$", t):
                t = t + "！"
        if params.style == "简洁":
            if len(t) > 22:
                t = t[:22].rstrip("，。；;") + "…"
        if params.style == "传播感更强":
            if "？" not in t and "!" not in t and "！" not in t:
                t = t + "？"
        return t

    titles: List[str] = []
    for t in rotated:
        tt = post_process(t)
        if not tt or tt in titles:
            continue
        titles.append(tt)
        if len(titles) >= 5:
            break

    while len(titles) < 5:
        titles.append(post_process(f"{kw1}做轻一点，{style_tag()}更好坚持"))
    return titles[:5]


def generate_optimization_suggestions(text: str, params: RewriteParams) -> List[str]:
    _, body = _extract_title_and_body(text)
    body = _clean_text(body)
    sents = _split_sentences(body)
    if not sents:
        return [
            "问题：开头信息点不够集中  \n原句：—  \n建议改成：先用一句话给结论，再补一条最关键的理由。",
            "问题：动作描述不够具体  \n原句：—  \n建议改成：把“更努力/更自律”换成可执行动作（例如先做 20 分钟）。",
            "问题：结尾缺少收束  \n原句：—  \n建议改成：用一句结果/收益收尾，再加一句轻量行动提示。",
        ]

    uniq: List[str] = []
    for s in sents:
        s2 = re.sub(r"\s+", " ", s).strip()
        if 8 <= len(s2) <= 120 and s2 not in uniq:
            uniq.append(s2)

    first = uniq[0] if uniq else ""
    long_sent = max(uniq, key=lambda x: len(x)) if uniq else ""
    mid = uniq[len(uniq) // 2] if len(uniq) >= 3 else (uniq[1] if len(uniq) >= 2 else "")

    def tighten(s: str) -> str:
        s = s.strip().rstrip("。；;！!")
        s = re.sub(r"\s+", " ", s)
        s = re.sub(r"^(以前|后来|最近|其实|我觉得|我发现)\s*", "", s)
        return s

    def to_platform(s: str) -> str:
        s = tighten(s)
        if params.platform == "微博":
            s = re.sub(r"[，,、；;]", "，", s)
            if len(s) > 38:
                s = s[:38].rstrip("，。；;") + "…"
            return s + "。"
        if params.platform == "抖音":
            s = re.sub(r"[，,；;]", "，", s)
            if len(s) > 32:
                s = s[:32].rstrip("，。；;") + "…"
            return s + "。"
        if len(s) > 60:
            s = s[:60].rstrip("，。；;") + "…"
        return s + "。"

    def to_audience(s: str) -> str:
        s = tighten(s)
        if params.audience == "学生":
            s = s.replace("持续施压", "逼自己").replace("执行", "坚持")
            if "先" not in s and "一步" not in s and "分钟" not in s:
                s = s + "（先做 20 分钟也算完成）"
        elif params.audience == "职场人":
            s = s.replace("更好坚持", "更可持续").replace("轻松", "更省成本")
            if "效率" not in s and "稳定" not in s:
                s = s + "（更稳定、更省时间）"
        else:
            s = s.replace("变量", "影响因素")
        return s

    def to_style(s: str) -> str:
        if params.style == "简洁":
            s = re.sub(r"[，,；;]", "，", s)
            if len(s) > 36:
                s = s[:36].rstrip("，。；;") + "…"
        if params.style == "传播感更强":
            if not re.search(r"[！!？?]$", s):
                s = s.rstrip("。") + "！"
        if params.style == "正式":
            s = s.replace("别", "不要").replace("真的", "")
        return s

    def compose(s: str) -> str:
        return to_style(to_platform(to_audience(s)))

    def rewrite_opening(s: str) -> str:
        s = tighten(s)
        if params.platform == "小红书":
            k1 = _top_keywords(text, k=1)
            head = k1[0] if k1 else "这件事"
            if params.audience == "学生":
                return compose(f"最近我在{head}上踩过坑：{s}，尤其是早八/赶课那种时候更明显，所以我把写法改成更轻、更稳。")
            if params.audience == "职场人":
                return compose(f"最近我在{head}上踩过坑：{s}，通勤+工作日节奏一上来就容易崩，所以我把写法改成更轻、更稳。")
            return compose(f"最近我在{head}上踩过坑：{s}，所以我把写法改成更轻、更稳。")
        if params.platform == "微博":
            if params.audience == "职场人":
                return compose(f"结论：{s}。工作日想稳定输出，先把一步做稳。")
            return compose(f"结论：{s}。把动作做轻，反而更稳。")
        if params.output_format == "短视频脚本":
            return compose(f"别划走：{s}。先把一步做稳，后面才有提升。")
        return compose(f"别硬扛了：{s}。先把一步做稳。")

    def rewrite_long(s: str) -> str:
        s = tighten(s)
        parts = re.split(r"[，,；;]", s)
        parts = [p.strip() for p in parts if p.strip()]
        if len(parts) >= 2:
            a = parts[0]
            b = "，".join(parts[1:])[:28].rstrip("，")
            if params.platform == "微博":
                return compose(f"{a}。{b}。")
            if params.platform == "抖音":
                return compose(f"{a}。{b}。")
            return compose(f"{a}，{b}。")
        return compose(s)

    def rewrite_closing(s: str) -> str:
        s = tighten(s)
        if params.platform == "小红书":
            if params.audience == "学生":
                return compose(f"{s}。你也可以先试一周：自习/备考只先做 20 分钟版本，把一步做稳，再慢慢加。")
            if params.audience == "职场人":
                return compose(f"{s}。你也可以先试一周：通勤/开会前就做“最小版本”，把一步做稳，再加细节。")
            return compose(f"{s}。你也可以先试一周，把最关键的一步做稳，后面再加细节。")
        if params.platform == "微博":
            return compose(f"{s}。你现在最想先改哪一句？")
        if params.output_format == "短视频脚本":
            return compose(f"{s}。你照着念一遍就会顺很多。")
        return compose(f"{s}。配图/配视频发出去就够用了。")

    out: List[str] = []
    if first:
        out.append(
            "问题：开头铺垫偏多，重点不够集中  \n"
            f"原句：{first}  \n"
            f"建议改成：{rewrite_opening(first)}"
        )
    if long_sent and long_sent != first:
        out.append(
            "问题：句子过长，信息堆叠导致阅读吃力  \n"
            f"原句：{long_sent}  \n"
            f"建议改成：{rewrite_long(long_sent)}"
        )
    if mid and mid not in {first, long_sent}:
        out.append(
            "问题：结尾缺少收束与行动提示，发布感不够  \n"
            f"原句：{mid}  \n"
            f"建议改成：{rewrite_closing(mid)}"
        )
    while len(out) < 3:
        out.append(
            "问题：表达偏抽象，缺少可执行动作  \n"
            "原句：—  \n"
            f"建议改成：{compose('先把动作写具体：先做 20 分钟/先完成 1 步，再考虑加量。')}"
        )
    return out[:3]


def build_export_bundle(
    source_text: str,
    params: RewriteParams,
    summary: str,
    key_points: List[str],
    rewritten: str,
    titles: List[str],
    suggestions: List[str],
) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines: List[str] = []
    lines.append("AI Content Rewriter - 内容包导出（TXT）")
    lines.append(f"导出时间：{now}")
    lines.append("")
    lines.append("【原文】")
    lines.append(source_text.strip())
    lines.append("")
    lines.append("【参数】")
    lines.append(f"平台：{params.platform}")
    lines.append(f"输出形式：{params.output_format}")
    lines.append(f"风格：{params.style}")
    lines.append(f"长度：{params.length}")
    lines.append(f"受众：{params.audience}")
    lines.append("")
    lines.append("【一句话摘要】")
    lines.append(summary)
    lines.append("")
    lines.append("【核心信息点】")
    for p in key_points:
        lines.append(f"- {p}")
    lines.append("")
    lines.append("【改写结果】")
    lines.append(rewritten)
    lines.append("")
    lines.append("【标题建议】")
    for t in titles:
        lines.append(f"- {t}")
    lines.append("")
    lines.append("【优化建议】")
    for s in suggestions:
        lines.append(f"- {s}")
    lines.append("")
    return "\n".join(lines).strip() + "\n"


def _read_sample(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except Exception:
        return ""


def main() -> None:
    st.set_page_config(page_title="AI Content Rewriter", layout="wide")

    st.title("AI Content Rewriter")
    st.subheader("中文内容改写与多平台适配原型")
    st.markdown(
        """
轻量中文写作辅助：多平台改写、标题建议、摘要与信息点提炼、表达优化提示。  
支持小红书 / 微博 / 抖音，覆盖图文文案、发布配文与短视频脚本。
        """.strip()
    )
    st.markdown("A rule-based prototype：平台风格由内置规则库控制；参考文案仅作轻量风格参考；离线运行，不依赖外部 API。")

    with st.sidebar:
        st.markdown("### AI Content Rewriter")
        st.markdown("中文内容改写与写作辅助（rule-based prototype）。")
        st.markdown("**使用步骤**")
        st.markdown(
            """
1. 粘贴原文或加载示例文案  
2. 选择平台、输出形式、风格、长度、受众  
3. 点击「开始改写」查看摘要、信息点、改写稿与标题建议  
4. 下载内容包（TXT）
            """.strip()
        )
        st.markdown("**局限性说明**")
        st.markdown(
            """
- 规则/模板方法（非大模型）  
- 不调用外部 API  
- 结果用于写作辅助与结构参考
            """.strip()
        )

    st.markdown("## 原文输入区")
    c1, c2 = st.columns([1, 1])
    with c1:
        if st.button("加载示例文案（美妆类）", use_container_width=True):
            st.session_state["source_text"] = _read_sample(SAMPLE_BEAUTY_PATH)
    with c2:
        if st.button("加载示例文案（个人成长类）", use_container_width=True):
            st.session_state["source_text"] = _read_sample(SAMPLE_GROWTH_PATH)

    source_text = st.text_area(
        "粘贴原文（可包含“标题：xxx”）",
        key="source_text",
        height=260,
        placeholder="在这里粘贴你的中文内容…",
    )

    reference_text = st.text_area(
        "参考文案（可选）",
        key="reference_text",
        height=160,
        placeholder="可选：粘贴一段你喜欢的风格文本（轻量参考；不逐句复制；不保证显著改变结果）…",
    )

    st.markdown("## 改写参数设置")
    p1, p2, p3, p4, p5 = st.columns([1, 1, 1, 1, 1])
    with p1:
        platform = st.selectbox("平台选择", ["小红书", "微博", "抖音"], index=0)
    with p2:
        output_format = st.selectbox("输出形式选择", ["图文文案", "发布配文", "短视频脚本"], index=0)
    with p3:
        style = st.selectbox("风格选择", ["正式", "活泼", "简洁", "传播感更强"], index=2)
    with p4:
        length = st.selectbox("长度选择", ["短版", "标准版", "扩展版"], index=1)
    with p5:
        audience = st.selectbox("受众选择", ["普通大众", "学生", "职场人"], index=0)

    params = RewriteParams(
        platform=platform,
        output_format=output_format,
        style=style,
        length=length,
        audience=audience,
    )

    st.markdown("## 生成")
    generate = st.button("开始改写", type="primary", use_container_width=True)

    if generate:
        src = _clean_text(source_text or "")
        if not src.strip():
            st.markdown("请输入原文内容后再点击「开始改写」。")
            st.stop()

        ref_style = None
        if _clean_text(reference_text or "").strip():
            ref_style = analyze_reference_style(reference_text)

        summary = generate_one_line_summary(src)
        key_points = extract_key_points(src, n=3)
        rewritten = rewrite_content(src, params, reference_style=ref_style)
        titles = generate_title_suggestions(src, params, n=5)
        suggestions = generate_optimization_suggestions(src, params)

        st.session_state["result"] = {
            "summary": summary,
            "key_points": key_points,
            "rewritten": rewritten,
            "titles": titles,
            "suggestions": suggestions,
        }

    result = st.session_state.get("result")
    if result:
        st.markdown("## 输出结果")

        st.subheader("1. 一句话摘要")
        st.write(result["summary"])

        st.subheader("2. 核心信息点")
        for p in result["key_points"]:
            st.markdown(f"- {p}")

        st.subheader("3. 改写结果")
        st.text_area("改写后的中文内容", value=result["rewritten"], height=320)

        st.subheader("4. 标题建议")
        for t in result["titles"]:
            st.markdown(f"- {t}")

        st.subheader("5. 优化建议")
        for s in result["suggestions"]:
            st.markdown(f"- {s}")

        st.markdown("## 导出区")
        bundle_txt = build_export_bundle(
            source_text=_clean_text(source_text or ""),
            params=params,
            summary=result["summary"],
            key_points=result["key_points"],
            rewritten=result["rewritten"],
            titles=result["titles"],
            suggestions=result["suggestions"],
        )
        filename = f"ai_content_rewriter_bundle_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        st.download_button(
            "下载内容包（TXT）",
            data=bundle_txt.encode("utf-8"),
            file_name=filename,
            mime="text/plain",
            use_container_width=True,
        )


if __name__ == "__main__":
    main()


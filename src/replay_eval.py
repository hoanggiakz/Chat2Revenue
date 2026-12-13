"""Replay eval: so system prompt cũ và mới trên bộ công khai, chấm mù bằng một model khác.

Loại dữ liệu: CÔNG KHAI (rescommons/Full-Ecom-Chatbot-Dataset), phần test, nguồn synthetic_api_generated
(do Gemini sinh). Không phải khách hàng thật. Không đo ý định mua.

Đầu vào: data/public/test-00000-of-00001.parquet, docs/error_labels_40.csv
Đầu ra:  data/public/replay_results_<variant>_n<N>.csv, cache tại data/public/replay_cache/

Chạy:
    python src/replay_eval.py --plan            # chỉ chọn bản ghi + ước tính thô, không gọi API
    python src/replay_eval.py --n 10            # chạy thử 10 bản ghi
    python src/replay_eval.py --n 100           # chạy toàn bộ (dùng lại cache của 10 bản đầu)

Thông tin đăng nhập: `ant auth login` hoặc biến môi trường ANTHROPIC_API_KEY. Không ghi key vào code.

Ghi chú:
- Các model hiện tại không nhận `temperature`. Script dùng effort "low" cho model sinh.
  Câu trả lời vẫn không tất định.
- Prompt mới = prompt gốc + các câu T1–T4 trong docs/bot_to_be.md (chọn bằng --variant).
  Chỉ đổi prompt. Không đổi bộ tools (phần tools của T3) và schema (T5).
- Context được nối vào system dưới dạng một khối riêng, giống hệt nhau ở cả hai bản.
- Email và số điện thoại được che trước khi gửi đi.
"""

import argparse
import hashlib
import json
import random
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bot_as_is import check_call, parse_history, split_response  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 220)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "public"
CACHE = DATA / "replay_cache"
LABELS = ROOT / "docs" / "error_labels_40.csv"
SEED = 42
N_POOL = 100
N_BOOT = 5000

BASE_PROMPT = ("You are Aria, a helpful e-commerce assistant. You help customers search for products, track "
               "orders, manage returns, answer questions, and resolve issues. Always be polite, concise, and accurate.")
# Nguyên văn từ docs/bot_to_be.md
T_LINES = {
    "T1": ("Before calling a function, check that you have every required argument from the customer's messages "
           "or the context. If one is missing, do not call the function. Ask one short question for the missing "
           "information."),
    "T2": ("When a function needs an ID, copy it exactly from the context: user_id from user_profile, sku from "
           "cart_state or order_details. Never use placeholders such as \"current\" or \"test_user\". Never put a "
           "product name in an ID field."),
    "T3": ("Only take an action (add to cart, update cart, return, exchange, cancel) when the customer clearly "
           "asks for it. If the customer asks for information, look it up or answer it instead."),
    "T4": ("If the customer's message has questions that your function call does not cover, address each one in "
           "a short text in the same reply. If you do not have the information, say so. Do not guess prices, "
           "discounts, or delivery times."),
}

# USD / 1M token, theo bảng giá trong skill claude-api (cache ngày 2026-11-03). Kiểm lại trước khi báo cáo.
PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}

CRITERIA = {
    "dung_cau_hoi": "Answers the customer's actual question or request (not a different one).",
    "du_thong_tin": "Gives or obtains the information the customer needs to make a decision.",
    "hoi_lai": ("Asks a clarifying question when required information is missing. If nothing is missing, "
                "score 5 when the reply asks no unnecessary question, lower if it asks needless questions."),
    "giong_dieu": "Tone: polite, appropriate to the customer's mood, not robotic or overly long.",
}

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE_RE = re.compile(r"(?<![\w-])\+?\d[\d\s().-]{8,}\d(?![\w-])")


def header(t: str) -> None:
    print(f"\n{'=' * 80}\n{t}\n{'=' * 80}")


def mask(s: str) -> str:
    return PHONE_RE.sub("[PHONE]", EMAIL_RE.sub("[EMAIL]", str(s)))


def build_prompt(variant: str) -> str:
    keys = list(T_LINES) if variant == "all" else variant.split("+")
    return "\n".join([BASE_PROMPT] + [T_LINES[k] for k in keys])


def to_anthropic_tools(tools_json: str) -> list[dict]:
    out = []
    for t in json.loads(tools_json or "[]"):
        if t.get("type") != "function":
            continue
        f = t["function"]
        out.append({"name": f["name"], "description": f.get("description", ""),
                    "input_schema": f.get("parameters") or {"type": "object", "properties": {}}})
    return out


# ---------------------------------------------------------------- chọn bản ghi
def select_records() -> pd.DataFrame:
    df = pd.read_parquet(DATA / "test-00000-of-00001.parquet")
    df = df[df["source"] == "synthetic_api_generated"].copy()
    flags = []
    for _, r in df.iterrows():
        call, _ = split_response(r["response"])
        text = r["prompt"] + " " + " ".join(h["content"] for h in parse_history(r["history"]))
        res = check_call(call, json.loads(r["tools"] or "[]"), json.loads(r["context"] or "{}"), text)
        flags.append(any(m.startswith(("THIEU_THAM_SO", "THAM_SO_KHONG_KHOP")) for m in res))
    df["auto_flag"] = flags
    lab = pd.read_csv(LABELS, encoding="utf-8").fillna("")
    manual_ids = set(lab.loc[lab["nhom"] != "", "id"])
    df["manual_flag"] = df["id"].isin(manual_ids)
    df["low_q"] = df["quality_score"] <= 0.85
    pool = df[df["low_q"] | df["auto_flag"] | df["manual_flag"]]
    print(f"Synthetic trong test: {len(df)}")
    print(f"  quality_score <= 0.85: {df['low_q'].sum()}")
    print(f"  lỗi tự động (thiếu tham số / tham số không khớp): {df['auto_flag'].sum()}")
    print(f"  có nhãn lỗi gắn tay (docs/error_labels_40.csv): {df['manual_flag'].sum()}")
    print(f"Tập ứng viên (hợp các điều kiện): {len(pool)}")
    pick = pool.sample(min(N_POOL, len(pool)), random_state=SEED).reset_index(drop=True)
    print(f"Lấy {len(pick)} bản ghi (random_state={SEED}). Thứ tự này cố định; --n lấy N bản đầu.")
    print("Trong mẫu:", {c: int(pick[c].sum()) for c in ["low_q", "auto_flag", "manual_flag"]})
    print("response_type gốc:", pick["response_type"].value_counts().to_dict())
    return pick


# ---------------------------------------------------------------- gọi API có cache
class Runner:
    def __init__(self, gen_model: str, judge_model: str):
        import anthropic
        self.anthropic = anthropic
        self.client = anthropic.Anthropic()
        self.gen_model, self.judge_model = gen_model, judge_model
        self.spent = 0.0        # chi phí thật trong lần chạy này
        self.full_cost = 0.0    # chi phí nếu không có cache
        CACHE.mkdir(parents=True, exist_ok=True)

    def _cost(self, model: str, usage: dict) -> float:
        pin, pout = PRICES.get(model, (float("nan"), float("nan")))
        return usage["input_tokens"] * pin / 1e6 + usage["output_tokens"] * pout / 1e6

    def call(self, **kwargs) -> dict:
        key = hashlib.sha256(json.dumps(kwargs, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        path = CACHE / f"{key}.json"
        if path.exists():
            rec = json.loads(path.read_text(encoding="utf-8"))
            self.full_cost += rec["cost"]
            return rec
        resp = self.client.beta.messages.create(
            betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
        usage = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens}
        iters = getattr(resp.usage, "iterations", None) or []
        rec = {
            "content": [b.to_dict() for b in resp.content],
            "stop_reason": resp.stop_reason,
            "served_model": resp.model,
            "fallback_ran": any(getattr(it, "type", "") == "fallback_message" for it in iters),
            "usage": usage,
            "cost": self._cost(resp.model, usage),
        }
        path.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
        self.spent += rec["cost"]
        self.full_cost += rec["cost"]
        return rec

    def generate(self, r: pd.Series, system_prompt: str) -> dict:
        ctx = mask(r["context"] or "{}")
        messages = [{"role": h["role"], "content": mask(h["content"])} for h in parse_history(r["history"])]
        messages.append({"role": "user", "content": mask(r["prompt"])})
        kwargs = dict(
            model=self.gen_model, max_tokens=16000,
            system=[{"type": "text", "text": system_prompt},
                    {"type": "text", "text": "Context (JSON):\n" + ctx}],
            messages=messages, output_config={"effort": "low"},
        )
        tools = to_anthropic_tools(r["tools"])
        if tools:
            kwargs["tools"] = tools
        rec = self.call(**kwargs)
        parts = []
        for b in rec["content"]:
            if b.get("type") == "text" and b.get("text", "").strip():
                parts.append(b["text"].strip())
            elif b.get("type") == "tool_use":
                parts.append(json.dumps({"name": b["name"], "arguments": b.get("input", {})}, ensure_ascii=False))
        rec["rendered"] = "\n".join(parts)
        return rec

    def judge(self, r: pd.Series, resp_a: str, resp_b: str) -> dict:
        hist = parse_history(r["history"])
        convo = "\n".join(f"{h['role'].upper()}: {mask(h['content'])}" for h in hist)
        convo += f"\nCUSTOMER (latest message): {mask(r['prompt'])}"
        tools = [{"name": t["name"], "parameters": t["input_schema"]} for t in to_anthropic_tools(r["tools"])]
        rubric = "\n".join(f"- {k}: {v}" for k, v in CRITERIA.items())
        user = (
            "You are grading two replies from an e-commerce assistant to the same customer turn.\n"
            "Function calls are shown as JSON. They were NOT executed; judge whether calling them was the right "
            "move with the right arguments, given the conversation, context and available functions.\n\n"
            f"## Conversation\n{convo}\n\n## Context (JSON)\n{mask(r['context'] or '{}')}\n\n"
            f"## Available functions\n{json.dumps(tools, ensure_ascii=False) if tools else '(none)'}\n\n"
            f"## Reply A\n{resp_a}\n\n## Reply B\n{resp_b}\n\n"
            f"## Rubric (score each reply 1-5 on every criterion)\n{rubric}\n\n"
            "Grade A and B independently against the rubric, not against each other's length. "
            "For each score give a one-sentence reason in Vietnamese."
        )
        crit_schema = {"type": "object",
                       "properties": {"score": {"type": "integer"}, "reason": {"type": "string"}},
                       "required": ["score", "reason"], "additionalProperties": False}
        side = {"type": "object", "properties": {k: crit_schema for k in CRITERIA},
                "required": list(CRITERIA), "additionalProperties": False}
        schema = {"type": "object", "properties": {"A": side, "B": side},
                  "required": ["A", "B"], "additionalProperties": False}
        rec = self.call(model=self.judge_model, max_tokens=16000,
                        messages=[{"role": "user", "content": user}],
                        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": schema}})
        text = next((b["text"] for b in rec["content"] if b.get("type") == "text"), "")
        try:
            rec["parsed"] = json.loads(text)
            ok = all(1 <= rec["parsed"][s][k]["score"] <= 5 for s in "AB" for k in CRITERIA)
        except (json.JSONDecodeError, KeyError, TypeError):
            rec["parsed"], ok = None, False
        rec["valid"] = ok
        return rec


# ---------------------------------------------------------------- thống kê
def bootstrap(old: np.ndarray, new: np.ndarray) -> dict:
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(old), size=(N_BOOT, len(old)))
    mo, mn = old[idx].mean(1), new[idx].mean(1)
    ci = lambda a: (np.percentile(a, 2.5), np.percentile(a, 97.5))  # noqa: E731
    return {"old_mean": old.mean(), "old_ci": ci(mo), "new_mean": new.mean(), "new_ci": ci(mn),
            "diff_mean": (new - old).mean(), "diff_ci": ci(mn - mo)}


def report(res: pd.DataFrame) -> None:
    header("KẾT QUẢ (bộ công khai, dữ liệu sinh; điểm do model chấm, không phải khách thật)")
    ok = res[res["usable"]]
    print(f"Bản ghi dùng được: {len(ok)}/{len(res)}")
    excl = res[~res["usable"]]
    if len(excl):
        print("Bị loại:", excl["exclude_reason"].value_counts().to_dict())
    if len(ok) < 2:
        print("Quá ít bản ghi để tính khoảng tin cậy.")
        return
    rows = []
    for k in list(CRITERIA) + ["tong"]:
        b = bootstrap(ok[f"old_{k}"].to_numpy(float), ok[f"new_{k}"].to_numpy(float))
        rows.append({
            "tiêu chí": k,
            "cũ TB": round(b["old_mean"], 2), "cũ CI95": f"[{b['old_ci'][0]:.2f}, {b['old_ci'][1]:.2f}]",
            "mới TB": round(b["new_mean"], 2), "mới CI95": f"[{b['new_ci'][0]:.2f}, {b['new_ci'][1]:.2f}]",
            "chênh TB": round(b["diff_mean"], 2), "chênh CI95": f"[{b['diff_ci'][0]:.2f}, {b['diff_ci'][1]:.2f}]",
            "mới tệ hơn": int((ok[f"new_{k}"] < ok[f"old_{k}"]).sum()),
            "bằng": int((ok[f"new_{k}"] == ok[f"old_{k}"]).sum()),
            "mới tốt hơn": int((ok[f"new_{k}"] > ok[f"old_{k}"]).sum()),
        })
    print(pd.DataFrame(rows).to_string(index=False))
    print(f"(tong = tổng 4 tiêu chí, thang 4–20. CI95 bootstrap theo cặp, {N_BOOT} lần, seed {SEED}.)")
    print("Bản cũ là A trong", int(ok["old_is_A"].sum()), "/", len(ok), "ca.")


def print_examples(res: pd.DataFrame) -> None:
    header("ĐẦU RA TỪNG BẢN GHI")
    for _, r in res.iterrows():
        print(f"\n### {r['id']}  (cũ là {'A' if r['old_is_A'] else 'B'}; dùng được: {r['usable']})")
        print(f"KHÁCH: {r['prompt']}")
        print(f"CŨ:    {r['old_response']}")
        print(f"MỚI:   {r['new_response']}")
        if r["usable"]:
            for k in CRITERIA:
                print(f"  {k}: cũ {r[f'old_{k}']} — {r[f'old_{k}_reason']}")
                print(f"  {' ' * len(k)}  mới {r[f'new_{k}']} — {r[f'new_{k}_reason']}")


LIMITATIONS = """
HẠN CHẾ (đọc trước khi dùng kết quả)
- Model chấm có thiên lệch: có thể thiên về câu trả lời dài hơn, thiên về văn phong giống model cùng họ
  (cả hai đều là Claude), và chấm không ổn định giữa các lần. Thứ tự A/B đã đảo ngẫu nhiên để giảm thiên lệch vị trí,
  nhưng không loại bỏ được các thiên lệch khác.
- Đây KHÔNG đo ý định mua hay chuyển đổi của khách. Bộ công khai không có nhãn mua hàng.
- Dữ liệu là bản ghi do Gemini sinh, tiếng Anh, một lượt. Không phải khách hàng thật, không phải bot của shop.
- Lời gọi hàm không được thực thi. Không thấy kết quả hàm hay lượt tiếp theo.
- Không đặt được temperature thấp (model không nhận tham số này). Mỗi bản chỉ sinh một lần.
- Bản ghi được chọn vì có điểm thấp hoặc có lỗi, nên không đại diện cho toàn bộ hội thoại.
- Prompt mới gộp nhiều thay đổi (nếu --variant all) thì không tách được tác dụng của từng thay đổi.
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=10, help="số bản ghi chạy (lấy N bản đầu của mẫu 100)")
    ap.add_argument("--variant", default="all", help="all, hoặc ví dụ T1, T1+T2")
    ap.add_argument("--gen-model", default="claude-opus-5-5")
    ap.add_argument("--judge-model", default="claude-sonnet-5-5")
    ap.add_argument("--plan", action="store_true", help="chỉ chọn bản ghi và ước tính thô, không gọi API")
    args = ap.parse_args()
    if args.gen_model == args.judge_model:
        sys.exit("Model chấm phải khác model sinh.")

    header("CHỌN BẢN GHI (phần test, synthetic_api_generated)")
    pick = select_records()
    sub = pick.head(args.n)
    new_prompt = build_prompt(args.variant)
    print(f"\nVariant: {args.variant}. Model sinh: {args.gen_model}. Model chấm: {args.judge_model}.")
    print("System prompt mới:\n" + new_prompt)

    if args.plan:
        chars = sum(len(BASE_PROMPT) + len(new_prompt) + 2 * (len(r["context"]) + len(r["tools"] or "")
                    + len(r["history"] or "") + len(r["prompt"])) for _, r in sub.iterrows())
        print(f"\nƯớc tính thô token đầu vào cho {len(sub)} bản ghi (chỉ phần sinh, ký tự/4): {chars // 4}")
        print("Chưa tính token đầu ra, suy nghĩ và phần chấm. Chi phí thật sẽ in sau khi chạy --n 10.")
        print(LIMITATIONS)
        return

    runner = Runner(args.gen_model, args.judge_model)
    old_prompt = BASE_PROMPT
    rows = []
    for _, r in sub.iterrows():
        row = {"id": r["id"], "prompt": r["prompt"], "intent": r["intent"], "usable": False, "exclude_reason": ""}
        try:
            g_old = runner.generate(r, old_prompt)
            g_new = runner.generate(r, new_prompt)
            row["old_response"], row["new_response"] = g_old["rendered"], g_new["rendered"]
            old_is_a = random.Random(f"{SEED}-{r['id']}").random() < 0.5
            row["old_is_A"] = old_is_a
            a, b = (g_old, g_new) if old_is_a else (g_new, g_old)
            j = runner.judge(r, a["rendered"], b["rendered"])
            problems = []
            for name, g in [("sinh cũ", g_old), ("sinh mới", g_new), ("chấm", j)]:
                if g["stop_reason"] == "refusal":
                    problems.append(f"{name} bị từ chối")
                if g["fallback_ran"]:
                    problems.append(f"{name} chạy bằng model dự phòng")
            if not j["valid"]:
                problems.append("điểm chấm không hợp lệ")
            if not g_old["rendered"] or not g_new["rendered"]:
                problems.append("câu trả lời rỗng")
            if j["parsed"]:
                so, sn = ("A", "B") if old_is_a else ("B", "A")
                for k in CRITERIA:
                    row[f"old_{k}"] = j["parsed"][so][k]["score"]
                    row[f"new_{k}"] = j["parsed"][sn][k]["score"]
                    row[f"old_{k}_reason"] = j["parsed"][so][k]["reason"]
                    row[f"new_{k}_reason"] = j["parsed"][sn][k]["reason"]
                row["old_tong"] = sum(row[f"old_{k}"] for k in CRITERIA)
                row["new_tong"] = sum(row[f"new_{k}"] for k in CRITERIA)
            row["usable"] = not problems
            row["exclude_reason"] = "; ".join(problems)
        except runner.anthropic.AuthenticationError:
            sys.exit("Thông tin đăng nhập không hợp lệ. Chạy `ant auth login` hoặc đặt ANTHROPIC_API_KEY.")
        except TypeError as e:
            if "authentication" in str(e).lower():
                sys.exit("Chưa có thông tin đăng nhập. Chạy `ant auth login` hoặc đặt ANTHROPIC_API_KEY.")
            raise
        except runner.anthropic.APIError as e:
            row["exclude_reason"] = f"lỗi API: {type(e).__name__}"
            row.setdefault("old_is_A", False)
        rows.append(row)
        print(f"  {len(rows)}/{len(sub)} {r['id']} {'ok' if row['usable'] else row['exclude_reason']}")

    res = pd.DataFrame(rows)
    for c in ["old_response", "new_response"]:
        if c not in res:
            res[c] = ""
    out = DATA / f"replay_results_{args.variant.replace('+', '-')}_n{args.n}.csv"
    res.to_csv(out, index=False, encoding="utf-8-sig")

    if args.n <= 10:
        print_examples(res)
    report(res)
    header("CHI PHÍ")
    print(f"Chi phí thật lần chạy này (không tính phần lấy từ cache): ${runner.spent:.4f}")
    print(f"Chi phí đầy đủ cho {len(sub)} bản ghi nếu không có cache:   ${runner.full_cost:.4f}")
    if len(sub) < len(pick):
        print(f"Ngoại suy cho {len(pick)} bản ghi: ${runner.full_cost / len(sub) * len(pick):.4f} "
              f"(ngoại suy tuyến tính, không phải số đo).")
    print("Giá lấy từ bảng trong skill claude-api (cache 2026-11-03). Kiểm lại với bảng giá hiện hành.")
    print(f"Đã lưu: {out.relative_to(ROOT)}")
    print(LIMITATIONS)


if __name__ == "__main__":
    main()

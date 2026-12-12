"""Số liệu cho docs/root_cause.md: nối nhóm lỗi với system prompt và flow.

Loại dữ liệu: CÔNG KHAI (rescommons/Full-Ecom-Chatbot-Dataset), phần synthetic_api_generated (do Gemini sinh).
Đầu vào: data/public/sample_600.csv, data/public/{train,test}-00000-of-00001.parquet, docs/error_labels_40.csv
Chạy:    python src/root_cause.py > data/public/root_cause_output.txt
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bot_as_is import check_call, parse_history, split_response  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 220)
pd.set_option("display.max_rows", 200)
pd.set_option("display.max_colwidth", 80)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "public"

# Kết quả nhóm lỗi lấy từ output của src/bot_as_is.py mục 3
ERROR_IDS = {
    "BO_SOT": ["ecomm_50b266f2", "ecomm_7a6a6f24", "ecomm_7f15efc9", "ecomm_c3e1de13",
               "ecomm_2e1cf484", "ecomm_3c6f81fd", "ecomm_5e298583"],
    "SAI_HANH_DONG": ["ecomm_50b266f2", "ecomm_7a6a6f24", "ecomm_7f15efc9", "ecomm_0952c231"],
    "THIEU_THAM_SO": ["ecomm_02326e57", "ecomm_1c069b65", "ecomm_48761bb8", "ecomm_4c83c647", "ecomm_65b14bfa"],
    "THAM_SO_KHONG_KHOP": ["ecomm_7a6a6f24", "ecomm_7f15efc9", "ecomm_c09ea65c", "ecomm_c3e1de13",
                           "ecomm_2e1cf484", "ecomm_4c83c647", "ecomm_50f07fa7", "ecomm_5e298583",
                           "ecomm_64f8e0bb"],
}


def header(t: str) -> None:
    print(f"\n{'=' * 80}\n{t}\n{'=' * 80}")


def tool_names(t: str) -> list[str]:
    return [x["function"]["name"] for x in json.loads(t or "[]") if x.get("type") == "function"]


def main() -> None:
    full = pd.concat([pd.read_parquet(DATA / f"{x}-00000-of-00001.parquet") for x in ["train", "test"]])
    full = full.set_index("id")
    syn = full[full["source"] == "synthetic_api_generated"].copy()

    header("1. SYSTEM PROMPT CÓ PHẢI PROMPT SINH RA RESPONSE KHÔNG")
    print(f"Số system prompt khác nhau trong toàn bộ dataset: {full['system'].nunique()}")
    for ann, d in full.groupby("annotator"):
        print(f"- annotator={ann}: {len(d)} bản ghi, {d['system'].nunique()} system prompt")
    print("Ví dụ response của amazon_user (review do người mua viết) dưới cùng system prompt:")
    ex = full[full["annotator"] == "amazon_user"].sort_index().head(2)
    for i, r in ex.iterrows():
        print(f"  {i}: prompt={r['prompt'][:70]!r} | response={r['response'][:90]!r}")

    header("2. TỪNG BẢN GHI LỖI: tools được cấp, context, phần chữ")
    all_ids = sorted({i for v in ERROR_IDS.values() for i in v})
    rows = []
    for i in all_ids:
        r = full.loc[i]
        ctx = json.loads(r["context"] or "{}")
        call, text = split_response(r["response"])
        skus = [it.get("sku") for p in ("cart_state", "order_details")
                for it in ((ctx.get(p) or {}).get("items") or [])]
        rows.append({
            "id": i,
            "groups": ",".join(g for g, ids in ERROR_IDS.items() if i in ids),
            "intent/sub": f"{r['intent']}/{r['sub_intent']}",
            "tools": ",".join(tool_names(r["tools"])),
            "called": call["name"] if call else "",
            "text_part": bool(text),
            "ctx_user_id": (ctx.get("user_profile") or {}).get("user_id", ""),
            "ctx_skus": ",".join(filter(None, skus)),
        })
    print(pd.DataFrame(rows).to_string(index=False))

    header("3. TOÀN BỘ SYNTHETIC: hành vi khi có tools")
    parts = syn["response"].map(split_response)
    syn["call"] = parts.map(lambda p: p[0])
    syn["text_part"] = parts.map(lambda p: p[1])
    syn["has_tools"] = syn["tools"].map(lambda t: len(tool_names(t)) > 0)
    syn["has_call"] = syn["call"].notna()
    print(pd.crosstab(syn["has_tools"], syn["has_call"], margins=True, margins_name="tổng")
          .rename_axis(index="có tools", columns="có gọi hàm").to_string())
    wt = syn[syn["has_tools"]]
    print(f"Có tools: gọi hàm {wt['has_call'].sum()}/{len(wt)} = {wt['has_call'].mean() * 100:.2f} %")
    calls = syn[syn["has_call"]]
    with_text = (calls["text_part"] != "").sum()
    print(f"Lời gọi hàm có kèm phần chữ: {with_text}/{len(calls)} = {with_text / len(calls) * 100:.2f} %")
    print(f"Lời gọi hàm có kèm câu hỏi ('?'): {calls['text_part'].str.contains(r'[?]', regex=True).sum()}/{len(calls)}")
    print(f"Có tools nhưng chỉ trả lời bằng chữ, có '?': "
          f"{(wt[~wt['has_call']]['text_part'].str.contains(r'[?]', regex=True)).sum()}/{(~wt['has_call']).sum()}")

    header("4. TOÀN BỘ SYNTHETIC: kiểm tra tham số của mọi lời gọi hàm")
    issues = []
    for i, r in calls.iterrows():
        ctx = json.loads(r["context"] or "{}")
        tools = json.loads(r["tools"] or "[]")
        text = r["prompt"] + " " + " ".join(h["content"] for h in parse_history(r["history"]))
        res = check_call(r["call"], tools, ctx, text)
        issues.append({
            "id": i,
            "missing_required": any(m.startswith("THIEU_THAM_SO:") for m in res),
            "fn_not_in_tools": any(m.startswith("THIEU_THAM_SO?") for m in res),
            "uid_mismatch": any("user_id=" in m and "context user_id" in m for m in res),
            "sku_mismatch": any("mã trong context" in m for m in res),
            "no_source": any("không có trong prompt" in m for m in res),
        })
    iss = pd.DataFrame(issues).set_index("id")
    n = len(iss)
    for c in iss.columns:
        print(f"{c}: {iss[c].sum()}/{n} = {iss[c].mean() * 100:.2f} %")

    # Mẫu số riêng cho từng loại kiểm tra
    def has_ctx_uid(r):
        return bool((json.loads(r["context"] or "{}").get("user_profile") or {}).get("user_id"))

    uid_calls = calls[calls["call"].map(lambda c: "user_id" in (c.get("arguments") or {}))]
    uid_ctx = uid_calls[uid_calls.apply(has_ctx_uid, axis=1)]
    print(f"\nLời gọi có tham số user_id: {len(uid_calls)}; trong đó context có user_id: {len(uid_ctx)}; "
          f"không khớp: {iss.loc[uid_ctx.index, 'uid_mismatch'].sum()}")
    vals = uid_calls["call"].map(lambda c: c["arguments"]["user_id"]).value_counts().head(8)
    print("Giá trị user_id hay gặp:", vals.to_dict())

    def ctx_skus(r):
        ctx = json.loads(r["context"] or "{}")
        return [it.get("sku") for p in ("cart_state", "order_details")
                for it in ((ctx.get(p) or {}).get("items") or []) if it.get("sku")]

    sku_calls = calls[calls["call"].map(lambda c: bool({"sku", "item_sku"} & set(c.get("arguments") or {})))]
    sku_ctx = sku_calls[sku_calls.apply(lambda r: len(ctx_skus(r)) > 0, axis=1)]
    print(f"Lời gọi có sku/item_sku: {len(sku_calls)}; trong đó context có mã sku: {len(sku_ctx)}; "
          f"không khớp: {iss.loc[sku_ctx.index, 'sku_mismatch'].sum()}")

    req_by_fn = []
    for i, r in calls.iterrows():
        req_by_fn.append({"fn": r["call"]["name"], "missing": iss.loc[i, "missing_required"]})
    rb = pd.DataFrame(req_by_fn).groupby("fn")["missing"].agg(["sum", "size"])
    print("\nThiếu tham số bắt buộc theo hàm:")
    print(rb.to_string())

    header("5. TOÀN BỘ SYNTHETIC: tools được cấp theo intent")
    syn["tool_set"] = syn["tools"].map(lambda t: ",".join(sorted(tool_names(t))) or "<không có>")
    print(syn.groupby(["intent", "tool_set"]).size().to_string())

    header("6. BẢN GHI LỖI NHÓM BO_SOT / SAI_HANH_DONG: khách hỏi thông tin nhưng tools chỉ có hàm hành động?")
    info_tools = {"search_products", "get_product_details", "check_stock", "get_recommendations",
                  "compare_products", "get_order_status"}
    for i in sorted(set(ERROR_IDS["BO_SOT"]) | set(ERROR_IDS["SAI_HANH_DONG"])):
        names = set(tool_names(full.loc[i, "tools"]))
        print(f"{i}: tools={sorted(names)}; có hàm tra cứu thông tin: {bool(names & info_tools)}")
    print("(Danh sách hàm tra cứu dùng để kiểm:", sorted(info_tools), ")")
    print("Mọi tên hàm có trong synthetic:", sorted({n for t in syn["tools"] for n in tool_names(t)}))


if __name__ == "__main__":
    main()

"""Chọn 600 bản ghi liên quan đến bán hàng từ bộ công khai.

Loại dữ liệu: CÔNG KHAI (rescommons/Full-Ecom-Chatbot-Dataset). Không phải hội thoại khách hàng thật.
Đầu vào: data/public/{train,test}-00000-of-00001.parquet
Đầu ra:  data/public/sample_600.csv
Chạy:    python src/sample_public.py

Các bước:
1. Bỏ họ nguồn amazon_reviews_2023: mọi prompt có dạng "Tell me about this product: <tiêu đề review>".
   Response là review của người mua. Nhãn intent không khớp với nội dung prompt.
2. Gắn chủ đề bán hàng dựa vào intent/sub_intent (bảng TOPIC_RULES) và từ khóa trong prompt.
   Chỉ tìm từ khóa ở synthetic và bitext, vì prompt Amazon/ASOS là tên sản phẩm.
3. Giữ bản ghi có ít nhất một chủ đề, trừ các intent trong HARD_EXCLUDE.
4. Bỏ prompt trùng nhau trong cùng một họ nguồn.
5. Lấy mẫu phân tầng: chia đều 600 cho các họ nguồn, rồi chia đều phần của mỗi họ cho các
   intent_category. Ô nào thiếu thì lấy hết, phần thiếu chia cho các ô khác cùng họ.
   Nếu cả họ thiếu thì phần thiếu chia cho các họ khác. Mọi lần bù đều được in ra.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 220)
pd.set_option("display.max_rows", 200)

SEED = 42
N_TOTAL = 600
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "public"
OUT = DATA / "sample_600.csv"

EXCLUDED_FAMILIES = {"amazon_reviews_2023"}
KEYWORD_FAMILIES = {"synthetic_api_generated", "bitext_customer_support", "bitext_retail_ecom"}

# Chủ đề theo (intent, sub_intent). sub_intent = None nghĩa là mọi sub_intent của intent đó.
TOPIC_RULES = {
    "san_pham": [
        ("product_search", "brand_filter"), ("product_search", "category_browse"),
        ("product_search", "keyword_search"), ("product_search", "price_filter"),
        ("product_detail_qa", None), ("product_comparison", None), ("similarity_search", None),
        ("gift_recommendation", None), ("personalized_recommendations", None),
        ("bundle_suggestions", None),
    ],
    "gia": [
        ("product_comparison", "price_compare"), ("product_search", "price_filter"),
        ("gift_recommendation", "budget_gift"),
    ],
    "giao_hang": [("order_status", None), ("faq_answering", "delivery_info")],
    "doi_tra": [
        ("return_refund", None), ("faq_answering", "return_policy"),
        ("exchange_request", "exchange_different_item"), ("exchange_request", "exchange_same_variant"),
        ("exchange_request", "color_exchange"), ("exchange_request", "size_exchange"),
        ("exchange_request", "variant_swap"),
    ],
    "khuyen_mai": [("payment_issues", "promo_code_issue"), ("bundle_suggestions", "bundle_deal")],
    "tinh_trang_hang": [("stock_availability", None)],
}
KEYWORDS = {
    "gia": r"\b(?:price|prices|pricing|cost|costs|cheap|cheaper|cheapest|expensive|budget|"
           r"affordable|how much)\b|[$₹]\s?\d",
    "khuyen_mai": r"\b(?:discount|discounts|promo|promotion|promotions|promotional|coupon|coupons|"
                  r"voucher|vouchers|on sale|deals|good deal|better deal|best deal|bundle deal|"
                  r"offers|free shipping)\b",
}
# Intent không lấy kể cả khi prompt có từ khóa: không phải câu hỏi mua hàng.
HARD_EXCLUDE = {"order_cancellation", "account_management", "human_handoff", "complaint_handling"}
TOPICS = list(TOPIC_RULES)

DATA_TYPE = {
    "synthetic_api_generated": "sinh (Gemini)",
    "bitext_customer_support": "sinh (Bitext, theo mô tả của Bitext)",
    "bitext_retail_ecom": "sinh (Bitext, theo mô tả của Bitext)",
    "amazon_meta_2023": "prompt template + mô tả catalog Amazon",
    "asos_ecom_dataset": "prompt template + mô tả catalog ASOS",
}


def header(t: str) -> None:
    print(f"\n{'=' * 80}\n{t}\n{'=' * 80}")


def allocate(total: int, caps: dict[str, int]) -> dict[str, int]:
    """Chia đều `total` cho các khóa, không vượt `caps`. Phần dư chia tiếp cho khóa còn chỗ."""
    alloc = {k: 0 for k in caps}
    remaining = total
    open_keys = sorted(k for k in caps if caps[k] > 0)
    while remaining > 0 and open_keys:
        share, extra = divmod(remaining, len(open_keys))
        for i, k in enumerate(open_keys):
            add = min(share + (1 if i < extra else 0), caps[k] - alloc[k])
            alloc[k] += add
            remaining -= add
        open_keys = [k for k in open_keys if alloc[k] < caps[k]]
    return alloc


def equal_split(total: int, keys: list[str]) -> dict[str, int]:
    share, extra = divmod(total, len(keys))
    return {k: share + (1 if i < extra else 0) for i, k in enumerate(sorted(keys))}


def main() -> None:
    parts = []
    for split in ["train", "test"]:
        d = pd.read_parquet(DATA / f"{split}-00000-of-00001.parquet")
        d["split"] = split
        parts.append(d)
    df = pd.concat(parts, ignore_index=True)
    df["source_family"] = df["source"].str.replace(r"^(amazon_(?:reviews|meta)_2023)_.*", r"\1", regex=True)

    header("1. PHỄU LỌC")
    print(f"Tổng bản ghi: {len(df)}")
    excl = df["source_family"].isin(EXCLUDED_FAMILIES)
    print(f"Bỏ họ nguồn {sorted(EXCLUDED_FAMILIES)}: -{excl.sum()}")
    df = df[~excl].copy()
    print(f"Còn lại: {len(df)}")

    # Gắn chủ đề
    for t, rules in TOPIC_RULES.items():
        m = pd.Series(False, index=df.index)
        for intent, sub in rules:
            mm = df["intent"] == intent
            if sub is not None:
                mm &= df["sub_intent"] == sub
            m |= mm
        df[f"t_{t}_rule"] = m
    kw_ok = df["source_family"].isin(KEYWORD_FAMILIES)
    for t, pat in KEYWORDS.items():
        df[f"t_{t}_kw"] = kw_ok & df["prompt"].str.contains(pat, case=False, regex=True)
    for t in TOPICS:
        cols = [c for c in (f"t_{t}_rule", f"t_{t}_kw") if c in df]
        df[f"t_{t}"] = df[cols].any(axis=1)
    df["topics"] = df[[f"t_{t}" for t in TOPICS]].apply(
        lambda r: "|".join(t for t in TOPICS if r[f"t_{t}"]), axis=1)
    df["match_by"] = np.select(
        [df[[f"t_{t}_rule" for t in TOPICS]].any(axis=1)], ["intent/sub_intent"], "chỉ từ khóa")

    has_topic = df["topics"] != ""
    hard = df["intent"].isin(HARD_EXCLUDE)
    print(f"Không có chủ đề bán hàng: -{(~has_topic).sum()}")
    print(f"Có từ khóa nhưng intent bị loại cứng {sorted(HARD_EXCLUDE)}: -{(has_topic & hard).sum()}")
    pool = df[has_topic & ~hard].copy()
    print(f"Còn lại: {len(pool)}")
    print(f"  trong đó vào nhờ intent/sub_intent: {(pool['match_by'] == 'intent/sub_intent').sum()}")
    print(f"  trong đó vào chỉ nhờ từ khóa:       {(pool['match_by'] == 'chỉ từ khóa').sum()}")
    n_before = len(pool)
    pool = pool.drop_duplicates(subset=["source_family", "prompt"], keep="first")
    print(f"Bỏ prompt trùng trong cùng họ nguồn: -{n_before - len(pool)}")
    print(f"Tập ứng viên (pool): {len(pool)}")

    print("\nBản ghi bị loại vì không có chủ đề, theo intent:")
    print(df[~has_topic].groupby(["source_family", "intent"]).size().to_string())

    header("2. TẬP ỨNG VIÊN: họ nguồn × intent_category")
    print(pd.crosstab(pool["source_family"], pool["intent_category"], margins=True, margins_name="tổng").to_string())
    print("\nTập ứng viên: họ nguồn × chủ đề (một bản ghi có thể có nhiều chủ đề)")
    print(pool.groupby("source_family")[[f"t_{t}" for t in TOPICS]].sum()
          .rename(columns=lambda c: c[2:]).to_string())

    header("3. PHÂN BỔ")
    fam_caps = pool["source_family"].value_counts().to_dict()
    fam_equal = equal_split(N_TOTAL, list(fam_caps))
    fam_alloc = allocate(N_TOTAL, fam_caps)
    rows = []
    for f in sorted(fam_caps):
        rows.append({"họ nguồn": f, "chia đều": fam_equal[f], "có sẵn": fam_caps[f],
                     "lấy": fam_alloc[f], "chênh": fam_alloc[f] - fam_equal[f]})
    print(pd.DataFrame(rows).to_string(index=False))
    for r in rows:
        if r["chênh"] < 0:
            print(f"!! {r['họ nguồn']} QUÁ NHỎ: chỉ có {r['có sẵn']}, thiếu {-r['chênh']} so với phần chia đều.")
        elif r["chênh"] > 0:
            print(f"!! {r['họ nguồn']} được BÙ THÊM {r['chênh']} bản ghi cho họ khác thiếu.")

    picked = []
    cell_rows = []
    for f in sorted(fam_caps):
        sub = pool[pool["source_family"] == f]
        caps = sub["intent_category"].value_counts().to_dict()
        eq = equal_split(fam_alloc[f], list(caps))
        al = allocate(fam_alloc[f], caps)
        for c in sorted(caps):
            cell_rows.append({"họ nguồn": f, "intent_category": c, "chia đều": eq[c],
                              "có sẵn": caps[c], "lấy": al[c], "chênh": al[c] - eq[c]})
            if al[c]:
                picked.append(sub[sub["intent_category"] == c].sample(al[c], random_state=SEED))
    cells = pd.DataFrame(cell_rows)
    print("\nTrong từng họ nguồn, theo intent_category:")
    print(cells.to_string(index=False))
    for r in cell_rows:
        if r["chênh"] < 0:
            print(f"!! Ô {r['họ nguồn']} / {r['intent_category']} QUÁ NHỎ: có {r['có sẵn']}, "
                  f"thiếu {-r['chênh']}. Phần thiếu chia cho ô khác CÙNG họ nguồn.")

    sample = pd.concat(picked).sample(frac=1, random_state=SEED).reset_index(drop=True)
    sample["data_type"] = sample["source_family"].map(DATA_TYPE)

    header("4. MẪU CUỐI")
    print(f"Số bản ghi: {len(sample)} (mục tiêu {N_TOTAL})")
    print(f"id trùng: {sample['id'].duplicated().sum()}")
    print("\nHọ nguồn × intent_category:")
    print(pd.crosstab(sample["source_family"], sample["intent_category"], margins=True, margins_name="tổng").to_string())
    print("\nHọ nguồn × chủ đề (một bản ghi có thể có nhiều chủ đề):")
    tcount = sample.groupby("source_family")[[f"t_{t}" for t in TOPICS]].sum().rename(columns=lambda c: c[2:])
    tcount.loc["tổng"] = tcount.sum()
    print(tcount.to_string())
    print("\nLoại dữ liệu:")
    print(sample["data_type"].value_counts().to_string())
    print("\nCách vào mẫu:")
    print(sample["match_by"].value_counts().to_string())
    print("\nsplit:")
    print(sample["split"].value_counts().to_string())

    cols = ["id", "split", "source_family", "source", "annotator", "data_type", "intent_category",
            "intent", "sub_intent", "topics", "match_by", "response_type", "language", "locale", "quality_score",
            "system", "history", "prompt", "response"]
    sample[cols].to_csv(OUT, index=False, encoding="utf-8-sig")
    print(f"\nĐã lưu: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

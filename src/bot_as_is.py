"""Mô tả bot "as-is" từ mẫu 600 bản ghi của bộ công khai.

Loại dữ liệu: CÔNG KHAI (rescommons/Full-Ecom-Chatbot-Dataset). Không phải hội thoại khách hàng thật.
Đầu vào: data/public/sample_600.csv
         data/public/{train,test}-00000-of-00001.parquet (lấy cột context, tools)
         docs/error_labels_40.csv (nhãn lỗi gắn tay sau khi đọc từng bản ghi)
Chạy:    python src/bot_as_is.py > data/public/bot_as_is_output.txt

Mục:
1. Nhóm system prompt
2. Số liệu cho sơ đồ flow (intent_category, history, kiểu trả lời, hỏi lại) và mã Mermaid
3. 40 bản ghi quality_score thấp nhất: kiểm tra tự động lời gọi hàm + nhãn gắn tay
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 220)
pd.set_option("display.max_rows", 200)
pd.set_option("display.max_colwidth", 120)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "public"
LABELS = ROOT / "docs" / "error_labels_40.csv"
N_LOW = 40

GROUPS = {
    "BO_SOT": "Bỏ sót yêu cầu hoặc điều kiện khách nêu rõ",
    "SAI_HANH_DONG": "Hành động khác điều khách yêu cầu",
    "THIEU_THAM_SO": "Gọi hàm thiếu tham số bắt buộc thay vì hỏi lại",
    "THAM_SO_KHONG_KHOP": "Giá trị tham số khác context hoặc không có nguồn trong bản ghi",
}
ID_FIELDS = ["sku", "item_sku", "user_id"]


def header(t: str) -> None:
    print(f"\n{'=' * 80}\n{t}\n{'=' * 80}")


def parse_history(h) -> list:
    if not isinstance(h, str) or h.strip() in ("", "[]"):
        return []
    return json.loads(h)


def split_response(r: str) -> tuple[dict | None, str]:
    """Tách lời gọi hàm JSON ở đầu (nếu có) và phần chữ còn lại."""
    s = str(r).lstrip()
    if s.startswith("{"):
        try:
            obj, end = json.JSONDecoder().raw_decode(s)
            if isinstance(obj, dict) and "name" in obj:
                return obj, s[end:].strip()
        except json.JSONDecodeError:
            pass
    return None, s


def tokens(s: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", str(s).lower()))


def context_codes(ctx: dict) -> tuple[set[str], str | None]:
    skus = set()
    for part in ("cart_state", "order_details"):
        for it in (ctx.get(part) or {}).get("items", []) or []:
            if it.get("sku"):
                skus.add(str(it["sku"]))
    uid = (ctx.get("user_profile") or {}).get("user_id")
    return skus, uid


def check_call(call: dict | None, tools: list, ctx: dict, text: str) -> list[str]:
    """Kiểm tra trực tiếp được: tên hàm, tham số bắt buộc, giá trị id có khớp context/nguồn."""
    if call is None:
        return []
    issues = []
    spec = {t["function"]["name"]: t["function"] for t in tools if t.get("type") == "function"}
    name, args = call.get("name"), call.get("arguments") or {}
    if name not in spec:
        issues.append(f"THIEU_THAM_SO? hàm '{name}' không có trong tools")
        return issues
    missing = [p for p in spec[name]["parameters"].get("required", []) if p not in args or args[p] in ("", None)]
    if missing:
        issues.append(f"THIEU_THAM_SO: thiếu {missing}")
    skus, uid = context_codes(ctx)
    src_tokens = tokens(text) | tokens(json.dumps(ctx))
    for f in ID_FIELDS:
        if f not in args:
            continue
        v = str(args[f])
        if f == "user_id" and uid:
            if v != uid:
                issues.append(f"THAM_SO_KHONG_KHOP: user_id='{v}', context user_id='{uid}'")
        elif f in ("sku", "item_sku") and skus:
            if v not in skus:
                issues.append(f"THAM_SO_KHONG_KHOP: {f}='{v}', mã trong context={sorted(skus)}")
        elif not tokens(v) <= src_tokens:
            issues.append(f"THAM_SO_KHONG_KHOP: {f}='{v}' không có trong prompt/history/context")
    return issues


def main() -> None:
    s = pd.read_csv(DATA / "sample_600.csv", encoding="utf-8-sig")
    full = pd.concat([pd.read_parquet(DATA / f"{x}-00000-of-00001.parquet") for x in ["train", "test"]])

    # 1. System prompt
    header("1. SYSTEM PROMPT")
    norm = s["system"].str.replace(r"\d+", "<N>", regex=True).str.strip()
    print(f"Mẫu 600: {s['system'].nunique()} system prompt khác nhau; {norm.nunique()} mẫu sau khi thay số")
    print(f"Toàn bộ dataset ({len(full)} dòng): {full['system'].nunique()} system prompt khác nhau")
    for t, c in s["system"].value_counts().items():
        print(f"[{c} bản ghi] {t}")
    print("\nTheo họ nguồn:")
    print(s.groupby("source_family")["system"].nunique().to_string())

    # 2. Flow
    header("2. SỐ LIỆU CHO SƠ ĐỒ FLOW")
    s["hist"] = s["history"].map(parse_history)
    s["n_hist"] = s["hist"].map(len)
    parts = s["response"].map(split_response)
    s["call_name"] = parts.map(lambda p: p[0]["name"] if p[0] else None)
    s["text_part"] = parts.map(lambda p: p[1])
    s["asks_back"] = s["text_part"].str.contains(r"\?", regex=True)
    s["asks_back_only"] = s["call_name"].isna() & s["asks_back"]

    print(f"Có history: {(s['n_hist'] > 0).sum()}/{len(s)}")
    print("Số lượt trong history:", s.loc[s["n_hist"] > 0, "n_hist"].value_counts().sort_index().to_dict())
    print("Họ nguồn của bản ghi có history:", s.loc[s["n_hist"] > 0, "source_family"].value_counts().to_dict())
    greet = re.compile(r"^\s*(hey|hi|hello|good (morning|day|afternoon|evening))\b", re.I)
    first_user = s.loc[s["n_hist"] > 0, "hist"].map(lambda h: h[0]["content"] if h and h[0]["role"] == "user" else "")
    print(f"Lượt đầu history là lời chào: {first_user.map(lambda x: bool(greet.match(x))).sum()}/{len(first_user)}")
    print(f"Lượt đầu history đã nêu việc cần làm (không chỉ chào): "
          f"{first_user.str.contains(r'order|help|return|purchase|food|ORD-', case=False).sum()}/{len(first_user)}")
    print("Vai trò theo thứ tự trong history:",
          s.loc[s["n_hist"] > 0, "hist"].map(lambda h: "-".join(t["role"][0] for t in h)).value_counts().to_dict())
    print("intent_category của bản ghi có history:",
          s.loc[s["n_hist"] > 0, "intent_category"].value_counts().to_dict())

    print("\nintent_category × response_type:")
    ct = pd.crosstab(s["intent_category"], s["response_type"], margins=True, margins_name="tổng")
    print(ct.to_string())
    print("\nBot hỏi lại (phần chữ có '?'), theo intent_category:")
    print(s.groupby("intent_category")["asks_back"].agg(["sum", "size"]).to_string())
    print(f"Tổng hỏi lại: {s['asks_back'].sum()}; hỏi lại mà không gọi hàm: {s['asks_back_only'].sum()}")
    print("\nHàm được gọi, theo intent_category:")
    print(s.dropna(subset=["call_name"]).groupby(["intent_category", "call_name"]).size().to_string())
    print(f"\nresponse_type=tool_call nhưng không có JSON gọi hàm: "
          f"{((s['response_type'] == 'tool_call') & s['call_name'].isna()).sum()}")
    print("  theo họ nguồn:", s[(s["response_type"] == "tool_call") & s["call_name"].isna()]
          ["source_family"].value_counts().to_dict())

    # Mermaid
    n = len(s)
    nh = (s["n_hist"] > 0).sum()
    cat = s["intent_category"].value_counts()
    has_call = s["call_name"].notna().sum()
    text_only = n - has_call
    ask = s["asks_back"].sum()
    lines = ["flowchart TD",
             f'    A["Khách gửi tin nhắn<br/>{n} bản ghi"] --> B{{"Có history?"}}',
             f'    B -- "có: {nh}" --> C["Lượt chào / nêu việc<br/>rồi bot đáp"]',
             f'    B -- "không: {n - nh}" --> D["Tin nhắn đơn lẻ"]',
             '    C --> E{"intent_category"}',
             '    D --> E']
    for i, (k, v) in enumerate(cat.items()):
        lines.append(f'    E -- "{v}" --> K{i}["{k}"]')
        lines.append(f"    K{i} --> R")
    lines += [f'    R{{"Kiểu phản hồi"}} -- "có JSON gọi hàm: {has_call}" --> T["Gọi hàm<br/>(không thấy kết quả hàm)"]',
              f'    R -- "chỉ có chữ: {text_only}" --> X["Trả lời bằng chữ"]',
              f'    X -- "có dấu ?: {s["asks_back_only"].sum()}" --> Q["Phần chữ có câu hỏi"]',
              f'    T -- "kèm chữ có dấu ?: {ask - s["asks_back_only"].sum()}" --> Q',
              '    T --> Z["Hết bản ghi<br/>(không có lượt tiếp theo)"]',
              '    X --> Z',
              '    Q --> Z']
    print("\nMermaid:\n```mermaid\n" + "\n".join(lines) + "\n```")

    # 3. 40 bản ghi thấp nhất
    header(f"3. {N_LOW} BẢN GHI quality_score THẤP NHẤT")
    print("quality_score trong mẫu:", s["quality_score"].value_counts().sort_index().to_dict())
    low = s.sort_values(["quality_score", "id"]).head(N_LOW).copy()
    cutoff = low["quality_score"].max()
    print(f"Ngưỡng: quality_score <= {cutoff}. Ở mức {cutoff}: có {(s['quality_score'] == cutoff).sum()} bản ghi, "
          f"lấy {(low['quality_score'] == cutoff).sum()} (tách hòa theo id tăng dần).")
    print("Họ nguồn:", low["source_family"].value_counts().to_dict())
    print("response_type:", low["response_type"].value_counts().to_dict())

    ctx = full.set_index("id").loc[low["id"], ["context", "tools"]]
    auto = {}
    for _, r in low.iterrows():
        c = json.loads(ctx.loc[r["id"], "context"] or "{}")
        t = json.loads(ctx.loc[r["id"], "tools"] or "[]")
        call, _ = split_response(r["response"])
        text = r["prompt"] + " " + " ".join(h["content"] for h in r["hist"])
        auto[r["id"]] = check_call(call, t, c, text)

    lab = pd.read_csv(LABELS, encoding="utf-8").fillna("")
    assert set(lab["id"]) == set(low["id"]), "docs/error_labels_40.csv không khớp 40 id"
    manual = dict(zip(lab["id"], lab["nhom"]))
    note = dict(zip(lab["id"], lab["ghi_chu"]))

    rows = []
    for _, r in low.iterrows():
        g = set(filter(None, manual[r["id"]].split(";")))
        for msg in auto[r["id"]]:
            g.add(msg.split(":")[0].rstrip("?"))
        rows.append({"id": r["id"], "groups": ";".join(sorted(g)),
                     "auto": " | ".join(auto[r["id"]]), "note": note[r["id"]]})
    res = pd.DataFrame(rows)

    print("\nKết quả từng bản ghi (auto = kiểm tra tự động bằng tools/context; note = ghi chú gắn tay):")
    print(res.to_string(index=False))

    print("\nSố bản ghi theo nhóm lỗi (một bản ghi có thể thuộc nhiều nhóm):")
    for g, d in GROUPS.items():
        ids = res.loc[res["groups"].str.split(";").map(lambda x: g in x), "id"].tolist()
        print(f"- {g} ({d}): {len(ids)}  {ids}")
    print(f"Có ít nhất một lỗi: {(res['groups'] != '').sum()}/{N_LOW}")
    print(f"Không thấy lỗi: {(res['groups'] == '').sum()}/{N_LOW}")

    print("\nquality_score × response_type của synthetic_api_generated, toàn bộ dataset:")
    syn = full[full["source"] == "synthetic_api_generated"]
    print(pd.crosstab(syn["quality_score"], syn["response_type"], margins=True, margins_name="tổng").to_string())

    print("\nVí dụ nguyên văn (tối đa 3 mỗi nhóm; ưu tiên id chưa dùng ở nhóm trước, rồi theo id):")
    low_idx = low.set_index("id")
    used: set[str] = set()
    for g in GROUPS:
        cand = res.loc[res["groups"].str.split(";").map(lambda x: g in x), "id"].tolist()
        ids = ([i for i in cand if i not in used] + [i for i in cand if i in used])[:3]
        used |= set(ids)
        print(f"\n## {g}")
        for i in ids:
            r = low_idx.loc[i]
            print(f"- {i}")
            print(f"  prompt:   {r['prompt']}")
            print(f"  response: {r['response']}")
            if auto[i]:
                print(f"  auto:     {' | '.join(auto[i])}")


if __name__ == "__main__":
    main()

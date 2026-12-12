"""Profile bộ công khai rescommons/Full-Ecom-Chatbot-Dataset.

Loại dữ liệu: CÔNG KHAI (tiếng Anh, một phần do mô hình sinh).
Đầu vào: data/public/{train,test}-00000-of-00001.parquet và data/public/README.md
Chạy:    python src/profile_public.py > data/public/profile_output.txt
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 200)
pd.set_option("display.max_rows", 200)
pd.set_option("display.max_colwidth", 120)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "public"
SPLITS = {"train": "train-00000-of-00001.parquet", "test": "test-00000-of-00001.parquet"}
COUNT_COLS = ["source", "annotator", "domain", "intent_category", "language"]


def header(title: str) -> None:
    print(f"\n{'=' * 80}\n{title}\n{'=' * 80}")


def table_after(md: str, heading: str) -> list[list[str]]:
    """Lấy các dòng của bảng markdown đầu tiên sau một heading."""
    part = md.split(heading, 1)[1]
    rows = []
    for line in part.splitlines()[1:]:
        if line.startswith("## "):
            break
        if line.startswith("|") and not re.match(r"^\|[-\s|]+\|$", line):
            rows.append([c.strip() for c in line.strip("|").split("|")])
    return rows[1:]  # bỏ dòng tiêu đề


def ticks(s: str) -> list[str]:
    return re.findall(r"`([^`]+)`", s)


def to_int(s: str) -> int:
    return int(re.sub(r"[^\d]", "", s))


def history_turns(h) -> int:
    if h is None or (isinstance(h, float) and pd.isna(h)):
        return 0
    h = str(h).strip()
    if h in ("", "[]", "null", "None"):
        return 0
    try:
        v = json.loads(h)
    except json.JSONDecodeError:
        return -1  # không parse được
    return len(v) if isinstance(v, list) else -1


def short(x, n=160) -> str:
    s = str(x).replace("\n", " ")
    return s if len(s) <= n else s[:n] + "…"


def main() -> None:
    dfs = {name: pd.read_parquet(DATA / f) for name, f in SPLITS.items()}
    for name, d in dfs.items():
        d["split"] = name
    df = pd.concat(dfs.values(), ignore_index=True)
    readme = (DATA / "README.md").read_text(encoding="utf-8")

    # 1. Kích thước và cột
    header("1. KÍCH THƯỚC VÀ CỘT")
    for name, d in dfs.items():
        print(f"{name}: {len(d)} dòng, {d.shape[1] - 1} cột")
    print(f"tổng: {len(df)} dòng")
    if list(dfs["train"].columns) != list(dfs["test"].columns):
        print("CẢNH BÁO: train và test có cột khác nhau")

    file_cols = [c for c in dfs["train"].columns if c != "split"]
    readme_cols = [r[0].strip("`") for r in table_after(readme, "## Schema")]
    print(f"\nCột trong file ({len(file_cols)}): {file_cols}")
    print(f"Cột trong README ({len(readme_cols)}): {readme_cols}")
    print(f"Có trong file, thiếu trong README: {sorted(set(file_cols) - set(readme_cols))}")
    print(f"Có trong README, thiếu trong file: {sorted(set(readme_cols) - set(file_cols))}")
    print(f"Thứ tự cột giống nhau: {file_cols == readme_cols}")

    print("\nTỉ lệ rỗng/null theo cột (train+test):")
    empty = df[file_cols].apply(
        lambda s: (s.isna() | (s.astype(str).str.strip().isin(["", "[]", "{}", "null", "None"]))).mean()
    )
    print((empty * 100).round(2).astype(str).add(" %").to_string())

    # 2. Đếm theo cột
    header("2. ĐẾM THEO CỘT")
    for col in COUNT_COLS:
        ct = pd.crosstab(df[col].fillna("<null>"), df["split"], margins=True, margins_name="tổng")
        ct = ct.sort_values("tổng", ascending=False)
        print(f"\n--- {col} ({df[col].nunique(dropna=False)} giá trị) ---")
        print(ct.to_string())

    print("\n--- source × annotator (train+test) ---")
    print(pd.crosstab(df["source"], df["annotator"].fillna("<null>")).to_string())

    print("\n--- annotator × language/locale (train+test) ---")
    print(pd.crosstab(df["annotator"], [df["language"], df["locale"]]).to_string())

    print("\n--- annotator × response_type (train+test) ---")
    print(pd.crosstab(df["annotator"], df["response_type"]).to_string())

    print("\n--- intent × intent_category (train+test) ---")
    print(pd.crosstab(df["intent"], df["intent_category"]).to_string())

    # Kiểm tra response có thật là lời gọi hàm JSON không
    def looks_like_call(r: str) -> bool:
        r = str(r).lstrip()
        if not r.startswith("{"):
            return False
        try:
            obj, _ = json.JSONDecoder().raw_decode(r)
        except json.JSONDecodeError:
            return False
        return isinstance(obj, dict) and "name" in obj

    df["response_is_call"] = df["response"].map(looks_like_call)
    print("\n--- % response bắt đầu bằng JSON {'name': ...}, theo annotator × response_type ---")
    print((df.pivot_table(index="annotator", columns="response_type", values="response_is_call",
                          aggfunc="mean") * 100).round(2).to_string())

    # Prompt theo template: tỉ lệ prompt có chung 4 từ đầu phổ biến nhất
    print("\n--- Prompt template: 4 từ đầu phổ biến nhất theo annotator ---")
    df["prefix4"] = df["prompt"].str.split().str[:4].str.join(" ")
    for ann, d in df.groupby("annotator"):
        top = d["prefix4"].value_counts().head(1)
        print(f"{ann}: '{top.index[0]}' = {top.iloc[0]}/{len(d)} "
              f"({top.iloc[0] / len(d) * 100:.2f} %); số prefix khác nhau: {d['prefix4'].nunique()}")

    # 3. quality_score
    header("3. PHÂN BỐ quality_score")
    q = df["quality_score"]
    print(q.describe().to_string())
    print(f"null: {q.isna().sum()}")
    print("\nĐếm theo giá trị (10 giá trị phổ biến nhất):")
    print(q.value_counts(dropna=False).head(10).to_string())
    print("\nĐếm theo khoảng:")
    q_bins = pd.cut(q, bins=[0, 0.8, 0.9, 1.0], right=False).astype(str).where(q < 1.0, "= 1.0")
    print(q_bins.value_counts().sort_index().to_string())
    print("\nTheo source:")
    print(df.groupby("source")["quality_score"].describe().round(3).to_string())

    # 4. history
    header("4. HỘI THOẠI NHIỀU LƯỢT (history không rỗng)")
    df["history_turns"] = df["history"].map(history_turns)
    bad = (df["history_turns"] == -1).sum()
    print(f"history không parse được JSON list: {bad}")
    df["multi_turn"] = df["history_turns"] > 0
    for name in ["train", "test"]:
        s = df.loc[df["split"] == name, "multi_turn"]
        print(f"{name}: {s.sum()}/{len(s)} = {s.mean() * 100:.2f} %")
    print(f"tổng: {df['multi_turn'].sum()}/{len(df)} = {df['multi_turn'].mean() * 100:.2f} %")
    print("\nTheo source:")
    g = df.groupby("source").agg(
        so_ban_ghi=("multi_turn", "size"),
        nhieu_luot=("multi_turn", "sum"),
        ti_le_pct=("multi_turn", lambda s: round(s.mean() * 100, 2)),
        so_luot_tb=("history_turns", lambda s: round(s[s > 0].mean(), 2) if (s > 0).any() else 0),
    )
    print(g.to_string())

    # 5. Mẫu
    header("5. 5 BẢN GHI MẪU CHO MỖI source (random_state=42)")
    for src, d in df.groupby("source"):
        print(f"\n##### source = {src} ({len(d)} bản ghi) #####")
        for _, r in d.sample(min(5, len(d)), random_state=42).iterrows():
            print(f"- id={r['id']} split={r['split']} annotator={r['annotator']} "
                  f"domain={r['domain']} intent={r['intent']} response_type={r['response_type']} "
                  f"quality={r['quality_score']} history_turns={r['history_turns']}")
            print(f"    prompt:   {short(r['prompt'])}")
            print(f"    response: {short(r['response'])}")
            if r["history_turns"] > 0:
                print(f"    history:  {short(r['history'])}")

    # 6. Đối chiếu README
    header("6. ĐỐI CHIẾU README VỚI FILE")
    # 6a. Số bản ghi
    split_rows = {r[0].strip("*").lower(): to_int(r[1]) for r in table_after(readme, "## Dataset Summary")}
    for k, real in [("train", len(dfs["train"])), ("test", len(dfs["test"])), ("total", len(df))]:
        rd = split_rows.get(k)
        print(f"{k}: README={rd} file={real} {'KHỚP' if rd == real else 'LỆCH'}")

    # 6b. Bảng Sources
    print("\nBảng Sources (README) so với file:")
    readme_src = table_after(readme, "## Sources")
    matched = set()
    for row in readme_src:
        name = row[0].strip("`")
        pat = "^" + re.escape(name).replace(r"\*", ".*") + "$"
        sub = df[df["source"].str.match(pat)]
        matched |= set(sub["source"].unique())
        rd_n = to_int(row[1])
        print(f"- {name}: README={rd_n} file={len(sub)} {'KHỚP' if rd_n == len(sub) else 'LỆCH'}")
        print(f"    response_type README=[{row[2]}] file={sorted(sub['response_type'].unique())}")
        print(f"    domains README=[{row[3]}] file={sub['domain'].nunique()} giá trị")
        print(f"    intents README=[{row[4]}] file={sub['intent'].nunique()} giá trị")
        if "*" in name:
            print(f"    source cụ thể khớp mẫu: {sorted(sub['source'].unique())}")
    print(f"Source trong file không có trong README: {sorted(set(df['source'].unique()) - matched)}")

    # 6c. Intent
    readme_intents = [i for r in table_after(readme, "## Intents") for i in ticks(r[1])]
    file_intents = set(df["intent"].dropna().unique())
    print(f"\nIntent: README {len(readme_intents)}, file {len(file_intents)}")
    print(f"  Có trong file, không có trong README: {sorted(file_intents - set(readme_intents))}")
    print(f"  Có trong README, không có trong file: {sorted(set(readme_intents) - file_intents)}")
    readme_cats = [r[0] for r in table_after(readme, "## Intents")]
    print(f"intent_category: README {len(readme_cats)} {readme_cats}")
    print(f"                 file {df['intent_category'].nunique()} {sorted(df['intent_category'].dropna().unique())}")

    # 6d. Domain
    dom_part = readme.split("## Product Domains", 1)[1].split("---", 1)[0]
    readme_domains = set(ticks(dom_part))
    file_domains = set(df["domain"].dropna().unique())
    print(f"\nDomain: README {len(readme_domains)}, file {len(file_domains)}")
    print(f"  Có trong file, không có trong README: {sorted(file_domains - readme_domains)}")
    print(f"  Có trong README, không có trong file: {sorted(readme_domains - file_domains)}")

    # 6e. Giá trị trong schema
    print("\nGiá trị thực của các cột README mô tả:")
    print(f"  group: {sorted(df['group'].dropna().unique())}")
    print(f"  group × response_type:\n{pd.crosstab(df['group'], df['response_type']).to_string()}")
    print(f"  difficulty: {sorted(df['difficulty'].dropna().unique())}")
    print(f"  response_type: {sorted(df['response_type'].dropna().unique())}")
    print(f"  locale: {df['locale'].value_counts(dropna=False).to_dict()}")
    print(f"  language: {df['language'].value_counts(dropna=False).to_dict()} "
          f"(README metadata: language=[en], multilinguality=monolingual)")
    print(f"  capability rỗng: {empty['capability'] * 100:.2f} %; test_tier rỗng: {empty['test_tier'] * 100:.2f} %")
    print(f"  quality_score trong [0,1]: {bool(q.between(0, 1).all())}")
    print(f"  id dạng ecomm_xxx: {df['id'].str.match(r'^ecomm_').mean() * 100:.2f} %; "
          f"id trùng: {df['id'].duplicated().sum()}")
    print(f"  annotator ví dụ trong README: gemini_synthetic, bitext, amazon_user; "
          f"file: {sorted(df['annotator'].dropna().unique())}")

    # 6f. Split methodology
    groups = df.groupby(["source", "prompt"])
    n_groups = groups.ngroups
    shared = (groups["id"].transform("size") > 1).sum()
    leak = df.groupby(["source", "prompt"])["split"].nunique().gt(1).sum()
    leak_prompt_only = df.groupby("prompt")["split"].nunique().gt(1).sum()
    print(f"\nNhóm (source, prompt): README=40949 file={n_groups}")
    print(f"Bản ghi chung prompt với bản ghi khác: README=3082 file={shared}")
    print(f"  Số bản ghi trừ số nhóm (len - ngroups): {len(df) - n_groups}")
    print(f"Nhóm (source, prompt) nằm ở cả train và test: README=0 file={leak}")
    print(f"Prompt (bỏ qua source) nằm ở cả train và test: {leak_prompt_only}")

    # 6g. Usage
    repos = sorted(set(re.findall(r'load_dataset\("([^"]+)"\)', readme)))
    print(f"\nRepo trong ví dụ Usage: {repos} (repo thật: rescommons/Full-Ecom-Chatbot-Dataset)")


if __name__ == "__main__":
    main()

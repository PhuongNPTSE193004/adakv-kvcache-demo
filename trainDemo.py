import argparse
import json
import os
import statistics
from pathlib import Path

# Không để transformers tải "kernel" từ Hugging Face giữa lúc huấn luyện: mất mạng là cả lượt chạy hỏng.
os.environ["USE_HUB_KERNELS"] = "NO"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from datasets import Dataset, load_dataset
from setfit import SetFitModel, Trainer, TrainingArguments
from sklearn.metrics import accuracy_score

import claimtrace

# ==================== CẤU HÌNH (theo mã nguồn chính thức của bài SetFit) ====================
MODEL_NAME = "sentence-transformers/paraphrase-mpnet-base-v2"  # mô hình SetFit-MPNet trong Bảng 2
NUM_SHOTS = 8                    # 8 câu mỗi nhãn
NUM_ITERATIONS = 20              # nhà nghiên cứu sẽ tự chỉnh thành 20 như bài báo
BATCH_SIZE = 16
MAX_SEQ_LENGTH = 256
SEEDS = list(range(10))          # 10 bộ mẫu ngẫu nhiên: 0..9
T_95_DF9 = 2.262                 # hệ số Student cho khoảng tin cậy 95% với 10 cặp
SOURCE_DOI = {
    "SetFit/CR": "10.1145/1014052.1014073",
    "SetFit/sst2": "10.18653/v1/D13-1170",
}
# ============================================================================================


def sample_few_shot(df: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Rút 8 câu mỗi nhãn, giống hàm create_samples của tác giả SetFit."""
    parts = [
        df[df["label"] == c].sample(NUM_SHOTS, random_state=seed, replace=False)
        for c in df["label"].unique()
    ]
    return pd.concat(parts)


def load_model() -> SetFitModel:
    model = SetFitModel.from_pretrained(MODEL_NAME)
    model.model_body.max_seq_length = MAX_SEQ_LENGTH
    return model


def predict_frozen(shot_df: pd.DataFrame, texts: list[str]) -> list[int]:
    """Mốc đối chứng: giữ nguyên mô hình, chỉ học lớp phân loại trên 16 câu."""
    model = load_model()
    model.fit(shot_df["text"].tolist(), shot_df["label"].tolist(), num_epochs=1)
    return [int(p) for p in model.predict(texts)]


def predict_finetuned(shot_df: pd.DataFrame, texts: list[str]) -> list[int]:
    """
    [AI PLACEHOLDER] SetFit đầy đủ: tinh chỉnh mô hình rồi học lớp phân loại trên CÙNG 16 câu.
    1. Đổi shot_df[["text", "label"]] sang Dataset.from_pandas(..., preserve_index=False).
    2. Nạp mô hình bằng load_model().
    3. Huấn luyện bằng Trainer với TrainingArguments(batch_size=BATCH_SIZE, num_epochs=1,
       num_iterations=NUM_ITERATIONS, report_to="none").
    4. Trả về list[int] dự đoán cho `texts`.
    """
    train_ds = Dataset.from_pandas(shot_df[["text", "label"]], preserve_index=False)
    model = load_model()
    args = TrainingArguments(
        batch_size=BATCH_SIZE,
        num_epochs=1,
        num_iterations=NUM_ITERATIONS,
        report_to="none",
    )
    trainer = Trainer(model=model, args=args, train_dataset=train_ds)
    trainer.train()
    return [int(p) for p in model.predict(texts)]


def evaluate(train_df: pd.DataFrame, test_df: pd.DataFrame, seeds: list[int]):
    texts, labels = test_df["text"].tolist(), test_df["label"].tolist()
    frozen, tuned = [], []
    for s in seeds:
        shot_df = sample_few_shot(train_df, s)
        frozen.append(accuracy_score(labels, predict_frozen(shot_df, texts)))
        tuned.append(accuracy_score(labels, predict_finetuned(shot_df, texts)))
        print(f"  split {s}: frozen = {frozen[-1]:.4f} | finetuned = {tuned[-1]:.4f}", flush=True)
    return frozen, tuned


def draw(frozen, tuned, title: str, path: str) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0))
    means = [statistics.mean(frozen), statistics.mean(tuned)]
    axes[0].bar(["Frozen encoder", "SetFit (fine-tuned)"], means,
                yerr=[statistics.stdev(frozen), statistics.stdev(tuned)], capsize=6,
                color=["#94a3b8", "#4f46e5"])
    axes[0].set_ylim(0.4, 1.0)
    axes[0].set_ylabel("Mean accuracy over 10 splits")
    axes[0].set_title(title)
    for i, v in enumerate(means):
        axes[0].text(i, 0.43, f"{v:.4f}", ha="center", color="white", fontweight="bold")
    axes[1].plot(SEEDS, frozen, "o--", color="#64748b", label="Frozen encoder")
    axes[1].plot(SEEDS, tuned, "s-", color="#4f46e5", label="SetFit (fine-tuned)")
    axes[1].set_ylim(0.4, 1.0)
    axes[1].set_xticks(SEEDS)
    axes[1].set_xlabel("Training split")
    axes[1].set_title("Same 16 sentences per split")
    axes[1].legend(loc="lower right")
    plt.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="SetFit/CR", choices=list(SOURCE_DOI))
    parser.add_argument("--split", default="test", choices=["test", "validation"])
    parser.add_argument("--check", type=int, default=0, metavar="N",
                        help="Chỉ chạy lại N bộ mẫu đầu và đối chiếu với kết quả đã lưu (không ghi lên ClaimTrace)")
    opts = parser.parse_args()

    tag = f"{opts.dataset.split('/')[-1].lower()}_{opts.split}"
    data = load_dataset(opts.dataset)
    train_df, test_df = data["train"].to_pandas(), data[opts.split].to_pandas()
    results_file = Path(f"results_{tag}.json")

    if opts.check:
        saved = json.loads(results_file.read_text(encoding="utf-8"))
        frozen, tuned = evaluate(train_df, test_df, SEEDS[:opts.check])
        for s, f, t in zip(SEEDS, frozen, tuned):
            same = abs(f - saved["frozen"][s]) < 1e-9 and abs(t - saved["tuned"][s]) < 1e-9
            print(f"split {s}: da luu = {saved['frozen'][s]:.4f} / {saved['tuned'][s]:.4f} -> {'TRUNG KHOP' if same else 'KHAC'}")
        return

    snapshot = f"{tag}_snapshot.csv"
    test_df.to_csv(snapshot, index=False)
    official = opts.dataset == "SetFit/CR"
    with claimtrace.start_run(
        name=f"setfit-{tag}-8shot",
        group="official_cr_10_splits" if official else "pilot_sst2_10_splits",
        hypothesis_id="H1" if official else None,
    ) as run:
        run.use_dataset(snapshot, source_doi=SOURCE_DOI[opts.dataset])
        frozen, tuned = evaluate(train_df, test_df, SEEDS)
        gains = [t - f for f, t in zip(frozen, tuned)]
        mean_f, mean_t, mean_g = map(statistics.mean, (frozen, tuned, gains))
        half = T_95_DF9 * statistics.stdev(gains) / len(gains) ** 0.5
        majority = test_df["label"].value_counts(normalize=True).max()

        common = dict(dataset_split=opts.split.upper(), sample_size_n=len(test_df))
        run.log_metric("accuracy", round(mean_t, 4), scale_unit="RATIO_0_1", raw_values=tuned, **common)
        run.log_metric("frozen_accuracy", round(mean_f, 4), scale_unit="RATIO_0_1", raw_values=frozen, **common)
        run.log_metric("finetune_gain", round(mean_g, 4), scale_unit="RAW_FLOAT", raw_values=gains, **common)

        figure = f"setfit_{tag}.png"
        draw(frozen, tuned, f"{opts.dataset} {opts.split}, 8-shot (N={len(test_df)})", figure)
        run.log_figure(figure, name=f"Fine-tuned vs. frozen encoder on {opts.dataset} (10 splits)")

        results_file.write_text(json.dumps({"frozen": frozen, "tuned": tuned}), encoding="utf-8")
        print(f"Luon doan nhan dong nhat : {majority:.4f}")
        print(f"Frozen encoder           : {mean_f:.4f} +- {statistics.stdev(frozen):.4f}")
        print(f"SetFit (fine-tuned)      : {mean_t:.4f} +- {statistics.stdev(tuned):.4f}")
        print(f"Chenh lech tung cap      : {mean_g:+.4f} | khoang tin cay 95% [{mean_g - half:+.4f}, {mean_g + half:+.4f}] (N={len(test_df)})")


if __name__ == "__main__":
    main()

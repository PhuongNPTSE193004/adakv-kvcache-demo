import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

import claimtrace


def run_random_forest_benchmark(X_train_scaled, X_test_scaled, y_train, y_test, seeds):
    """
    [BẢN DỰ PHÒNG] Dùng khi AI điền lỗi lúc demo: copy đè lên trainDemo.py.
    Huấn luyện mô hình đề xuất RandomForestRegressor qua từng seed trong `seeds`
    (max_depth=16, random_state=s, n_jobs=-1; số cây `n_estimators` do nhà nghiên cứu chốt),
    tính `r2_score(y_test, preds)` và `mean_absolute_error(y_test, preds)`
    (giữ nguyên đơn vị gốc của `y_test`, chưa nhân 100_000),
    rồi trả về bộ 3: `(rf_r2, rf_mae, last_rf_preds)`.
    """
    rf_r2, rf_mae = [], []
    last_rf_preds = None
    for s in seeds:
        model = RandomForestRegressor(n_estimators=100, max_depth=16, random_state=s, n_jobs=-1)
        model.fit(X_train_scaled, y_train)
        last_rf_preds = model.predict(X_test_scaled)
        rf_r2.append(r2_score(y_test, last_rf_preds))
        rf_mae.append(mean_absolute_error(y_test, last_rf_preds))
    return rf_r2, rf_mae, last_rf_preds


def main() -> None:
    df = pd.read_csv("housing.csv")
    X = df.drop(columns=["price"])
    y = df["price"]  # đơn vị: 100.000 USD

    # Tách 80/20 (16.512 train / 4.128 test) TRƯỚC khi chuẩn hóa -> chống rò rỉ dữ liệu
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    seeds = [42, 43, 44, 45, 46]

    with claimtrace.start_run(
        name="housing-benchmark",
        group="proposed_rf_5_seeds",
        hypothesis_id="H1",
    ) as run:
        run.use_dataset("housing.csv", source_doi="10.1016/S0167-7152(96)00140-X")

        # 1. Mô hình cơ sở (Baseline): Decision Tree qua 5 seeds
        dt_r2, dt_mae = [], []
        for s in seeds:
            preds_dt = DecisionTreeRegressor(random_state=s).fit(X_train_scaled, y_train).predict(X_test_scaled)
            dt_r2.append(r2_score(y_test, preds_dt))
            dt_mae.append(mean_absolute_error(y_test, preds_dt))
        mean_dt_r2 = sum(dt_r2) / len(dt_r2)
        mean_dt_mae_usd = (sum(dt_mae) / len(dt_mae)) * 100_000

        # 2. Mô hình đề xuất (Proposed): Random Forest qua 5 seeds (điền vào placeholder ở trên)
        rf_r2, rf_mae, last_rf_preds = run_random_forest_benchmark(
            X_train_scaled, X_test_scaled, y_train, y_test, seeds
        )
        mean_rf_r2 = sum(rf_r2) / len(rf_r2)
        mean_rf_mae_usd = (sum(rf_mae) / len(rf_mae)) * 100_000
        dt_cv_percent = statistics.stdev(dt_r2) / mean_dt_r2 * 100
        rf_cv_percent = statistics.stdev(rf_r2) / mean_rf_r2 * 100

        # 3. Ghi số liệu chính thức (kèm 5 seeds) gắn thẳng với Git CodeVersion
        run.log_metric(
            "r2_score",
            round(mean_rf_r2, 4),
            dataset_split="TEST",
            sample_size_n=len(y_test),
            scale_unit="RATIO_0_1",
            raw_values=rf_r2,
        )
        run.log_metric(
            "baseline_dt_r2",
            round(mean_dt_r2, 4),
            dataset_split="TEST",
            sample_size_n=len(y_test),
            scale_unit="RATIO_0_1",
            raw_values=dt_r2,
        )
        # Sai số tiền (USD/căn) — bằng chứng cho con số 32.972 / 45.459 USD nêu trong câu Claim
        run.log_metric(
            "mae_usd",
            round(mean_rf_mae_usd),
            dataset_split="TEST",
            sample_size_n=len(y_test),
            scale_unit="USD",
            raw_values=[m * 100_000 for m in rf_mae],
        )
        run.log_metric(
            "baseline_dt_mae_usd",
            round(mean_dt_mae_usd),
            dataset_split="TEST",
            sample_size_n=len(y_test),
            scale_unit="USD",
            raw_values=[m * 100_000 for m in dt_mae],
        )

        # 4. Biểu đồ 2 khung: So sánh R2 & Giá nhà thật vs. Giá AI dự đoán
        fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
        axes[0].bar(
            ["Decision Tree\n(Baseline)", "Random Forest\n(Proposed)"],
            [mean_dt_r2, mean_rf_r2],
            color=["#94a3b8", "#4f46e5"],
        )
        axes[0].set_ylim(0.5, 0.9)
        axes[0].set_ylabel("Mean R² Score (5 seeds)")
        axes[0].set_title("So sánh R²: Baseline vs. Proposed")
        for idx, val in enumerate([mean_dt_r2, mean_rf_r2]):
            axes[0].text(idx, val + 0.01, f"{val:.4f}", ha="center", fontweight="bold")

        axes[1].scatter(y_test * 100, last_rf_preds * 100, alpha=0.2, s=10, color="#4f46e5")
        axes[1].plot([0, 500], [0, 500], "r--", lw=1.5, label="Dự đoán hoàn hảo")
        axes[1].set_xlabel("Giá nhà thật (nghìn USD)")
        axes[1].set_ylabel("Giá AI dự đoán (nghìn USD)")
        axes[1].set_title(f"Giá thật vs. Dự đoán (MAE ≈ {mean_rf_mae_usd:,.0f} USD)")
        axes[1].legend()
        plt.tight_layout()
        fig.savefig("housing_results.png", dpi=150)
        plt.close(fig)

        run.log_figure("housing_results.png", name="So sánh R2 & Dự đoán giá nhà")

        print(f"Baseline Decision Tree (5 seeds): R2 = {mean_dt_r2:.4f} | MAE = {mean_dt_mae_usd:,.0f} USD | CV% = {dt_cv_percent:.2f}%")
        print(f"Proposed Random Forest (5 seeds): R2 = {mean_rf_r2:.4f} | MAE = {mean_rf_mae_usd:,.0f} USD | CV% = {rf_cv_percent:.2f}%")
        print(f"Cải thiện: +{mean_rf_r2 - mean_dt_r2:.4f} R2 | Giảm sai số {mean_dt_mae_usd - mean_rf_mae_usd:,.0f} USD/căn (N={len(y_test):,})")


if __name__ == "__main__":
    main()

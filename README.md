# Bộ luyện tập Demo ClaimTrace — Dự đoán giá nhà California

Thư mục này là **điểm xuất phát cố định** để luyện demo ClaimTrace đi luyện lại. Kịch bản đầy đủ (lời nói, ảnh chụp màn hình cần chỉ): `D:\ClaimtraceBE\md_local\DemoScript.md`.

> Phiên bản trước của repo (bộ mẫu AdaKV KV-cache với số liệu gõ tay) vẫn còn trong lịch sử Git, trước tag `demo-start`.

## Có gì trong thư mục

| File | Dùng ở | Vai trò |
| :--- | :--- | :--- |
| `housing.csv` | Chặng 1, 3 | Dữ liệu California Housing (20.640 × 9), Pace & Barry 1997 |
| `eda.ipynb` | Chặng 1 | **Pha khám phá**: 3 ô, đã xóa output, chưa gắn giả thuyết |
| `trainDemo.py` | Chặng 3 | **Pha xác nhận**: bản khung, hàm Random Forest để trống cho AI điền |
| `copy/1_boi_canh.txt` | Chặng 2 | Khoảng trống, mã RQ, câu hỏi nghiên cứu |
| `copy/2_gia_thuyet_H1.txt` | Chặng 2 | Phát biểu `H1`, ngưỡng `0.78`, 2 DOI |
| `copy/3_prompt_AI.txt` | Chặng 3 | Câu nhờ Antigravity điền hàm |
| `copy/4_luan_diem.txt` | Chặng 4–5 | Câu luận điểm, con số cần đánh dấu, số liệu chính |
| `backup/trainDemo_solution.py` | Chặng 3 | Bản đã điền sẵn — dùng khi AI điền lỗi lúc demo |
| `scripts/reset_demo.ps1` | Trước mỗi lượt | Đưa thư mục về trạng thái ban đầu, tạo nhánh tập mới |
| `scripts/check_ready.ps1` | Trước mỗi lượt / trước khi chạy script | Tự kiểm tra checklist |
| `scripts/make_data.py` | Khi lỡ xóa | Tạo lại `housing.csv` |

Kết quả mong đợi khi chạy `trainDemo.py` (đã kiểm tra bằng bản dự phòng):
Random Forest `R² = 0.8044`, `MAE = 32,972 USD`; Decision Tree `R² = 0.6193`, `MAE = 45,459 USD`.

## Cài đặt (1 lần)

```powershell
pip install -r requirements.txt
pip install -e "D:\ClaimtraceBE\sdk\python[all]"
```

Cần **quyền push** lên remote `origin` (mức tái lập `EXACT` đòi hỏi code đã push). Nếu không push được lên repo hiện tại, fork về tài khoản của bạn rồi đổi remote:

```powershell
git remote set-url origin https://github.com/<tai-khoan-cua-ban>/<ten-repo>.git
```

## Mỗi lượt luyện tập

1. **Reset:**
   ```powershell
   .\scripts\reset_demo.ps1
   ```
   Bỏ code AI đã điền, ảnh kết quả, output notebook; ngắt kết nối ClaimTrace cũ; tạo nhánh mới `tap-<ngày-giờ>` từ tag `demo-start`.
2. **Web App: tạo workspace MỚI** cho mỗi lượt → Cài đặt Workspace → API Keys → khóa `INGEST_ALL`. *(Workspace cũ còn giả thuyết, lượt chạy, số liệu của lần trước — tập lại trên đó sẽ lẫn số và sai mốc khóa giả thuyết.)*
3. **Kết nối:**
   ```powershell
   claimtrace init <API_KEY> --verify
   ```
4. **Kiểm tra:**
   ```powershell
   .\scripts\check_ready.ps1
   ```
5. Làm theo **6 chặng** trong `DemoScript.md`:
   - **Chặng 0** — Lưu 2 tài liệu tham khảo (DOI trong `copy/2_gia_thuyet_H1.txt`).
   - **Chặng 1** — Chạy 3 ô của `eda.ipynb` (pha khám phá).
   - **Chặng 2** — Khai báo bối cảnh + khóa `H1` (`copy/1_*.txt`, `copy/2_*.txt`).
   - **Chặng 3** — Nhờ AI điền hàm (`copy/3_*.txt`), tự đổi `n_estimators=100`, rồi:
     ```powershell
     git add trainDemo.py eda.ipynb
     ```
     *(Thêm `eda.ipynb` vì chạy notebook ở Chặng 1 đã làm file này thay đổi — thiếu nó thì thư mục chưa sạch, lượt chạy chỉ đạt `PATCHED`.)*
     ```powershell
     git commit -m "feat: implement RandomForest 5-seed benchmark in trainDemo.py"
     ```
     ```powershell
     git push
     ```
     ```powershell
     .\scripts\check_ready.ps1
     ```
     ```powershell
     python trainDemo.py
     ```
   - **Chặng 4** — Tạo luận điểm (`copy/4_luan_diem.txt`).
   - **Chặng 5** — Gắn bằng chứng, đặt số liệu chính, đánh dấu `0.8044`, đánh giá, xem sơ đồ AIF.

**Nếu AI điền lỗi ở Chặng 3:**
```powershell
Copy-Item backup\trainDemo_solution.py trainDemo.py -Force
```
*(Khi đó tỷ lệ dòng AI/Người sẽ không còn đúng — chỉ dùng để cứu buổi demo.)*

## Quy tắc vàng

- **Không chạy `trainDemo.py` trước khi khóa `H1`** trong cùng workspace.
- **Không commit** `.env`, `.claimtrace.json`, `.agents/` — chứa API key (đã có trong `.gitignore`).
- Nhánh `tap-*` có thể xóa sau khi tập: `git branch -D tap-...` (và `git push origin --delete tap-...` nếu đã push).
- Muốn đổi điểm xuất phát (ví dụ sửa khung `trainDemo.py`): commit thay đổi rồi dời tag:
  ```powershell
  git tag -f demo-start
  ```

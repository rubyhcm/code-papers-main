# HỆ THỐNG TÀI LIỆU & KẾ HOẠCH LUẬN VĂN THẠC SĨ

> **Trạng thái (2026-12-16):** Bộ kế hoạch đã được rà soát toàn diện với đề cương chính thức và mã nguồn thực tế (`LightAD/`, `LogFormer/`, `LogRAG/`), nâng cấp lên **phiên bản v2 — sẵn sàng thực hiện từ Task 1.0**.

---

## 📚 Phân loại các file trong thư mục gốc

### Nhóm 1 — Tài liệu chính thức đang sử dụng (Active)

| File | Vai trò | Người đọc |
|---|---|---|
| [`S01.QuiTrinh.Mẫu 2_De cuong LVThS.md`](./S01.QuiTrinh.Mẫu%202_De%20cuong%20LVThS.md) | **Đề cương chính thức** (nguồn chân lý — 4 mục tiêu, ND1–ND4, 6 tháng T1–T6) | GVHD, Hội đồng |
| [`ke_hoach_thuc_hien.md`](./ke_hoach_thuc_hien.md) | **Kế hoạch thực hiện chi tiết (v2)** — chia theo tuần (T1–T6), Gate kiểm soát, ngân sách tài nguyên, rủi ro, danh sách quyết định cần hỏi GVHD | Học viên, GVHD |
| [`ke_hoach_agent_executable.md`](./ke_hoach_agent_executable.md) | **Kế hoạch thực thi cho AI Agent (v2)** — kiểm toán lỗi mã nguồn gốc, quyết định thiết kế D1–D12, Data Contract thống nhất, từng task 1.0–6.16 kèm tiêu chí nghiệm thu | AI Agent, Học viên |
| [`CHANGELOG_ke_hoach.md`](./CHANGELOG_ke_hoach.md) | **Nhật ký thay đổi** — ghi toàn bộ lỗi phát hiện ở bản v1 và lý do chỉnh sửa lên v2 | Học viên, Agent |
| [`gantt-chart.html`](./gantt-chart.html) | Biểu đồ Gantt trực quan 6 tháng (đã có HDFS_v1, Kaggle 2× T4, LogRAG-TG) | Học viên, GVHD |

### Nhóm 2 — Tài liệu tham khảo / bản nháp cũ (Legacy — không dùng làm nguồn thực thi)

| File | Ghi chú |
|---|---|
| `de_cuong_chi_tiet_tong_hop.md` | Bản nháp đề cương giai đoạn đầu (còn nhắc HDFS_v3, Logs2Graph, chưa có ND4 LogRAG-TG). Chỉ dùng tham khảo bố cục chương/phụ lục. |
| `chart-1.html` | Phiên bản biểu đồ Gantt cũ trước khi bổ sung ND4 (LogRAG-TG). Dùng `gantt-chart.html` thay thế. |
| `notes.md` | Ghi chú giải thích khái niệm (seed, std, RQ4…); một số ví dụ nhắc Logs2Graph từ giai đoạn chọn đề tài. |
| `LightAD.pdf`, `LogFormer.pdf`, `LogRAG.pdf` | 3 bài báo gốc dùng trực tiếp cho Task 1.1. |

---

## 🔄 Nguyên tắc đồng bộ

```text
S01.QuiTrinh.Mẫu 2_De cuong LVThS.md  (Nguồn chân lý)
        │
        ├──► ke_hoach_thuc_hien.md          (Lộ trình tuần · Gate · Ngân sách · Rủi ro)
        │
        └──► ke_hoach_agent_executable.md   (D1–D12 · Data Contract · Đặc tả kỹ thuật từng Task)
```

1. **Mã Task khớp 1–1** giữa `ke_hoach_thuc_hien.md` và `ke_hoach_agent_executable.md` (`1.0–1.12`, `2.1–2.13`, `3.1–3.12`, `4.1–4.12` + `5.1*–5.2*`, `5.3–5.16`, `6.1–6.16`).
2. Mọi điều chỉnh phát sinh trong quá trình chạy thực nghiệm đều phải ghi vào `CHANGELOG_ke_hoach.md` và `experiments/deviations_log.md`.

---

## ✅ Checklist đồng bộ v2 (đã xác minh)

- [x] **Datasets:** HDFS_v1 (80/10/10 stratified, seed 42) + BGL (70/15/15 chronological, cửa sổ 20s/10s) — đã loại bỏ hoàn toàn `HDFS_v3`.
- [x] **Phương pháp & LLM:** LightAD + LogFormer + LogRAG (**Mistral-7B-Instruct-v0.2 4-bit** local và **GPT-4o-mini** API) — đã loại bỏ `gpt-3.5-turbo`.
- [x] **Phần cứng & Môi trường:** Kaggle Notebooks (2× Tesla T4, 4 vCPU, 29 GB RAM, 20 GB `/kaggle/working`, phiên 12h) — đã loại bỏ `RTX 3090` / `Python 3.8` / `PyTorch 1.13` cục bộ.
- [x] **Xử lý bất định & Thống kê:** 5 seeds **`42, 43, 44, 45, 46`**, mean ± std, CI 95%, warmup 10 + đo 100 mẫu (P95), NVML/psutil polling 0,1s, **Mann-Whitney U** (α=0,05) + Holm + A12.
- [x] **Nội dung ND1–ND4:** Đủ ND1–ND3 và **ND4 (LogRAG-TG)** với thiết kế xử lý template chưa từng thấy (D9) và đánh giá giả thuyết trung thực (D12).
- [x] **Kiểm toán mã nguồn:** Mọi lệnh chạy và bản patch trong `ke_hoach_agent_executable.md` đã đối chiếu trực tiếp với code thật trong `LightAD/`, `LogFormer/`, `LogRAG/`.

---

## 🚀 Bắt đầu thực hiện ngay

1. Mở [`ke_hoach_agent_executable.md`](./ke_hoach_agent_executable.md) và thực hiện **TASK 1.0** (cấu hình Kaggle GPU + Secrets `HF_TOKEN`, `OPENAI_API_KEY`, thư mục dự án).
2. Thực hiện **TASK 1.1** (tóm tắt & đối chiếu 3 file PDF `LightAD.pdf`, `LogFormer.pdf`, `LogRAG.pdf` với mã nguồn).
3. Theo dõi tiến độ từng tuần bằng [`ke_hoach_thuc_hien.md`](./ke_hoach_thuc_hien.md) và dùng danh sách **6 quyết định thiết kế (D1, D3, D6, D8, D9, D10)** để họp chốt với GVHD vào cuối T1 (Task 1.12).

```bash
# Kiểm tra tiến độ
tail -n 20 progress.log 2>/dev/null || echo "Chưa có task nào hoàn thành — bắt đầu từ TASK 1.0"
grep "\- \[ \]" ke_hoach_thuc_hien.md
```

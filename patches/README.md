# Patches Directory

Thư mục này chứa các bản patch/sửa đổi cho 3 repo baseline (LightAD, LogFormer, LogRAG).

## Lý do

3 repo gốc (`LightAD/`, `LogFormer/`, `LogRAG/`) được giữ trong `.gitignore` để:
1. Tránh commit code của người khác vào repo của mình
2. Dễ so sánh với bản gốc
3. Tuân thủ license

Mọi sửa đổi được lưu dưới dạng patches hoặc wrapper scripts trong thư mục này.

## Cấu trúc

```
patches/
├── lightad/
│   ├── 01_remove_hardcode_path.patch
│   ├── 02_add_seed_support.patch
│   └── README.md
├── logformer/
│   ├── 01_fix_npz_naming.patch
│   ├── 02_memory_optimization.patch
│   └── README.md
└── lograg/
    ├── 01_add_hdfs_support.patch
    ├── 02_4bit_quantization.patch
    ├── 03_fix_embedding.patch
    └── README.md
```

## Sử dụng

Các patches sẽ được tạo trong quá trình thực hiện T3 (tháng 3).

Thay vì sửa trực tiếp trong repo gốc, chúng ta sẽ:
1. Tạo wrapper scripts trong `runners/`
2. Lưu diff patches ở đây để tham khảo
3. Báo cáo đầy đủ trong `experiments/reproduction_report.md`

## Quy tắc

- Mỗi patch phải có mô tả rõ ràng
- Ghi nhận lý do sửa đổi
- Đối chiếu với bài báo gốc
- Tuân thủ license của repo gốc

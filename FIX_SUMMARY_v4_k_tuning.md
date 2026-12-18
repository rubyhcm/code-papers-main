# LightAD v4 K-Tuning Fixes

## Ngày: 2026-12-18

## Vấn đề phát hiện

### 1. UnboundLocalError (Log: new-lightad-2.log)
```
UnboundLocalError: cannot access local variable 'train_seqs_normal' where it is not associated with a value
```
- **Nguyên nhân**: Biến `train_seqs_normal` được sử dụng trong phần K tuning nhưng mới được định nghĩa sau đó.

### 2. Kết quả HDFS tệ hơn nhiều so với v3_fixed (Log: new-lightad-3.log)
- **v3_fixed**: F1 mean = 0.8688 ± 0.0047
- **v4_k_tuning**: F1 mean = 0.6295 ± 0.0307
- **Chênh lệch**: -0.2393 (-27.5%)
- **Nguyên nhân**: Thiếu bước threshold tuning

### 3. IndexError với BGL dataset (Cả 2 log)
```
IndexError: index 2061 is out of bounds for axis 1 with size 1820
```
- **Nguyên nhân**: Dòng code `features[i, unique] = counts` gán giá trị với template IDs chưa được filter, trong khi BGL có template IDs vượt quá `num_templates` (1820).

## Các sửa chữa đã thực hiện

### Fix 1: Di chuyển định nghĩa `train_seqs_normal`
**File**: `notebooks/kaggle/01_baseline_lightad_v4_k_tuning.ipynb`

**Thứ tự mới**:
1. Set random seed
2. **Filter training data** → định nghĩa `train_seqs_normal` ✅
3. Tune K (sử dụng `train_seqs_normal`)
4. Train final model với best K

### Fix 2: Thêm Threshold Tuning
**File**: `notebooks/kaggle/01_baseline_lightad_v4_k_tuning.ipynb`

**Thêm vào hàm `run_experiment`**:
```python
# Tune threshold on validation set
print(f"\n🔧 Threshold Tuning:")
best_threshold = model.threshold
best_f1 = val_metrics['f1']

for percentile in [90, 92, 95, 97, 99]:
    threshold = np.percentile(model.train_distances, percentile)
    val_pred_tuned = (val_scores > threshold).astype(int)
    metrics_tuned = evaluate.compute_metrics(data['val_y'], val_pred_tuned, val_scores)
    print(f"   {percentile}th percentile: F1={metrics_tuned['f1']:.4f} (threshold={threshold:.4f})")
    if metrics_tuned['f1'] > best_f1:
        best_f1 = metrics_tuned['f1']
        best_threshold = threshold

print(f"   ✅ Best: threshold={best_threshold:.4f}, F1={best_f1:.4f}")
model.threshold = best_threshold
```

**Thêm vào class `LightAD`**:
- Thêm thuộc tính `self.train_distances = None` trong `__init__`
- Lưu `self.train_distances = distances` trong `fit()`

### Fix 3: Sửa IndexError trong `_extract_features`
**File**: `notebooks/kaggle/01_baseline_lightad_v4_k_tuning.ipynb`

**Trước (có bug)**:
```python
def _extract_features(self, sequences, num_templates):
    features = np.zeros((len(sequences), num_templates), dtype=np.float32)
    
    for i, seq in enumerate(sequences):
        if len(seq) > 0:
            unique, counts = np.unique(seq, return_counts=True)
            
            # Filter out-of-range template IDs
            valid_mask = unique < num_templates
            unique_filtered = unique[valid_mask]
            counts_filtered = counts[valid_mask]
            
            if len(unique_filtered) > 0:
                features[i, unique_filtered] = counts_filtered
            features[i, unique] = counts  # ❌ BUG: sử dụng unique chưa filter!
    
    return features
```

**Sau (đã sửa)**:
```python
def _extract_features(self, sequences, num_templates):
    features = np.zeros((len(sequences), num_templates), dtype=np.float32)
    
    for i, seq in enumerate(sequences):
        if len(seq) > 0:
            unique, counts = np.unique(seq, return_counts=True)
            
            # Filter out-of-range template IDs
            valid_mask = unique < num_templates
            unique_filtered = unique[valid_mask]
            counts_filtered = counts[valid_mask]
            
            if len(unique_filtered) > 0:
                features[i, unique_filtered] = counts_filtered
            # ✅ Đã xóa dòng lỗi
    
    return features
```

## Kết quả mong đợi

Sau khi sửa:
1. ✅ Không còn UnboundLocalError
2. ✅ Kết quả HDFS cải thiện gần bằng v3_fixed (nhờ threshold tuning)
3. ✅ Không còn IndexError với BGL dataset
4. ✅ Notebook có cả K tuning VÀ threshold tuning = tốt nhất cả hai

## Các bước tiếp theo

1. Upload notebook đã sửa lên Kaggle
2. Chạy lại experiment
3. So sánh kết quả với v3_fixed
4. Kiểm tra BGL dataset hoàn thành không có lỗi

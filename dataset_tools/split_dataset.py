"""
Công cụ chia tập dữ liệu (Train / Val / Test) và tự động tạo data.yaml chuẩn 5 lớp cho YOLO26.
Lưu ý:
  - Nếu bạn dùng Roboflow (Cách 1A): Bạn chỉ cần lấy trực tiếp ảnh trong thư mục `dataset_tools/dataset/images`
    upload thẳng lên project Roboflow `blister_pack_final_dataset` (không bắt buộc phải chạy file này).
  - Nếu bạn gán nhãn offline (bằng MakeSense.ai / LabelImg) tạo file .txt trong `dataset_tools/dataset/labels`:
    Chạy file này để tự động chia 80% Train / 15% Val / 5% Test và sinh sẵn file `data.yaml` chuẩn 5 class.
"""
from pathlib import Path
import random
import shutil

# ==========================
# CẤU HÌNH CHUẨN DỰ ÁN BLISTER AI SYSTEM
# ==========================

DATASET_DIR = Path(__file__).parent / "dataset"

SOURCE_IMAGES = DATASET_DIR / "images"
SOURCE_LABELS = DATASET_DIR / "labels"

TRAIN_RATIO = 0.80
VAL_RATIO = 0.15
TEST_RATIO = 0.05

RANDOM_SEED = 42

IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".tif",
    ".tiff",
}

# 5 lớp chuẩn bắt buộc của hệ thống (khớp 100% với vision/model_profiles.py)
CLASS_NAMES = [
    "blister_full",
    "blister_partial",
    "pocket_empty",
    "pocket_ok",
    "pocket_wrong",
]


def create_empty_labels(image_paths):
    """Tạo file label rỗng cho ảnh negative (băng tải trống không có vỉ) chưa có file .txt."""
    SOURCE_LABELS.mkdir(parents=True, exist_ok=True)
    created_count = 0

    for image_path in image_paths:
        label_path = SOURCE_LABELS / f"{image_path.stem}.txt"
        if not label_path.exists():
            label_path.touch()
            created_count += 1
            print(f"Tạo label rỗng: {label_path.name}")

    return created_count


def create_output_directories():
    """Tạo cấu trúc thư mục YOLO (images/train,val,test và labels/train,val,test)."""
    for split_name in ["train", "val", "test"]:
        (DATASET_DIR / "images" / split_name).mkdir(parents=True, exist_ok=True)
        (DATASET_DIR / "labels" / split_name).mkdir(parents=True, exist_ok=True)


def copy_pair(image_path, split_name):
    """Sao chép một cặp ảnh và label vào tập tương ứng."""
    label_path = SOURCE_LABELS / f"{image_path.stem}.txt"

    destination_image = DATASET_DIR / "images" / split_name / image_path.name
    destination_label = DATASET_DIR / "labels" / split_name / label_path.name

    shutil.copy2(image_path, destination_image)
    shutil.copy2(label_path, destination_label)


def write_data_yaml():
    """Tự động sinh file data.yaml đúng chuẩn 5 class của hệ thống."""
    yaml_path = DATASET_DIR / "data.yaml"
    content = (
        f"path: {DATASET_DIR.resolve().as_posix()}\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n\n"
        f"nc: {len(CLASS_NAMES)}\n"
        f"names: {CLASS_NAMES}\n"
    )
    yaml_path.write_text(content, encoding="utf-8")
    return yaml_path


def main():
    if not SOURCE_IMAGES.exists():
        raise FileNotFoundError(
            f"Không tìm thấy thư mục ảnh: {SOURCE_IMAGES}\n"
            "Hãy chạy capture_basler_dataset.py để chụp ảnh trước!"
        )

    SOURCE_LABELS.mkdir(parents=True, exist_ok=True)

    # Chỉ lấy ảnh nằm trực tiếp trong dataset/images (không lấy lại ảnh trong train/val/test)
    image_paths = sorted(
        path
        for path in SOURCE_IMAGES.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )

    if not image_paths:
        raise RuntimeError(f"Không tìm thấy ảnh nào trong {SOURCE_IMAGES}.")

    print(f"Tổng số ảnh tìm thấy: {len(image_paths)}")

    empty_label_count = create_empty_labels(image_paths)
    print(f"Số label rỗng vừa được tạo: {empty_label_count}")

    random.seed(RANDOM_SEED)
    random.shuffle(image_paths)

    total = len(image_paths)
    train_count = int(total * TRAIN_RATIO)
    val_count = int(total * VAL_RATIO)

    train_images = image_paths[:train_count]
    val_images = image_paths[train_count : train_count + val_count]
    test_images = image_paths[train_count + val_count :]

    create_output_directories()

    for image_path in train_images:
        copy_pair(image_path, "train")

    for image_path in val_images:
        copy_pair(image_path, "val")

    for image_path in test_images:
        copy_pair(image_path, "test")

    yaml_path = write_data_yaml()

    print("\nChia dataset hoàn tất:")
    print(f"  - Train: {len(train_images)} ảnh")
    print(f"  - Val:   {len(val_images)} ảnh")
    print(f"  - Test:  {len(test_images)} ảnh")

    print("\nCấu trúc thư mục đã tạo:")
    print(" ", DATASET_DIR / "images" / "train")
    print(" ", DATASET_DIR / "images" / "val")
    print(" ", DATASET_DIR / "images" / "test")
    print(" ", DATASET_DIR / "labels" / "train")
    print(" ", DATASET_DIR / "labels" / "val")
    print(" ", DATASET_DIR / "labels" / "test")
    print("  File cấu hình YOLO26:", yaml_path)


if __name__ == "__main__":
    main()

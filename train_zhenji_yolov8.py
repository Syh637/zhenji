#!/usr/bin/env python3
"""
YOLOv8训练脚本
在已有模型基础上训练新数据集
"""

import os
import argparse
from ultralytics import YOLO


def train_yolov8(args):
    """训练YOLOv8模型"""
    # 加载预训练模型
    model = YOLO(args.model)
    
    # 开始训练
    results = model.train(
        data=args.data,
        epochs=args.epochs,
        batch=args.batch,
        imgsz=args.imgsz,
        workers=args.workers,
        project=args.project,
        name=args.name,
        exist_ok=args.exist_ok,
        patience=args.patience,
        verbose=args.verbose
    )
    
    print("\n训练完成！")
    print(f"模型保存路径：{results.save_dir}")
    
    # 评估模型
    metrics = model.val()
    print("\n模型评估结果：")
    print(f"mAP50: {metrics.box.map50:.4f}")
    print(f"mAP50-95: {metrics.box.map:.4f}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="YOLOv8训练脚本")
    
    # 训练参数
    parser.add_argument("--model", type=str, default="/home/ubuntu/Desktop/zhenji/runs/detect/runs/detect/train/weights/best.pt", help="预训练模型")
    parser.add_argument("--data", type=str, default="zhenji_data.yaml", help="数据配置文件")
    parser.add_argument("--epochs", type=int, default=100, help="训练轮数")
    parser.add_argument("--batch", type=int, default=8, help="批量大小")
    parser.add_argument("--imgsz", type=int, default=640, help="图像尺寸")
    parser.add_argument("--workers", type=int, default=4, help="数据加载器工作线程数")
    parser.add_argument("--project", type=str, default="runs/detect", help="保存项目路径")
    parser.add_argument("--name", type=str, default="train_zhenji", help="实验名称")
    parser.add_argument("--exist_ok", action="store_true", help="覆盖现有实验")
    parser.add_argument("--patience", type=int, default=10, help="早停耐心值")
    parser.add_argument("--verbose", action="store_true", help="详细输出")
    
    args = parser.parse_args()
    
    # 检查数据配置文件是否存在
    if not os.path.exists(args.data):
        print(f"错误：数据配置文件 {args.data} 不存在！")
        return
    
    # 检查模型文件是否存在
    if not os.path.exists(args.model):
        print(f"错误：模型文件 {args.model} 不存在！")
        return
    
    # 开始训练
    train_yolov8(args)


if __name__ == "__main__":
    main()
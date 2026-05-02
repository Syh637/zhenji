#!/usr/bin/env python3
"""
验证模型脚本
使用指定的模型对测试数据集进行推理和验证
"""

import os
import cv2
import json
import argparse
import numpy as np
from ultralytics import YOLO
from collections import defaultdict


def load_class_mapping(mapping_path):
    """加载类别映射"""
    if os.path.exists(mapping_path):
        with open(mapping_path, 'r') as f:
            mapping = json.load(f)
        return mapping
    return {"class_names": ["object"], "class_id_map": {"object": 0}}

def calculate_metrics(predictions, ground_truths, iou_threshold=0.5):
    """计算检测指标"""
    if not predictions:
        return {}
    
    total_objects = 0
    total_ground_truth = 0
    true_positives = 0
    false_positives = 0
    false_negatives = 0
    
    class_counts = defaultdict(int)
    class_confidences = defaultdict(list)
    class_tp = defaultdict(int)
    class_fp = defaultdict(int)
    class_fn = defaultdict(int)
    
    for image_name, image_preds in predictions.items():
        total_objects += len(image_preds)
        gt = ground_truths.get(image_name, [])
        total_ground_truth += len(gt)
        
        # 标记已匹配的ground truth
        matched_gt = [False] * len(gt)
        
        # 对预测结果按置信度排序
        sorted_preds = sorted(image_preds, key=lambda x: x['confidence'], reverse=True)
        
        for pred in sorted_preds:
            class_counts[pred['class_name']] += 1
            class_confidences[pred['class_name']].append(pred['confidence'])
            
            # 查找最佳匹配的ground truth
            best_iou = 0
            best_gt_idx = -1
            
            for i, obj in enumerate(gt):
                if not matched_gt[i] and pred['class_id'] == obj['class_id']:
                    iou = calculate_iou(pred['bbox'], obj['bbox'])
                    if iou > best_iou and iou >= iou_threshold:
                        best_iou = iou
                        best_gt_idx = i
            
            if best_gt_idx != -1:
                # 真正例
                true_positives += 1
                class_tp[pred['class_name']] += 1
                matched_gt[best_gt_idx] = True
            else:
                # 假正例
                false_positives += 1
                class_fp[pred['class_name']] += 1
        
        # 计算假负例
        false_negatives += sum(not matched for matched in matched_gt)
        for i, obj in enumerate(gt):
            if not matched_gt[i]:
                class_fn[obj['class_name']] += 1
    
    # 计算每个类别的平均置信度
    class_avg_conf = {}
    for cls, confs in class_confidences.items():
        class_avg_conf[cls] = sum(confs) / len(confs) if confs else 0
    
    # 计算总体指标
    precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
    recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
    f1_score = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    
    metrics = {
        "total_images": len(predictions),
        "total_objects": total_objects,
        "total_ground_truth": total_ground_truth,
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "precision": precision,
        "recall": recall,
        "f1_score": f1_score,
        "class_counts": dict(class_counts),
        "class_avg_confidence": class_avg_conf,
        "class_tp": dict(class_tp),
        "class_fp": dict(class_fp),
        "class_fn": dict(class_fn)
    }
    
    return metrics

def validate_model(args):
    """使用模型进行验证"""
    # 加载模型
    model = YOLO(args.model)

    # 加载类别映射
    mapping = load_class_mapping(args.mapping)
    gt_class_names = mapping.get("class_names", ["object"])
    model_class_names = model.names
    if isinstance(model_class_names, dict):
        pred_class_names = [model_class_names[idx] for idx in sorted(model_class_names)]
    else:
        pred_class_names = list(model_class_names)
    
    # 存储所有预测结果和ground truth
    predictions = {}
    ground_truths = {}
    
    # 处理测试目录中的所有图像
    for file in os.listdir(args.source):
        if file.endswith(('.png', '.jpg', '.jpeg')):
            image_path = os.path.join(args.source, file)
            process_image(model, image_path, pred_class_names, gt_class_names, args.output, predictions, ground_truths)
    
    # 计算并打印指标
    print("\n" + "="*60)
    print("验证结果汇总")
    print("="*60)
    
    metrics = calculate_metrics(predictions, ground_truths)
    print(f"处理图像数量: {metrics.get('total_images', 0)}")
    print(f"检测目标总数: {metrics.get('total_objects', 0)}")
    print(f"真实目标总数: {metrics.get('total_ground_truth', 0)}")
    print(f"真正例: {metrics.get('true_positives', 0)}")
    print(f"假正例: {metrics.get('false_positives', 0)}")
    print(f"假负例: {metrics.get('false_negatives', 0)}")
    print(f"精确率: {metrics.get('precision', 0):.4f}")
    print(f"召回率: {metrics.get('recall', 0):.4f}")
    print(f"F1分数: {metrics.get('f1_score', 0):.4f}")
    
    print("\n各类别检测统计:")
    for cls in sorted(set(list(metrics.get('class_counts', {}).keys()) + list(metrics.get('class_tp', {}).keys()))):
        count = metrics.get('class_counts', {}).get(cls, 0)
        tp = metrics.get('class_tp', {}).get(cls, 0)
        fp = metrics.get('class_fp', {}).get(cls, 0)
        fn = metrics.get('class_fn', {}).get(cls, 0)
        avg_conf = metrics.get('class_avg_confidence', {}).get(cls, 0)
        
        class_precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        class_recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        class_f1 = 2 * class_precision * class_recall / (class_precision + class_recall) if (class_precision + class_recall) > 0 else 0
        
        print(f"  {cls}:")
        print(f"    检测数量: {count}, 真正例: {tp}, 假正例: {fp}, 假负例: {fn}")
        print(f"    平均置信度: {avg_conf:.4f}, 精确率: {class_precision:.4f}, 召回率: {class_recall:.4f}, F1分数: {class_f1:.4f}")
    
    # 保存预测结果和评估指标到JSON文件
    output_json = os.path.join(args.output, "validation_results.json")
    with open(output_json, 'w') as f:
        json.dump({
            "predictions": predictions,
            "ground_truths": ground_truths,
            "metrics": metrics
        }, f, indent=2)
    print(f"\n验证结果和评估指标已保存到: {output_json}")
    
    return metrics

def load_ground_truth(image_path, class_names):
    """加载图像的ground truth标注"""
    # 生成标签文件路径
    label_path = image_path.replace('images', 'labels').replace('.png', '.txt').replace('.jpg', '.txt')
    
    ground_truth = []
    if os.path.exists(label_path):
        with open(label_path, 'r') as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) == 5:
                    class_id = int(parts[0])
                    # YOLO格式：class_id x_center y_center width height (归一化)
                    x_center = float(parts[1])
                    y_center = float(parts[2])
                    width = float(parts[3])
                    height = float(parts[4])
                    
                    # 读取图像尺寸以转换为像素坐标
                    img = cv2.imread(image_path)
                    if img is not None:
                        img_height, img_width = img.shape[:2]
                        # 转换为x1, y1, x2, y2格式
                        x1 = (x_center - width/2) * img_width
                        y1 = (y_center - height/2) * img_height
                        x2 = (x_center + width/2) * img_width
                        y2 = (y_center + height/2) * img_height
                        
                        class_name = class_names[class_id] if class_id < len(class_names) else f"Class {class_id}"
                        ground_truth.append({
                            "class_id": class_id,
                            "class_name": class_name,
                            "bbox": [x1, y1, x2, y2]
                        })
    return ground_truth

def calculate_iou(box1, box2):
    """计算两个边界框的IoU"""
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])
    
    intersection = max(0, x2 - x1) * max(0, y2 - y1)
    area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
    area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])
    union = area1 + area2 - intersection
    
    return intersection / union if union > 0 else 0

def process_image(model, image_path, pred_class_names, gt_class_names, output_dir, predictions, ground_truths):
    """处理单个图像"""
    # 读取图像
    img = cv2.imread(image_path)
    if img is None:
        print(f"无法读取图像：{image_path}")
        return
    
    # 推理
    results = model(image_path)
    
    # 加载ground truth
    gt = load_ground_truth(image_path, gt_class_names)
    ground_truths[os.path.basename(image_path)] = gt
    
    # 存储当前图像的预测结果
    image_predictions = []
    
    # 绘制结果
    for result in results:
        boxes = result.boxes
        for box in boxes:
            # 获取边界框
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            conf = box.conf[0].item()
            cls = int(box.cls[0].item())
            
            # 获取类别名称
            class_name = pred_class_names[cls] if cls < len(pred_class_names) else f"Class {cls}"
            
            # 绘制边界框
            cv2.rectangle(img, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
            
            # 绘制标签
            label = f"{class_name}: {conf:.2f}"
            cv2.putText(img, label, (int(x1), int(y1) - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            # 记录预测结果
            image_predictions.append({
                "class_id": cls,
                "class_name": class_name,
                "confidence": conf,
                "bbox": [x1, y1, x2, y2]
            })
    
    # 保存结果
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, os.path.basename(image_path))
    cv2.imwrite(output_path, img)
    
    # 存储预测结果
    predictions[os.path.basename(image_path)] = image_predictions
    
    # 打印详细信息
    print(f"\n处理完成：{image_path} -> {output_path}")
    print(f"检测到 {len(image_predictions)} 个目标，真实目标 {len(gt)} 个：")
    for pred in image_predictions:
        print(f"  - {pred['class_name']}: 置信度 {pred['confidence']:.4f}, 边界框 {[round(x, 2) for x in pred['bbox']]}")
    if gt:
        print("真实目标：")
        for obj in gt:
            print(f"  - {obj['class_name']}: 边界框 {[round(x, 2) for x in obj['bbox']]}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="模型验证脚本")
    
    # 验证参数
    parser.add_argument("--model", type=str, default="/home/ubuntu/Desktop/zhenji/runs/detect/runs/detect/train_zhenji/weights/best.pt", help="训练好的模型路径")
    parser.add_argument("--source", type=str, default="/home/ubuntu/Desktop/zhenji/data/zhenji_split/test/images", help="测试图像目录")
    parser.add_argument("--output", type=str, default="runs/detect/validate", help="输出目录")
    parser.add_argument("--mapping", type=str, default="class_mapping.json", help="用于解析GT标签的类别映射文件")
    
    args = parser.parse_args()
    
    # 检查模型文件是否存在
    if not os.path.exists(args.model):
        print(f"错误：模型文件 {args.model} 不存在！")
        return
    
    # 检查测试目录是否存在
    if not os.path.exists(args.source):
        print(f"错误：测试目录 {args.source} 不存在！")
        return
    
    # 开始验证
    validate_model(args)


if __name__ == "__main__":
    main()
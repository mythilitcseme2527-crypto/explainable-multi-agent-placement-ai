"""CLI script to train and evaluate Skillora's ML & Multi-Agent models."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.ml.evaluator import train_and_evaluate_models


if __name__ == "__main__":
    print("Training Skillora models on synthetic demo dataset (80/20 stratified split, seed=42)...")
    summary = train_and_evaluate_models(use_synthetic_demo=True, random_seed=42)
    print(f"Dataset: {summary['dataset_name']} | Synthetic Demo: {summary['is_synthetic_demo']}")
    for m in summary["models"]:
        print(
            f"  - {m['model_name']}: "
            f"Accuracy={m['accuracy']:.4f}, Macro-F1={m['macro_f1']:.4f}, Weighted-F1={m['weighted_f1']:.4f}"
        )
    print("Model training and evaluation complete.")

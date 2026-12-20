#!/usr/bin/env python3
"""
DeepGuard — model self-check.  Run from anywhere:

    cd ai-engine && python verify_models.py

Loads every model artifact through the SAME code path the API uses
(main.ModelRegistry.load_models), prints where each file was found, scores two
sample transactions, and exits 0 only if the real models are active
(non-zero if the engine would fall back to DEMO mode).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import main  # noqa: E402  (importing main does NOT load models — startup does)

OK, WARN, FAIL = "✅", "⚠️ ", "❌"


def main_check() -> int:
    reg = main.registry
    reg.load_models()

    model_dir, gnn_dir = Path(reg.model_dir), Path(reg.gnn_dir) if reg.gnn_dir else None
    print(f"\nModel folder : {model_dir}")
    print(f"GNN folder   : {gnn_dir}\n")

    expected = ["isolation_forest.pkl", "xgboost_model.json", "scaler.pkl",
                "feature_cols.pkl", "model_metadata.json"]
    for name in expected:
        found = (model_dir / name).is_file()
        print(f"  {OK if found else FAIL} {name}")
    ae = [n for n in ("autoencoder.keras", "autoencoder.h5") if (model_dir / n).is_file()]
    print(f"  {OK if ae else WARN} autoencoder file: {', '.join(ae) or 'missing (optional — weight is 0 in the ensemble)'}")
    if gnn_dir:
        for name in ["gnn_model.pt", "gnn_metadata.json", "gnn_edge_num_mean.npy", "gnn_edge_num_std.npy",
                     "gnn_node_feat_mean.npy", "gnn_node_feat_std.npy"]:
            found = (gnn_dir / name).is_file()
            print(f"  {OK if found else WARN} GNN/{name}")

    print("\nLoaded into memory:")
    if reg.is_demo_mode():
        print(f"  {FAIL} DEMO MODE — real models did NOT load (see log lines above for the file it couldn't find).")
        return 1
    print(f"  {OK} Isolation Forest, scaler, {len(reg.feature_cols)} features, metadata")
    print(f"  {OK if reg.xgboost_model is not None else FAIL} XGBoost")
    print(f"  {OK if reg.autoencoder is not None else WARN} Autoencoder"
          + ("" if reg.autoencoder is not None else "  (not loaded — engine runs fine without it; check tensorflow/keras versions)"))
    print(f"  {OK if reg.is_gnn_available() else WARN} GNN"
          + ("" if reg.is_gnn_available() else "  (optional — needs: pip install torch==2.2.2 torch_geometric==2.5.3)"))
    print(f"  Ensemble weights: { {k: round(v, 3) for k, v in reg.ensemble_weights.items()} }  "
          f"threshold={reg.ensemble_threshold:.4f}")

    sample = main.Transaction(timestamp="2022-09-01 03:10:00", account="A1", to_account="B1",
                              amount_paid=12500.0, amount_received=12500.0, payment_format="Wire",
                              sender_tx_count=40, sender_unique_receivers=30, receiver_tx_count=5)
    res = main.analyze_transactions([sample], use_gnn=False)[0]
    print(f"\nSample scoring: risk={res.risk_score}  level={res.risk_level}  "
          f"xgb={res.xgboost_score}  if={res.isolation_forest_score}  ae={res.autoencoder_score}")
    print(f"\n{OK} Real models are active.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main_check())

#!/usr/bin/env python3
"""
scripts/make_paper_results.py

Reproducible evaluation script for paper results:
1. Copies data/trade_data.db to a temporary copy so production DB is never touched.
2. Calls the live prediction logic (the exact logic powering /api/prediction/predict)
   for 5 series:
     - IND flow X
     - IND flow M
     - USA flow X
     - CHN flow M
     - DEU flow X
   (World aggregate 'W00', forecast_years=3).
3. Writes raw JSON and a comprehensive CSV for each series to the output folder.
4. Executes the live policy simulation engine (powering POST /api/simulator/run)
   for USA reporter, partner CHN, product 85, elasticity -1.5, tariffs 10, 25, 50.
5. Renders deterministic plots (fig_<series>.png) directly from the saved JSON files.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Dict, Any, List

# Ensure project root and backend are on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

ORIGINAL_DB_PATH = PROJECT_ROOT / "data" / "trade_data.db"


def compute_sha256(file_path: Path) -> str:
    """Computes SHA-256 hash of a file."""
    sha = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            sha.update(chunk)
    return sha.hexdigest()


def run_all(output_dir: Path, include_simulations: bool = True, include_plots: bool = True):
    print("=" * 70)
    print("REPRODUCIBLE PAPER RESULTS PIPELINE")
    print("=" * 70)

    if not ORIGINAL_DB_PATH.exists():
        raise FileNotFoundError(f"Original database not found at: {ORIGINAL_DB_PATH}")

    orig_sha256 = compute_sha256(ORIGINAL_DB_PATH)
    orig_mtime = ORIGINAL_DB_PATH.stat().st_mtime
    print(f"[DB INTEGRITY] Original DB: {ORIGINAL_DB_PATH}")
    print(f"[DB INTEGRITY] SHA-256 before run: {orig_sha256}")

    # Create temporary copy of database
    temp_dir = tempfile.mkdtemp(prefix="paper_res_db_")
    temp_db_path = Path(temp_dir) / "temp_trade_data.db"
    shutil.copyfile(ORIGINAL_DB_PATH, temp_db_path)
    print(f"[DB ISOLATION] Created temp copy at: {temp_db_path}")

    # Set environment variables for isolation
    os.environ["DB_PATH"] = str(temp_db_path)
    os.environ["DATABASE_URL"] = f"sqlite:///{temp_db_path}"

    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"[OUTPUT] Target directory: {output_dir}")

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.api.prediction import run_prediction_logic
    from app.schemas import SimulationRequest
    from app.services.simulation_engine import simulation_engine

    engine = create_engine(
        f"sqlite:///{temp_db_path}",
        connect_args={"check_same_thread": False},
        echo=False,
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()

    # Define prediction series
    series_targets = [
        ("IND", "X", "IND_X"),
        ("IND", "M", "IND_M"),
        ("USA", "X", "USA_X"),
        ("CHN", "M", "CHN_M"),
        ("DEU", "X", "DEU_X"),
    ]

    saved_json_files: Dict[str, Path] = {}

    try:
        print("\n--- 1. RUNNING LIVE PREDICTION SUITE ---")
        for rep, flow, series_id in series_targets:
            print(f"\nProcessing series: {series_id} ({rep} flow {flow}, World aggregate, forecast_years=3)...")
            pred_resp = run_prediction_logic(
                reporter=rep,
                flow=flow,
                forecast_years=3,
                start_year=None,
                end_year=None,
                db=db,
            )

            # Convert response to dict
            pred_dict = pred_resp.model_dump()

            # 1. Save raw JSON
            json_file = output_dir / f"prediction_{series_id}.json"
            with open(json_file, "w", encoding="utf-8") as f:
                json.dump(pred_dict, f, indent=2, sort_keys=True)
            saved_json_files[series_id] = json_file
            print(f"  -> Saved JSON: {json_file.name}")

            # 2. Save CSV with model metrics
            csv_file = output_dir / f"prediction_{series_id}.csv"
            with open(csv_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "model_key",
                    "display_name",
                    "model_order",
                    "is_selected",
                    "mae",
                    "rmse",
                    "mape",
                    "r2",
                    "aic",
                    "bic",
                    "baseline_mae",
                    "training_years",
                    "test_years",
                    "low_confidence_warning",
                ])

                # Row 1: Historical Mean Baseline
                # Note: The codebase ONLY computes baseline_mae via float(mean_absolute_error(y_test, baseline_test_preds)).
                # Extra baseline metrics (RMSE, MAPE, R2, AIC, BIC) are not computed by the backend and left blank.
                writer.writerow([
                    "historical_mean_baseline",
                    "Historical Mean Baseline",
                    "N/A",
                    "False",
                    pred_dict["baseline_mae"],
                    "",  # rmse (not computed by codebase)
                    "",  # mape (not computed by codebase)
                    "",  # r2 (not computed by codebase)
                    "",  # aic (not computed by codebase)
                    "",  # bic (not computed by codebase)
                    pred_dict["baseline_mae"],
                    str(pred_dict["training_years"]),
                    str(pred_dict["test_years"]),
                    pred_dict["low_confidence_warning"] or "",
                ])

                # Subsequent rows: candidate models
                for m_key, m_val in pred_dict["models"].items():
                    metrics = m_val["metrics"]
                    writer.writerow([
                        m_key,
                        m_val["display_name"],
                        m_val.get("model_order", "N/A"),
                        str(m_val.get("is_best", False)),
                        metrics["mae"],
                        metrics["rmse"],
                        metrics["mape"],
                        metrics["r2"],
                        metrics["aic"] if metrics.get("aic") is not None else "",
                        metrics["bic"] if metrics.get("bic") is not None else "",
                        pred_dict["baseline_mae"],
                        str(pred_dict["training_years"]),
                        str(pred_dict["test_years"]),
                        pred_dict["low_confidence_warning"] or "",
                    ])
            print(f"  -> Saved CSV:  {csv_file.name}")

        # 2. Run Simulations
        if include_simulations:
            print("\n--- 2. RUNNING COUNTERFACTUAL POLICY SIMULATION SUITE ---")
            sim_tariffs = [10.0, 25.0, 50.0]
            sim_summary_rows = []

            for tariff in sim_tariffs:
                print(f"Simulating USA -> CHN (HS 85, elasticity=-1.5, tariff={tariff}%)...")
                req = SimulationRequest(
                    reporter_iso="USA",
                    partner_iso="CHN",
                    product_code="85",
                    tariff_pct=tariff,
                    demand_shock_pct=0.0,
                    price_elasticity=-1.5,
                    diversion_rate=0.40,
                    baseline_year=None,
                    projection_horizon_years=4,
                )
                sim_res = simulation_engine.run_simulation(db=db, req=req)
                sim_dict = sim_res.model_dump()

                sim_file = output_dir / f"simulation_USA_CHN_85_tariff_{int(tariff)}.json"
                with open(sim_file, "w", encoding="utf-8") as f:
                    json.dump(sim_dict, f, indent=2, sort_keys=True)
                print(f"  -> Saved JSON: {sim_file.name}")

                sim_summary_rows.append({
                    "tariff_pct": tariff,
                    "baseline_year": sim_res.baseline.year,
                    "flow_reporter": sim_res.baseline.reporter_iso,
                    "flow_partner": sim_res.baseline.partner_iso,
                    "product_code": sim_res.baseline.product_code,
                    "baseline_imports": sim_res.baseline.baseline_imports,
                    "baseline_exports": sim_res.baseline.baseline_exports,
                    "simulated_imports": sim_res.shock_impact.simulated_imports,
                    "delta_value": sim_res.shock_impact.import_delta_value,
                    "delta_pct": sim_res.shock_impact.import_delta_pct,
                    "tariff_revenue": sim_res.shock_impact.annual_tariff_revenue,
                    "diversion_total": sim_res.shock_impact.total_diverted_volume,
                })

            # Save simulation summary CSV
            sim_csv = output_dir / "simulation_USA_CHN_85_summary.csv"
            with open(sim_csv, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=[
                    "tariff_pct",
                    "baseline_year",
                    "flow_reporter",
                    "flow_partner",
                    "product_code",
                    "baseline_imports",
                    "baseline_exports",
                    "simulated_imports",
                    "delta_value",
                    "delta_pct",
                    "tariff_revenue",
                    "diversion_total",
                ])
                writer.writeheader()
                writer.writerows(sim_summary_rows)
            print(f"  -> Saved CSV:  {sim_csv.name}")

        # 3. Plotting
        if include_plots:
            print("\n--- 3. RENDERING FIGURES FROM SAVED JSON ONLY ---")
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt

            # Fixed plot styling for deterministic high-contrast rendering
            INK = "#000000"
            plt.rcParams["font.sans-serif"] = "DejaVu Sans"
            plt.rcParams["font.family"] = "sans-serif"
            plt.rcParams["figure.dpi"] = 300
            plt.rcParams["text.color"] = INK
            plt.rcParams["axes.labelcolor"] = INK
            plt.rcParams["xtick.color"] = INK
            plt.rcParams["ytick.color"] = INK

            for series_id, json_path in saved_json_files.items():
                fig_file = output_dir / f"fig_{series_id}.png"
                with open(json_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                hist_series = data["historical_series"]
                best_model = data["best_model"]
                best_model_data = data["models"][best_model]
                backtest_series = best_model_data["backtest_series"]
                forecast_series = best_model_data["forecast_series"]
                model_order = best_model_data.get("model_order", "")

                fig, ax = plt.subplots(figsize=(9.4, 4.7))

                # 1. Historical Actuals
                hx = [pt["year"] for pt in hist_series]
                hy = [pt["actual"] / 1e9 for pt in hist_series]
                ax.plot(hx, hy, marker="o", markersize=6.0, color="#0F4C81", linewidth=2.4, label="Historical Actuals (World)")

                # 2. Backtest Predictions
                bx = [pt["year"] for pt in backtest_series]
                by = [pt["predicted"] / 1e9 for pt in backtest_series]
                ax.plot(bx, by, marker="s", markersize=6.0, linestyle="--", color="#C2410C", linewidth=2.4, label=f"Backtest ({best_model})")

                # 3. Future Forecast with Bounds
                fx = [pt["year"] for pt in forecast_series]
                fy = [pt["predicted"] / 1e9 for pt in forecast_series]
                flow = [pt["lower_bound"] / 1e9 for pt in forecast_series]
                fhigh = [pt["upper_bound"] / 1e9 for pt in forecast_series]

                # Connect last historical point to first forecast point
                fx_conn = [hx[-1]] + fx
                fy_conn = [hy[-1]] + fy
                flow_conn = [hy[-1]] + flow
                fhigh_conn = [hy[-1]] + fhigh

                ax.plot(fx_conn, fy_conn, marker="^", markersize=6.5, linestyle="-.", color="#065F46", linewidth=2.4, label=f"Forecast: {best_model} ({model_order})")
                ax.fill_between(fx_conn, flow_conn, fhigh_conn, color="#10B981", alpha=0.22, label="95% Confidence Bounds")

                ax.set_title(f"Trade Series {series_id}: Historical & Multi-Step Projection\nChart Driver: {best_model} ({model_order})", fontsize=12.6, fontweight="bold", color=INK, pad=10)
                ax.set_xlabel("Year", fontsize=11.0, fontweight="bold", color=INK)
                ax.set_ylabel("Trade Value (Billions USD)", fontsize=11.0, fontweight="bold", color=INK)
                ax.tick_params(axis="both", labelsize=10.5, colors=INK)
                for lbl in ax.get_xticklabels() + ax.get_yticklabels():
                    lbl.set_fontweight("bold")
                for spine in ax.spines.values():
                    spine.set_color("#1E293B")
                    spine.set_linewidth(1.2)
                ax.grid(True, linestyle=":", color="#94A3B8", alpha=0.8)
                leg = ax.legend(loc="best", frameon=True, fontsize=9.8, edgecolor="#1E293B", facecolor="#FFFFFF")
                for t in leg.get_texts():
                    t.set_color(INK)
                    t.set_fontweight("bold")
                plt.tight_layout()

                # Deterministic metadata
                fig.savefig(fig_file, dpi=300, metadata={"Software": "matplotlib", "Creation Time": None})
                plt.close(fig)
                print(f"  -> Generated plot: {fig_file.name}")

    finally:
        db.close()
        engine.dispose()
        # Clean up temporary database
        try:
            shutil.rmtree(temp_dir)
            print(f"\n[CLEANUP] Deleted temporary database folder: {temp_dir}")
        except Exception as e:
            print(f"[CLEANUP WARNING] Could not remove temp dir: {e}")

    # Verify original DB was completely untouched
    post_sha256 = compute_sha256(ORIGINAL_DB_PATH)
    post_mtime = ORIGINAL_DB_PATH.stat().st_mtime
    print(f"[DB INTEGRITY] SHA-256 after run:  {post_sha256}")
    if orig_sha256 != post_sha256 or orig_mtime != post_mtime:
        raise RuntimeError("CRITICAL ERROR: Original database was modified during execution!")
    print("[DB INTEGRITY SUCCESS] data/trade_data.db is 100% UNTOUCHED and VERIFIED identical.\n")


def main():
    parser = argparse.ArgumentParser(description="Generate reproducible paper results.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROJECT_ROOT / "docs" / "paper_results",
        help="Directory to save output files.",
    )
    parser.add_argument(
        "--no-simulations",
        action="store_true",
        help="Skip policy simulations.",
    )
    parser.add_argument(
        "--no-plots",
        action="store_true",
        help="Skip figure plotting.",
    )
    args = parser.parse_args()

    run_all(
        output_dir=args.output_dir,
        include_simulations=not args.no_simulations,
        include_plots=not args.no_plots,
    )


if __name__ == "__main__":
    main()

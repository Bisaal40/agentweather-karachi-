import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def evaluate_predictions(y_true, y_pred) -> dict:
    """Compute RMSE, MAE, and R2 for a single target array/series."""
    y_true_arr = np.asarray(y_true, dtype=float)
    y_pred_arr = np.asarray(y_pred, dtype=float)

    rmse = float(np.sqrt(mean_squared_error(y_true_arr, y_pred_arr)))
    mae = float(mean_absolute_error(y_true_arr, y_pred_arr))
    r2 = float(r2_score(y_true_arr, y_pred_arr))

    return {
        "rmse": round(rmse, 4),
        "mae": round(mae, 4),
        "r2": round(r2, 4),
    }


def evaluate_model(
    model_name: str,
    y_true: pd.DataFrame,
    y_pred: pd.DataFrame | np.ndarray,
    results_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """
    Evaluate predictions across all target columns and append rows with columns:
    ['model', 'metric', 'rmse', 'mae', 'r2'] to results_df.
    """
    if not isinstance(y_pred, pd.DataFrame):
        y_pred = pd.DataFrame(y_pred, columns=y_true.columns, index=y_true.index)

    rows = []
    for col in y_true.columns:
        scores = evaluate_predictions(y_true[col], y_pred[col])
        rows.append(
            {
                "model": model_name,
                "metric": col,
                "rmse": scores["rmse"],
                "mae": scores["mae"],
                "r2": scores["r2"],
            }
        )

    new_results = pd.DataFrame(rows)
    if results_df is None or results_df.empty:
        return new_results

    return pd.concat([results_df, new_results], ignore_index=True)

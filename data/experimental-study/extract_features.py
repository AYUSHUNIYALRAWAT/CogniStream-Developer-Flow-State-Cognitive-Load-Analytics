"""Export EEG activity predictions for each held-out participant."""

from pathlib import Path

import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    f1_score,
    confusion_matrix,
)
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

ROOT = Path(__file__).resolve().parent

ACTIVITIES = [
    "BL01",
    "BL02",
    "BL03",
    "BL04",
]


def main():
    data = pd.read_csv(
        ROOT / "features.csv",
        dtype={"Participante": str},
    )

    feature_columns = [
        column
        for column in data.columns
        if column.endswith("_delta_dB")
    ]

    X = data[feature_columns]
    y = data["Atividade"]
    participants = data["Participante"]

    model = make_pipeline(
        StandardScaler(),
        SVC(kernel="rbf"),
    )

    validation = LeaveOneGroupOut()

    prediction_rows = []
    participant_metrics = []

    output_dir = ROOT / "prediction_exports"
    output_dir.mkdir(exist_ok=True)

    for train_idx, test_idx in validation.split(
        X, y, groups=participants
    ):
        X_train = X.iloc[train_idx]
        X_test = X.iloc[test_idx]

        y_train = y.iloc[train_idx]
        y_test = y.iloc[test_idx]

        participant = participants.iloc[test_idx[0]]

        model.fit(X_train, y_train)
        predictions = model.predict(X_test)

        accuracy = accuracy_score(
            y_test, predictions
        )

        macro_f1 = f1_score(
            y_test,
            predictions,
            labels=ACTIVITIES,
            average="macro",
            zero_division=0,
        )

        participant_metrics.append({
            "Participant": participant,
            "Samples": len(test_idx),
            "Accuracy": accuracy,
            "Macro_F1": macro_f1,
        })

        for index, actual, predicted in zip(
            test_idx, y_test, predictions
        ):
            prediction_rows.append({
                "Participant": participant,
                "Actual": actual,
                "Predicted": predicted,
                "Correct": actual == predicted,
            })

    prediction_df = pd.DataFrame(prediction_rows)
    metrics_df = pd.DataFrame(participant_metrics)

    prediction_df.to_csv(
        output_dir / "participant_predictions.csv",
        index=False,
    )

    metrics_df.to_csv(
        output_dir / "participant_metrics.csv",
        index=False,
    )

    matrix = confusion_matrix(
        prediction_df["Actual"],
        prediction_df["Predicted"],
        labels=ACTIVITIES,
    )

    matrix_df = pd.DataFrame(
        matrix,
        index=ACTIVITIES,
        columns=ACTIVITIES,
    )

    matrix_df.to_csv(
        output_dir / "confusion_matrix.csv"
    )

    print("Participant evaluation:")
    print(metrics_df.to_string(index=False))

    print(
        "\nOverall accuracy:",
        f"{accuracy_score(prediction_df.Actual, prediction_df.Predicted):.2%}",
    )

    print(f"\nExports saved to {output_dir}")


if __name__ == "__main__":
    main()

from pathlib import Path

import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import LeaveOneGroupOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

data = pd.read_csv(
    Path(__file__).with_name("features.csv"),
    dtype={"Participante": str},
)

X = data.drop(columns=["Participante", "Atividade"])
y = data["Atividade"]
groups = data["Participante"]

models = {
    "Dummy": DummyClassifier(strategy="most_frequent"),
    "Random Forest": RandomForestClassifier(
        n_estimators=200, random_state=42
    ),
    "Logistic Regression": make_pipeline(
        StandardScaler(), LogisticRegression(max_iter=2000)
    ),
    "SVM": make_pipeline(
        StandardScaler(), SVC(kernel="rbf")
    ),
}

results = []

for name, model in models.items():
    predictions = cross_val_predict(
        model, X, y,
        groups=groups,
        cv=LeaveOneGroupOut(),
    )

    results.append({
        "Model": name,
        "Accuracy": accuracy_score(y, predictions),
        "Macro F1": f1_score(
            y, predictions, average="macro", zero_division=0
        ),
    })

results = pd.DataFrame(results).sort_values(
    "Macro F1", ascending=False
)

print(results.to_string(index=False))
results.to_csv(
    Path(__file__).with_name("model_comparison.csv"),
    index=False,
)
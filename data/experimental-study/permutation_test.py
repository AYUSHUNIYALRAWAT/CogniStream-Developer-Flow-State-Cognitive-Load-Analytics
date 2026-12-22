from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score
from sklearn.model_selection import LeaveOneGroupOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

folder = Path(__file__).resolve().parent
data = pd.read_csv(folder / "features.csv", dtype={"Participante": str})

X = data.drop(columns=["Participante", "Atividade"])
y = data["Atividade"].to_numpy()
groups = data["Participante"].to_numpy()

model = make_pipeline(StandardScaler(), SVC(kernel="rbf"))
cv = LeaveOneGroupOut()
rng = np.random.default_rng(42)

def evaluate(labels):
    predictions = cross_val_predict(
        model, X, labels, groups=groups, cv=cv
    )
    return accuracy_score(labels, predictions)

observed = evaluate(y)
n_permutations = 1000
scores = []

for i in range(n_permutations):
    shuffled = y.copy()

    for participant in np.unique(groups):
        mask = groups == participant
        shuffled[mask] = rng.permutation(y[mask])

    scores.append(evaluate(shuffled))

    if (i + 1) % 100 == 0:
        print(f"Completed {i + 1}/{n_permutations}", flush=True)

scores = np.asarray(scores)
p_value = (1 + np.sum(scores >= observed)) / (n_permutations + 1)

print(f"\nObserved SVM accuracy: {observed:.2%}")
print(f"Mean shuffled accuracy: {scores.mean():.2%}")
print(f"Permutation p-value: {p_value:.4f}")

pd.DataFrame({"accuracy": scores}).to_csv(
    folder / "permutation_results.csv", index=False
)
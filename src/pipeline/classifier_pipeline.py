import numpy as np

from sklearn.svm import SVC
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score


def train_classifier(features, labels):

    X = np.asarray(features, dtype=np.float64)
    y = np.asarray(labels)

    if X.ndim != 2:
        raise ValueError("Invalid feature dimensions.")

    if len(X) != len(y):
        raise ValueError("Features and labels must match.")

    if not np.all(np.isfinite(X)):
        raise ValueError("Invalid feature values.")

    if len(np.unique(y)) < 2:
        raise ValueError("At least two classes are required.")

    classifier = Pipeline([
        ("scaler", StandardScaler()),
        ("svm", SVC(kernel="linear"))
    ])

    classifier.fit(X, y)

    return classifier


def predict_class(classifier, features):

    X = np.asarray(features, dtype=np.float64)

    if X.ndim == 1:
        X = X.reshape(1, -1)

    return classifier.predict(X).tolist()


def evaluate_classifier(classifier, features, labels):

    predictions = predict_class(classifier, features)

    return accuracy_score(labels, predictions)
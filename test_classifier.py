import numpy as np
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split

rng = np.random.default_rng(42)

class_a = rng.normal(0, 0.1, (50, 128))
class_b = rng.normal(1, 0.1, (50, 128))

X = np.vstack([class_a, class_b])
y = np.array(["A"] * 50 + ["B"] * 50)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

model = SVC(kernel="linear")
model.fit(X_train, y_train)

predictions = model.predict(X_test)

print("Classifier trained successfully")
print("Embedding dimensions:", X.shape[1])
print("Training samples:", len(X_train))
print("Testing samples:", len(X_test))
print("Accuracy:", accuracy_score(y_test, predictions) * 100, "%")
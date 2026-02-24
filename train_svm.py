from datasets import load_dataset
import pandas as pd
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix
import pickle
import os


# -----------------------------
# TEXT CLEANING FUNCTION
# -----------------------------
def clean_text(text):
    text = text.lower()
    text = re.sub(r"http\S+", " url ", text)   # replace links with word 'url'
    text = re.sub(r"\d+", " ", text)           # remove numbers
    text = re.sub(r"[^a-z\s]", " ", text)      # remove special characters
    text = re.sub(r"\s+", " ", text)           # remove extra spaces
    return text.strip()


print("Loading dataset...")
dataset = load_dataset("drorrabin/phishing_emails-data")

# Convert to pandas
train_df = dataset["train"].to_pandas()
test_df = dataset["test"].to_pandas()

# Combine train + test to avoid bias
full_df = pd.concat([train_df, test_df], ignore_index=True)

print("Columns:", full_df.columns)

# Apply cleaning
print("Cleaning text...")
full_df["cleaned_text"] = full_df["text"].apply(clean_text)

X = full_df["cleaned_text"]
y = full_df["email_type"]

# Fresh train/test split
print("Creating fresh train/test split...")
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

# TF-IDF with bigrams
print("Training TF-IDF with bigrams...")
vectorizer = TfidfVectorizer(
    stop_words="english",
    max_features=20000,
    ngram_range=(1, 2),  # unigrams + bigrams
    min_df=2
)

X_train_tfidf = vectorizer.fit_transform(X_train)
X_test_tfidf = vectorizer.transform(X_test)

# Balanced Logistic Regression
print("Training Balanced Logistic Regression...")
model = LogisticRegression(
    class_weight="balanced",
    max_iter=3000
)

model.fit(X_train_tfidf, y_train)

# Evaluation
print("\nEvaluating Model...\n")
y_pred = model.predict(X_test_tfidf)

print(classification_report(y_test, y_pred))
print("Confusion Matrix:\n", confusion_matrix(y_test, y_pred))

# Save model + vectorizer
os.makedirs("models", exist_ok=True)

pickle.dump(model, open("models/phishing_model.pkl", "wb"))
pickle.dump(vectorizer, open("models/vectorizer.pkl", "wb"))

print("\n✅ Model saved successfully!")
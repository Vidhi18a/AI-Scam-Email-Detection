from transformers import pipeline

classifier = None  # lazy loading

def get_bert_score(text: str) -> float:
    global classifier

    try:
        # Load model only once (fix crash issue)
        if classifier is None:
            classifier = pipeline(
                "text-classification",
                model="mrm8488/bert-tiny-finetuned-sms-spam-detection"
            )

        result = classifier(text[:512])[0]

        if result['label'] == "spam":
            return result['score']
        else:
            return 1 - result['score']

    except Exception as e:
        print("⚠️ BERT ERROR:", e)
        return 0.5  # safe fallback
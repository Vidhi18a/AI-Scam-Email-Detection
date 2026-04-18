def get_html_score(text: str) -> float:
    score = 0

    if "<form" in text:
        score += 0.3

    if "password" in text:
        score += 0.4

    if "iframe" in text:
        score += 0.3

    return min(score, 1.0)
import re

def get_url_score(text: str) -> float:
    urls = re.findall(r'https?://\S+', text)

    if not urls:
        return 0.1

    score = 0

    for url in urls:
        if "bit.ly" in url or "tinyurl" in url:
            score += 0.5

        if "@" in url:
            score += 0.3

        if len(url) > 50:
            score += 0.2

    return min(score, 1.0)
def calculate_risk_score(
    bert_score: float,
    url_score: float,
    domain_score: float,
    html_score: float
) -> float:

    final_score = (
        0.6 * bert_score +
        0.2 * url_score +
        0.1 * domain_score +
        0.1 * html_score
    )

    return round(final_score, 3)
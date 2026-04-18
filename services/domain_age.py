def get_domain_age_score(domain: str) -> float:
    suspicious_domains = ["xyz", "top", "click"]

    for d in suspicious_domains:
        if d in domain:
            return 0.7

    return 0.2
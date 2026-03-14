import re
from urllib.parse import urlparse


def parse_pr_url(pr_url: str) -> tuple[str, str, int]:
    parsed = urlparse(pr_url)
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 4 or parts[2] != "pull":
        raise ValueError("PR URL must look like https://github.com/<owner>/<repo>/pull/<number>")

    owner, repo, _, number_str = parts[:4]
    if not re.fullmatch(r"\d+", number_str):
        raise ValueError("Pull request number must be numeric")
    return owner, repo, int(number_str)

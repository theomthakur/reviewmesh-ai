import pytest

from src.pr_reviewer.utils.parsing import parse_pr_url


def test_parse_pr_url_success() -> None:
    owner, repo, number = parse_pr_url("https://github.com/octocat/hello-world/pull/42")
    assert owner == "octocat"
    assert repo == "hello-world"
    assert number == 42


def test_parse_pr_url_invalid() -> None:
    with pytest.raises(ValueError):
        parse_pr_url("https://github.com/octocat/hello-world/issues/42")

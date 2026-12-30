"""Collect public adoption figures for AgentBridge. Maintainer tool; uses the network.

    python tools/collect_adoption.py

Reads only public GitHub, PyPI and pypistats endpoints, without credentials. A value of
null means the source had no figure, which is not the same as zero. Downloads include
CI, mirrors and the maintainer, so they never show how many people use the package.
"""
import datetime
import json
import urllib.error
import urllib.request

REPOSITORY = "https://api.github.com/repos/Lachlan513/NEXUS-AgentBridge"
OWNER = "Lachlan513"


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "adoption-check"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.load(response)
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None


def outside(items):
    """Count entries not made by the owner or a bot; null when unavailable."""
    if items is None:
        return None
    users = [item.get("user") or item for item in items]
    return sum(user.get("login") != OWNER and user.get("type") != "Bot" for user in users)


def main():
    repository = get(REPOSITORY) or {}
    package = get("https://pypi.org/pypi/nexus-agentbridge/json") or {}
    downloads = (get("https://pypistats.org/api/packages/nexus-agentbridge/recent") or {}).get("data") or {}
    print(json.dumps({
        "collected_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "github": {"stars": repository.get("stargazers_count"), "forks": repository.get("forks_count"),
                   "watchers": repository.get("subscribers_count"),
                   "outside_contributors": outside(get(REPOSITORY + "/contributors?per_page=100")),
                   "outside_issues_and_pull_requests": outside(get(REPOSITORY + "/issues?state=all&per_page=100"))},
        "pypi": {"versions": sorted(package.get("releases", {})),
                 "downloads_last_month_excluding_mirrors": downloads.get("last_month")}}, indent=2))


if __name__ == "__main__":
    main()

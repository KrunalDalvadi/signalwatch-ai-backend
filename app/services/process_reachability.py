import requests


def validate_reachable(url: str, timeout: int = 5):
    try:
        response = requests.get(url, timeout=timeout)
        if response.status_code >= 400:
            raise ValueError(f"URL returned {response.status_code}")
        return True
    except Exception as e:
        raise ValueError(f"Site not reachable: {str(e)}")

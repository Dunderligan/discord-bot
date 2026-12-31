"""
Script that defines the standard network requests that the API will make,
currently keeps track of the API endpoint and key, which should be moved
if script will make requests to different APIs.
"""

import requests

TIMEOUT_SECONDS = 15


class RejectedRequest(Exception):
    def __init__(self, error_code: int):
        self.error_code = error_code
        super().__init__(f"Request was rejected with status code {error_code}")


class UnreachableAPI(Exception):
    """Raised when the API can't be reached, or doesn't answer with valid JSON."""


class Network:
    def __init__(self, api_endpoint: str, api_key: str):
        self.api_endpoint = api_endpoint
        self.api_key = api_key
        self.authorization = {"Authorization": f"Bearer {self.api_key}"}

    def get(self, endpoint: str, response_type):
        """Standard method for making a GET request to the API."""
        return self._request("GET", endpoint, response_type)

    def post(self, endpoint: str, json: dict, response_type):
        """Standard method for making a POST request to the API."""
        return self._request("POST", endpoint, response_type, json)

    def _request(self, method: str, endpoint: str, response_type, json: dict | None = None):
        try:
            response = requests.request(
                method,
                url=f"{self.api_endpoint}/{endpoint}",
                headers=self.authorization,
                json=json,
                timeout=TIMEOUT_SECONDS,
            )
            if response.status_code != 200:
                raise RejectedRequest(response.status_code)
            content = response.json()
        except requests.RequestException as e:
            raise UnreachableAPI(f"{method} {endpoint} failed: {e}") from e
        return response_type.from_json(content)

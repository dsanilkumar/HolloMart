import requests
import math

from functools import lru_cache


@lru_cache(maxsize=1000)
def get_coordinates(pin):

    url = (
        "https://aniket-thapa.github.io/"
        f"india-pincode-api/pincodes/{pin}.json"
    )

    try:

        response = requests.get(url, timeout=15)
        response.raise_for_status()

        data = response.json()

        for office in data.get("offices", []):

            try:

                lat = float(office["latitude"])
                lon = float(office["longitude"])

                if (
                    math.isfinite(lat)
                    and math.isfinite(lon)
                    and 6 <= lat <= 38
                    and 68 <= lon <= 98
                ):
                    return lat, lon

            except (KeyError, TypeError, ValueError):
                continue

    except (requests.RequestException, ValueError):

        raise ValueError(
            "Unable to resolve delivery PIN."
        )

    raise ValueError(
        "Location unavailable for this PIN code."
    )
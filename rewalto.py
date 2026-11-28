import os
import re
import requests

from datetime import datetime, timezone

from agents import (
    PLATFORMS,
    identity,
    family_identity,
    normalize_name,
    normalize_brand
)

from sources import (
    exact_pack,
    effective_pack,
    safe_url
)

API_URL = (
    'https://api.rewalto.com'
    '/v1/data/listings/search'
)

RETAILERS = {
    'blinkit': 'Blinkit',
    'zepto': 'Zepto',
    'instamart': 'Swiggy Instamart',
    'bigbasket': 'BigBasket',
    'jiomart': 'JioMart'
}

LIMIT = 10


def normalize_title(title):

    title = str(title or '').strip()

    title = re.sub(
        r'\s*\((?:tamatar|tameta)\)\s*$',
        '',
        title,
        flags=re.IGNORECASE
    )

    return title


def valid_timestamp(value):

    try:

        observed = datetime.fromisoformat(
            str(value).replace('Z', '+00:00')
        )

        if observed.tzinfo is None:

            return False

        return observed <= datetime.now(
            timezone.utc
        )

    except (ValueError, TypeError):

        return False


def parse_records(
    records,
    retailer,
    pin,
    groups
):

    platform = RETAILERS[retailer]

    count = 0

    for record in records:

        if not isinstance(record, dict):

            continue

        if record.get('retailer') != retailer:

            continue

        latest = record.get('latest') or {}

        if latest.get('pincode') != pin:

            continue

        if latest.get('state') != 'priced':

            continue

        if latest.get('currency') != 'INR':

            continue

        price = latest.get('priceMinor')

        if type(price) is not int or price <= 0:

            continue

        observed = latest.get('observedAt')

        if not valid_timestamp(observed):

            continue

        original_name = str(
            record.get('title') or ''
        ).strip()

        original_brand = str(
            record.get('brand') or ''
        ).strip()

        original_size = str(
            record.get('packSizeRaw') or ''
        ).strip()

        if not original_name:

            continue

        name = normalize_title(
            original_name
        )

        size = effective_pack(
            name,
            original_size
        )

        if (
            not exact_pack(size)
            or re.search(
                r'\bapprox\b|\bapproximately\b',
                name,
                flags=re.IGNORECASE
            )
        ):

            continue

        product_id = identity(
            name,
            size,
            original_brand
        )

        normalized_name = normalize_name(
            name,
            size
        )

        normalized_brand = normalize_brand(
            normalized_name,
            original_brand
        )

        product = groups.setdefault(
            product_id,
            {
                'id': product_id,
                'family_id': family_identity(
                    name,
                    size,
                    original_brand
                ),
                'name': normalized_name,
                'brand': (
                    original_brand
                    if normalized_brand
                    else ''
                ),
                'size': size,
                'category': 'Search results',
                'image': safe_url(
                    record.get('imageUrl')
                ),
                'offers': []
            }
        )

        available = latest.get(
            'inStock'
        )

        if not isinstance(available, bool):

            available = None

        product['offers'].append({
            'platform': platform,
            'price': price / 100,
            'available': available,
            'inventory': None,
            'source': 'Rewalto API',
            'observed_at': observed,
            'retailer_name': original_name,
            'retailer_brand': original_brand,
            'retailer_size': original_size,
            'retailer_sku': record.get(
                'retailerSku'
            ),
            'provider_product_id': record.get(
                'productId'
            ),
            'url': safe_url(
                record.get('url')
            ),
            'pin': pin
        })

        count += 1

    return count


def rewalto_search(query, pin):

    key = os.getenv(
        'REWALTO_API_KEY',
        ''
    ).strip()

    if not key:

        raise ValueError(
            'REWALTO_API_KEY is missing in .env.'
        )

    headers = {
        'Authorization': f'Bearer {key}',
        'Accept': 'application/json'
    }

    groups = {}

    statuses = {
        platform: 'Not checked'
        for platform in PLATFORMS
    }

    charged = 0

    stopped = False

    for retailer, platform in RETAILERS.items():

        if stopped:

            continue

        try:

            response = requests.get(
                API_URL,
                headers=headers,
                params={
                    'q': query,
                    'retailer': retailer,
                    'pincode': pin,
                    'include': 'latest',
                    'limit': LIMIT
                },
                timeout=20,
                allow_redirects=False
            )

            if response.status_code in (
                401,
                402,
                403,
                429
            ):

                errors = {
                    401: 'API key rejected',
                    402: 'API credits exhausted',
                    403: 'API permission denied',
                    429: 'API rate limit reached'
                }

                statuses[platform] = errors[
                    response.status_code
                ]

                stopped = True

                if not groups:

                    raise ValueError(
                        statuses[platform]
                    )

                continue

            if response.status_code != 200:

                statuses[platform] = (
                    f'Provider HTTP {response.status_code}'
                )

                continue

            data = response.json()

            records = data.get(
                'data',
                []
            )

            if not isinstance(records, list):

                statuses[platform] = (
                    'Unexpected response format'
                )

                continue

            count = parse_records(
                records,
                retailer,
                pin,
                groups
            )

            credits = data.get(
                'meta',
                {}
            ).get(
                'credits',
                {}
            ).get(
                'charged'
            )

            statuses[platform] = (
                f'{count} local priced records '
                f'from {len(records)} listings'
            )

            if type(credits) is int:

                charged += credits

                if charged >= 5:

                    stopped = True

            else:

                statuses[platform] += (
                    '; unknown credit charge'
                )

                stopped = True

        except requests.RequestException:

            statuses[platform] = (
                'Network request failed'
            )

        except requests.exceptions.JSONDecodeError:

            statuses[platform] = (
                'Invalid provider response'
            )

    return {
        'products': list(groups.values()),
        'statuses': statuses,
        'credits_charged': charged,
        'price_status': 'Latest recorded prices'
    }
import os
import re
import math
import requests

from datetime import datetime, timezone

from agents import (
    identity,
    family_identity,
    normalize_name,
    normalize_brand,
    clean_pack,
    PLATFORMS
)

API_URL = (
    'https://api.quickcommerceapi.com/v1/groupsearch'
)

API_PLATFORMS = dict(
    zip(
        [
            'BlinkIt',
            'Zepto',
            'Swiggy',
            'BigBasket',
            'JioMart'
        ],
        PLATFORMS
    )
)


def number(value):

    try:

        result = float(value)

        if isinstance(value, bool):

            return None

        if not math.isfinite(result):

            return None

        if result < 0:

            return None

        return result

    except (TypeError, ValueError):

        return None


def safe_url(value):

    if (
        isinstance(value, str)
        and value.startswith(
            ('https://', 'http://')
        )
    ):

        return value

    return None


def normalize(value):

    return ''.join(
        character
        for character in str(value).lower()
        if character.isalnum()
    )


def effective_pack(name, size):

    pattern = (
        r'(\d+(?:\.\d+)?)\s*'
        r'(kg|g|ml|l)?\s*[-–—]\s*'
        r'(\d+(?:\.\d+)?)\s*'
        r'(kg|g|ml|l)\b'
    )

    match = re.search(
        pattern,
        str(name),
        flags=re.IGNORECASE
    )

    if match:

        first_unit = (
            match.group(2)
            or match.group(4)
        )

        return (
            match.group(1)
            + ' '
            + first_unit
            + ' - '
            + match.group(3)
            + ' '
            + match.group(4)
        )

    return str(size or '').strip()


def exact_pack(size):

    return bool(
        re.fullmatch(
            r'(?:\d+x)?\d+(?:\.\d+)?\s*(?:g|ml|pc)',
            clean_pack(size)
        )
    )


def parse_live(payload):

    if (
        not isinstance(payload, dict)
        or payload.get('status') != 'success'
    ):

        raise ValueError(
            'Provider reported an unsuccessful search.'
        )

    data = payload.get('data') or {}

    results = data.get('results')

    if not isinstance(results, dict):

        raise ValueError(
            'Unexpected provider response format.'
        )

    groups = {}

    statuses = {
        platform: 'No results returned'
        for platform in PLATFORMS
    }

    aliases = {
        'instamart': 'Swiggy Instamart',
        'swiggyinstamart': 'Swiggy Instamart',
        'bbnow': 'BigBasket',
        **{
            normalize(key): value
            for key, value in API_PLATFORMS.items()
        }
    }

    for key, value in results.items():

        platform = aliases.get(
            normalize(key)
        )

        if not platform:

            continue

        if isinstance(value, dict):

            value = next(
                (
                    value[field]
                    for field in (
                        'products',
                        'items',
                        'results',
                        'data'
                    )
                    if isinstance(
                        value.get(field),
                        list
                    )
                ),
                []
            )

        if not isinstance(value, list):

            continue

        count = 0

        for index, product in enumerate(value):

            if not isinstance(product, dict):

                continue

            original_name = str(
                product.get('name') or ''
            ).strip()

            original_size = str(
                product.get('quantity') or ''
            ).strip()

            original_brand = str(
                product.get('brand') or ''
            ).strip()

            price = number(
                product.get('offer_price')
            )

            currency = str(
                product.get('currency') or 'INR'
            ).upper()

            if (
                not original_name
                or price is None
                or price <= 0
                or currency not in ('INR', '₹')
            ):

                continue

            size = effective_pack(
                original_name,
                original_size
            )

            name = normalize_name(
                original_name,
                size
            )

            brand = normalize_brand(
                name,
                original_brand
            )

            available = product.get(
                'available'
            )

            available = (
                available
                if isinstance(available, bool)
                else None
            )

            inventory = number(
                product.get('inventory')
            )

            platform_info = product.get(
                'platform'
            )

            if (
                inventory == 0
                or (
                    isinstance(platform_info, dict)
                    and platform_info.get('open') is False
                )
            ):

                available = False

            family_id = family_identity(
                original_name,
                size,
                original_brand
            )

            if (
                exact_pack(size)
                and not re.search(
                    r'\bapprox\b|\bapproximately\b',
                    original_name,
                    flags=re.IGNORECASE
                )
            ):

                group_id = identity(
                    original_name,
                    size,
                    original_brand
                )

            else:

                group_id = (
                    family_id
                    + '|uncertain|'
                    + platform
                    + '|'
                    + str(
                        product.get('id')
                        or index
                    )
                )

            images = product.get(
                'images'
            ) or []

            first_image = (
                images[0]
                if isinstance(images, list) and images
                else images
            )

            if isinstance(first_image, dict):

                first_image = first_image.get(
                    'url'
                )

            image = (
                safe_url(first_image)
                or safe_url(product.get('image'))
            )

            group = groups.setdefault(
                group_id,
                {
                    'id': group_id,
                    'family_id': family_id,
                    'name': name,
                    'size': size or 'Pack size unknown',
                    'brand': original_brand if brand else '',
                    'category': 'Search results',
                    'image': image,
                    'offers': []
                }
            )

            if not group['image']:

                group['image'] = image

            group['offers'].append({
                'platform': platform,
                'price': price,
                'available': available,
                'inventory': inventory,
                'retailer_name': original_name,
                'retailer_size': original_size,
                'retailer_brand': original_brand,
                'url': (
                    safe_url(
                        product.get('deeplink')
                    )
                    or safe_url(
                        product.get('url')
                    )
                ),
                'source': 'QuickCommerce API',
                'observed_at': datetime.now(
                    timezone.utc
                ).isoformat()
            })

            count += 1

        statuses[platform] = (
            f'{count} priced offers returned'
        )

    failed = data.get(
        'failed_platforms'
    ) or []

    if isinstance(failed, dict):

        failed = list(failed)

    if isinstance(failed, list):

        for item in failed:

            if isinstance(item, dict):

                item = (
                    item.get('platform')
                    or item.get('name')
                )

            platform = aliases.get(
                normalize(item)
            )

            if platform:

                statuses[platform] = (
                    'Provider reported failure'
                )

                for group in groups.values():

                    group['offers'] = [
                        offer
                        for offer in group['offers']
                        if offer['platform'] != platform
                    ]

    products = [
        group
        for group in groups.values()
        if group['offers']
    ]

    return {
        'products': products,
        'statuses': statuses,
        'credits_remaining': payload.get(
            'credits_remaining'
        )
    }


def live_search(query, pin, lat, lon):

    key = os.getenv(
        'QUICKCOMMERCE_API_KEY',
        ''
    ).strip()

    if not key:

        raise ValueError(
            'Set QUICKCOMMERCE_API_KEY in .env and restart.'
        )

    response = requests.get(
        API_URL,
        headers={
            'X-API-Key': key,
            'Accept': 'application/json'
        },
        params={
            'q': query,
            'pincode': pin,
            'lat': lat,
            'lon': lon,
            'platforms': ','.join(
                API_PLATFORMS
            )
        },
        timeout=45,
        allow_redirects=False
    )

    if response.status_code != 200:

        errors = {
            401: 'API key rejected',
            402: 'API credits exhausted',
            403: 'API access denied',
            429: 'API rate limit reached'
        }

        raise ValueError(
            errors.get(
                response.status_code,
                f'Provider HTTP {response.status_code}'
            )
        )

    return parse_live(
        response.json()
    )
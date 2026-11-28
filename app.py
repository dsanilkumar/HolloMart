import re
import json
import math
import os

from pathlib import Path
from location import get_coordinates

import requests

from flask import (
    Flask,
    jsonify,
    render_template,
    request
)

from dotenv import load_dotenv

from catalog import CATALOG, demo_search

from sources import live_search

from rewalto import rewalto_search

from database import cached

from agents import (
    PLATFORMS,
    compare,
    group_products,
    platform_count,
    common_platforms,
    eligible_offer
)

load_dotenv(
    Path(__file__).with_name('.env')
)

BASE_DIR = Path(__file__).resolve().parent

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / 'templates'),
    static_folder=str(BASE_DIR / 'static')
)

app.config['TEMPLATES_AUTO_RELOAD'] = True

app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024

CACHE_VERSION = 'groceryiq-3.1'

MODES = {
    'demo': 'Synthetic demo',
    'live': 'QuickCommerce API',
    'rewalto': 'Rewalto API'
}


@app.get('/')
def index():

    return render_template(
        'index.html',
        categories=list(CATALOG),
        platforms=PLATFORMS
    ), 200, {
        'Cache-Control': 'no-store'
    }


def prepare_results(result, mode):

    result = dict(result)

    products = result.get(
        'products',
        []
    )

    families = group_products(
        products
    )

    result['families'] = families

    result['product_count'] = len(
        families
    )

    result['variant_count'] = len(
        products
    )

    result['mode'] = mode

    result['coverage_counts'] = {
        str(required): sum(
            any(
                platform_count(variant) >= required
                for variant in family['variants']
            )
            for family in families
        )
        for required in (3, 4, 5)
    }

    return result


@app.get('/api/search')
def search():

    query = request.args.get(
        'q',
        ''
    ).strip()[:180]

    category = request.args.get(
        'category',
        'All'
    )

    mode = request.args.get(
        'mode',
        'demo'
    )

    pin = request.args.get(
        'pin',
        ''
    ).strip()

    try:

        if mode not in MODES:

            raise ValueError(
                'Invalid price source.'
            )

        if mode == 'demo':

            result = {
                'products': demo_search(
                    query,
                    category
                ),
                'statuses': {},
                'cached': False
            }

            return jsonify(
                prepare_results(
                    result,
                    mode
                )
            )

        if not query and category != 'All':

            query = category

        if not query:

            raise ValueError(
                'Enter a product name to search.'
            )

        if not re.fullmatch(
            r'[1-9]\d{5}',
            pin
        ):

            raise ValueError(
                'Enter a valid six-digit PIN code.'
            )

        if mode == 'rewalto':

            cache_key = json.dumps([
                CACHE_VERSION,
                mode,
                query.lower(),
                pin
            ])

            result = cached(
                cache_key,
                lambda: rewalto_search(
                    query,
                    pin
                )
            )

        else:

            lat, lon = get_coordinates(pin)

            cache_key = json.dumps([
                CACHE_VERSION,
                mode,
                query.lower(),
                pin,
                lat,
                lon
            ])

            result = cached(
                cache_key,
                lambda: live_search(
                    query,
                    pin,
                    lat,
                    lon
                )
            )

        return jsonify(
            prepare_results(
                result,
                mode
            )
        )

    except ValueError as error:

        return jsonify(
            error=str(error)
        ), 400

    except requests.RequestException:

        return jsonify(
            error='Unable to connect to the price provider.'
        ), 502


@app.post('/api/compare')
def comparison():

    body = request.get_json(
        silent=True
    )

    try:

        mode = body['mode']

        items = body['items']

        if mode not in MODES:

            raise ValueError(
                'Invalid price source.'
            )

        if (
            not isinstance(items, list)
            or not items
            or len(items) > 100
        ):

            raise ValueError(
                'Select between 1 and 100 products.'
            )

        seen = set()

        for item in items:

            product_id = item['id']

            quantity = item['quantity']

            if (
                not isinstance(product_id, str)
                or not product_id
                or product_id in seen
                or not isinstance(item['name'], str)
                or type(quantity) is not int
                or not 1 <= quantity <= 99
                or not isinstance(item['offers'], list)
                or len(item['offers']) > 500
            ):

                raise ValueError(
                    'Invalid product selection.'
                )

            seen.add(product_id)

            for offer in item['offers']:

                price = offer['price']

                if (
                    offer['platform'] not in PLATFORMS
                    or offer.get('source') != MODES[mode]
                    or type(price) not in (int, float)
                    or not math.isfinite(price)
                    or not 0 < price <= 1000000
                ):

                    raise ValueError(
                        'Invalid product offer.'
                    )

                inventory = offer.get(
                    'inventory'
                )

                if inventory is not None:

                    if (
                        type(inventory) not in (int, float)
                        or not math.isfinite(inventory)
                        or inventory < 0
                    ):

                        raise ValueError(
                            'Invalid inventory.'
                        )

            if platform_count(item, quantity) == 0:

                raise ValueError(
                    f"{item['name']} has no available offers."
                )

        result = compare(items)

        result['price_status'] = {
            'demo': 'Synthetic demo',
            'live': 'Retrieved QuickCommerce prices',
            'rewalto': 'Latest recorded Rewalto prices'
        }[mode]

        for basket in [
            *result['baskets'],
            result['mixed']
        ]:

            for line in basket['lines']:

                item = items[
                    line['item_index']
                ]

                matches = [
                    offer
                    for offer in item['offers']
                    if (
                        offer['platform'] == line['platform']
                        and offer['price'] == line['unit_price']
                        and eligible_offer(
                            offer,
                            item['quantity']
                        )
                    )
                ]

                if matches:

                    line['observed_at'] = matches[0].get(
                        'observed_at'
                    )

                    line['source'] = matches[0].get(
                        'source'
                    )

        return jsonify(result)

    except (
        KeyError,
        TypeError,
        AttributeError,
        ValueError,
        OverflowError
    ) as error:

        return jsonify(
            error=str(error)
            if isinstance(error, ValueError)
            else 'Invalid basket data.'
        ), 400


if __name__ == '__main__':

    print('HolloMart |', BASE_DIR)

    app.run(
        host=os.environ.get(
            'HOST',
            '127.0.0.1'
        ),
        port=int(
            os.environ.get(
                'PORT',
                '5001'
            )
        ),
        debug=False
    )
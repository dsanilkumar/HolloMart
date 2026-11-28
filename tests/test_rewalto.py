import unittest

from datetime import datetime, timezone
from unittest.mock import patch, Mock

from rewalto import (
    RETAILERS,
    parse_records,
    rewalto_search
)

from agents import platform_count


def listing(
    retailer='blinkit',
    title='Hybrid Tomato (Tamatar)',
    pin='560001',
    price=2400
):

    return {
        'retailer': retailer,
        'retailerSku': '367909',
        'title': title,
        'brand': None,
        'packSizeRaw': '500 g',
        'productId': 'sample-product',
        'imageUrl': None,
        'url': None,
        'latest': {
            'state': 'priced',
            'priceMinor': price,
            'currency': 'INR',
            'inStock': True,
            'pincode': pin,
            'observedAt': datetime.now(
                timezone.utc
            ).isoformat()
        }
    }


class RewaltoTests(unittest.TestCase):

    def test_price_conversion(self):

        groups = {}

        parse_records(
            [listing()],
            'blinkit',
            '560001',
            groups
        )

        product = next(iter(groups.values()))

        self.assertEqual(
            product['offers'][0]['price'],
            24
        )

    def test_wrong_location_rejected(self):

        groups = {}

        parse_records(
            [listing(pin='700019')],
            'blinkit',
            '560001',
            groups
        )

        self.assertEqual(groups, {})

    def test_wrong_retailer_rejected(self):

        groups = {}

        parse_records(
            [listing(retailer='zepto')],
            'blinkit',
            '560001',
            groups
        )

        self.assertEqual(groups, {})

    def test_missing_price(self):

        groups = {}

        parse_records(
            [listing(price=None)],
            'blinkit',
            '560001',
            groups
        )

        self.assertEqual(groups, {})

    def test_three_platform_grouping(self):

        groups = {}

        records = [
            ('blinkit', 'Hybrid Tomato (Tamatar)'),
            ('zepto', 'Tomato Hybrid'),
            ('instamart', 'Hybrid Tomato')
        ]

        for retailer, title in records:

            parse_records(
                [
                    listing(
                        retailer=retailer,
                        title=title
                    )
                ],
                retailer,
                '560001',
                groups
            )

        self.assertEqual(len(groups), 1)

        product = next(iter(groups.values()))

        self.assertEqual(
            platform_count(product),
            3
        )

    def test_unknown_inventory(self):

        groups = {}

        parse_records(
            [listing()],
            'blinkit',
            '560001',
            groups
        )

        product = next(iter(groups.values()))

        self.assertEqual(
            platform_count(product, 1),
            1
        )

        self.assertEqual(
            platform_count(product, 2),
            0
        )

    @patch.dict(
        'os.environ',
        {'REWALTO_API_KEY': 'test-key'}
    )
    @patch('rewalto.requests.get')
    def test_balanced_search(self, request):

        def fake_response(*args, **kwargs):

            retailer = kwargs['params']['retailer']

            response = Mock()

            response.status_code = 200

            response.json.return_value = {
                'data': [
                    listing(retailer=retailer)
                ],
                'meta': {
                    'credits': {
                        'charged': 1
                    }
                }
            }

            return response

        request.side_effect = fake_response

        result = rewalto_search(
            'hybrid tomato',
            '560001'
        )

        self.assertEqual(
            request.call_count,
            len(RETAILERS)
        )

        self.assertEqual(
            len(result['products']),
            1
        )

        self.assertEqual(
            platform_count(result['products'][0]),
            5
        )

        self.assertEqual(
            result['credits_charged'],
            5
        )

    @patch.dict(
        'os.environ',
        {'REWALTO_API_KEY': 'test-key'}
    )
    @patch('rewalto.requests.get')
    def test_empty_response(self, request):

        response = Mock()

        response.status_code = 200

        response.json.return_value = {
            'data': [],
            'meta': {
                'credits': {
                    'charged': 0
                }
            }
        }

        request.return_value = response

        result = rewalto_search(
            'unknown product',
            '560001'
        )

        self.assertEqual(
            result['products'],
            []
        )

        self.assertEqual(
            result['credits_charged'],
            0
        )

    @patch.dict(
        'os.environ',
        {'REWALTO_API_KEY': 'test-key'}
    )
    @patch('rewalto.requests.get')
    def test_exhausted_credits(self, request):

        response = Mock()

        response.status_code = 402

        request.return_value = response

        with self.assertRaisesRegex(
            ValueError,
            'API credits exhausted'
        ):

            rewalto_search(
                'tomato',
                '560001'
            )

        self.assertEqual(request.call_count, 1)


if __name__ == '__main__':
    unittest.main()
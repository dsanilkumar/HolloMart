import unittest

from unittest.mock import patch

from app import app

from agents import PLATFORMS

from catalog import demo_search


class ProjectTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def product(self, name, platforms=None):

        platforms = platforms or PLATFORMS

        return {
            'id': name.lower(),
            'name': name,
            'size': '500 g',
            'quantity': 1,
            'offers': [
                {
                    'platform': platform,
                    'price': 20 + index,
                    'available': True,
                    'inventory': 10,
                    'source': 'Synthetic demo'
                }
                for index, platform in enumerate(platforms)
            ]
        }

    def test_home(self):

        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)

        self.assertIn(b'QuickCommerce API', response.data)

        self.assertIn(b'Rewalto API', response.data)
        self.assertIn(b'ValueMore', response.data)
        self.assertIn(b'enginePrice', response.data)
        self.assertNotIn(b'GroceryIQ', response.data)

    def test_demo_catalog(self):

        self.assertGreater(len(demo_search()), 50)

    def test_demo_search(self):

        response = self.client.get(
            '/api/search?mode=demo&q=milk'
        )

        self.assertEqual(response.status_code, 200)

        self.assertGreater(
            response.json['product_count'],
            0
        )

    def test_category(self):

        response = self.client.get(
            '/api/search?mode=demo&category=Vegetables'
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.json['products']
        )

    def test_unknown_mode(self):

        response = self.client.get(
            '/api/search?mode=unknown'
        )

        self.assertEqual(response.status_code, 400)

    def test_invalid_pin(self):

        response = self.client.get(
            '/api/search?mode=rewalto&q=milk&pin=123'
        )

        self.assertEqual(response.status_code, 400)

    def test_unresolvable_pin(self):
        with patch('app.get_coordinates', side_effect=ValueError('Location unavailable')):
            response = self.client.get('/api/search?mode=live&q=milk&pin=560001')
        self.assertEqual(response.status_code, 400)

    def test_rewalto_route(self):

        with patch(
            'app.cached',
            side_effect=lambda key, fetch: fetch()
        ), patch(
            'app.rewalto_search',
            return_value={
                'products': [],
                'statuses': {}
            }
        ) as provider:

            response = self.client.get(
                '/api/search'
                '?mode=rewalto&q=tomato&pin=560001'
            )

            self.assertEqual(response.status_code, 200)

            provider.assert_called_once_with(
                'tomato',
                '560001'
            )

    def test_quickcommerce_route(self):

        with patch('app.get_coordinates', return_value=(13.0945, 77.586)), patch(
            'app.cached',
            side_effect=lambda key, fetch: fetch()
        ), patch(
            'app.live_search',
            return_value={
                'products': [],
                'statuses': {}
            }
        ) as provider:

            response = self.client.get(
                '/api/search'
                '?mode=live'
                '&q=tomato'
                '&pin=560064'
            )

            self.assertEqual(response.status_code, 200)

            provider.assert_called_once_with(
                'tomato',
                '560064',
                13.0945,
                77.586
            )

    def test_valid_basket(self):

        response = self.client.post(
            '/api/compare',
            json={
                'mode': 'demo',
                'minimum_platforms': 3,
                'items': [
                    self.product('Potato'),
                    self.product('Onion')
                ]
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json['best']['total'],
            40
        )

    def test_two_platforms_accepted(self):

        response = self.client.post(
            '/api/compare',
            json={
                'mode': 'demo',
                'minimum_platforms': 3,
                'items': [
                    self.product(
                        'Potato',
                        ['Blinkit', 'Zepto']
                    )
                ]
            }
        )

        self.assertEqual(response.status_code, 200)

    def test_legacy_minimum_ignored(self):

        response = self.client.post(
            '/api/compare',
            json={
                'mode': 'demo',
                'minimum_platforms': 2,
                'items': [
                    self.product('Potato')
                ]
            }
        )

        self.assertEqual(response.status_code, 200)

    def test_partial_overlap_accepted(self):

        first = self.product(
            'Potato',
            ['Blinkit', 'Zepto', 'BigBasket']
        )

        second = self.product(
            'Onion',
            ['Blinkit', 'Zepto', 'JioMart']
        )

        response = self.client.post(
            '/api/compare',
            json={
                'mode': 'demo',
                'minimum_platforms': 3,
                'items': [first, second]
            }
        )

        self.assertEqual(response.status_code, 200)

    def test_empty_basket(self):

        response = self.client.post(
            '/api/compare',
            json={
                'mode': 'demo',
                'items': []
            }
        )

        self.assertEqual(response.status_code, 400)

    def test_source_mixing_rejected(self):

        product = self.product('Potato')

        product['offers'][0]['source'] = 'Rewalto API'

        response = self.client.post(
            '/api/compare',
            json={
                'mode': 'demo',
                'items': [product]
            }
        )

        self.assertEqual(response.status_code, 400)


if __name__ == '__main__':
    unittest.main()
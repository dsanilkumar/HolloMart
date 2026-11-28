import unittest

from agents import (
    PLATFORMS,
    normalize_name,
    clean_pack,
    identity,
    platform_count,
    common_platforms,
    compare
)

from sources import (
    exact_pack,
    parse_live
)


class UnifiedTests(unittest.TestCase):

    def product(self, name, platforms):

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
                    'source': 'QuickCommerce API'
                }
                for index, platform in enumerate(platforms)
            ]
        }

    def test_weight_conversion(self):

        self.assertEqual(
            clean_pack('1 kg'),
            clean_pack('1000 g')
        )

    def test_volume_conversion(self):

        self.assertEqual(
            clean_pack('1 litre'),
            clean_pack('1000 ml')
        )

    def test_local_name(self):

        self.assertEqual(
            normalize_name('Carrot Gajjari'),
            'Carrot'
        )

    def test_generic_produce(self):

        self.assertEqual(
            identity(
                'Carrot',
                '500 g',
                'fresho!'
            ),
            identity(
                'Carrot Gajjari',
                '500 g',
                'Fruits and Vegetables'
            )
        )

    def test_different_pack(self):

        self.assertNotEqual(
            identity('Potato', '500 g'),
            identity('Potato', '1 kg')
        )

    def test_different_brand(self):

        self.assertNotEqual(
            identity('Milk', '1 L', 'Amul'),
            identity('Milk', '1 L', 'Heritage')
        )

    def test_organic_separation(self):

        self.assertNotEqual(
            identity('Tomato', '500 g'),
            identity('Organic Tomato', '500 g')
        )

    def test_variable_weight(self):

        self.assertFalse(
            exact_pack('400 g - 600 g')
        )

    def test_platform_count(self):

        product = self.product(
            'Potato',
            PLATFORMS
        )

        self.assertEqual(
            platform_count(product),
            5
        )

    def test_duplicate_platform(self):

        product = self.product(
            'Potato',
            ['Blinkit', 'Blinkit', 'Zepto']
        )

        self.assertEqual(
            platform_count(product),
            2
        )

    def test_unknown_stock(self):

        product = self.product(
            'Potato',
            PLATFORMS
        )

        product['offers'][0]['available'] = None

        self.assertEqual(
            platform_count(product),
            4
        )

    def test_quantity_check(self):

        product = self.product(
            'Potato',
            PLATFORMS
        )

        self.assertEqual(
            platform_count(product, 11),
            0
        )

    def test_common_platforms(self):

        first = self.product(
            'Potato',
            ['Blinkit', 'Zepto', 'BigBasket']
        )

        second = self.product(
            'Onion',
            ['Blinkit', 'Zepto', 'JioMart']
        )

        self.assertEqual(
            common_platforms([first, second]),
            {'Blinkit', 'Zepto'}
        )

    def test_comparison(self):

        product = self.product(
            'Potato',
            PLATFORMS
        )

        product['quantity'] = 2

        result = compare([product])

        self.assertEqual(
            result['best']['total'],
            40
        )

    def test_quickcommerce_matching(self):

        payload = {
            'status': 'success',
            'data': {
                'results': {
                    'BlinkIt': [
                        {
                            'name': 'Carrot',
                            'quantity': '500 g',
                            'offer_price': 25,
                            'available': True
                        }
                    ],
                    'Zepto': [
                        {
                            'name': 'Carrot Gajjari',
                            'quantity': '500 g',
                            'offer_price': 24,
                            'available': True
                        }
                    ]
                }
            }
        }

        products = parse_live(payload)['products']

        self.assertEqual(len(products), 1)

        self.assertEqual(
            platform_count(products[0]),
            2
        )


if __name__ == '__main__':
    unittest.main()
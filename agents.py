import re
import math

from decimal import Decimal

PLATFORMS = [
    'Blinkit',
    'Zepto',
    'Swiggy Instamart',
    'BigBasket',
    'JioMart'
]

LOCAL_NAMES = {
    'alugadde',
    'eerulli',
    'bendekayi',
    'menasinakayi',
    'hoo kosu',
    'hoogobbi',
    'dappa menasinakayi',
    'kottambari soppu',
    'thondekaayi',
    'tondekaayi',
    'tondekai',
    'yele kosu',
    'yelekosu',
    'nimbe',
    'southekayi',
    'pudina soppu',
    'karibevina soppu',
    'bellulli',
    'hurulikayi',
    'anabe',
    'gajjari',
    'sorekaayi',
    'paalak',
    'palak'
}

PRODUCE_LABELS = {
    '',
    'fresho',
    'fruits and vegetables',
    'private label',
    'reliance',
    'freshbury',
    'unbranded',
    'generic',
    'no brand'
}

ALIASES = {
    'potato': 'Potato',
    'potatoes': 'Potato',
    'onion': 'Onion',
    'onions': 'Onion',
    'tomato': 'Tomato',
    'tomatoes': 'Tomato',
    'tomato local': 'Local Tomato',
    'local tomato': 'Local Tomato',
    'tomato desi': 'Desi Tomato',
    'desi tomato': 'Desi Tomato',
    'tomato hybrid': 'Hybrid Tomato',
    'hybrid tomato': 'Hybrid Tomato',
    'capsicum green': 'Green Capsicum',
    'green capsicum': 'Green Capsicum',
    'lady finger': 'Okra',
    'lady fingers': 'Okra',
    'ladies fingers': 'Okra',
    'ladys finger': 'Okra',
    'okra': 'Okra',
    'bhindi': 'Okra',
    'coccinia': 'Ivy Gourd',
    'ivy gourd': 'Ivy Gourd',
    'tindli': 'Ivy Gourd',
    'tondekai': 'Ivy Gourd',
    'chilli green': 'Green Chilli',
    'green chilli': 'Green Chilli',
    'green chili': 'Green Chilli',
    'coriander leaves': 'Coriander Leaves',
    'coriander bunch': 'Coriander Leaves',
    'curry leaves': 'Curry Leaves',
    'garlic': 'Garlic',
    'ginger': 'Ginger',
    'spinach': 'Spinach',
    'palak': 'Spinach',
    'paalak': 'Spinach',
    'carrot': 'Carrot',
    'carrot local': 'Local Carrot',
    'local carrot': 'Local Carrot',
    'ooty carrot': 'Ooty Carrot',
    'orange carrot': 'Orange Carrot',
    'cucumber': 'Cucumber',
    'green cucumber': 'Green Cucumber',
    'cucumber green': 'Green Cucumber',
    'english cucumber': 'English Cucumber',
    'radish white': 'White Radish',
    'white radish': 'White Radish',
    'cauliflower': 'Cauliflower',
    'cabbage': 'Cabbage',
    'beetroot': 'Beetroot',
    'bottle gourd': 'Bottle Gourd',
    'ridge gourd': 'Ridge Gourd',
    'bitter gourd': 'Bitter Gourd',
    'ash gourd': 'Ash Gourd',
    'snake gourd': 'Snake Gourd',
    'beans cowpea': 'Cowpea Beans',
    'cowpea beans': 'Cowpea Beans',
    'beans haricot': 'Haricot Beans',
    'haricot beans': 'Haricot Beans',
    'lemon': 'Lemon',
    'mint leaves': 'Mint Leaves',
    'broccoli': 'Broccoli',
    'sweet potato': 'Sweet Potato',
    'button mushroom': 'Button Mushroom',
    'banana': 'Banana',
    'apple': 'Apple',
    'orange': 'Orange',
    'mango': 'Mango',
    'grapes': 'Grapes',
    'pomegranate': 'Pomegranate',
    'papaya': 'Papaya',
    'pineapple': 'Pineapple',
    'watermelon': 'Watermelon',
    'guava': 'Guava'
}

PRODUCE_NAMES = set(ALIASES.values())


def clean_text(value):

    text = str(value or '').lower()

    text = text.replace('’', '')

    text = text.replace("'", '')

    text = text.replace('×', 'x')

    return ' '.join(
        re.findall(
            r'[a-z0-9]+',
            text
        )
    )


def clean_pack(size):

    text = str(size or '').lower().strip()

    text = text.replace('×', 'x')

    text = text.replace('–', '-')

    text = text.replace('—', '-')

    text = re.sub(
        r'\b(?:pieces?|pcs?)\b',
        'pc',
        text
    )

    text = re.sub(
        r'\b(?:litres?|liters?|ltrs?)\b',
        'l',
        text
    )

    text = re.sub(
        r'\b(?:grams?|gms?)\b',
        'g',
        text
    )

    text = re.sub(
        r'\b(?:kilograms?|kgs?)\b',
        'kg',
        text
    )

    def convert(match):

        amount = Decimal(
            match.group(1)
        )

        unit = match.group(2)

        if unit == 'kg':

            amount *= 1000

            unit = 'g'

        elif unit == 'l':

            amount *= 1000

            unit = 'ml'

        return (
            format(amount.normalize(), 'f')
            + ' '
            + unit
        )

    text = re.sub(
        r'(\d+(?:\.\d+)?)\s*(kg|ml|g|l|pc)\b',
        convert,
        text
    )

    text = re.sub(
        r'\s*-\s*',
        '-',
        text
    )

    text = re.sub(
        r'\s*x\s*',
        'x',
        text
    )

    return ' '.join(
        text.split()
    )


def normalize_name(name, size=''):

    text = str(name or '').strip()

    def remove_local(match):

        value = clean_text(
            match.group(1)
        )

        if value in LOCAL_NAMES:

            return ''

        return match.group(0)

    text = re.sub(
        r'\(([^()]*)\)',
        remove_local,
        text
    )

    suffix = re.search(
        r'\s*(\d+(?:\.\d+)?\s*'
        r'(?:kg|g|ml|l|litres?|liters?|ltr|pcs?|pieces?))'
        r'(?:\s+pack)?\s*$',
        text,
        flags=re.IGNORECASE
    )

    if suffix and size:

        prefix = text[:suffix.start()]

        uncertain = re.search(
            r'\bapprox\b|\brange\b|\d\s*[-–]',
            text,
            flags=re.IGNORECASE
        )

        if (
            not uncertain
            and clean_pack(
                suffix.group(1)
            ) == clean_pack(size)
            and not re.search(
                r'\d+\s*[x×]\s*$',
                prefix
            )
        ):

            text = prefix

    text = clean_text(text)

    text = text.replace(
        'organically grown',
        'organic'
    )

    organic = False

    if text.startswith('organic '):

        organic = True

        text = text[8:].strip()

    elif text.endswith(' organic'):

        organic = True

        text = text[:-8].strip()

    for local in sorted(
        LOCAL_NAMES,
        key=len,
        reverse=True
    ):

        ending = ' ' + local

        if text.endswith(ending):

            candidate = text[:-len(ending)].strip()

            if candidate in ALIASES:

                text = candidate

                break

    result = ALIASES.get(
        text,
        text.title()
    )

    if organic:

        result = 'Organic ' + result

    return result


def normalize_brand(name, brand=''):

    name = normalize_name(name)

    base = name.removeprefix(
        'Organic '
    )

    label = clean_text(brand)

    if (
        base in PRODUCE_NAMES
        and label in PRODUCE_LABELS
    ):

        return ''

    return label


def family_identity(name, size='', brand=''):

    normalized = normalize_name(
        name,
        size
    )

    normalized_brand = normalize_brand(
        normalized,
        brand
    )

    return (
        clean_text(normalized)
        + '|'
        + normalized_brand
    )


def identity(name, size, brand=''):

    return (
        family_identity(
            name,
            size,
            brand
        )
        + '|'
        + clean_pack(size)
    )


def eligible_offer(offer, quantity=1):

    platform = offer.get(
        'platform'
    )

    price = offer.get(
        'price'
    )

    inventory = offer.get(
        'inventory'
    )

    if platform not in PLATFORMS:

        return False

    if offer.get('available') is not True:

        return False

    if (
        type(price) not in (int, float)
        or not math.isfinite(price)
        or price <= 0
    ):

        return False

    if inventory is None:

        return (
            quantity == 1
            or offer.get('source') == 'Synthetic demo'
        )

    if (
        type(inventory) not in (int, float)
        or not math.isfinite(inventory)
    ):

        return False

    return inventory >= quantity


def matching_platforms(product, quantity=1):

    return {
        offer['platform']
        for offer in product.get('offers', [])
        if eligible_offer(
            offer,
            quantity
        )
    }


def platform_count(product, quantity=1):

    return len(
        matching_platforms(
            product,
            quantity
        )
    )


def common_platforms(items):

    if not items:

        return set()

    common = set(
        PLATFORMS
    )

    for item in items:

        common &= matching_platforms(
            item,
            item.get('quantity', 1)
        )

    return common


def group_products(products):

    families = {}

    for product in products:

        name = product.get(
            'name',
            ''
        )

        brand = product.get(
            'brand',
            ''
        )

        family_id = product.get(
            'family_id'
        ) or family_identity(
            name,
            product.get('size', ''),
            brand
        )

        family = families.setdefault(
            family_id,
            {
                'id': family_id,
                'name': name,
                'brand': brand,
                'category': product.get(
                    'category',
                    'Search results'
                ),
                'image': product.get('image'),
                'variants': []
            }
        )

        if not family['image']:

            family['image'] = product.get(
                'image'
            )

        family['variants'].append(
            product
        )

    for family in families.values():

        family['variants'].sort(
            key=lambda product: (
                -platform_count(product),
                product.get('size', '')
            )
        )

    return sorted(
        families.values(),
        key=lambda family: family['name'].lower()
    )


def compare(items, platforms=PLATFORMS):

    def choose(item, platform=None):

        offers = [
            offer
            for offer in item['offers']
            if (
                platform is None
                or offer['platform'] == platform
            )
            and eligible_offer(
                offer,
                item['quantity']
            )
        ]

        return min(
            offers,
            key=lambda offer: offer['price'],
            default=None
        )

    def basket(platform):

        lines = []

        missing = []

        total = Decimal('0')

        for index, item in enumerate(items):

            offer = choose(
                item,
                platform
            )

            if offer is None:

                missing.append(
                    item['name']
                    + ' '
                    + item.get('size', '')
                )

                continue

            cost = (
                Decimal(str(offer['price']))
                * item['quantity']
            )

            total += cost

            lines.append({
                'item_index': index,
                'name': item['name'],
                'size': item.get('size', ''),
                'platform': offer['platform'],
                'quantity': item['quantity'],
                'unit_price': offer['price'],
                'cost': float(cost),
                'url': offer.get('url'),
                'retailer_name': offer.get(
                    'retailer_name',
                    item['name']
                )
            })

        complete = bool(items) and not missing

        return {
            'platform': platform or 'Mixed platforms',
            'lines': lines,
            'missing': missing,
            'covered': len(lines),
            'required': len(items),
            'subtotal': float(total) if lines else None,
            'total': float(total) if complete else None,
            'complete': complete
        }

    baskets = [
        basket(platform)
        for platform in platforms
    ]

    best = min(
        (
            result
            for result in baskets
            if result['complete']
        ),
        key=lambda result: result['total'],
        default=None
    )

    rows = []

    for index, item in enumerate(items):

        prices = {}

        for platform in platforms:

            offer = choose(
                item,
                platform
            )

            prices[platform] = (
                float(
                    Decimal(str(offer['price']))
                    * item['quantity']
                )
                if offer is not None
                else None
            )

        rows.append({
            'item_index': index,
            'name': item['name'],
            'size': item.get('size', ''),
            'quantity': item['quantity'],
            'prices': prices
        })

    common = common_platforms(
        items
    )

    return {
        'baskets': baskets,
        'best': best,
        'mixed': basket(None),
        'comparison_rows': rows,
        'platforms': list(platforms),
        'common_platforms': [
            platform
            for platform in platforms
            if platform in common
        ]
    }
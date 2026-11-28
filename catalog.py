import hashlib
from agents import PLATFORMS, identity

CATALOG = {
    'Fruits': (
        'Apple:1 kg:150;'
        'Banana:6 pcs:45;'
        'Orange:1 kg:90;'
        'Grapes:500 g:65;'
        'Mango:1 kg:120;'
        'Pomegranate:1 kg:180'
    ),

    'Vegetables': (
        'Tomato:1 kg:40;'
        'Onion:1 kg:42;'
        'Potato:1 kg:35;'
        'Carrot:500 g:30;'
        'Cucumber:500 g:25;'
        'Spinach:250 g:22;'
        'Capsicum:500 g:55'
    ),

    'Dairy and eggs': (
        'Amul Taaza Milk:1 L:68;'
        'Amul Gold Milk:1 L:76;'
        'Amul Butter:100 g:58;'
        'Amul Paneer:200 g:95;'
        'Curd:400 g:45;'
        'Eggs:6 pcs:48'
    ),

    'Rice, atta and dal': (
        'India Gate Basmati Rice:1 kg:135;'
        'Aashirvaad Atta:5 kg:265;'
        'Toor Dal:1 kg:150;'
        'Moong Dal:1 kg:130;'
        'Chana Dal:1 kg:85;'
        'Sona Masoori Rice:5 kg:310'
    ),

    'Cooking essentials': (
        'Fortune Sunflower Oil:1 L:145;'
        'Tata Salt:1 kg:28;'
        'Sugar:1 kg:48;'
        'Turmeric Powder:100 g:42;'
        'Red Chilli Powder:100 g:55;'
        'Jeera:100 g:68'
    ),

    'Snacks': (
        'Maggi Noodles:70 g:15;'
        'Parle-G Biscuits:250 g:30;'
        'Lay’s Classic Chips:52 g:20;'
        'Oreo Vanilla Biscuits:120 g:35;'
        'Cadbury Dairy Milk:50 g:50'
    ),

    'Beverages': (
        'Tata Tea Gold:500 g:250;'
        'Nescafe Classic Coffee:50 g:175;'
        'Real Mixed Fruit Juice:1 L:110;'
        'Coca-Cola:750 ml:40;'
        'Bisleri Water:1 L:20'
    ),

    'Meat and seafood': (
        'Chicken Breast:500 g:180;'
        'Chicken Curry Cut:500 g:145;'
        'Prawns:250 g:220;'
        'Fish Fillet:500 g:260'
    ),

    'Breakfast and bakery': (
        'Whole Wheat Bread:400 g:50;'
        'Quaker Oats:1 kg:175;'
        'Kelloggs Corn Flakes:475 g:190;'
        'Peanut Butter:350 g:150'
    ),

    'Frozen food': (
        'Frozen Green Peas:500 g:95;'
        'Vanilla Ice Cream:500 ml:120;'
        'Frozen French Fries:500 g:140'
    ),

    'Personal care': (
        'Dove Intense Repair Shampoo:650 ml:480;'
        'Colgate Strong Teeth Toothpaste:200 g:110;'
        'Dove Soap:100 g:65;'
        'Dettol Handwash:200 ml:90'
    ),

    'Household essentials': (
        'Surf Excel Detergent:1 kg:145;'
        'Vim Dishwash Gel:500 ml:110;'
        'Lizol Floor Cleaner:500 ml:105;'
        'Tissue Paper:100 pcs:65'
    ),

    'Baby care': (
        'Pampers Medium Diapers:24 pcs:350;'
        'Johnson Baby Shampoo:200 ml:160'
    ),

    'Dry fruits': (
        'Almonds:250 g:230;'
        'Cashews:250 g:250;'
        'Raisins:250 g:110'
    ),

    'Pet care': (
        'Pedigree Adult Dog Food:1 kg:260;'
        'Whiskas Adult Cat Food:1 kg:320'
    )
}


def demo_search(query='', category='All'):

    rows = []

    for cat, entries in CATALOG.items():

        if category not in ('All', cat):
            continue

        for entry in entries.split(';'):

            name, size, price = entry.split(':')

            price = int(price)

            if not all(
                t in (name + ' ' + size + ' ' + cat).lower()
                for t in query.lower().split()
            ):
                continue

            key = identity(name, size)

            offers = []

            for p in PLATFORMS:

                h = int(
                    hashlib.sha256(
                        (key + p).encode()
                    ).hexdigest()[:8],
                    16
                )

                offers.append({
                    'platform': p,
                    'price': round(
                        price * (0.90 + (h % 21) / 100),
                        2
                    ),
                    'available': True,
                    'inventory': None,
                    'source': 'Synthetic demo'
                })

            rows.append({
                'id': key,
                'name': name,
                'size': size,
                'brand': '',
                'category': cat,
                'offers': offers
            })

    return rows
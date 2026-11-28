'use strict';

const $ = id => document.getElementById(id);

const PLATFORMS = [
    'Blinkit',
    'Zepto',
    'Swiggy Instamart',
    'BigBasket',
    'JioMart'
];

const PAGE_SIZE = 24;

let category = 'All';
let families = [];
let cart = new Map();
let selectedVariants = new Map();
let visibleLimit = PAGE_SIZE;
let searchSerial = 0;
let comparisonSerial = 0;
let toastTimer;

function el(tag, text, className) {
    const node = document.createElement(tag);

    if (text != null) {
        node.textContent = text;
    }

    if (className) {
        node.className = className;
    }

    return node;
}

function money(value) {
    return value == null
        ? '—'
        : new Intl.NumberFormat('en-IN', {
            style: 'currency',
            currency: 'INR'
        }).format(value);
}

function displayDate(value) {
    if (!value) {
        return 'Observation time unavailable';
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return 'Observation time unavailable';
    }

    return new Intl.DateTimeFormat('en-IN', {
        dateStyle: 'medium',
        timeStyle: 'short',
        timeZone: 'Asia/Kolkata'
    }).format(date) + ' IST';
}

function notify(message) {
    $('toast').textContent = message;
    $('toast').hidden = false;

    clearTimeout(toastTimer);

    toastTimer = setTimeout(() => {
        $('toast').hidden = true;
    }, 3500);
}

function modeUI() {
    const mode = $('mode').value;

    $('pinField').hidden = mode === 'demo';

    const notes = {
        demo: 'Demo mode uses fictional prices and stock.',
        live: 'Location-based QuickCommerce search using your delivery PIN. New searches may consume credits.',
        rewalto: 'Latest recorded prices from Rewalto, not verified live prices. New searches may consume up to 5 expected credits.'
    };

    $('modeNote').textContent = notes[mode];
}

function eligibleOffer(offer, quantity = 1) {
    if (
        !PLATFORMS.includes(offer.platform)
        || offer.available !== true
        || typeof offer.price !== 'number'
        || !Number.isFinite(offer.price)
        || offer.price <= 0
    ) {
        return false;
    }

    if (offer.inventory == null) {
        return (
            quantity === 1
            || offer.source === 'Synthetic demo'
        );
    }

    return (
        typeof offer.inventory === 'number'
        && Number.isFinite(offer.inventory)
        && offer.inventory >= quantity
    );
}

function matchingPlatforms(product, quantity = 1) {
    return new Set(
        (product.offers || [])
            .filter(offer => eligibleOffer(offer, quantity))
            .map(offer => offer.platform)
    );
}

function platformCount(product, quantity = 1) {
    return matchingPlatforms(product, quantity).size;
}

function commonPlatforms(items) {
    if (!items.length) {
        return new Set();
    }

    let common = new Set(PLATFORMS);

    for (const item of items) {
        const matching = matchingPlatforms(
            item,
            item.quantity
        );

        common = new Set(
            [...common].filter(
                platform => matching.has(platform)
            )
        );
    }

    return common;
}

function canSelect(product, quantity = 1) {
    if (quantity <= 0) {
        return true;
    }

    return quantity <= 99
        && platformCount(product, quantity) > 0;
}

function invalidateComparison() {
    comparisonSerial++;

    $('comparisonSection').hidden = true;
    $('results').replaceChildren();

    window.HolloMartCharts?.clear();
}

function resetContext() {
    searchSerial++;

    cart.clear();
    families = [];
    selectedVariants.clear();
    visibleLimit = PAGE_SIZE;

    $('providerDetails').hidden = true;
    $('localFilter').value = '';
    $('searchButton').disabled = false;

    modeUI();
    renderCart();

    if ($('mode').value === 'demo') {
        search();
    } else {
        renderCatalog();

        $('status').textContent =
            'Enter a product name and click Explore.';
    }
}

async function search() {
    const mode = $('mode').value;

    let query = $('query').value.trim();

    if (
        mode !== 'demo'
        && !query
        && category !== 'All'
    ) {
        query = category;
    }

    if (mode !== 'demo' && !query) {
        $('status').textContent =
            'Enter a product name or select a category.';

        return;
    }

    const ticket = ++searchSerial;

    $('searchButton').disabled = true;
    $('status').className = '';
    $('status').textContent = 'Finding products...';

    families = [];
    selectedVariants.clear();
    visibleLimit = PAGE_SIZE;

    $('products').replaceChildren();
    $('catalogCount').textContent = '';
    $('localFilter').value = '';
    $('providerDetails').hidden = true;
    $('loadMore').hidden = true;

    try {
        const params = new URLSearchParams({
            mode,
            q: query,
            category,
            pin: $('pin').value.trim()
        });

        const response = await fetch(
            '/api/search?' + params
        );

        const data = await response.json();

        if (ticket !== searchSerial) {
            return;
        }

        if (!response.ok) {
            throw new Error(
                data.error || 'Search failed.'
            );
        }

        families = data.families || [];

        const source = {
            demo: 'Synthetic demo',
            live: 'QuickCommerce',
            rewalto: 'Recorded Rewalto prices'
        }[mode];

        let message =
            `${data.product_count} product families · `
            + `${data.variant_count} variants · `
            + source;

        if (data.cached) {
            message += ' · Cached result';
        } else {
            if (data.credits_charged != null) {
                message +=
                    ' · Credits charged: '
                    + data.credits_charged;
            }

            if (data.credits_remaining != null) {
                message +=
                    ' · Credits remaining: '
                    + data.credits_remaining;
            }
        }

        $('status').textContent = message;

        $('providerStatus').replaceChildren();

        for (
            const [platform, status]
            of Object.entries(data.statuses || {})
        ) {
            $('providerStatus').append(
                el('p', platform + ': ' + status)
            );
        }

        $('providerDetails').hidden =
            !Object.keys(data.statuses || {}).length;

        renderCatalog();

    } catch (error) {
        if (ticket === searchSerial) {
            $('status').textContent = error.message;
            $('status').className = 'error';

            renderCatalog();
        }

    } finally {
        if (ticket === searchSerial) {
            $('searchButton').disabled = false;
        }
    }
}

function filteredFamilies() {
    const words = $('localFilter')
        .value
        .trim()
        .toLowerCase()
        .split(/\s+/);

    const mode = $('mode').value;

    let result = families.map(family => ({
        ...family,

        variants: family.variants.filter(variant => {
            const selected = cart.get(variant.id);

            const product = selected || variant;

            const quantity = selected?.quantity || 1;

            if (mode === 'rewalto') {
                return platformCount(product, 1) > 0;
            }

            return canSelect(product, quantity);
        })

    })).filter(
        family => family.variants.length > 0
    );

    result = result.filter(family => {
        const text = (
            family.name
            + ' '
            + (family.brand || '')
            + ' '
            + family.variants.map(
                variant => variant.size
            ).join(' ')
        ).toLowerCase();

        return words.every(
            word => text.includes(word)
        );
    });

    const coverage = family => Math.max(
        ...family.variants.map(
            variant => platformCount(variant)
        )
    );

    result.sort((a, b) => {
        const aEligible = a.variants.some(
            variant => canSelect(variant, 1)
        );

        const bEligible = b.variants.some(
            variant => canSelect(variant, 1)
        );

        if (aEligible !== bEligible) {
            return Number(bEligible) - Number(aEligible);
        }

        if ($('sortProducts').value === 'coverage') {
            return coverage(b) - coverage(a)
                || a.name.localeCompare(b.name);
        }

        return a.name.localeCompare(b.name);
    });

    return result;
}

function renderCatalog() {
    const filtered = filteredFamilies();

    const visible = filtered.slice(
        0,
        visibleLimit
    );

    const eligible = filtered.filter(
        family => family.variants.some(
            variant => {
                const selected = cart.get(variant.id);

                return canSelect(
                    selected || variant,
                    selected?.quantity || 1
                );
            }
        )
    );

    $('products').replaceChildren();

    $('catalogCount').textContent =
        `Showing ${visible.length} of ${filtered.length} products`
        + ` · ${eligible.length} eligible for your basket`;

    if (!visible.length) {
        const empty = el(
            'div',
            null,
            'empty-state'
        );

        empty.append(
            el(
                'h3',
                'No matching products found'
            ),
            el(
                'p',
                'Try another product name or delivery PIN.',
                'muted'
            )
        );

        $('products').append(empty);
    }

    for (const family of visible) {
        renderProduct(family);
    }

    $('loadMore').hidden =
        visible.length >= filtered.length;
}

function productEmoji(name) {
    const text = name.toLowerCase();

    const emojis = {
        chocolate: '🍫',
        cadbury: '🍫',
        biscuit: '🍪',
        potato: '🥔',
        tomato: '🍅',
        onion: '🧅',
        carrot: '🥕',
        capsicum: '🫑',
        cucumber: '🥒',
        cabbage: '🥬',
        spinach: '🥬',
        gourd: '🥒',
        beetroot: '🥗',
        garlic: '🧄',
        milk: '🥛',
        butter: '🧈',
        cheese: '🧀',
        curd: '🥣',
        egg: '🥚',
        rice: '🌾',
        atta: '🌾',
        dal: '🫘',
        almond: '🥜',
        cashew: '🥜',
        banana: '🍌',
        apple: '🍎',
        mango: '🥭',
        orange: '🍊',
        grapes: '🍇',
        chicken: '🍗',
        fish: '🐟',
        bread: '🍞',
        water: '💧',
        juice: '🧃',
        cola: '🥤',
        shampoo: '🧴',
        soap: '🧼',
        toothpaste: '🪥'
    };

    for (const [word, emoji] of Object.entries(emojis)) {
        if (text.includes(word)) {
            return emoji;
        }
    }

    return '🛒';
}

function quantityControls(product) {
    const row = el(
        'div',
        null,
        'quantity-controls'
    );

    const minus = el(
        'button',
        '−',
        'secondary'
    );

    const plus = el('button', '+');

    minus.onclick = () => changeProduct(product, -1);

    plus.onclick = () => changeProduct(product, 1);

    plus.disabled = !canSelect(
        product,
        product.quantity + 1
    );

    if (plus.disabled) {
        plus.title =
            'Sufficient stock is not confirmed.';
    }

    row.append(
        minus,
        el('strong', product.quantity),
        plus
    );

    return row;
}

function renderProduct(family) {
    const card = el(
        'article',
        null,
        'product'
    );

    const imageBox = el(
        'div',
        null,
        'product-image'
    );

    const placeholder = el(
        'span',
        productEmoji(family.name),
        'product-placeholder'
    );

    imageBox.append(placeholder);

    if (
        family.image
        && /^https?:\/\//i.test(family.image)
    ) {
        const image = el('img');

        image.alt = family.name;
        image.loading = 'lazy';
        image.hidden = true;

        image.onload = () => {
            placeholder.hidden = true;
            image.hidden = false;
        };

        image.onerror = () => image.remove();

        image.src = family.image;

        imageBox.append(image);
    }

    card.append(
        imageBox,
        el('small', family.category),
        el('h3', family.name)
    );

    if (family.brand) {
        card.append(
            el('small', family.brand)
        );
    }

    const select = el('select');

    select.setAttribute(
        'aria-label',
        'Pack size for ' + family.name
    );

    for (const variant of family.variants) {
        const option = el(
            'option',
            variant.size
        );

        option.value = variant.id;

        select.append(option);
    }

    const selectedId = selectedVariants.get(
        family.id
    );

    select.value = family.variants.some(
        variant => variant.id === selectedId
    )
        ? selectedId
        : family.variants[0].id;

    const coverage = el(
        'div',
        '',
        'coverage'
    );

    const observation = el('small');

    const controls = el(
        'div',
        null,
        'product-controls'
    );

    card.append(
        select,
        coverage,
        observation,
        controls
    );

    function update() {
        const variant = family.variants.find(
            item => item.id === select.value
        );

        const selected = cart.get(variant.id);

        const product = selected || variant;

        const quantity = selected?.quantity || 0;

        coverage.textContent =
            `${platformCount(product, quantity || 1)}`
            + '/5 matching platforms';

        if ($('mode').value === 'rewalto') {
            const dates = product.offers
                .filter(
                    offer => eligibleOffer(
                        offer,
                        quantity || 1
                    )
                )
                .map(offer => offer.observed_at)
                .filter(Boolean)
                .sort(
                    (a, b) =>
                        new Date(a).getTime()
                        - new Date(b).getTime()
                );

            observation.textContent = dates.length
                ? 'Oldest record: ' + displayDate(dates[0])
                : 'Recorded prices';

            observation.hidden = false;

        } else {
            observation.hidden = true;
        }

        controls.replaceChildren();

        if (quantity) {
            controls.append(
                quantityControls(product)
            );
        } else {
            const add = el(
                'button',
                '+ Add to basket',
                'add-button'
            );

            add.disabled = !canSelect(product, 1);

            add.onclick = () => changeProduct(
                variant,
                1
            );

            controls.append(add);
        }
    }

    select.onchange = () => {
        selectedVariants.set(
            family.id,
            select.value
        );

        update();
    };

    update();

    $('products').append(card);
}

function changeProduct(product, delta) {
    const existing = cart.get(product.id);

    const current = existing || product;

    const quantity =
        (existing?.quantity || 0) + delta;

    if (!existing && cart.size >= 100) {
        notify('Maximum 100 different products.');

        return;
    }

    if (
        quantity > 0
        && !canSelect(current, quantity)
    ) {
        notify(
            'Insufficient confirmed stock for this product.'
        );

        return;
    }

    if (quantity <= 0) {
        cart.delete(product.id);
    } else {
        cart.set(product.id, {
            ...current,
            quantity
        });
    }

    renderCart();

    renderCatalog();
}

function renderCart() {
    invalidateComparison();

    const items = [...cart.values()];

    const common = commonPlatforms(items);

    const total = items.reduce(
        (sum, product) => sum + product.quantity,
        0
    );

    $('basket').replaceChildren();

    $('count').textContent = `(${cart.size})`;

    $('headerCount').textContent = total;

    $('floatingCount').textContent =
        `${cart.size} products · ${total} packs`;

    $('floatingCoverage').textContent =
        `${common.size}/5 common platforms`;

    $('floatingBasket').hidden = !cart.size;

    $('clear').disabled = !cart.size;

    $('compare').disabled = !cart.size;

    $('basketCoverage').textContent = cart.size
        ? (
            common.size
                ? `${common.size}/5 common platforms: `
                    + [...common].join(', ')
                : 'No single retailer covers the entire basket. Compare partial and mixed-platform totals.'
        )
        : 'No products selected';

    if (!cart.size) {
        $('basket').append(
            el(
                'p',
                'Your basket is empty.',
                'muted'
            )
        );
    }

    for (const product of items) {
        const row = el(
            'div',
            null,
            'basketline'
        );

        const info = el(
            'div',
            null,
            'basket-info'
        );

        info.append(
            el(
                'strong',
                product.name
            ),
            el(
                'p',
                product.size + ' × ' + product.quantity,
                'muted'
            ),
            el(
                'p',
                `${platformCount(product, product.quantity)}`
                + '/5 matching platforms',
                'muted'
            )
        );

        const remove = el(
            'button',
            'Remove',
            'remove-button'
        );

        remove.onclick = () => {
            cart.delete(product.id);

            renderCart();

            renderCatalog();
        };

        row.append(
            info,
            quantityControls(product),
            remove
        );

        $('basket').append(row);
    }
}

function summaryCard(label, value) {
    const card = el(
        'div',
        null,
        'summary-card'
    );

    card.append(
        el('small', label),
        el('strong', value)
    );

    return card;
}

function createComparisonTable(data) {
    const wrapper = el(
        'div',
        null,
        'table-wrap'
    );

    const table = el(
        'table',
        null,
        'comparison-table'
    );

    const head = el('thead');

    const heading = el('tr');

    heading.append(
        el('th', 'Product')
    );

    for (const platform of PLATFORMS) {
        heading.append(
            el('th', platform)
        );
    }

    head.append(heading);

    table.append(head);

    const body = el('tbody');

    for (const item of data.comparison_rows) {
        const row = el('tr');

        const name = el('td');

        name.append(
            el(
                'strong',
                item.name
            ),
            el(
                'div',
                item.size + ' × ' + item.quantity,
                'muted'
            )
        );

        row.append(name);

        const prices = Object.values(item.prices)
            .filter(price => price != null);

        const lowest = prices.length
            ? Math.min(...prices)
            : null;

        for (const platform of PLATFORMS) {
            const price = item.prices[platform];

            const cell = el(
                'td',
                money(price)
            );

            if (
                price != null
                && price === lowest
            ) {
                cell.classList.add('best-cell');
            }

            row.append(cell);
        }

        body.append(row);
    }

    const totals = el(
        'tr',
        null,
        'total-row'
    );

    const coverage = el('tr');

    const status = el('tr');

    totals.append(
        el(
            'td',
            'Product subtotal'
        )
    );

    coverage.append(
        el(
            'td',
            'Products matched'
        )
    );

    status.append(
        el(
            'td',
            'Basket status'
        )
    );

    for (const basket of data.baskets) {
        totals.append(
            el(
                'td',
                money(basket.subtotal)
            )
        );

        coverage.append(
            el(
                'td',
                `${basket.covered}/${basket.required}`
            )
        );

        status.append(
            el(
                'td',
                basket.complete
                    ? 'Complete'
                    : basket.covered
                        ? 'Partial'
                        : 'No matches'
            )
        );
    }

    body.append(
        totals,
        coverage,
        status
    );

    table.append(body);

    wrapper.append(table);

    return wrapper;
}

function platformCard(basket, best) {
    const isBest = (
        best
        && basket.platform === best.platform
    );

    const card = el(
        'article',
        null,
        isBest ? 'result best' : 'result'
    );

    card.append(
        el(
            'h3',
            basket.platform
        ),
        el(
            'strong',
            basket.complete
                ? money(basket.total)
                : 'Incomplete',
            'result-price'
        ),
        el(
            'p',
            `${basket.covered}/${basket.required} products matched`,
            'muted'
        )
    );

    if (
        !basket.complete
        && basket.subtotal != null
    ) {
        card.append(
            el(
                'p',
                'Partial subtotal: ' + money(basket.subtotal),
                'muted'
            )
        );
    }

    if (isBest) {
        card.append(
            el(
                'strong',
                'Lowest complete basket'
            )
        );
    }

    const details = el('details');

    details.append(
        el(
            'summary',
            'View product breakdown'
        )
    );

    for (const line of basket.lines) {
        const row = el(
            'div',
            null,
            'result-line'
        );

        row.append(
            el(
                'strong',
                line.name
            ),
            el(
                'div',
                line.size + ' × ' + line.quantity
            ),
            el(
                'div',
                line.platform + ' · ' + money(line.cost)
            )
        );

        if (
            line.retailer_name
            && line.retailer_name !== line.name
        ) {
            row.append(
                el(
                    'p',
                    'Retailer listing: ' + line.retailer_name,
                    'muted'
                )
            );
        }

        if (line.observed_at) {
            row.append(
                el(
                    'p',
                    'Recorded: ' + displayDate(line.observed_at),
                    'muted'
                )
            );
        }

        if (
            line.url
            && /^https?:\/\//i.test(line.url)
        ) {
            const link = el(
                'a',
                'View product →'
            );

            link.href = line.url;

            link.target = '_blank';

            link.rel = 'noopener noreferrer';

            row.append(link);
        }

        details.append(row);
    }

    if (basket.missing.length) {
        details.append(
            el(
                'p',
                'Missing: ' + basket.missing.join(', '),
                'muted'
            )
        );
    }

    card.append(details);

    return card;
}

function renderComparison(data) {
    const target = $('results');

    target.replaceChildren();

    target.append(
        el(
            'p',
            data.price_status
            + ' · '
            + data.common_platforms.length
            + '/5 common platforms',
            'coverage'
        )
    );

    const summary = el(
        'div',
        null,
        'summary-grid'
    );

    summary.append(
        summaryCard(
            'Cheapest complete single-platform basket',
            data.best
                ? data.best.platform
                    + ' · '
                    + money(data.best.total)
                : 'No complete basket'
        ),
        summaryCard(
            'Cheapest mixed-platform basket',
            data.mixed.complete
                ? money(data.mixed.total)
                : 'Incomplete'
        )
    );

    target.append(
        summary,
        el(
            'h3',
            'Product-wise price comparison'
        ),
        createComparisonTable(data),
        el(
            'p',
            'Product-only subtotals. Confirm actual prices '
            + 'and availability with the retailer.',
            'muted'
        ),
        el(
            'h3',
            'Platform-wise baskets'
        )
    );

    const cards = el(
        'div',
        null,
        'platform-results'
    );

    for (const basket of data.baskets) {
        cards.append(
            platformCard(
                basket,
                data.best
            )
        );
    }

    cards.append(
        platformCard(
            data.mixed,
            null
        )
    );

    target.append(cards);

    window.ValueMoreCharts?.render(data);
}

async function compareBasket() {
    if (!cart.size) {
        return;
    }

    const ticket = ++comparisonSerial;

    $('compare').disabled = true;

    window.ValueMoreCharts?.clear();

    $('comparisonSection').hidden = false;

    $('results').textContent =
        'Comparing basket prices...';

    try {
        const response = await fetch(
            '/api/compare',
            {
                method: 'POST',

                headers: {
                    'Content-Type': 'application/json'
                },

                body: JSON.stringify({
                    mode: $('mode').value,
                    items: [...cart.values()]
                })
            }
        );

        const data = await response.json();

        if (ticket !== comparisonSerial) {
            return;
        }

        if (!response.ok) {
            throw new Error(
                data.error || 'Comparison failed.'
            );
        }

        renderComparison(data);

        $('comparisonSection').scrollIntoView({
            behavior: 'smooth',
            block: 'start'
        });

    } catch (error) {
        if (ticket === comparisonSerial) {
            $('results').replaceChildren(
                el(
                    'p',
                    error.message,
                    'error'
                )
            );
        }

    } finally {
        if (ticket === comparisonSerial) {
            $('compare').disabled = !cart.size;
        }
    }
}

$('searchForm').onsubmit = event => {
    event.preventDefault();

    search();
};

$('categories').onclick = event => {
    const button = event.target.closest(
        'button[data-cat]'
    );

    if (!button) {
        return;
    }

    category = button.dataset.cat;

    for (const item of $('categories').children) {
        item.classList.toggle(
            'active',
            item === button
        );
    }

    $('query').value = '';

    if ($('mode').value === 'demo') {
        search();

    } else {
        searchSerial++;

        families = [];

        selectedVariants.clear();

        $('searchButton').disabled = false;

        $('providerDetails').hidden = true;

        $('status').textContent =
            'Category selected. Click Explore.';

        renderCatalog();
    }
};

$('localFilter').oninput = () => {
    visibleLimit = PAGE_SIZE;

    renderCatalog();
};

$('sortProducts').onchange = () => {
    visibleLimit = PAGE_SIZE;

    renderCatalog();
};

$('loadMore').onclick = () => {
    visibleLimit += PAGE_SIZE;

    renderCatalog();
};

for (const id of ['mode', 'pin']) {
    $(id).onchange = resetContext;
}

$('clear').onclick = () => {
    cart.clear();

    renderCart();

    renderCatalog();
};

$('compare').onclick = compareBasket;

modeUI();

renderCart();

search();
'use strict';

(() => {

    const byId = id => document.getElementById(id);

    const stores = [
        'Blinkit',
        'Zepto',
        'Swiggy Instamart',
        'BigBasket',
        'JioMart'
    ];

    const samples = {
        milk: [58, 52, 62, 65, 55],
        rice: [82, 95, 86, 78, 90],
        tomato: [32, 38, 29, 35, 40]
    };

    const currency = n => new Intl.NumberFormat(
        'en-IN',
        {
            style: 'currency',
            currency: 'INR',
            maximumFractionDigits: 2
        }
    ).format(n);

    const ticker = document.querySelector(
        '.ticker-wrap'
    );

    const toggle = byId('tickerToggle');

    if (ticker && toggle) {

        toggle.addEventListener('click', () => {

            const paused = ticker.classList.toggle(
                'paused'
            );

            toggle.textContent = paused
                ? 'Resume'
                : 'Pause';

            toggle.setAttribute(
                'aria-pressed',
                String(paused)
            );

            toggle.setAttribute(
                'aria-label',
                paused
                    ? 'Resume scrolling retailer names'
                    : 'Pause scrolling retailer names'
            );

            if (!paused) {

                toggle.blur();

            }

        });

    }

    const options = [
        ...document.querySelectorAll(
            '.engine-option'
        )
    ];

    const bars = [
        ...document.querySelectorAll(
            '.engine-bar'
        )
    ];

    function preview(product) {

        const values = samples[product];

        if (!values) {

            return;

        }

        const min = Math.min(...values);

        const max = Math.max(...values);

        byId('enginePrice').textContent =
            '₹' + min;

        byId('engineCaption').textContent =
            `Lowest illustrative ${product} price`;

        byId('engineChart').setAttribute(

            'aria-label',

            `Illustrative ${product} prices: `
            + stores.map(
                (store, index) =>
                    `${store} ₹${values[index]}`
            ).join(', ')

        );

        bars.forEach((bar, index) => {

            bar.style.setProperty(

                '--bar-height',

                `${values[index] / max * 95}%`

            );

            bar.classList.toggle(

                'best-bar',

                values[index] === min

            );

            bar.title =
                `${stores[index]}: ₹${values[index]} (demo)`;

        });

        options.forEach(button => {

            const active =
                button.dataset.product === product;

            button.classList.toggle(

                'active',

                active

            );

            button.setAttribute(

                'aria-pressed',

                String(active)

            );

        });

    }

    options.forEach(button => {

        button.addEventListener('click', () => {

            preview(button.dataset.product);

        });

    });

    const chart = byId(
        'actualComparisonChart'
    );

    const node = (tag, text, cls) => {

        const element = document.createElement(
            tag
        );

        if (text != null) {

            element.textContent = text;

        }

        if (cls) {

            element.className = cls;

        }

        return element;

    };

    function clear() {

        if (chart) {

            chart.hidden = true;

            chart.replaceChildren();

        }

    }

    function render(data) {

        clear();

        if (
            !chart
            || !Array.isArray(data.baskets)
        ) {

            return;

        }

        const complete = data.baskets.filter(

            basket =>

                basket.complete

                && Number.isFinite(basket.total)

                && basket.total >= 0

        );

        const max = Math.max(

            1,

            ...complete.map(
                basket => basket.total
            )

        );

        const best = Math.min(

            ...complete.map(
                basket => basket.total
            )

        );

        chart.append(

            node(
                'h3',
                'Retailer basket comparison'
            ),

            node(
                'p',

                `${data.price_status || 'Selected source'}`
                + ' · Product prices only. '
                + 'Only complete baskets are compared.'
            )

        );

        if (!complete.length) {

            chart.append(

                node(

                    'p',

                    'No complete single-store basket is available. '
                    + 'See partial subtotals below.'

                )

            );

        }

        for (const store of stores) {

            const basket = data.baskets.find(

                item => item.platform === store

            );

            const row = node(

                'div',

                null,

                'actual-chart-row'

            );

            row.append(

                node(

                    'span',

                    store,

                    'actual-chart-name'

                )

            );

            const track = node(

                'div',

                null,

                'actual-chart-track'

            );

            if (
                basket
                && complete.includes(basket)
            ) {

                const fill = node(

                    'div',

                    null,

                    'actual-chart-fill'
                    + (
                        basket.total === best
                            ? ' best'
                            : ''
                    )

                );

                fill.style.width =
                    `${basket.total / max * 100}%`;

                track.append(fill);

                row.append(

                    track,

                    node(

                        'span',

                        currency(basket.total),

                        'actual-chart-value'

                    )

                );

            } else {

                row.classList.add(
                    'incomplete'
                );

                row.append(

                    track,

                    node(

                        'span',

                        basket
                            ? `${basket.covered}/${basket.required} matched`
                            : 'Unavailable',

                        'actual-chart-value'

                    )

                );

            }

            chart.append(row);

        }

        chart.hidden = false;

    }

    window.HolloMartCharts = {

        clear,

        render

    };

})();
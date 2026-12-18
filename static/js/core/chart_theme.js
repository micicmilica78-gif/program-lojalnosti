/* Chart look for the Reports pages: smooth lines with a soft area, gradient
   bars and donuts with small gaps. Only the drawing changes; the data, the
   labels and the page layout stay exactly as the report scripts render them. */
(function () {
    'use strict';

    const NS = 'http://www.w3.org/2000/svg';
    const BLUE = '#3b82e6';

    /* Old chart colors mapped to the new palette (blue is the main color). */
    const CATEGORY = ['#3b82e6', '#4caf6a', '#f5c342', '#f59342', '#9b6fd6', '#9aa3ad', '#38b2ac', '#7da7e8'];
    const SALES_DONUT = ['#285f9b', '#3978b9', '#568fca', '#78a7d8', '#9fc2e4', '#bfd5eb', '#426f9e', '#6b8eaf'];
    const GENERIC = {
        // Transaction status: completed blue, pending amber, refunded red, voided gray
        '#326ba9': BLUE,
        '#7396bc': '#f5b43c',
        '#a9bfd7': '#e5585d',
        '#d2dfec': '#a3acb6',
        '#e4e9ee': '#e6eaf0',
        // Membership levels: three blues, darker for higher levels
        '#113e73': '#3b82e6',
        '#236ab2': '#4caf6a',
        '#76a9db': '#9b6fd6',
        // New vs returning customers
        '#9bb6d4': '#4caf6a',
        // Empty rings
        '#e8edf2': '#e6eaf0',
        '#e9edf2': '#e6eaf0'
    };
    const PAYMENT_METHOD = { '#326ba9': BLUE, '#7396bc': '#a3acb6', '#a9bfd7': '#4caf6a', '#d2dfec': '#f5c342' };

    SALES_DONUT.forEach((hex, index) => { GENERIC[hex] = CATEGORY[index % CATEGORY.length]; });

    function toHex(color) {
        const value = color.trim().toLowerCase();
        if (value.startsWith('#')) {
            return value.length === 4
                ? '#' + value.slice(1).split('').map(c => c + c).join('')
                : value;
        }
        const match = value.match(/rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)/);
        if (!match) {
            return value;
        }
        return '#' + match.slice(1, 4).map(n => Number(n).toString(16).padStart(2, '0')).join('');
    }

    function mapColor(color, table) {
        const hex = toHex(color);
        return (table && table[hex]) || GENERIC[hex] || color;
    }

    function recolorText(text, table) {
        return text.replace(/#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\([^)]*\)/g, color => mapColor(color, table));
    }

    /* Shared gradients for SVG charts */
    function ensureDefs() {
        if (document.getElementById('chartThemeDefs')) {
            return;
        }
        const svg = document.createElementNS(NS, 'svg');
        svg.setAttribute('id', 'chartThemeDefs');
        svg.setAttribute('aria-hidden', 'true');
        svg.setAttribute('focusable', 'false');
        svg.setAttribute('width', '0');
        svg.setAttribute('height', '0');
        svg.style.cssText = 'position:absolute;width:0;height:0;overflow:hidden;pointer-events:none';
        svg.innerHTML =
            '<defs>' +
            '<linearGradient id="ctBarBlue" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6aa9f4"/><stop offset="1" stop-color="#2f74d8"/></linearGradient>' +
            '<linearGradient id="ctBarPurple" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b996ec"/><stop offset="1" stop-color="#8a5fd0"/></linearGradient>' +
            '<linearGradient id="ctBarGreen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7fd08f"/><stop offset="1" stop-color="#3f9e58"/></linearGradient>' +
            '<linearGradient id="ctAreaBlue" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3b82e6" stop-opacity="0.26"/><stop offset="1" stop-color="#3b82e6" stop-opacity="0.02"/></linearGradient>' +
            '<linearGradient id="ctAreaRed" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e5585d" stop-opacity="0.24"/><stop offset="1" stop-color="#e5585d" stop-opacity="0.02"/></linearGradient>' +
            '</defs>';
        document.body.appendChild(svg);
    }

    /* Smooth line through the points without overshooting (monotone cubic) */
    function smoothPath(points) {
        if (points.length < 2) {
            return '';
        }
        if (points.length === 2) {
            return `M${points[0].x},${points[0].y}L${points[1].x},${points[1].y}`;
        }
        const n = points.length;
        const dx = [], slope = [], tangent = [];
        for (let i = 0; i < n - 1; i += 1) {
            dx[i] = points[i + 1].x - points[i].x;
            slope[i] = dx[i] === 0 ? 0 : (points[i + 1].y - points[i].y) / dx[i];
        }
        tangent[0] = slope[0];
        tangent[n - 1] = slope[n - 2];
        for (let i = 1; i < n - 1; i += 1) {
            tangent[i] = slope[i - 1] * slope[i] <= 0 ? 0 : (slope[i - 1] + slope[i]) / 2;
        }
        for (let i = 0; i < n - 1; i += 1) {
            if (slope[i] === 0) {
                tangent[i] = 0;
                tangent[i + 1] = 0;
                continue;
            }
            const a = tangent[i] / slope[i];
            const b = tangent[i + 1] / slope[i];
            const h = a * a + b * b;
            if (h > 9) {
                const t = 3 / Math.sqrt(h);
                tangent[i] = t * a * slope[i];
                tangent[i + 1] = t * b * slope[i];
            }
        }
        let d = `M${points[0].x},${points[0].y}`;
        for (let i = 0; i < n - 1; i += 1) {
            const p0 = points[i], p1 = points[i + 1], step = dx[i] / 3;
            d += `C${p0.x + step},${p0.y + tangent[i] * step} ${p1.x - step},${p1.y - tangent[i + 1] * step} ${p1.x},${p1.y}`;
        }
        return d;
    }

    function parsePoints(text) {
        return (text || '').trim().split(/\s+/).map(pair => {
            const [x, y] = pair.split(',').map(Number);
            return { x, y };
        }).filter(point => Number.isFinite(point.x) && Number.isFinite(point.y));
    }

    function baselineFor(svg, points) {
        let base = Math.max(...points.map(point => point.y));
        svg.querySelectorAll('line').forEach(line => {
            const y1 = Number(line.getAttribute('y1'));
            const y2 = Number(line.getAttribute('y2'));
            if (Number.isFinite(y1) && y1 === y2 && y1 > base) {
                base = y1;
            }
        });
        return base;
    }

    const LINE_SELECTOR = [
        'polyline.sales-trend-line',
        'polyline.loyalty-issued-line',
        'polyline.loyalty-redeemed-line',
        'polyline.financial-timeline-line',
        'polyline.custom-report-line-path',
        'polyline.customer-line-path',
        '.registration-chart polyline'
    ].join(',');

    const AREA_SELECTOR = 'polygon.loyalty-area-fill, polygon.customer-line-area, .registration-chart polygon';

    function isNegativeChart(element) {
        return Boolean(element.closest('[data-financial-report="financial_refunds"]'));
    }

    function themeLines(root) {
        root.querySelectorAll(LINE_SELECTOR).forEach(polyline => {
            const points = parsePoints(polyline.getAttribute('points'));
            const svg = polyline.ownerSVGElement;
            if (!svg || points.length < 2) {
                return;
            }
            const negative = isNegativeChart(polyline);
            const path = document.createElementNS(NS, 'path');
            Array.from(polyline.attributes).forEach(attribute => {
                if (attribute.name !== 'points') {
                    path.setAttribute(attribute.name, attribute.value);
                }
            });
            path.setAttribute('d', smoothPath(points));
            path.setAttribute('fill', 'none');
            path.classList.add('ct-line');
            if (negative) {
                path.classList.add('ct-negative');
            }

            const secondary = polyline.classList.contains('previous') || polyline.classList.contains('loyalty-redeemed-line');
            const area = svg.querySelector(AREA_SELECTOR);
            if (area || !secondary) {
                const base = area
                    ? Math.max(...parsePoints(area.getAttribute('points')).map(point => point.y))
                    : baselineFor(svg, points);
                const areaPath = document.createElementNS(NS, 'path');
                const last = points[points.length - 1];
                areaPath.setAttribute('d', `${smoothPath(points)}L${last.x},${base}L${points[0].x},${base}Z`);
                areaPath.setAttribute('class', 'ct-area' + (negative ? ' ct-negative' : ''));
                areaPath.setAttribute('aria-hidden', 'true');
                if (area) {
                    area.replaceWith(areaPath);
                } else {
                    polyline.parentNode.insertBefore(areaPath, polyline);
                }
            }
            polyline.replaceWith(path);
        });
    }

    /* Donuts: new colors and a thin gap between segments */
    function splitTopLevel(text) {
        const parts = [];
        let depth = 0, current = '';
        for (const char of text) {
            if (char === '(') depth += 1;
            if (char === ')') depth -= 1;
            if (char === ',' && depth === 0) {
                parts.push(current.trim());
                current = '';
            } else {
                current += char;
            }
        }
        if (current.trim()) parts.push(current.trim());
        return parts;
    }

    function toPercent(token) {
        if (token.endsWith('%')) return parseFloat(token);
        if (token.endsWith('deg')) return parseFloat(token) / 3.6;
        if (token.endsWith('turn')) return parseFloat(token) * 100;
        return parseFloat(token) || 0;
    }

    function themeDonut(element, table) {
        const background = element.style.backgroundImage || element.style.background || '';
        if (!background.includes('conic-gradient') || element.dataset.ctOut === background) {
            return;
        }
        const inner = background.slice(background.indexOf('conic-gradient(') + 15, background.lastIndexOf(')'));
        const segments = [];
        let previousEnd = 0;
        splitTopLevel(inner).forEach(stop => {
            const colorMatch = stop.match(/^(rgba?\([^)]*\)|#[0-9a-fA-F]{3,8}|[a-z]+)/);
            if (!colorMatch) return;
            const positions = stop.slice(colorMatch[0].length).trim().split(/\s+/).filter(Boolean).map(toPercent);
            const start = positions.length > 1 ? positions[0] : previousEnd;
            const end = positions.length > 1 ? positions[1] : (positions.length ? positions[0] : 100);
            previousEnd = end;
            if (end > start) {
                segments.push({ color: mapColor(colorMatch[0], table), start, end });
            }
        });
        if (!segments.length) {
            return;
        }
        const gap = segments.length > 1 ? 0.6 : 0;
        const stops = [];
        segments.forEach(segment => {
            const size = segment.end - segment.start;
            const half = Math.min(gap, size / 4);
            stops.push(`transparent ${segment.start}% ${segment.start + half}%`);
            stops.push(`${segment.color} ${segment.start + half}% ${segment.end - half}%`);
            stops.push(`transparent ${segment.end - half}% ${segment.end}%`);
        });
        element.style.background = `conic-gradient(${stops.join(', ')})`;
        element.dataset.ctOut = element.style.backgroundImage || element.style.background;
    }

    function recolorInline(root, selector, table) {
        root.querySelectorAll(selector).forEach(element => {
            const style = element.getAttribute('style');
            if (!style || element.dataset.ctStyle === style) return;
            const next = recolorText(style, table);
            element.setAttribute('style', next);
            element.dataset.ctStyle = next;
        });
    }

    function themeAll() {
        const main = document.querySelector('main.reports-page');
        if (!main) return;
        ensureDefs();
        themeLines(main);
        main.querySelectorAll('.financial-status-donut, .customer-analytics-donut, .sales-donut-chart').forEach(donut => themeDonut(donut));
        recolorInline(main, '.financial-channel-chart [style], .financial-channel-legend [style]', PAYMENT_METHOD);
        recolorInline(main, '.financial-status-legend [style], .customer-analytics-donut-legend [style], .sales-donut-legend [style]');
    }

    let scheduled = false;
    function schedule() {
        if (scheduled) return;
        scheduled = true;
        requestAnimationFrame(() => {
            scheduled = false;
            observer.disconnect();
            themeAll();
            observe();
        });
    }

    const observer = new MutationObserver(schedule);
    function observe() {
        const main = document.querySelector('main.reports-page');
        if (main) {
            observer.observe(main, { childList: true, subtree: true, attributes: true, attributeFilter: ['style'] });
        }
    }

    function start() {
        themeAll();
        observe();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', start);
    } else {
        start();
    }
})();

/** Auto-Info Product Catalog — group / department / tag filter + scroll reveal. */
(function () {
    'use strict';

    function init() {
        // Catalog filter (catalog page only).  Each pill carries a
        // ``data-filter`` that is matched generically against each section's
        // ``data-dept`` (domain), ``data-group`` (product family) or the
        // per-card ``data-tag`` (popular / rare spotlight).
        var root = document.querySelector('.od19-pc');
        if (root) {
            var pills = root.querySelectorAll('.od19-pc-pill');
            var sections = root.querySelectorAll('.od19-pc-dept');

            var applyFilter = function (filter) {
                sections.forEach(function (section) {
                    var cards = section.querySelectorAll('.od19-pc-card');
                    var show;
                    if (filter === 'all'
                        || section.getAttribute('data-dept') === filter
                        || section.getAttribute('data-group') === filter) {
                        // Whole section (or whole catalog) matches.
                        show = true;
                        cards.forEach(function (card) {
                            card.classList.remove('od19-pc-hidden');
                        });
                    } else {
                        // Spotlight tag (popular / rare): keep only matching cards.
                        var visible = 0;
                        cards.forEach(function (card) {
                            var match = card.getAttribute('data-tag') === filter;
                            card.classList.toggle('od19-pc-hidden', !match);
                            if (match) { visible++; }
                        });
                        show = visible > 0;
                    }
                    section.classList.toggle('od19-pc-hidden', !show);
                });
            };

            pills.forEach(function (pill) {
                pill.addEventListener('click', function () {
                    var filter = pill.getAttribute('data-filter');
                    pills.forEach(function (p) {
                        p.classList.toggle('active', p === pill);
                    });
                    applyFilter(filter);
                });
            });
        }

        // Reveal on scroll (any page using the reveal class)
        var items = document.querySelectorAll('.od19-pc-reveal');
        if (!items.length) {
            return;
        }
        if ('IntersectionObserver' in window) {
            var observer = new IntersectionObserver(function (entries) {
                entries.forEach(function (entry) {
                    if (entry.isIntersecting) {
                        entry.target.classList.add('od19-pc-in');
                        observer.unobserve(entry.target);
                    }
                });
            }, { threshold: 0.12 });
            items.forEach(function (el) {
                observer.observe(el);
            });
        } else {
            items.forEach(function (el) {
                el.classList.add('od19-pc-in');
            });
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();

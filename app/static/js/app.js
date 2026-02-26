/* ============================================================
   PricePulse — Client-side JavaScript
   ============================================================ */

(function () {
    'use strict';

    // --- Global Search ---
    const searchInput = document.getElementById('global-search');
    const searchDropdown = document.getElementById('search-results');

    if (searchInput && searchDropdown) {
        let debounceTimer = null;

        searchInput.addEventListener('input', function () {
            clearTimeout(debounceTimer);
            const q = this.value.trim();

            if (q.length < 2) {
                searchDropdown.classList.remove('open');
                searchDropdown.innerHTML = '';
                return;
            }

            debounceTimer = setTimeout(() => {
                fetch(`/api/search?q=${encodeURIComponent(q)}`)
                    .then(r => r.json())
                    .then(results => {
                        if (results.length === 0) {
                            searchDropdown.innerHTML = '<div class="search-item"><span class="search-item-info"><span class="search-item-name">No results found</span></span></div>';
                            searchDropdown.classList.add('open');
                            return;
                        }

                        searchDropdown.innerHTML = results.map(b => `
                            <div class="search-item" data-id="${b.id}">
                                ${b.image_url
                                    ? `<img src="${b.image_url}" alt="">`
                                    : '<div class="search-item-placeholder">img</div>'}
                                <div class="search-item-info">
                                    <div class="search-item-name">${escapeHtml(b.name)}</div>
                                    <div class="search-item-sub">
                                        ${b.distillery ? escapeHtml(b.distillery) : ''}
                                        ${b.latest_price ? ` &mdash; Last sale: $${b.latest_price.toLocaleString()}` : ''}
                                    </div>
                                </div>
                            </div>
                        `).join('');
                        searchDropdown.classList.add('open');
                    })
                    .catch(() => {
                        searchDropdown.classList.remove('open');
                    });
            }, 300);
        });

        searchDropdown.addEventListener('click', function (e) {
            const item = e.target.closest('.search-item');
            if (item && item.dataset.id) {
                window.location.href = `/bottle/${item.dataset.id}`;
            }
        });

        // Close dropdown when clicking outside
        document.addEventListener('click', function (e) {
            if (!searchInput.contains(e.target) && !searchDropdown.contains(e.target)) {
                searchDropdown.classList.remove('open');
            }
        });

        // Close dropdown on Escape
        searchInput.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') {
                searchDropdown.classList.remove('open');
                this.blur();
            }
        });
    }

    // --- Watchlist helpers ---
    window.toggleWatchlist = function (bottleId, isWatched) {
        const btn = document.getElementById('watch-btn');
        if (!btn) return;

        if (isWatched) {
            fetch(`/api/watchlist/${bottleId}`, { method: 'DELETE' })
                .then(r => r.json())
                .then(() => {
                    btn.textContent = 'Add to Watchlist';
                    btn.className = 'btn btn-primary';
                    btn.setAttribute('onclick', `toggleWatchlist(${bottleId}, false)`);
                });
        } else {
            fetch('/api/watchlist', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ bottle_id: bottleId }),
            })
                .then(r => r.json())
                .then(() => {
                    btn.textContent = 'Remove from Watchlist';
                    btn.className = 'btn btn-secondary';
                    btn.setAttribute('onclick', `toggleWatchlist(${bottleId}, true)`);
                });
        }
    };

    window.removeFromWatchlist = function (bottleId, element) {
        fetch(`/api/watchlist/${bottleId}`, { method: 'DELETE' })
            .then(r => r.json())
            .then(() => {
                const card = element.closest('.watchlist-card');
                if (card) {
                    card.style.transition = 'opacity .3s';
                    card.style.opacity = '0';
                    setTimeout(() => {
                        card.remove();
                        // Show empty state if no cards left
                        const grid = document.querySelector('.watchlist-grid');
                        if (grid && grid.children.length === 0) {
                            grid.outerHTML = `
                                <div class="empty-state">
                                    <div class="empty-icon">&#127867;</div>
                                    <p>Your watchlist is empty.</p>
                                    <p class="empty-hint">Search for a bottle above and add it to your watchlist to track price changes and get notified when it goes on sale.</p>
                                </div>`;
                        }
                    }, 300);
                }
            });
    };

    // --- Helpers ---
    function escapeHtml(str) {
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    }
})();

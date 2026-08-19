function updateCartBadge(count) {
    var link = document.getElementById('nav-cart-link');
    var badge = document.getElementById('nav-cart-count');
    var menuCartCount = document.querySelector('.menu-cart-count');

    if (badge) badge.textContent = count;
    if (menuCartCount) menuCartCount.textContent = count;
    if (link) link.style.display = count > 0 ? '' : 'none';

    if (count > 0 && link && link.getAttribute('href') === '#') {
        var menuHeader = document.querySelector('[data-cart-url]');
        var cartUrl = menuHeader ? menuHeader.dataset.cartUrl : null;
        if (!cartUrl) {
            var cartForm = document.querySelector('.menu-add-form');
            cartUrl = cartForm ? cartForm.action : null;
        }
        if (cartUrl) link.href = cartUrl;
    }
}

document.addEventListener('DOMContentLoaded', function() {
    document.querySelectorAll('.message').forEach(function(msg) {
        setTimeout(function() {
            msg.style.opacity = '0';
            msg.style.transform = 'translateX(100%)';
            setTimeout(function() { msg.remove(); }, 300);
        }, 4000);
    });

    document.querySelectorAll('.btn-favorite').forEach(function(btn) {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            fetch(this.dataset.url, {
                method: 'POST',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-CSRFToken': getCookie('csrftoken')
                }
            }).then(function(r) { return r.json(); }).then(function(data) {
                btn.classList.toggle('active', data.is_favorite);
                btn.textContent = data.is_favorite ? '❤️' : '🤍';
            });
        });
    });

    document.querySelectorAll('.btn-add-cart').forEach(function(btn) {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            var form = this.closest('form');
            if (!form) return;

            var csrfInput = form.querySelector('[name=csrfmiddlewaretoken]');
            var csrfToken = csrfInput ? csrfInput.value : getCookie('csrftoken');
            var formData = new FormData(form);

            btn.disabled = true;
            var origText = btn.textContent;
            btn.textContent = '...';

            fetch(form.action, {
                method: 'POST',
                body: formData,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-CSRFToken': csrfToken
                }
            }).then(function(r) {
                if (!r.ok) throw new Error('Xatolik: ' + r.status);
                return r.json();
            }).then(function(data) {
                updateCartBadge(data.cart_count);
                btn.textContent = '✓ Qo\'shildi';
                btn.classList.add('btn-success-flash');
                setTimeout(function() {
                    btn.textContent = origText;
                    btn.classList.remove('btn-success-flash');
                    btn.disabled = false;
                }, 1500);
            }).catch(function() {
                btn.disabled = false;
                btn.textContent = origText;
                form.submit();
            });
        });
    });

    if (document.querySelector('.kitchen-display')) {
        setInterval(function() { location.reload(); }, 30000);
    }
});

function getCookie(name) {
    var value = '; ' + document.cookie;
    var parts = value.split('; ' + name + '=');
    if (parts.length === 2) return parts.pop().split(';').shift();
}

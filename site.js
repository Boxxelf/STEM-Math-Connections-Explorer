/** Header menu for narrow screens. */
(function () {
    var btn = document.querySelector('.menu-btn');
    var nav = document.getElementById('nav');
    function setOpen(open) {
        nav.classList.toggle('is-open', open);
        btn.setAttribute('aria-expanded', String(open));
    }
    btn.addEventListener('click', function () {
        setOpen(!nav.classList.contains('is-open'));
    });
    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && nav.classList.contains('is-open')) {
            setOpen(false);
            btn.focus();
        }
    });
})();

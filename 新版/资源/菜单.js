(() => {
  const menu = document.getElementById('site-menu');
  if (!menu) return;
  const summary = menu.querySelector('summary');
  const desktop = window.matchMedia('(min-width: 1181px)');

  function syncState() {
    summary.setAttribute('aria-expanded', String(menu.open));
    document.body.classList.toggle('menu-open', menu.open);
  }

  menu.addEventListener('toggle', syncState);
  menu.addEventListener('click', event => {
    if (event.target.closest('a')) menu.open = false;
  });
  document.addEventListener('click', event => {
    if (menu.open && !menu.contains(event.target)) menu.open = false;
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && menu.open) {
      menu.open = false;
      summary.focus();
    }
  });
  desktop.addEventListener('change', event => {
    if (event.matches) menu.open = false;
  });
  syncState();
})();

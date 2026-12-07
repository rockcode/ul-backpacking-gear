(() => {
  const menu = document.getElementById('site-menu');
  if (!menu) return;
  const summary = menu.querySelector('summary');
  const desktop = window.matchMedia('(min-width: 1181px)');

  const desktopGroups = [...document.querySelectorAll('.category-nav .nav-group')];
  const mobileGroups = [...menu.querySelectorAll('.nav-group')];

  function syncState() {
    summary.setAttribute('aria-expanded', String(menu.open));
    document.body.classList.toggle('menu-open', menu.open);
  }

  menu.addEventListener('toggle', syncState);
  menu.addEventListener('click', event => {
    if (event.target.closest('a')) menu.open = false;
    const clickedGroup = event.target.closest('.nav-group');
    if (clickedGroup) {
      for (const group of mobileGroups) {
        if (group !== clickedGroup) group.open = false;
      }
    }
  });
  document.addEventListener('click', event => {
    if (menu.open && !menu.contains(event.target)) menu.open = false;
    for (const group of desktopGroups) {
      if (group.open && (!group.contains(event.target) || event.target.closest('a'))) {
        group.open = false;
      }
    }
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    const openGroup = (desktop.matches ? desktopGroups : mobileGroups).find(group => group.open);
    if (openGroup && (desktop.matches || menu.open)) {
      openGroup.open = false;
      openGroup.querySelector('summary').focus();
      return;
    }
    if (menu.open) {
      menu.open = false;
      summary.focus();
    }
  });
  desktop.addEventListener('change', event => {
    if (event.matches) menu.open = false;
    else for (const group of desktopGroups) group.open = false;
  });
  syncState();
})();

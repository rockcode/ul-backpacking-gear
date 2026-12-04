(() => {
  const catalog = document.querySelector('[data-catalog]');
  if (!catalog) return;
  const query = document.getElementById('search');
  const category = document.getElementById('category');
  const sort = document.getElementById('sort');
  const reset = document.getElementById('reset');
  const count = document.getElementById('result-count');
  const title = document.getElementById('collection-title');
  const empty = document.getElementById('empty-result');
  const sections = [...catalog.querySelectorAll('[data-category-section]')];
  const links = [...document.querySelectorAll('[data-category-link]')];
  const total = sections.reduce((sum, section) => sum + section.querySelectorAll('[data-product]').length, 0);
  const requested = new URLSearchParams(window.location.search).get('category');
  if ([...category.options].some(option => option.value === requested)) category.value = requested;

  function orderedCards(section) {
    const cards = [...section.querySelectorAll('[data-product]')];
    if (sort.value === 'name') return cards.sort((a, b) => a.dataset.name.localeCompare(b.dataset.name, 'zh-Hans-CN'));
    if (sort.value === 'weight-asc' || sort.value === 'weight-desc') {
      return cards.sort((a, b) => {
        const aMissing = a.dataset.weight === '';
        const bMissing = b.dataset.weight === '';
        if (aMissing || bMissing) return aMissing === bMissing ? Number(a.dataset.order) - Number(b.dataset.order) : aMissing ? 1 : -1;
        const difference = Number(a.dataset.weight) - Number(b.dataset.weight);
        return (sort.value === 'weight-asc' ? difference : -difference) || Number(a.dataset.order) - Number(b.dataset.order);
      });
    }
    return cards.sort((a, b) => Number(a.dataset.order) - Number(b.dataset.order));
  }

  function render() {
    const term = query.value.trim().toLocaleLowerCase('zh-CN');
    let shown = 0;
    for (const section of sections) {
      let sectionCount = 0;
      const grid = section.querySelector('[data-grid]');
      for (const card of orderedCards(section)) {
        const matchesCategory = category.value === '' || card.dataset.category === category.value;
        const matchesQuery = !term || card.dataset.search.toLocaleLowerCase('zh-CN').includes(term);
        card.hidden = !(matchesCategory && matchesQuery);
        if (!card.hidden) sectionCount++;
        grid.append(card);
      }
      section.hidden = sectionCount === 0;
      const counter = section.querySelector('[data-section-count]');
      counter.textContent = String(sectionCount).padStart(2, '0') + ' ITEMS';
      shown += sectionCount;
    }
    count.textContent = `显示 ${shown} / ${total} 件装备`;
    title.textContent = category.value || '全部装备';
    const totalLabel = document.createElement('sup');
    totalLabel.textContent = String(shown);
    title.append(totalLabel);
    empty.hidden = shown !== 0;
    reset.hidden = !term && category.value === '' && sort.value === 'default';
    for (const link of links) {
      const active = link.dataset.categoryLink === category.value;
      if (active) link.setAttribute('aria-current', 'true');
      else link.removeAttribute('aria-current');
    }
  }

  query.addEventListener('input', render);
  category.addEventListener('change', render);
  sort.addEventListener('change', render);
  reset.addEventListener('click', () => {
    query.value = '';
    category.value = '';
    sort.value = 'default';
    render();
  });
  for (const link of links) {
    link.addEventListener('click', event => {
      event.preventDefault();
      category.value = link.dataset.categoryLink;
      render();
      catalog.scrollIntoView({block: 'start'});
    });
  }
  document.addEventListener('keydown', event => {
    const tag = document.activeElement?.tagName;
    if (event.key === '/' && !['INPUT', 'TEXTAREA', 'SELECT'].includes(tag)) {
      event.preventDefault();
      query.focus();
    }
    if (event.key === 'Escape' && document.activeElement === query && query.value) {
      query.value = '';
      render();
    }
  });
  render();
})();
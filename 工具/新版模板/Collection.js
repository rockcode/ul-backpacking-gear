(() => {
  const store = window.gearCollection;
  const trigger = document.getElementById('collection-trigger');
  const count = document.getElementById('collection-count');
  const triggerWeight = document.getElementById('collection-trigger-weight');
  const drawer = document.getElementById('gear-collection');
  const close = document.getElementById('collection-close');
  const list = document.getElementById('collection-items');
  const grid = document.getElementById('collection-grid');
  const variantDialog = document.getElementById('collection-variant-dialog');
  const variantProduct = document.getElementById('collection-variant-product');
  const variantList = document.getElementById('collection-variant-options');
  const summary = document.getElementById('collection-summary');
  const weightSection = document.getElementById('collection-weight-section');
  const weightGroups = document.getElementById('collection-weight-groups');
  const number = new Intl.NumberFormat('zh-CN', {maximumFractionDigits: 2});
  const empty = document.getElementById('collection-empty');
  const tripLink = document.getElementById('collection-trip-link');
  const announcement = document.getElementById('collection-announcement');
  const cards = new Map((window.gearCollectionCatalog ?? []).map(item => [item.id, item]));
  let selected = new Map();
  let choosing = null;
  let returnFocus = null;

  function element(tag, className, content) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (content) node.textContent = content;
    return node;
  }

  function previewImage(url) {
    const preview = element('span', 'collection-row-preview');
    preview.setAttribute('aria-hidden', 'true');
    if (url) {
      const image = element('img');
      image.alt = '';
      image.width = 44;
      image.height = 44;
      image.src = url;
      preview.append(image);
    }
    return preview;
  }

  for (const controls of document.querySelectorAll('[data-collection-id]')) {
    const card = controls.closest('[data-product]');
    const id = controls.dataset.collectionId;
    const button = controls.querySelector('.collection-add');
    const inline = controls.querySelector('[data-collection-inline]');
    const catalogItem = cards.get(id);
    cards.set(id, {
      id, card, name: card.dataset.name, category: card.dataset.category,
      url: inline ? location.href : card.querySelector('a').href,
      thumbnail: catalogItem?.thumbnail ?? card.querySelector('.product-image img')?.getAttribute('src'),
      options: JSON.parse(controls.dataset.collectionOptions),
      controls, button, inline, check: controls.querySelector('.collection-check'),
    });
    button.addEventListener('click', () => {
      const item = cards.get(id);
      if (item.options.length > 1) {
        choosing = item;
        renderChoices();
        variantDialog.showModal();
        variantList.querySelector('button:not(:disabled)')?.focus();
      } else {
        addOne(item, item.options[0]);
      }
    });
  }

  function quantities(item, selection = selected) {
    return new Map(item.options.map((option, index) => [
      option.id, store.quantity(selection.get(item.id), option, index),
    ]).filter(([, quantity]) => quantity > 0));
  }

  function total(item) {
    return [...quantities(item).values()].reduce((sum, quantity) => sum + quantity, 0);
  }

  function addOne(item, option) {
    return update(item.id, option.id, 1);
  }

  function update(id, optionId, delta, controlKey) {
    const item = cards.get(id);
    try {
      const next = store.read();
      const amounts = quantities(item, next);
      const option = item.options.find(choice => choice.id === optionId);
      const quantity = (amounts.get(optionId) ?? 0) + delta;
      if (!Number.isSafeInteger(quantity) || quantity < 0 ||
          (option.stock !== null && quantity > option.stock)) {
        selected = next;
        render();
        return false;
      }
      if (quantity === 0) amounts.delete(optionId);
      else amounts.set(optionId, quantity);
      if (amounts.size) next.set(id, amounts);
      else next.delete(id);
      store.save(next);
      selected = next;
      render();
      if (controlKey) {
        const controls = [...document.querySelectorAll('[data-quantity-control]')];
        const replacement = controls.find(node => node.dataset.quantityControl === controlKey);
        const alternative = controls.find(node => node.dataset.quantityControl.startsWith(`${id}:`));
        (replacement ?? alternative ?? (drawer?.open ? close : document.getElementById('collection-back')))?.focus();
      }
      announcement.textContent = `${item.name}，已选 ${total(item)} 件。`;
      return true;
    } catch {
      announcement.textContent = '无法保存 Collection，请检查浏览器存储设置。';
      return false;
    }
  }

  function remaining(option, amounts) {
    return option.stock === null ? Infinity : Math.max(0, option.stock - (amounts.get(option.id) ?? 0));
  }

  function renderInlineChoices(item, amounts) {
    const container = item.inline;
    const focusedId = container.contains(document.activeElement) ? document.activeElement.dataset.optionId : null;
    const buttons = item.options.map(option => {
      const quantity = amounts.get(option.id) ?? 0;
      const full = remaining(option, amounts) === 0;
      const button = element('button', 'collection-variant-choice');
      button.type = 'button';
      button.dataset.optionId = option.id;
      button.disabled = full;
      button.setAttribute('aria-label', `${full ? '已选满' : '加入 Collection'}：${option.label}`);
      if (option.image) button.append(previewImage(option.image));
      const label = element('span', 'collection-variant-label', option.label);
      if (Number.isFinite(option.weight)) label.append(element('small', '', option.weightNote || `${number.format(option.weight)} g`));
      const actionGroup = element('span', 'collection-inline-actions');
      if (quantity) actionGroup.append(element('small', 'collection-inline-quantity', `已选 ${quantity} 件`));
      actionGroup.append(element('span', 'collection-inline-action', full ? '已选满' : '加入'));
      button.append(label, actionGroup);
      button.addEventListener('click', () => addOne(item, option));
      return button;
    });
    container.replaceChildren(...buttons);
    if (focusedId !== null) {
      const next = buttons.find(button => button.dataset.optionId === focusedId && !button.disabled)
        ?? buttons.find(button => !button.disabled);
      (next ?? container).focus();
    }
  }

  function renderChoices() {
    if (!choosing) return;
    const item = choosing;
    const amounts = quantities(item);
    variantProduct.textContent = item.name;
    variantList.replaceChildren();
    for (const option of item.options) {
      const left = remaining(option, amounts);
      const row = element('button', 'collection-variant-choice');
      row.type = 'button';
      row.disabled = left === 0;
      row.append(previewImage(option.image ?? item.thumbnail), element('span', 'collection-variant-label', option.label));
      if (left === 0) row.append(element('small', '', '已选满'));
      else if (option.stock > 1) row.append(element('small', '', `剩余 ${left}`));
      row.addEventListener('click', () => {
        if (addOne(item, option)) variantDialog.close();
      });
      variantList.append(row);
    }
  }

  function openDrawer(button) {
    returnFocus = button;
    drawer.showModal();
  }

  function addQuantity(label, option, quantity) {
    if (option.stock !== 1) label.append(' ', element('span', 'collection-quantity', `x${quantity}`));
  }

  function removalButton(item, option) {
    const single = option.stock === 1;
    const button = element('button', 'collection-row-action', single ? '移除' : '−');
    button.type = 'button';
    const name = [item.name, option.label].filter(Boolean).join(' · ');
    button.setAttribute('aria-label', `${single ? '移除' : '减少数量'}：${name}`);
    button.dataset.quantityControl = `${item.id}:${option.id}`;
    button.addEventListener('click', () => update(item.id, option.id, -1, button.dataset.quantityControl));
    return button;
  }

  function optionEditor(item) {
    const current = quantities(item);
    const editor = element('div', 'collection-option-list');
    const heading = item.card.querySelector('h3');
    heading.textContent = item.name;
    if (item.options.length === 1) {
      const option = item.options[0];
      addQuantity(heading, option, current.get(option.id));
      const detailsLink = heading.closest('a');
      let titleRow = item.card.querySelector('.collection-detail-title');
      if (!titleRow) {
        titleRow = element('div', 'collection-detail-title');
        detailsLink.before(titleRow);
      }
      titleRow.replaceChildren(detailsLink, removalButton(item, option));
    }
    for (const option of item.options) {
      const quantity = current.get(option.id);
      if (!quantity) continue;
      const row = element('div', 'collection-option');
      const label = element('div', 'collection-option-label');
      if (option.label) {
        const name = element('span', '', option.label);
        addQuantity(name, option, quantity);
        label.append(name);
      }
      const weight = option.weightNote || `${number.format(option.weight)} g`;
      const info = Number.isFinite(option.weight)
        ? quantity === 1 ? weight : `单件 ${weight} · 小计 ${number.format(option.weight * quantity)} g`
        : '重量待核';
      label.append(element('small', '', info));
      row.append(label);
      if (option.label) row.append(removalButton(item, option));
      editor.append(row);
    }
    return editor;
  }

  function groupItems(items) {
    const groups = new Map();
    for (const item of items) {
      if (!groups.has(item.category)) groups.set(item.category, []);
      groups.get(item.category).push(item);
    }
    return groups;
  }

  function measure(items) {
    const result = {count: 0, weight: 0, missing: 0};
    for (const item of items) {
      const amounts = quantities(item);
      for (const option of item.options) {
        const quantity = amounts.get(option.id) ?? 0;
        result.count += quantity;
        if (Number.isFinite(option.weight)) result.weight += option.weight * quantity;
        else result.missing += quantity;
      }
    }
    return result;
  }

  function weightLabel({count, weight, missing}) {
    if (count === missing) return '重量待核';
    return `${missing ? '已知重量 ' : ''}${number.format(weight)} g`;
  }

  function renderWeight(groups, totals) {
    summary.hidden = totals.count === 0;
    summary.textContent = [
      drawer ? `已选 ${totals.count} 件` : '',
      totals.missing === 0 ? `合计 ${number.format(totals.weight)} g` : weightLabel(totals),
      totals.missing ? `${totals.missing} 件待核` : '',
    ].filter(Boolean).join(' · ');
    if (!weightSection) return;
    weightSection.hidden = groups.size === 0;
    weightGroups.replaceChildren();
    for (const [category, items] of groups) {
      const values = measure(items);
      const row = element('div', 'collection-weight-row');
      const share = totals.weight ? values.weight / totals.weight : 0;
      const detail = [`${values.count} 件`, weightLabel(values),
        values.missing ? `${values.missing} 件待核` : '',
        share ? `占已知重量 ${number.format(share * 100)}%` : '',
      ].filter(Boolean).join(' · ');
      const meter = element('progress');
      meter.max = 1;
      meter.value = share;
      meter.setAttribute('aria-label', `${category}占已知总重量的比例`);
      row.append(element('strong', '', category), meter, element('span', '', detail));
      weightGroups.append(row);
    }
  }

  function drawerRow(item, option, quantity) {
    const row = element('li', 'collection-drawer-row');
    const link = element('a', 'collection-drawer-product');
    link.href = item.url;
    const preview = previewImage(option.image ?? item.thumbnail);
    const label = element('span', '', [item.name, option.label].filter(Boolean).join(' · '));
    addQuantity(label, option, quantity);
    link.append(preview, label);
    row.append(link, removalButton(item, option));
    return row;
  }

  function render() {
    const activeItems = [...cards.values()].filter(item => total(item) > 0);
    const totals = measure(activeItems);
    if (count) count.textContent = String(totals.count);
    if (triggerWeight) triggerWeight.textContent = totals.count ? weightLabel(totals) : '0 g';
    if (empty) empty.hidden = activeItems.length > 0;
    if (tripLink) tripLink.hidden = activeItems.length === 0;

    for (const item of cards.values()) {
      if (!item.controls) continue;
      const amounts = quantities(item);
      const active = amounts.size > 0;
      const full = item.options.every(option => remaining(option, amounts) === 0);
      if (item.inline && item.options.length > 1) {
        item.button.hidden = true;
        item.check.hidden = true;
        item.inline.tabIndex = -1;
        renderInlineChoices(item, amounts);
        continue;
      }
      item.button.disabled = !grid && full;
      item.button.querySelector('.collection-add-icon').textContent = grid ? '−' : full ? '✓' : '+';
      item.button.querySelector('.collection-add-label').textContent = grid ? '移除' : full ? '已选满' : item.inline ? '加入 Collection' : 'Collection';
      item.button.setAttribute('aria-label', `${grid ? '移除' : full ? '已选满' : '选入 Collection'}：${item.name}`);
      item.check.hidden = !active;
    }

    if (!list && !grid) return;
    const groups = groupItems(activeItems);
    renderWeight(groups, totals);
    if (grid) {
      grid.replaceChildren();
      grid.hidden = groups.size === 0;
      for (const [category, items] of groups) {
        const section = element('section', 'collection-page-group');
        const heading = element('header', 'section-heading');
        heading.append(element('h2', '', category));
        const values = measure(items);
        heading.append(element('span', '', `${values.count} 件 · ${weightLabel(values)}`));
        const groupGrid = element('div', 'product-grid');
        for (const item of items) {
          item.card.querySelector('.collection-option-list')?.remove();
          item.card.append(optionEditor(item));
          groupGrid.append(item.card);
        }
        section.append(heading, groupGrid);
        grid.append(section);
      }
      return;
    }

    renderChoices();
    list.replaceChildren();
    for (const [category, items] of groups) {
      const group = element('section', 'collection-drawer-group');
      group.append(element('h3', '', category));
      const rows = element('ul');
      for (const item of items) {
        const current = quantities(item);
        for (const option of item.options) {
          const quantity = current.get(option.id);
          if (quantity) rows.append(drawerRow(item, option, quantity));
        }
      }
      group.append(rows);
      list.append(group);
    }
  }

  function sync() {
    try {
      selected = store.read();
      render();
    } catch {
      announcement.textContent = '无法读取 Collection。';
    }
  }

  window.addEventListener('storage', event => {
    if (event.key === store.key || event.key === null) sync();
  });
  window.addEventListener('pageshow', sync);
  if (drawer) {
    document.getElementById('collection-variant-close').addEventListener('click', () => variantDialog.close());
    variantDialog.addEventListener('close', () => {
      const button = choosing?.button;
      choosing = null;
      if (button && !button.disabled) button.focus();
      else trigger.focus();
    });
    trigger.addEventListener('click', () => openDrawer(trigger));
    close.addEventListener('click', () => drawer.close());
    drawer.addEventListener('click', event => {
      if (event.target !== drawer) return;
      const bounds = drawer.getBoundingClientRect();
      if (event.clientX < bounds.left || event.clientX > bounds.right ||
          event.clientY < bounds.top || event.clientY > bounds.bottom) drawer.close();
    });
    drawer.addEventListener('close', () => {
      returnFocus?.focus();
    });
  }

  sync();
  if (!grid) for (const {controls} of cards.values()) {
    if (controls) controls.hidden = false;
  }
  if (trigger) trigger.hidden = false;
})();

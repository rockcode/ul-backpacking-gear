(() => {
  const storageKey = 'gear-system-trip-plans-v1';
  const form = document.getElementById('trip-form');
  const fields = ['title', 'date', 'conditions', 'gear', 'medical', 'lessons', 'issues'];
  const list = document.getElementById('trip-list');
  const empty = document.getElementById('trip-empty');
  const status = document.getElementById('trip-status');
  const copy = document.getElementById('trip-copy');
  const exportButton = document.getElementById('trip-export');
  const importButton = document.getElementById('trip-collection-import');
  const fromCollection = new URLSearchParams(window.location.search).has('collection');
  const collection = window.gearCollection;
  const inventory = new Map([...document.querySelectorAll('#trip-gear-options [data-gear-id]')]
    .map(option => [option.dataset.gearId, {name: option.value, options: JSON.parse(option.dataset.collectionOptions)}]));
  let trips = [];
  let activeId = null;
  let dirty = false;

  function renderList() {
    const sorted = [...trips].sort((a, b) =>
      b.date.localeCompare(a.date) || b.updated.localeCompare(a.updated));
    list.replaceChildren();
    empty.hidden = sorted.length > 0;
    for (const trip of sorted) {
      const li = document.createElement('li');
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = trip.title;
      if (trip.id === activeId) button.setAttribute('aria-current', 'true');
      button.addEventListener('click', () => {
        if (trip.id !== activeId && canSwitch()) open(trip);
      });
      li.append(button);
      if (trip.date) {
        const date = document.createElement('time');
        date.dateTime = trip.date;
        date.textContent = trip.date;
        li.append(date);
      }
      list.append(li);
    }
  }

  function canSwitch() {
    return !dirty || window.confirm('当前有未保存的改动，确定切换行程吗？');
  }

  function open(trip = {}, id = trip.id ?? null) {
    activeId = id;
    for (const field of fields) form.elements[field].value = trip[field] ?? '';
    copy.disabled = exportButton.disabled = !activeId;
    dirty = false;
    status.textContent = '';
    renderList();
  }

  function markDirty() {
    dirty = true;
    status.textContent = '有未保存的改动。';
  }

  try {
    const stored = JSON.parse(localStorage.getItem(storageKey) ?? '[]');
    if (Array.isArray(stored)) trips = stored;
    open(fromCollection ? undefined : trips[0]);
  } catch {
    status.textContent = '无法读取此浏览器的行程记录。';
  }

  function collectionLines() {
    try {
      const lines = [];
      for (const [id, selected] of collection.read()) {
        const item = inventory.get(id);
        if (!item) continue;
        item.options.forEach((option, index) => {
          const quantity = collection.quantity(selected, option, index);
          if (!quantity) return;
          const name = [item.name, option.label].filter(Boolean).join(' · ');
          lines.push({name, quantity});
        });
      }
      return lines;
    } catch {
      return [];
    }
  }

  function refreshImport() {
    const count = collectionLines().reduce((sum, line) => sum + line.quantity, 0);
    importButton.hidden = count === 0;
    importButton.textContent = `加入 Collection 中的 ${count} 件装备`;
  }

  importButton.addEventListener('click', () => {
    const gear = form.elements.gear;
    const lines = gear.value.trimEnd().split('\n').filter(Boolean);
    const existing = new Set(lines.map(line =>
      line.trim().replace(/^-\s+(?:\[[ xX]\]\s*)?/, '').replace(/\s+×\s+\d+$/, '')));
    const additions = collectionLines().filter(({name}) => !existing.has(name));
    if (!additions.length) {
      status.textContent = 'Collection 中的装备已在这份清单中。';
      return;
    }
    gear.value = [...lines, ...additions.map(({name, quantity}) => `${name} × ${quantity}`)].join('\n');
    markDirty();
    status.textContent = `已加入 ${additions.reduce((sum, line) => sum + line.quantity, 0)} 件装备，请保存行程。`;
  });
  window.addEventListener('storage', event => {
    if (event.key === collection.key || event.key === null) refreshImport();
  });
  window.addEventListener('pageshow', refreshImport);
  refreshImport();
  if (fromCollection && !importButton.hidden) importButton.focus({preventScroll: true});

  form.addEventListener('input', markDirty);
  document.getElementById('trip-new').addEventListener('click', () => {
    if (!canSwitch()) return;
    open();
    form.elements.title.focus();
  });

  const picker = document.getElementById('trip-gear');
  picker.addEventListener('input', event => event.stopPropagation());
  function addGear() {
    const name = picker.value.trim();
    if (!name) return;
    const gear = form.elements.gear;
    gear.value = [gear.value.trimEnd(), name].filter(Boolean).join('\n');
    picker.value = '';
    markDirty();
    picker.focus();
  }
  document.getElementById('trip-add-gear').addEventListener('click', addGear);
  picker.addEventListener('keydown', event => {
    if (event.key !== 'Enter') return;
    event.preventDefault();
    addGear();
  });

  form.addEventListener('submit', event => {
    event.preventDefault();
    const trip = Object.fromEntries(fields.map(field => [field, form.elements[field].value.trim()]));
    if (!trip.title) {
      form.elements.title.focus();
      status.textContent = '请输入行程名称。';
      return;
    }
    trip.id = activeId ?? (globalThis.crypto?.randomUUID?.() ?? String(Date.now()));
    trip.updated = new Date().toISOString();
    const next = [trip, ...trips.filter(item => item.id !== trip.id)];
    try {
      localStorage.setItem(storageKey, JSON.stringify(next));
    } catch {
      status.textContent = '保存失败。请检查浏览器存储设置或可用空间。';
      return;
    }
    trips = next;
    if (fromCollection) {
      const url = new URL(window.location.href);
      url.searchParams.delete('collection');
      history.replaceState(history.state, '', url);
    }
    open(trip);
    status.textContent = '行程已保存。';
  });

  copy.addEventListener('click', () => {
    if (!canSwitch()) return;
    const trip = trips.find(item => item.id === activeId);
    open({
      title: `${trip.title}（新行程）`,
      conditions: trip.conditions,
      gear: trip.gear,
      medical: trip.medical,
    }, null);
    markDirty();
    form.elements.title.focus();
    form.elements.title.select();
  });

  exportButton.addEventListener('click', () => {
    const trip = trips.find(item => item.id === activeId);
    const checklist = value => value.split('\n').filter(line => line.trim())
      .map(line => /^-\s/.test(line) ? line : `- [ ] ${line}`).join('\n');
    const markdown = [
      `# ${trip.title}`, trip.date, '## 路线与行程条件', trip.conditions,
      '## 装备清单', checklist(trip.gear), '## 医疗包 · 出发前确认', checklist(trip.medical),
      '## 经验与有效做法', trip.lessons, '## 问题与下次调整', trip.issues,
    ].join('\n\n');
    const url = URL.createObjectURL(new Blob([markdown], {type: 'text/markdown;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = `${[trip.date, trip.title].filter(Boolean).join(' ').replace(/[\\/:*?"<>|]/g, '-')}.md`;
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    status.textContent = dirty ? '已导出上次保存的版本。当前改动尚未保存。' : '已导出 Markdown。';
  });

  window.addEventListener('beforeunload', event => {
    if (!dirty) return;
    event.preventDefault();
    event.returnValue = '';
  });
})();

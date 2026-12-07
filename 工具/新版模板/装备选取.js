(() => {
  const key = 'gear-system-collection-v1';
  const mergedIds = new Map();
  function addMergedIds(id, options) {
    for (const option of options) {
      if (option.legacyId) mergedIds.set(option.legacyId, {id, optionId: option.id});
    }
  }
  for (const item of window.gearCollectionCatalog ?? []) addMergedIds(item.id, item.options);
  for (const element of document.querySelectorAll('[data-collection-options]')) {
    addMergedIds(element.dataset.collectionId ?? element.dataset.gearId, JSON.parse(element.dataset.collectionOptions));
  }
  window.gearCollection = {
    key,
    read() {
      const stored = JSON.parse(localStorage.getItem(key) ?? '[]');
      const selection = new Map();
      if (!Array.isArray(stored)) return selection;
      for (const entry of stored) {
        if (typeof entry === 'string') {
          selection.set(entry, new Map([['', 1]]));
        } else if (Array.isArray(entry) && typeof entry[0] === 'string' && Array.isArray(entry[1])) {
          const quantities = new Map(entry[1].filter(option =>
            Array.isArray(option) && typeof option[0] === 'string' &&
            Number.isSafeInteger(option[1]) && option[1] > 0));
          if (quantities.size) selection.set(entry[0], quantities);
        }
      }
      for (const [oldId, {id, optionId}] of mergedIds) {
        const quantity = selection.get(oldId)?.get('');
        if (!quantity) continue;
        const options = selection.get(id) ?? new Map();
        if (!options.has(optionId)) options.set(optionId, quantity);
        selection.set(id, options);
        selection.delete(oldId);
      }
      return selection;
    },
    save(selection) {
      localStorage.setItem(key, JSON.stringify([...selection].map(([id, options]) => [id, [...options]])));
    },
    quantity(quantities, option, index) {
      const legacy = option.legacyBundle || index === 0 ? quantities?.get('') : 0;
      const value = quantities?.get(option.id) ?? legacy ?? 0;
      return option.stock === null ? value : Math.min(value, option.stock);
    },
  };
})();

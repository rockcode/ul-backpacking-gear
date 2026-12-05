(() => {
  const viewer = document.getElementById('photo-viewer');
  const mainButton = document.querySelector('[data-gallery-main]');
  if (!viewer || !mainButton) return;
  const mainImage = document.querySelector('[data-gallery-image]');
  const thumbnails = Array.from(document.querySelectorAll('[data-gallery-thumb]'));
  const status = document.querySelector('[data-gallery-status]');
  const previous = document.querySelector('[data-gallery-prev]');
  const following = document.querySelector('[data-gallery-next]');
  const photo = document.getElementById('viewer-photo');
  const name = document.getElementById('viewer-name');
  const meta = document.getElementById('viewer-meta');
  const close = document.getElementById('viewer-close');
  const viewerPrevious = document.getElementById('viewer-prev');
  const viewerFollowing = document.getElementById('viewer-next');
  const photos = thumbnails.length ? thumbnails.map(button => ({
    src: button.dataset.src,
    caption: button.dataset.caption
  })) : [{src: mainButton.dataset.zoom, caption: mainButton.dataset.caption}];
  let current = 0;
  let viewerCurrent = 0;

  function selectPhoto(index) {
    current = (index + photos.length) % photos.length;
    const item = photos[current];
    mainImage.src = item.src;
    mainImage.alt = `${mainButton.dataset.name} · ${item.caption}`;
    mainButton.dataset.zoom = item.src;
    mainButton.dataset.caption = item.caption;
    if (status) status.textContent = `${String(current + 1).padStart(2, '0')} / ${String(photos.length).padStart(2, '0')} · ${item.caption}`;
    thumbnails.forEach((button, buttonIndex) => {
      button.setAttribute('aria-pressed', String(buttonIndex === current));
    });
  }

  function showViewerPhoto(index) {
    viewerCurrent = (index + photos.length) % photos.length;
    const item = photos[viewerCurrent];
    meta.textContent = `${item.caption} · 正在加载高清原图…`;
    photo.alt = `${mainButton.dataset.name} · ${item.caption}`;
    photo.src = item.src;
  }

  thumbnails.forEach((button, index) => {
    button.addEventListener('click', () => selectPhoto(index));
  });
  previous?.addEventListener('click', () => selectPhoto(current - 1));
  following?.addEventListener('click', () => selectPhoto(current + 1));
  mainButton.addEventListener('click', () => {
    name.textContent = mainButton.dataset.name;
    viewerPrevious.hidden = photos.length < 2;
    viewerFollowing.hidden = photos.length < 2;
    showViewerPhoto(current);
    viewer.showModal();
  });
  viewerPrevious.addEventListener('click', () => showViewerPhoto(viewerCurrent - 1));
  viewerFollowing.addEventListener('click', () => showViewerPhoto(viewerCurrent + 1));
  photo.addEventListener('load', () => {
    const item = photos[viewerCurrent];
    meta.textContent = `${item.caption} · ${viewerCurrent + 1} / ${photos.length} · 原始尺寸 ${photo.naturalWidth} × ${photo.naturalHeight} px`;
  });
  photo.addEventListener('error', () => {
    meta.textContent = '原图加载失败，请通过维护工具检查图片路径';
  });
  close.addEventListener('click', () => viewer.close());
  viewer.addEventListener('click', event => {
    if (event.target === viewer) viewer.close();
  });
  viewer.addEventListener('keydown', event => {
    if (event.key === 'ArrowLeft') {
      event.preventDefault();
      showViewerPhoto(viewerCurrent - 1);
    }
    if (event.key === 'ArrowRight') {
      event.preventDefault();
      showViewerPhoto(viewerCurrent + 1);
    }
  });
  viewer.addEventListener('close', () => {
    photo.removeAttribute('src');
    meta.textContent = '';
  });
})();

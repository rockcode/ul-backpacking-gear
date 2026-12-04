(() => {
  const viewer = document.getElementById('photo-viewer');
  if (!viewer) return;
  const photo = document.getElementById('viewer-photo');
  const name = document.getElementById('viewer-name');
  const meta = document.getElementById('viewer-meta');
  const close = document.getElementById('viewer-close');
  document.querySelectorAll('[data-zoom]').forEach(button => {
    button.addEventListener('click', () => {
      name.textContent = button.dataset.name;
      meta.textContent = '正在加载高清原图…';
      photo.alt = `${button.dataset.name} 高清原图`;
      photo.addEventListener('load', () => {
        meta.textContent = `原始尺寸 ${photo.naturalWidth} × ${photo.naturalHeight} px`;
      }, {once: true});
      photo.addEventListener('error', () => {
        meta.textContent = '原图加载失败，请通过维护工具检查图片路径';
      }, {once: true});
      photo.src = button.dataset.zoom;
      viewer.showModal();
    });
  });
  close.addEventListener('click', () => viewer.close());
  viewer.addEventListener('click', event => {
    if (event.target === viewer) viewer.close();
  });
  viewer.addEventListener('close', () => {
    photo.removeAttribute('src');
    meta.textContent = '';
  });
})();
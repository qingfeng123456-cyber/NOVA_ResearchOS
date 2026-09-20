export function installPageHorizontalScroll(doc = document, win = window) {
  const bar = doc.getElementById("page-horizontal-scroll");
  const content = doc.getElementById("page-horizontal-scroll-content");
  if (!bar || !content) return () => {};

  const page = doc.scrollingElement || doc.documentElement;
  const update = () => {
    const viewportWidth = doc.documentElement.clientWidth;
    const pageWidth = Math.max(viewportWidth, page.scrollWidth, doc.body.scrollWidth);
    const hasOverflow = pageWidth > viewportWidth + 1;
    content.style.width = `${pageWidth}px`;
    bar.hidden = !hasOverflow;
    doc.body.classList.toggle("has-page-horizontal-scroll", hasOverflow);
    if (hasOverflow && bar.scrollLeft !== page.scrollLeft) bar.scrollLeft = page.scrollLeft;
  };
  const scrollPage = () => { page.scrollLeft = bar.scrollLeft; };
  const syncBar = () => {
    if (!bar.hidden && bar.scrollLeft !== page.scrollLeft) bar.scrollLeft = page.scrollLeft;
  };

  bar.addEventListener("scroll", scrollPage, { passive: true });
  win.addEventListener("scroll", syncBar, { passive: true });
  win.addEventListener("resize", update);
  win.addEventListener("load", update, { once: true });
  const observer = win.ResizeObserver ? new win.ResizeObserver(update) : null;
  observer?.observe(doc.body);
  update();

  return () => {
    observer?.disconnect();
    bar.removeEventListener("scroll", scrollPage);
    win.removeEventListener("scroll", syncBar);
    win.removeEventListener("resize", update);
    win.removeEventListener("load", update);
  };
}

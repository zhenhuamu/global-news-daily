// Native hash links provide bookmarking and Back/Forward; CSS switches the visible panel.
const edition = document.querySelector("[data-default-panel]");
const tabs = [...document.querySelectorAll("[data-panel-nav] a[href^='#']")];
if (edition && tabs.length) {
  const refreshCurrentTab = () => {
    const selected = tabs.find(tab => tab.hash === window.location.hash) ||
      tabs.find(tab => tab.hash === `#${edition.dataset.defaultPanel}`);
    tabs.forEach(tab => {
      if (tab === selected) tab.setAttribute("aria-current", "location");
      else tab.removeAttribute("aria-current");
    });
  };
  window.addEventListener("hashchange", refreshCurrentTab);
  refreshCurrentTab();
}

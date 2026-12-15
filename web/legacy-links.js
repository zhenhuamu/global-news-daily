// Redirect links shared before desks had their own documents. Navigation itself needs no script.
const previousDesk = window.location.hash.slice(1);
if (["ai-tech", "world", "economy", "social-focus"].includes(previousDesk)) {
  const destination = document.querySelector(`.edition-nav a[data-desk="${previousDesk}"]`);
  if (destination && !destination.hasAttribute("aria-current")) {
    window.location.replace(destination.href);
  }
}

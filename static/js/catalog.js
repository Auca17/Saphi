/* Catalog list: the species art sways only while its row is hovered,
   focused, or on screen. The CSS pauses the sway by default; this
   observer adds .live to in-view rows (and removes it when they scroll
   away) so offscreen rows stay paused — cheap on a mid-range phone. */
const io = new IntersectionObserver(
  (entries) => {
    for (const e of entries) e.target.classList.toggle("live", e.isIntersecting);
  },
  { threshold: 0.15 },
);
const watchRows = (root) => {
  for (const row of root.querySelectorAll(".cat-row")) io.observe(row);
};
watchRows(document);
// htmx swaps the list on search/filter — re-observe the new rows.
document.body.addEventListener("htmx:afterSwap", (e) => {
  if (e.detail?.target?.id === "catalogo-lista") watchRows(e.detail.target);
});
/* Sun and shade are opposite answers to one question: picking one drops
   the other (runs before the form sends itself). */
document.querySelector(".cat-filters")?.addEventListener("change", (e) => {
  if (e.target.name !== "sol" || !e.target.checked) return;
  for (const box of document.querySelectorAll('.cat-filters [name="sol"]')) if (box !== e.target) box.checked = false;
}, true);

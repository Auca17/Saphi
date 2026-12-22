/* Perfil: search and kind chips over the plants the person already has.
   Shown only with JS; the undiscovered ones follow the same filter. */
(() => {
  const tools = document.getElementById("coll-tools");
  if (!tools) return;
  const q = document.getElementById("coll-q");
  const none = document.getElementById("coll-none");
  const chips = [...tools.querySelectorAll("[data-coll]")];
  const items = [...document.querySelectorAll(".coll-item")];
  const plain = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
  let kind = "";
  const apply = () => {
    const text = plain(q.value);
    let mine = 0;
    for (const el of items) {
      const on = (!kind || el.dataset.kind.split(" ").includes(kind)) && plain(el.dataset.name).includes(text);
      el.hidden = !on;
      if (on && !el.classList.contains("undisc")) mine++;
    }
    none.hidden = mine > 0;
  };
  q.addEventListener("input", apply);
  for (const chip of chips) {
    chip.addEventListener("click", () => {
      kind = chip.dataset.coll;
      for (const c of chips) c.setAttribute("aria-pressed", String(c === chip));
      apply();
    });
  }
  tools.hidden = false;
})();

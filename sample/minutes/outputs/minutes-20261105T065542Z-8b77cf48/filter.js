"use strict";
document.documentElement.classList.add("js");
const forms = [...document.querySelectorAll("form[data-filter-for]")];
function filter(form) {
  const container = document.getElementById(form.dataset.filterFor);
  const query = form.querySelector("[data-query]").value.trim().toLocaleLowerCase("ja");
  const owner = form.querySelector("[data-owner]").value;
  let visible = 0;
  const terms = query.split(/\s+/).filter(Boolean);
  container.querySelectorAll("[data-item]").forEach(item => {
    const matchesText = terms.every(term => item.dataset.search.toLocaleLowerCase("ja").includes(term));
    const matchesOwner = !owner || item.dataset.owner.split("|").includes(owner);
    item.hidden = !(matchesText && matchesOwner);
    if (!item.hidden) visible++;
  });
  container.querySelectorAll("[data-group]").forEach(group => { group.hidden = ![...group.querySelectorAll("[data-item]")].some(item => !item.hidden); });
  form.querySelector("[data-count]").textContent = visible + "件を表示";
  container.querySelector("[data-empty]").hidden = visible !== 0;
}
forms.forEach(form => {
  form.addEventListener("submit", event => event.preventDefault());
  form.addEventListener("input", () => filter(form));
  form.addEventListener("change", () => filter(form));
  form.addEventListener("reset", () => queueMicrotask(() => filter(form)));
  filter(form);
});
function revealHash() {
  const id = decodeURIComponent(location.hash.slice(1));
  if (!id) return;
  const target = document.getElementById(id);
  if (!target) return;
  forms.forEach(form => {
    const container = document.getElementById(form.dataset.filterFor);
    if (container.contains(target)) {
      form.querySelector("[data-query]").value = "";
      form.querySelector("[data-owner]").value = "";
      filter(form);
    }
  });
  requestAnimationFrame(() => target.scrollIntoView({block:"start"}));
}
window.addEventListener("hashchange", revealHash);
revealHash();

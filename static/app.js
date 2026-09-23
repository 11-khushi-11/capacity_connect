setTimeout(() => document.querySelectorAll(".flash").forEach(x => {
  x.style.transition = "opacity .4s";
  x.style.opacity = "0";
  setTimeout(() => x.remove(), 500);
}), 4500);

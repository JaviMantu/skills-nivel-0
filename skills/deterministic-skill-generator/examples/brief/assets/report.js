"use strict";
document.addEventListener("DOMContentLoaded", () => {
  const button = document.querySelector("[data-toggle]");
  const evidence = document.getElementById("evidence");
  if (button && evidence) button.addEventListener("click", () => {
    evidence.hidden = !evidence.hidden;
    button.setAttribute("aria-expanded", String(!evidence.hidden));
  });
});

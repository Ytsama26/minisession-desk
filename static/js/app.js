"use strict";
(() => {
  // Meaningful DOM feature 1: preview the slot count without submitting the form.
  const eventForm = document.getElementById("event-form");
  const preview = document.getElementById("schedule-preview");
  if (eventForm && preview) {
    function updatePreview() {
      const startText = document.getElementById("start-time").value;
      const endText = document.getElementById("end-time").value;
      const duration = Number(document.getElementById("duration").value);
      const gap = Number(document.getElementById("gap").value);
      if (!startText || !endText || duration < 5 || gap < 0) {
        preview.textContent = "Set valid hours and a session length.";
        return;
      }
      function minutes(value) {
        const [hours, mins] = value.split(":").map(Number);
        return hours * 60 + mins;
      }
      const availableMinutes = minutes(endText) - minutes(startText);
      const count = Math.max(
        0,
        Math.floor((availableMinutes + gap) / (duration + gap)),
      );
      preview.textContent =
        count > 48
          ? "Too many slots — maximum 48."
          : count +
            " session" +
            (count === 1 ? "" : "s") +
            " · " +
            duration +
            " min each";
    }
    eventForm.addEventListener("input", updatePreview);
    updatePreview();
  }

  // Meaningful DOM feature 2: filter times and update the booking summary.
  const timeFilter = document.getElementById("time-filter");
  if (timeFilter) {
    const options = document.querySelectorAll(".time-option");
    const message = document.getElementById("filter-message");
    const selected = document.getElementById("selected-time");
    function updateSelection() {
      const choice = document.querySelector('input[name="slot_id"]:checked');
      selected.textContent = choice
        ? "Selected: " + choice.dataset.time + " · Montréal"
        : "Choose an available time above.";
    }
    function filterTimes() {
      let available = 0;
      options.forEach((option) => {
        const hour = Number(option.dataset.hour);
        const visible =
          timeFilter.value === "all" ||
          (timeFilter.value === "morning" ? hour < 12 : hour >= 12);
        option.hidden = !visible;
        const radio = option.querySelector("input");
        if (!visible) radio.checked = false;
        if (visible && !radio.disabled) available += 1;
      });
      message.textContent = available
        ? available +
          " available time" +
          (available === 1 ? "" : "s") +
          " shown."
        : "No available times in this period. Try another period or event.";
      updateSelection();
    }
    timeFilter.addEventListener("change", filterTimes);
    document
      .getElementById("booking-form")
      .addEventListener("change", updateSelection);
    filterTimes();
  }

  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!confirm(form.dataset.confirm)) event.preventDefault();
    });
  });
})();

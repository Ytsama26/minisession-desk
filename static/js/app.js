"use strict";
(() => {
  // Venue settings: only fields for the selected service type are submitted.
  const locationMode = document.getElementById("location-mode");
  if (locationMode) {
    function updateLocationMode() {
      const mobile = locationMode.value === "client";
      for (const [id, active] of [
        ["fixed-location-fields", !mobile],
        ["mobile-location-fields", mobile],
      ]) {
        const group = document.getElementById(id);
        group.hidden = !active;
        group.querySelectorAll("input, select").forEach((field) => {
          field.disabled = !active;
          field.required = active;
        });
      }
    }
    locationMode.addEventListener("change", updateLocationMode);
    updateLocationMode();
  }

  // A transparent estimate from entered road distance, not an automatic map route.
  const travel = document.querySelector("[data-travel-quote]");
  if (travel) {
    const municipality = document.getElementById("municipality");
    const distance = document.getElementById("distance-km");
    const distanceField = document.getElementById("distance-field");
    const message = document.getElementById("service-area-message");
    const feeOutput = document.getElementById("travel-fee-preview");
    const totalOutput = document.getElementById("booking-total");
    const base = Number(travel.dataset.baseCents);
    const rate = Number(travel.dataset.rateCents);
    const multiplier = travel.dataset.basis === "round_trip" ? 2 : 1;
    const cityKey = (value) =>
      value
        .toLowerCase()
        .replaceAll("œ", "oe")
        .normalize("NFD")
        .replace(/[^a-z0-9]/g, "");
    const freeCities = new Set(
      [...document.querySelectorAll("#cmm-cities option")].map((option) =>
        cityKey(option.value),
      ),
    );
    const money = (cents) => "$" + (cents / 100).toFixed(2) + " CAD";

    function updateTravelEstimate() {
      const city = municipality.value.trim();
      const included = freeCities.has(cityKey(city));
      distanceField.hidden = included;
      distance.disabled = included;
      distance.required = !included;
      message.textContent = !city
        ? "Enter your municipality to check travel pricing."
        : included
          ? "Greater Montréal service area — travel included, subject to address verification."
          : "Outside the Greater Montréal service area — enter the one-way road distance below.";
      let tenths = 0;
      if (!included) {
        const value = distance.value.trim();
        if (!city || !/^[0-9]{1,4}(\.[0-9])?$/.test(value)) {
          feeOutput.textContent = "Distance required";
          totalOutput.textContent = "Enter your municipality and distance";
          return;
        }
        const parts = value.split(".");
        tenths = Number(parts[0]) * 10 + Number(parts[1] || 0);
        if (tenths < 1 || tenths > 15000) {
          feeOutput.textContent = "Enter 0.1–1,500 km";
          totalOutput.textContent = "Check the road distance";
          return;
        }
      }
      // Integer cents and tenths of kilometres match Python's half-up rounding.
      const fee = Math.floor((rate * tenths * multiplier + 5) / 10);
      feeOutput.textContent = money(fee) + (included ? " · included" : "");
      totalOutput.textContent = money(base + fee);
    }
    municipality.addEventListener("input", updateTravelEstimate);
    distance.addEventListener("input", updateTravelEstimate);
    updateTravelEstimate();
  }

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

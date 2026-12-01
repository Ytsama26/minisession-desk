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

  // Address changes invalidate the quote; all distance and price values come from the server.
  const travel = document.querySelector("[data-travel-quote]");
  if (travel) {
    const form = travel.closest("form");
    const address = document.getElementById("client-address");
    const token = document.getElementById("travel-quote-token");
    const confirmAddress = document.getElementById("address-confirmed");
    const confirmLabel = document.getElementById("matched-address-check");
    const calculate = document.getElementById("calculate-travel");
    const message = document.getElementById("service-area-message");
    const feeOutput = document.getElementById("travel-fee-preview");
    const totalOutput = document.getElementById("booking-total");
    const submits = [...form.querySelectorAll('[type="submit"]')];
    const money = (cents) => "$" + (cents / 100).toFixed(2) + " CAD";
    let timer, controller, sequence = 0, lastAddress = "";

    function invalidate() {
      sequence += 1;
      clearTimeout(timer);
      if (controller) controller.abort();
      token.value = "";
      confirmAddress.checked = false;
      confirmAddress.required = false;
      confirmAddress.disabled = true;
      confirmLabel.hidden = true;
      submits.forEach((button) => { button.disabled = true; });
      calculate.disabled = false;
      feeOutput.textContent = "Waiting for address lookup";
      totalOutput.textContent = "Enter your location";
      document.getElementById("matched-address").textContent = "Waiting for an address";
      document.getElementById("resolved-municipality").textContent = "Detected automatically";
      document.getElementById("calculated-distance").textContent = "Calculated automatically";
      message.textContent = "Enter the complete street address, municipality and postal code.";
    }

    async function updateTravelEstimate(force = false) {
      const current = address.value.trim();
      if (current.length < 8 || (!force && current === lastAddress && token.value)) return;
      if (controller) controller.abort();
      controller = new AbortController();
      const requestNumber = ++sequence;
      calculate.disabled = true;
      submits.forEach((button) => { button.disabled = true; });
      token.value = "";
      confirmAddress.checked = false;
      confirmAddress.disabled = true;
      confirmLabel.hidden = true;
      message.textContent = "Finding the address and calculating the driving route…";
      feeOutput.textContent = "Calculating…";
      totalOutput.textContent = "Calculating…";
      const values = new URLSearchParams({
        csrf_token: form.querySelector('[name="csrf_token"]').value,
        client_address: current,
      });
      try {
        const response = await fetch(travel.dataset.quoteUrl, {
          method: "POST", body: values, credentials: "same-origin", signal: controller.signal,
          headers: { "Accept": "application/json" },
        });
        if (!response.headers.get("content-type")?.includes("application/json")) {
          throw new Error("Your session may have expired. Reload the page and calculate travel again.");
        }
        const result = await response.json();
        if (requestNumber !== sequence || address.value.trim() !== current) return;
        if (!response.ok) throw new Error(result.error || "Travel calculation is unavailable. Try again.");
        const quote = result.quote;
        token.value = result.quote_token;
        lastAddress = current;
        document.getElementById("matched-address").textContent = quote.resolved_address;
        document.getElementById("resolved-municipality").textContent = quote.municipality;
        document.getElementById("resolved-origin").textContent = quote.resolved_origin;
        document.getElementById("calculated-distance").textContent = (quote.distance_tenths / 10).toFixed(1) + " km one way · driving route";
        document.getElementById("base-price-preview").textContent = money(quote.base_price_cents);
        feeOutput.textContent = money(quote.travel_fee_cents) + (quote.in_free_area ? " · included" : "");
        totalOutput.textContent = money(quote.price_cents);
        message.textContent = quote.in_free_area
          ? "The matched address is within Greater Montréal — travel is included. Check the matched address below."
          : "The matched address is outside Greater Montréal. The travel fee uses the calculated driving distance. Check the address below.";
        confirmLabel.hidden = false;
        confirmAddress.disabled = false;
        confirmAddress.required = true;
        submits.forEach((button) => { button.disabled = false; });
      } catch (error) {
        if (error.name === "AbortError" || requestNumber !== sequence) return;
        token.value = "";
        message.textContent = error.message || "Travel calculation failed. Please try again.";
        feeOutput.textContent = "Unavailable";
        totalOutput.textContent = "Check the address and retry";
      } finally {
        if (requestNumber === sequence) calculate.disabled = false;
      }
    }
    address.addEventListener("input", () => {
      invalidate();
      if (address.value.trim().length >= 8) timer = setTimeout(() => updateTravelEstimate(), 1400);
    });
    address.addEventListener("change", () => {
      clearTimeout(timer);
      updateTravelEstimate();
    });
    calculate.addEventListener("click", () => {
      clearTimeout(timer);
      updateTravelEstimate(true);
    });
    form.addEventListener("submit", (event) => {
      if (!token.value || !confirmAddress.checked) {
        event.preventDefault();
        message.textContent = "Calculate travel and confirm the matched address before submitting.";
      }
    });
    invalidate();
    if (address.value.trim().length >= 8) updateTravelEstimate();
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

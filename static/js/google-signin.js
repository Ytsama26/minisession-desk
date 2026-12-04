/* Google's popup/FedCM returns an ID token; submit it only to our own server. */
"use strict";

window.onMiniSessionGoogleSignIn = function (response) {
  const form = document.getElementById("google-signin-form");
  if (!form || !response || typeof response.credential !== "string" || !response.credential) return;
  form.elements.namedItem("credential").value = response.credential;
  form.submit();
};

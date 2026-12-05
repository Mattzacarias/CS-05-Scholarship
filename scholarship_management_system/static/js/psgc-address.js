/* Address picker for the application form.
 * Loads provinces and cities/municipalities from OUR OWN API (/api/psgc/...), never from the
 * PSGC site directly, then builds "Barangay, City, Province" into the normal address field.
 * If the location service is down the applicant simply types the address by hand.
 */
(function () {
  "use strict";

  var address = document.getElementById("address");
  var provinceSelect = document.getElementById("psgc-province");
  var citySelect = document.getElementById("psgc-city");
  var barangayInput = document.getElementById("psgc-barangay");
  var status = document.getElementById("psgc-status");
  if (!address || !provinceSelect || !citySelect || !barangayInput) { return; }

  function setStatus(message, isError) {
    status.textContent = message;
    status.className = "form-text " + (isError ? "text-danger" : "text-muted");
  }

  function fillSelect(select, placeholder, rows) {
    select.innerHTML = "";
    var first = document.createElement("option");
    first.value = "";
    first.textContent = placeholder;
    select.appendChild(first);
    rows.forEach(function (row) {
      var option = document.createElement("option");
      option.value = row.code;
      option.textContent = row.name;
      select.appendChild(option);
    });
  }

  function selectedName(select) {
    var option = select.options[select.selectedIndex];
    return select.value && option ? option.textContent : "";
  }

  function composeAddress() {
    var parts = [barangayInput.value.trim(), selectedName(citySelect), selectedName(provinceSelect)];
    parts = parts.filter(function (part) { return part !== ""; });
    if (selectedName(provinceSelect) !== "") { address.value = parts.join(", "); }
  }

  function getJson(url) {
    return fetch(url, { headers: { "Accept": "application/json" } }).then(function (response) {
      return response.json().then(function (body) {
        if (!response.ok) { throw new Error(body.error || "Location list unavailable."); }
        return body.data;
      });
    });
  }

  function failed(error) {
    provinceSelect.disabled = true;
    citySelect.disabled = true;
    setStatus((error && error.message ? error.message : "Location list unavailable.") +
              " You can still type your address in the field below.", true);
  }

  provinceSelect.disabled = true;
  citySelect.disabled = true;
  setStatus("Loading provinces…", false);

  getJson("/api/psgc/provinces").then(function (rows) {
    fillSelect(provinceSelect, "Select province", rows);
    provinceSelect.disabled = false;
    setStatus("Pick your province, then your city or municipality. You can edit the address below.", false);
  }).catch(failed);

  provinceSelect.addEventListener("change", function () {
    fillSelect(citySelect, "Select city / municipality", []);
    citySelect.disabled = true;
    if (!provinceSelect.value) { return; }
    setStatus("Loading cities and municipalities…", false);
    getJson("/api/psgc/provinces/" + encodeURIComponent(provinceSelect.value) + "/cities").then(function (rows) {
      fillSelect(citySelect, "Select city / municipality", rows);
      citySelect.disabled = false;
      setStatus("Pick your city or municipality, then type your barangay.", false);
      composeAddress();
    }).catch(failed);
    composeAddress();
  });

  citySelect.addEventListener("change", composeAddress);
  barangayInput.addEventListener("input", composeAddress);
})();

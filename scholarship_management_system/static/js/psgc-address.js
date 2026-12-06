
/* ==========================================
   DAYEW ISKO — PSGC ADDRESS PICKER

   Province → City / Municipality → Barangay

   Features:
   - Cascading location dropdowns
   - Automatic address generation
   - Loading and error feedback
   - Retry functionality
   - Manual address fallback
   - Request timeout handling
   - Outdated response protection
========================================== */

(function () {

    "use strict";

    function initializeAddressPicker() {

        const address = document.getElementById("address");

        const provinceSelect = document.getElementById(
            "psgc-province"
        );

        const citySelect = document.getElementById(
            "psgc-city"
        );

        const barangaySelect = document.getElementById(
            "psgc-barangay"
        );

        const status = document.getElementById(
            "psgc-status"
        );

        const retryButton = document.getElementById(
            "psgc-retry"
        );


        // Check required HTML elements.

        if (
            !address ||
            !provinceSelect ||
            !citySelect ||
            !barangaySelect ||
            !status ||
            !retryButton
        ) {

            return;

        }


        let requestId = 0;

        let retryAction = null;

        let generatedAddress = null;


        /* ======================================
           STATUS MESSAGE
        ====================================== */

        function setStatus(message, type = "normal") {

            status.textContent = message;

            status.className = "psgc-feedback";

            if (type === "error") {

                status.classList.add("text-danger");

            } else if (type === "success") {

                status.classList.add("text-success");

            } else {

                status.classList.add("text-muted");

            }

        }


        /* ======================================
           POPULATE DROPDOWN
        ====================================== */

        function fillSelect(select, placeholder, rows = []) {

            select.replaceChildren();

            const firstOption = document.createElement(
                "option"
            );

            firstOption.value = "";

            firstOption.textContent = placeholder;

            select.appendChild(firstOption);


            rows.forEach(function (row) {

                const option = document.createElement(
                    "option"
                );

                option.value = String(row.code);

                option.textContent = row.name;

                select.appendChild(option);

            });

        }


        /* ======================================
           SELECTED LOCATION NAME
        ====================================== */

        function selectedName(select) {

            const option = select.options[
                select.selectedIndex
            ];

            return select.value && option
                ? option.textContent
                : "";

        }


        /* ======================================
           CLEAR PREVIOUS GENERATED ADDRESS

           Preserve manually entered addresses.
        ====================================== */

        function clearGeneratedAddress() {

            if (
                generatedAddress !== null &&
                address.value === generatedAddress
            ) {

                address.value = "";

            }

            generatedAddress = null;

        }


        /* ======================================
           GENERATE COMPLETE ADDRESS
        ====================================== */

        function composeAddress() {

            if (
                !provinceSelect.value ||
                !citySelect.value ||
                !barangaySelect.value
            ) {

                clearGeneratedAddress();

                return;

            }


            const parts = [

                selectedName(barangaySelect),

                selectedName(citySelect),

                selectedName(provinceSelect)

            ];


            generatedAddress = parts.join(", ");

            address.value = generatedAddress;


            setStatus(

                "Address generated successfully. Review your complete residential address below.",

                "success"

            );

        }


        /* ======================================
           FETCH PSGC API DATA
        ====================================== */

        async function getJson(url) {

            const controller = new AbortController();

            const timeout = setTimeout(function () {

                controller.abort();

            }, 60000);


            try {

                const response = await fetch(url, {

                    method: "GET",

                    headers: {

                        "Accept": "application/json"

                    },

                    signal: controller.signal

                });


                let body;


                try {

                    body = await response.json();

                } catch (error) {

                    throw new Error(

                        "Invalid response from the location directory."

                    );

                }


                if (!response.ok) {

                    throw new Error(

                        body.error ||
                        "Location directory unavailable."

                    );

                }


                if (
                    !Array.isArray(body.data) ||
                    body.data.length === 0
                ) {

                    throw new Error(

                        "No location records returned."

                    );

                }


                const validRows = body.data.filter(

                    function (row) {

                        return row &&
                               row.code &&
                               row.name;

                    }

                );


                if (validRows.length === 0) {

                    throw new Error(

                        "Invalid location records."

                    );

                }


                return validRows;

            } finally {

                clearTimeout(timeout);

            }

        }


        /* ======================================
           LOADING STATE
        ====================================== */

        function showLoading(message) {

            retryButton.hidden = true;

            retryButton.disabled = true;

            retryAction = null;

            setStatus(message);

        }


        /* ======================================
           ERROR STATE
        ====================================== */

        function showError(action, error) {

            retryAction = action;

            retryButton.hidden = false;

            retryButton.disabled = false;


            const message = error &&
                error.name === "AbortError"

                ? "The location request timed out."

                : "The location directory is temporarily unavailable.";


            setStatus(

                message +
                " Retry or enter your complete address manually below.",

                "error"

            );


            console.warn(

                "PSGC location service:",

                error

            );

        }


        /* ======================================
           RESET CITY DROPDOWN
        ====================================== */

        function resetCities() {

            citySelect.disabled = true;

            fillSelect(

                citySelect,

                "Select province first"

            );

        }


        /* ======================================
           RESET BARANGAY DROPDOWN
        ====================================== */

        function resetBarangays() {

            barangaySelect.disabled = true;

            fillSelect(

                barangaySelect,

                "Select municipality first"

            );

        }


        /* ======================================
           LOAD PROVINCES
        ====================================== */

        async function loadProvinces() {

            const currentRequest = ++requestId;


            provinceSelect.disabled = true;


            fillSelect(

                provinceSelect,

                "Loading provinces..."

            );


            resetCities();

            resetBarangays();


            showLoading(

                "Loading provinces from the location directory..."

            );


            try {

                const rows = await getJson(

                    "/api/psgc/provinces"

                );


                if (currentRequest !== requestId) {

                    return;

                }


                fillSelect(

                    provinceSelect,

                    "Select province",

                    rows

                );


                provinceSelect.disabled = false;


                setStatus(

                    "Select your province to begin."

                );

            } catch (error) {

                if (currentRequest !== requestId) {

                    return;

                }


                fillSelect(

                    provinceSelect,

                    "Provinces unavailable"

                );


                provinceSelect.disabled = true;


                showError(

                    loadProvinces,

                    error

                );

            }

        }


        /* ======================================
           LOAD CITIES / MUNICIPALITIES
        ====================================== */

        async function loadCities() {

            const currentRequest = ++requestId;

            const provinceCode = provinceSelect.value;


            resetCities();

            resetBarangays();

            clearGeneratedAddress();


            if (!provinceCode) {

                retryButton.hidden = true;

                retryAction = null;


                setStatus(

                    "Select your province or enter your address manually."

                );


                return;

            }


            fillSelect(

                citySelect,

                "Loading municipalities..."

            );


            showLoading(

                "Loading cities and municipalities..."

            );


            try {

                const rows = await getJson(

                    "/api/psgc/provinces/" +

                    encodeURIComponent(provinceCode) +

                    "/cities"

                );


                if (
                    currentRequest !== requestId ||
                    provinceSelect.value !== provinceCode
                ) {

                    return;

                }


                fillSelect(

                    citySelect,

                    "Select city / municipality",

                    rows

                );


                citySelect.disabled = false;


                setStatus(

                    "Select your city or municipality."

                );

            } catch (error) {

                if (currentRequest !== requestId) {

                    return;

                }


                fillSelect(

                    citySelect,

                    "Municipalities unavailable"

                );


                citySelect.disabled = true;


                showError(

                    loadCities,

                    error

                );

            }

        }


        /* ======================================
           LOAD BARANGAYS
        ====================================== */

        async function loadBarangays() {

            const currentRequest = ++requestId;

            const cityCode = citySelect.value;


            resetBarangays();

            clearGeneratedAddress();


            if (!cityCode) {

                retryButton.hidden = true;

                retryAction = null;


                setStatus(

                    "Select your city or municipality first."

                );


                return;

            }


            fillSelect(

                barangaySelect,

                "Loading barangays..."

            );


            showLoading(

                "Loading barangays from the location directory..."

            );


            try {

                const rows = await getJson(

                    "/api/psgc/cities/" +

                    encodeURIComponent(cityCode) +

                    "/barangays"

                );


                if (
                    currentRequest !== requestId ||
                    citySelect.value !== cityCode
                ) {

                    return;

                }


                fillSelect(

                    barangaySelect,

                    "Select barangay",

                    rows

                );


                barangaySelect.disabled = false;


                setStatus(

                    "Select your barangay to complete your address."

                );

            } catch (error) {

                if (currentRequest !== requestId) {

                    return;

                }


                fillSelect(

                    barangaySelect,

                    "Barangays unavailable"

                );


                barangaySelect.disabled = true;


                showError(

                    loadBarangays,

                    error

                );

            }

        }


        /* ======================================
           EVENT LISTENERS
        ====================================== */

        provinceSelect.addEventListener(

            "change",

            loadCities

        );


        citySelect.addEventListener(

            "change",

            loadBarangays

        );


        barangaySelect.addEventListener(

            "change",

            composeAddress

        );


        address.addEventListener(

            "input",

            function () {

                generatedAddress = null;

            }

        );


        retryButton.addEventListener(

            "click",

            function () {

                if (typeof retryAction === "function") {

                    retryAction();

                }

            }

        );


        /* ======================================
           INITIALIZE LOCATION DIRECTORY
        ====================================== */

        loadProvinces();

    }


    if (document.readyState === "loading") {

        document.addEventListener(

            "DOMContentLoaded",

            initializeAddressPicker

        );

    } else {

        initializeAddressPicker();

    }

})();

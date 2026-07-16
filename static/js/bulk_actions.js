document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-bulk-form]").forEach(function (form) {
        var selectAll = form.querySelector("[data-select-all]");
        var checkboxes = Array.from(form.querySelectorAll("[data-row-checkbox]"));
        var count = form.querySelector("[data-selected-count]");
        var submit = form.querySelector("[data-bulk-submit]");

        function updateState() {
            var selected = checkboxes.filter(function (box) { return box.checked; }).length;
            if (count) {
                count.textContent = selected + " record" + (selected === 1 ? "" : "s") + " selected";
            }
            if (submit) {
                submit.disabled = selected === 0;
            }
            if (selectAll) {
                selectAll.checked = selected > 0 && selected === checkboxes.length;
                selectAll.indeterminate = selected > 0 && selected < checkboxes.length;
            }
        }

        if (selectAll) {
            selectAll.addEventListener("change", function () {
                checkboxes.forEach(function (box) {
                    box.checked = selectAll.checked;
                });
                updateState();
            });
        }

        checkboxes.forEach(function (box) {
            box.addEventListener("change", updateState);
        });

        updateState();
    });
});

document.querySelectorAll("select[data-searchable]").forEach((select) => {
    if (typeof TomSelect === "undefined" || select.tomselect) return;
    new TomSelect(select, {
        allowEmptyOption: true,
        maxOptions: null,
        create: false,
        selectOnTab: true,
        plugins: ["dropdown_input"],
        render: {
            no_results: () => '<div class="no-results">No match</div>',
        },
    });
});

document.querySelectorAll("input[data-tags]").forEach((input) => {
    if (typeof TomSelect === "undefined" || input.tomselect) return;
    const names = JSON.parse(input.dataset.options || "[]");
    input.value = input.value.split(",").map((name) => name.trim()).filter(Boolean).join(",");
    const known = () => new Set([...names, ...input.value.split(",")].map((name) => name.trim().toLowerCase()));
    new TomSelect(input, {
        options: names.map((name) => ({ value: name, text: name })),
        delimiter: ",",
        create: true,
        createOnBlur: true,
        persist: false,
        maxOptions: 50,
        createFilter: (text) => text.trim() !== "" && !known().has(text.trim().toLowerCase()),
        plugins: ["remove_button"],
        render: {
            option_create: (data, escape) => `<div class="create">Add <strong>${escape(data.input)}</strong></div>`,
            no_results: () => '<div class="no-results">No match</div>',
        },
    });
});

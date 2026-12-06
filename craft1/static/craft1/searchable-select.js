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

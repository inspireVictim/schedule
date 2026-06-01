/* =========================================================================
   Утилиты UI: переключение разделов, модальные окна, уведомления.
   ========================================================================= */

const UI = (() => {
    let toastTimer = null;

    function toast(message, type = 'info') {
        const el = document.getElementById('toast');
        if (!el) { console.log(message); return; }
        el.textContent = message;
        el.className = 'toast' + (type ? ' toast-' + type : '');
        el.hidden = false;
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => { el.hidden = true; }, 4500);
    }

    function openModal(modalId) {
        const overlay = document.getElementById('modal-overlay');
        overlay.hidden = false;
        document.querySelectorAll('.modal').forEach((m) => { m.hidden = true; });
        const target = document.getElementById(modalId);
        if (target) target.hidden = false;
    }

    function closeModal() {
        document.getElementById('modal-overlay').hidden = true;
    }

    function switchView(view) {
        document.querySelectorAll('.view').forEach((v) => {
            v.classList.toggle('active', v.dataset.view === view);
        });
        document.querySelectorAll('.nav-item').forEach((b) => {
            b.classList.toggle('active', b.dataset.view === view);
        });
    }

    function clearChildren(el) {
        while (el.firstChild) el.removeChild(el.firstChild);
    }

    function option(value, label) {
        const opt = document.createElement('option');
        opt.value = value;
        opt.textContent = label;
        return opt;
    }

    function fillSelect(select, items, valueKey, labelFn) {
        clearChildren(select);
        items.forEach((it) => {
            select.appendChild(option(it[valueKey], labelFn(it)));
        });
    }

    function readForm(form) {
        const data = {};
        new FormData(form).forEach((value, key) => {
            const trimmed = typeof value === 'string' ? value.trim() : value;
            if (trimmed === '') {
                data[key] = null;
            } else if (!isNaN(trimmed) && form.elements[key].type === 'number') {
                data[key] = Number(trimmed);
            } else if (form.elements[key].tagName === 'SELECT'
                       && !isNaN(trimmed) && trimmed !== '') {
                data[key] = Number(trimmed);
            } else {
                data[key] = trimmed;
            }
        });
        return data;
    }

    return {
        toast, openModal, closeModal, switchView,
        clearChildren, option, fillSelect, readForm,
    };
})();

// Переключение reports/bans/mutes

document.querySelectorAll('.tabs a').forEach(link => {
    link.addEventListener('click', (e) => {
        e.preventDefault(); // Отменяет стандартную перезагрузку страницы при клике на <a>
        const tab = link.dataset.tab;

        fetch(`/moderation?tab=${tab}`, {
            headers: {"X-Requested-With": "XMLHttpRequest"}
        })
        .then(r => r.text())
        .then(html => {
            document.querySelector('.tab-content').innerHTML = html;
            // Обновляет URL в адресной строке без перезагрузки:
            window.history.pushState({}, '', link.href);
        });
    });
});


// Подгрузка новых строчек

document.querySelector('.tab-content').addEventListener('click', function(e) {
    if (!e.target.classList.contains('load-more')) return;
    
    const btn = e.target;
    const offset = btn.dataset.offset;
    const tab = btn.dataset.tab;

    fetch(`/moderation?tab=${tab}&offset=${offset}`, {
        headers: {"X-Requested-With": "XMLHttpRequest"}
    })
    .then(r => r.text())
    .then(html => {
        document.querySelector('.tab-content').innerHTML = html;
    });
});
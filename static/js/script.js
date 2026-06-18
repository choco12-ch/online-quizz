document.addEventListener('DOMContentLoaded', function () {
    const deleteLinks = document.querySelectorAll('a[href*="/admin/delete/"]');
    deleteLinks.forEach(function (link) {
        link.addEventListener('click', function (event) {
            if (!confirm('Are you sure you want to delete this question?')) {
                event.preventDefault();
            }
        });
    });
});

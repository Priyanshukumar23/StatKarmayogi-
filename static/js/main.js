const menuButton = document.getElementById('menu-button');
const sidebar = document.getElementById('sidebar');
const overlay = document.getElementById('sidebar-overlay');
const themeToggle = document.getElementById('theme-toggle');

if (menuButton && sidebar && overlay) {
    menuButton.addEventListener('click', function () {
        sidebar.classList.toggle('-translate-x-full');
        overlay.classList.toggle('hidden');
    });

    overlay.addEventListener('click', function () {
        sidebar.classList.add('-translate-x-full');
        overlay.classList.add('hidden');
    });
}

if (themeToggle) {
    const syncThemeButton = () => {
        const isDark = document.documentElement.classList.contains('dark');
        themeToggle.setAttribute('aria-pressed', String(isDark));
    };

    syncThemeButton();

    themeToggle.addEventListener('click', function () {
        const isDark = document.documentElement.classList.toggle('dark');
        try {
            localStorage.setItem('sk-theme', isDark ? 'dark' : 'light');
        } catch (e) {}
        syncThemeButton();
    });
}

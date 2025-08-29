document.addEventListener('DOMContentLoaded', () => {
    const menuToggle = document.getElementById('menu-toggle');
    const closeMenu = document.getElementById('close-menu');
    const mainMenu = document.getElementById('main-menu');

    if (menuToggle && mainMenu) {
        menuToggle.addEventListener('click', () => {
            mainMenu.classList.toggle('hidden');
            mainMenu.classList.toggle('flex');
        });
    }

    if (closeMenu && mainMenu) {
        closeMenu.addEventListener('click', () => {
            mainMenu.classList.add('hidden');
            mainMenu.classList.remove('flex');
        });
    }

    // Ocultar el menú al hacer clic en un enlace (útil para móviles)
    const navLinks = mainMenu.querySelectorAll('a');
    navLinks.forEach(link => {
        link.addEventListener('click', () => {
            if (window.innerWidth < 1024) { // Solo en pantallas pequeñas (lg breakpoint de Tailwind)
                mainMenu.classList.add('hidden');
                mainMenu.classList.remove('flex');
            }
        });
    });
});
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
    
    // --- Lógica del cronómetro para el registro de ejercicios ---
    const exerciseTypeSelect = document.getElementById('exercise_type');
    const valueInputContainer = document.getElementById('value-input-container');
    let timerInterval;
    let seconds = 0;

    const renderTimerInput = () => {
        valueInputContainer.innerHTML = `
            <label for="value" class="block text-left text-gray-700 text-sm font-medium mb-1">Duración de Plancha (segundos):</label>
            <div class="flex items-center justify-center space-x-2 mb-4">
                <span id="chronometer-display" class="text-4xl font-bold text-indigo-700">00:00</span>
                <input type="hidden" id="value" name="value" value="0" required min="1">
            </div>
            <div class="flex justify-center space-x-4">
                <button type="button" id="start-timer" class="submit-button px-6 py-3 bg-green-500 hover:bg-green-600">Iniciar</button>
                <button type="button" id="stop-timer" class="submit-button px-6 py-3 bg-red-500 hover:bg-red-600" disabled>Detener</button>
                <button type="button" id="reset-timer" class="submit-button px-6 py-3 bg-gray-500 hover:bg-gray-600" disabled>Reiniciar</button>
            </div>
        `;
        setupTimerListeners();
    };

    const renderNumberInput = (currentValue = '') => {
        valueInputContainer.innerHTML = `
            <label for="value" class="block text-left text-gray-700 text-sm font-medium mb-1">Valor (Repeticiones o Segundos de Plancha):</label>
            <input type="number" id="value" name="value" class="form-input w-full" placeholder="Ej: 10 (Sentadillas) o 30 (Plancha)" required min="1" value="${currentValue}">
        `;
    };

    const updateChronometerDisplay = () => {
        const minutes = Math.floor(seconds / 60);
        const remainingSeconds = seconds % 60;
        const display = `${String(minutes).padStart(2, '0')}:${String(remainingSeconds).padStart(2, '0')}`;
        document.getElementById('chronometer-display').textContent = display;
        document.getElementById('value').value = seconds; // Actualizar el campo oculto
    };

    const startTimer = () => {
        document.getElementById('start-timer').disabled = true;
        document.getElementById('stop-timer').disabled = false;
        document.getElementById('reset-timer').disabled = false;
        timerInterval = setInterval(() => {
            seconds++;
            updateChronometerDisplay();
        }, 1000);
    };

    const stopTimer = () => {
        clearInterval(timerInterval);
        document.getElementById('start-timer').disabled = false;
        document.getElementById('stop-timer').disabled = true;
    };

    const resetTimer = () => {
        stopTimer();
        seconds = 0;
        updateChronometerDisplay();
        document.getElementById('start-timer').disabled = false;
        document.getElementById('stop-timer').disabled = true;
        document.getElementById('reset-timer').disabled = true;
    };

    const setupTimerListeners = () => {
        document.getElementById('start-timer')?.addEventListener('click', startTimer);
        document.getElementById('stop-timer')?.addEventListener('click', stopTimer);
        document.getElementById('reset-timer')?.addEventListener('click', resetTimer);
    };

    if (exerciseTypeSelect) {
        // Al cargar la página, verificar si "Plancha" está seleccionado inicialmente
        if (exerciseTypeSelect.value === 'Plancha') {
            renderTimerInput();
        } else {
            renderNumberInput(document.getElementById('value')?.value); // Pasar el valor actual si existe
        }

        // Escuchar cambios en la selección de ejercicio
        exerciseTypeSelect.addEventListener('change', (event) => {
            const selectedExercise = event.target.value;
            if (selectedExercise === 'Plancha') {
                renderTimerInput();
                seconds = 0; // Reiniciar el cronómetro al seleccionar Plancha
                updateChronometerDisplay();
            } else {
                // Preservar el valor si se vuelve a un ejercicio numérico
                const currentValue = document.getElementById('value')?.value || '';
                renderNumberInput(currentValue);
                stopTimer(); // Detener el cronómetro si cambiamos de Plancha
                seconds = 0;
            }
        });
    }
});

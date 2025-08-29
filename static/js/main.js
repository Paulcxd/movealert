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
    let isRunning = false; // Nuevo: para saber si el cronómetro está corriendo

    const saveTimerState = () => {
        localStorage.setItem('plankTimerSeconds', seconds);
        localStorage.setItem('plankTimerIsRunning', isRunning);
        localStorage.setItem('plankSelectedExercise', exerciseTypeSelect.value); // Guardar el ejercicio seleccionado
    };

    const loadTimerState = () => {
        const storedSeconds = localStorage.getItem('plankTimerSeconds');
        const storedIsRunning = localStorage.getItem('plankTimerIsRunning');
        const storedExercise = localStorage.getItem('plankSelectedExercise');

        if (storedExercise === 'Plancha' && storedSeconds !== null) {
            seconds = parseInt(storedSeconds, 10);
            isRunning = (storedIsRunning === 'true'); // Convertir string a booleano

            // Renderizar el cronómetro si el ejercicio era Plancha
            if (exerciseTypeSelect.value === 'Plancha') {
                renderTimerInput();
                updateChronometerDisplay();
                if (isRunning) {
                    startTimer(); // Reiniciar el cronómetro si estaba corriendo
                } else {
                    // Si no estaba corriendo, simplemente actualizar el display y habilitar el botón de inicio
                    document.getElementById('start-timer').disabled = false;
                    document.getElementById('stop-timer').disabled = true;
                    document.getElementById('reset-timer').disabled = false;
                }
            }
        }
    };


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
        // Limpiar localStorage si no es Plancha
        localStorage.removeItem('plankTimerSeconds');
        localStorage.removeItem('plankTimerIsRunning');
        localStorage.removeItem('plankSelectedExercise');
    };

    const updateChronometerDisplay = () => {
        const minutes = Math.floor(seconds / 60);
        const remainingSeconds = seconds % 60;
        const display = `${String(minutes).padStart(2, '0')}:${String(remainingSeconds).padStart(2, '0')}`;
        document.getElementById('chronometer-display').textContent = display;
        document.getElementById('value').value = seconds; // Actualizar el campo oculto
        saveTimerState(); // Guardar el estado cada vez que se actualiza
    };

    const startTimer = () => {
        if (timerInterval) clearInterval(timerInterval); // Asegurarse de que no haya múltiples intervalos
        document.getElementById('start-timer').disabled = true;
        document.getElementById('stop-timer').disabled = false;
        document.getElementById('reset-timer').disabled = false;
        isRunning = true;
        updateChronometerDisplay(); // Actualizar inmediatamente al iniciar
        timerInterval = setInterval(() => {
            seconds++;
            updateChronometerDisplay();
        }, 1000);
        saveTimerState();
    };

    const stopTimer = () => {
        clearInterval(timerInterval);
        timerInterval = null; // Limpiar el intervalo
        document.getElementById('start-timer').disabled = false;
        document.getElementById('stop-timer').disabled = true;
        isRunning = false;
        saveTimerState();
    };

    const resetTimer = () => {
        stopTimer();
        seconds = 0;
        updateChronometerDisplay();
        document.getElementById('start-timer').disabled = false;
        document.getElementById('stop-timer').disabled = true;
        document.getElementById('reset-timer').disabled = true;
        // Limpiar localStorage al reiniciar
        localStorage.removeItem('plankTimerSeconds');
        localStorage.removeItem('plankTimerIsRunning');
        localStorage.removeItem('plankSelectedExercise');
    };

    const setupTimerListeners = () => {
        document.getElementById('start-timer')?.addEventListener('click', startTimer);
        document.getElementById('stop-timer')?.addEventListener('click', stopTimer);
        document.getElementById('reset-timer')?.addEventListener('click', resetTimer);
    };

    if (exerciseTypeSelect) {
        // Cargar estado al inicio
        loadTimerState();

        // Si después de cargar el estado, el ejercicio seleccionado es Plancha,
        // Y el cronómetro no estaba corriendo, asegurarse de que los botones estén bien.
        if (exerciseTypeSelect.value === 'Plancha' && !isRunning) {
             document.getElementById('start-timer').disabled = false;
             document.getElementById('stop-timer').disabled = true;
             document.getElementById('reset-timer').disabled = false;
             updateChronometerDisplay();
        }

        // Escuchar cambios en la selección de ejercicio
        exerciseTypeSelect.addEventListener('change', (event) => {
            const selectedExercise = event.target.value;
            if (selectedExercise === 'Plancha') {
                renderTimerInput();
                // Intentar cargar el estado anterior si el usuario vuelve a seleccionar Plancha
                const storedSeconds = localStorage.getItem('plankTimerSeconds');
                const storedIsRunning = localStorage.getItem('plankTimerIsRunning');
                if (storedSeconds !== null) {
                    seconds = parseInt(storedSeconds, 10);
                    isRunning = (storedIsRunning === 'true');
                } else {
                    seconds = 0; // Si no hay estado guardado, iniciar en 0
                    isRunning = false;
                }
                updateChronometerDisplay();
                if (isRunning) {
                    startTimer();
                } else {
                    document.getElementById('start-timer').disabled = false;
                    document.getElementById('stop-timer').disabled = true;
                    document.getElementById('reset-timer').disabled = (seconds === 0); // Deshabilitar reset si segundos es 0
                }
            } else {
                const currentValue = document.getElementById('value')?.value || '';
                renderNumberInput(currentValue);
                stopTimer(); // Detener el cronómetro si cambiamos de Plancha
                seconds = 0;
                isRunning = false;
            }
        });
    }
});

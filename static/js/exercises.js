document.addEventListener('DOMContentLoaded', () => {
    // --- Lógica del cronómetro para el registro de ejercicios ---
    const exerciseTypeSelect = document.getElementById('exercise_type');
    const valueInputContainer = document.getElementById('value-input-container');
    
    // Solo ejecutar si estamos en la página de registro de ejercicios
    if (!exerciseTypeSelect || !valueInputContainer) {
        return; // Salir si no estamos en la página correcta
    }

    let timerInterval;
    let seconds = 0;
    let isRunning = false;

    const saveTimerState = () => {
        localStorage.setItem('plankTimerSeconds', seconds);
        localStorage.setItem('plankTimerIsRunning', isRunning);
        localStorage.setItem('plankSelectedExercise', exerciseTypeSelect.value);
    };

    const loadTimerState = () => {
        const storedSeconds = localStorage.getItem('plankTimerSeconds');
        const storedIsRunning = localStorage.getItem('plankTimerIsRunning');
        const storedExercise = localStorage.getItem('plankSelectedExercise');

        if (storedExercise === 'Plancha' && storedSeconds !== null) {
            seconds = parseInt(storedSeconds, 10);
            isRunning = (storedIsRunning === 'true');

            if (exerciseTypeSelect.value === 'Plancha') {
                renderTimerInput();
                updateChronometerDisplay();
                if (isRunning) {
                    startTimer();
                } else {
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
        localStorage.removeItem('plankTimerSeconds');
        localStorage.removeItem('plankTimerIsRunning');
        localStorage.removeItem('plankSelectedExercise');
    };

    const updateChronometerDisplay = () => {
        const minutes = Math.floor(seconds / 60);
        const remainingSeconds = seconds % 60;
        const display = `${String(minutes).padStart(2, '0')}:${String(remainingSeconds).padStart(2, '0')}`;
        const displayElement = document.getElementById('chronometer-display');
        const valueInput = document.getElementById('value');
        
        if (displayElement) displayElement.textContent = display;
        if (valueInput) valueInput.value = seconds;
        saveTimerState();
    };

    const startTimer = () => {
        if (timerInterval) clearInterval(timerInterval);
        document.getElementById('start-timer').disabled = true;
        document.getElementById('stop-timer').disabled = false;
        document.getElementById('reset-timer').disabled = false;
        isRunning = true;
        updateChronometerDisplay();
        timerInterval = setInterval(() => {
            seconds++;
            updateChronometerDisplay();
        }, 1000);
        saveTimerState();
    };

    const stopTimer = () => {
        clearInterval(timerInterval);
        timerInterval = null;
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
        localStorage.removeItem('plankTimerSeconds');
        localStorage.removeItem('plankTimerIsRunning');
        localStorage.removeItem('plankSelectedExercise');
    };

    const setupTimerListeners = () => {
        const startBtn = document.getElementById('start-timer');
        const stopBtn = document.getElementById('stop-timer');
        const resetBtn = document.getElementById('reset-timer');

        if (startBtn) startBtn.addEventListener('click', startTimer);
        if (stopBtn) stopBtn.addEventListener('click', stopTimer);
        if (resetBtn) resetBtn.addEventListener('click', resetTimer);
    };

    // Inicializar
    loadTimerState();

    if (exerciseTypeSelect.value === 'Plancha' && !isRunning) {
        document.getElementById('start-timer').disabled = false;
        document.getElementById('stop-timer').disabled = true;
        document.getElementById('reset-timer').disabled = false;
        updateChronometerDisplay();
    }

    exerciseTypeSelect.addEventListener('change', (event) => {
        const selectedExercise = event.target.value;
        if (selectedExercise === 'Plancha') {
            renderTimerInput();
            const storedSeconds = localStorage.getItem('plankTimerSeconds');
            const storedIsRunning = localStorage.getItem('plankTimerIsRunning');
            if (storedSeconds !== null) {
                seconds = parseInt(storedSeconds, 10);
                isRunning = (storedIsRunning === 'true');
            } else {
                seconds = 0;
                isRunning = false;
            }
            updateChronometerDisplay();
            if (isRunning) {
                startTimer();
            } else {
                document.getElementById('start-timer').disabled = false;
                document.getElementById('stop-timer').disabled = true;
                document.getElementById('reset-timer').disabled = (seconds === 0);
            }
        } else {
            const currentValue = document.getElementById('value')?.value || '';
            renderNumberInput(currentValue);
            stopTimer();
            seconds = 0;
            isRunning = false;
        }
    });
});
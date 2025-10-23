// static/js/nutrition.js
// Maneja la interfaz de usuario para el tracker de nutrición
// Incluye funcionalidades para agregar, editar y eliminar comidas

class NutritionTracker {
    constructor() {
        this.initializeEventListeners();
        this.setDefaultTimes();
    }

    /**
     * Configura todos los event listeners del tracker
     */
    initializeEventListeners() {
        const mealForm = document.getElementById('mealForm');
        if (!mealForm) {
            console.error('No se encontró el formulario mealForm');
            return;
        }

        // Formulario principal para agregar comidas
        mealForm.addEventListener('submit', (e) => {
            e.preventDefault();
            this.handleAddMeal(e);
        });

        // Botón limpiar formulario
        document.getElementById('clearForm').addEventListener('click', () => this.clearForm());

        // Modal de edición
        document.getElementById('closeModal').addEventListener('click', () => this.closeModal());
        document.getElementById('cancelEdit').addEventListener('click', () => this.closeModal());
        document.getElementById('editMealForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.handleUpdateMeal(e);
        });

        // Cerrar modal al hacer clic fuera
        document.getElementById('editModal').addEventListener('click', (e) => {
            if (e.target.id === 'editModal') this.closeModal();
        });

        // Delegación de eventos para comidas existentes
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('edit-meal-btn')) {
                const mealElement = e.target.closest('.meal-item');
                this.openEditModal(mealElement);
            }

            if (e.target.classList.contains('delete-meal-btn')) {
                const mealElement = e.target.closest('.meal-item');
                const mealId = mealElement.dataset.mealId;
                this.deleteMeal(mealId, mealElement);
            }
        });
    }

    /**
     * Establece horas por defecto en el formulario (hora actual + 1 hora)
     */
    setDefaultTimes() {
        const now = new Date();
        const oneHourLater = new Date(now.getTime() + 60 * 60 * 1000);

        const formatForInput = (date) => {
            const year = date.getFullYear();
            const month = String(date.getMonth() + 1).padStart(2, '0');
            const day = String(date.getDate()).padStart(2, '0');
            const hours = String(date.getHours()).padStart(2, '0');
            const minutes = String(date.getMinutes()).padStart(2, '0');

            return `${year}-${month}-${day}T${hours}:${minutes}`;
        };

        const startInput = document.getElementById('start_eating');
        const endInput = document.getElementById('end_eating');

        if (startInput && endInput) {
            startInput.value = formatForInput(now);
            endInput.value = formatForInput(oneHourLater);
        }
    }

    /**
     * Maneja el envío del formulario para agregar nueva comida
     * @param {Event} e - Evento del formulario
     */
    async handleAddMeal(e) {
        const formData = new FormData(e.target);
        const data = {
            food_name: formData.get('food_name'),
            calories: formData.get('calories'),
            start_eating: formData.get('start_eating'),
            end_eating: formData.get('end_eating')
        };

        // Validación básica en frontend
        if (!data.food_name || !data.food_name.trim()) {
            this.showNotification('El nombre de la comida es requerido', 'error');
            return;
        }

        if (!data.calories || parseInt(data.calories) <= 0) {
            this.showNotification('Las calorías deben ser mayores a 0', 'error');
            return;
        }

        // Establecer valores por defecto si no hay fechas
        if (!data.start_eating) {
            const now = new Date();
            data.start_eating = now.toISOString().slice(0, 16);
        }

        if (!data.end_eating) {
            const oneHourLater = new Date(new Date(data.start_eating).getTime() + 60 * 60 * 1000);
            data.end_eating = oneHourLater.toISOString().slice(0, 16);
        }

        try {
            // Mostrar estado de carga en el botón
            const submitBtn = e.target.querySelector('button[type="submit"]');
            const originalText = submitBtn.innerHTML;
            submitBtn.innerHTML = '⏳ Guardando...';
            submitBtn.disabled = true;

            const response = await fetch('/nutrition/add_meal', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            });

            const result = await response.json();

            if (result.success) {
                this.showNotification('Comida agregada exitosamente', 'success');
                this.clearForm();
                this.addMealToDOM(result.meal);
                this.updateTodayCalories();
            } else {
                this.showNotification(result.message || 'Error al agregar la comida', 'error');
            }

        } catch (error) {
            console.error('Error al agregar comida:', error);
            this.showNotification('Error de conexión al agregar la comida', 'error');
        } finally {
            // Restaurar estado normal del botón
            const submitBtn = e.target.querySelector('button[type="submit"]');
            if (submitBtn) {
                submitBtn.innerHTML = '💾 Guardar Comida';
                submitBtn.disabled = false;
            }
        }
    }

    /**
     * Maneja la actualización de una comida existente
     * @param {Event} e - Evento del formulario de edición
     */
    async handleUpdateMeal(e) {
        const mealId = document.getElementById('edit_meal_id').value;

        const formData = new FormData(e.target);
        const data = {
            food_name: formData.get('food_name'),
            calories: formData.get('calories'),
            start_eating: formData.get('start_eating'),
            end_eating: formData.get('end_eating')
        };

        try {
            const response = await fetch(`/nutrition/update_meal/${mealId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            });

            const result = await response.json();

            if (result.success) {
                this.showNotification('Comida actualizada exitosamente', 'success');
                this.closeModal();
                this.updateMealInDOM(result.meal);
                this.updateTodayCalories();
            } else {
                this.showNotification(result.message, 'error');
            }
        } catch (error) {
            console.error('Error al actualizar comida:', error);
            this.showNotification('Error de conexión al actualizar la comida', 'error');
        }
    }

    /**
     * Elimina una comida después de confirmación
     * @param {number} mealId - ID de la comida a eliminar
     * @param {HTMLElement} mealElement - Elemento DOM de la comida
     */
    async deleteMeal(mealId, mealElement) {
        if (!confirm('¿Estás seguro de que quieres eliminar esta comida?')) {
            return;
        }

        try {
            const response = await fetch(`/nutrition/delete_meal/${mealId}`, {
                method: 'POST'
            });

            const result = await response.json();

            if (result.success) {
                this.showNotification('Comida eliminada exitosamente', 'success');
                mealElement.remove();
                this.updateTodayCalories();

                // Mostrar estado vacío si no quedan comidas
                const mealsContainer = document.getElementById('mealsContainer');
                if (mealsContainer && mealsContainer.children.length === 0) {
                    this.showEmptyState();
                }
            } else {
                this.showNotification(result.message, 'error');
            }
        } catch (error) {
            console.error('Error al eliminar comida:', error);
            this.showNotification('Error de conexión al eliminar la comida', 'error');
        }
    }

    /**
     * Abre el modal de edición con los datos de la comida
     * @param {HTMLElement} mealElement - Elemento DOM de la comida a editar
     */
    openEditModal(mealElement) {
        const mealId = mealElement.dataset.mealId;
        const foodName = mealElement.querySelector('h4').textContent;
        const caloriesText = mealElement.querySelector('.bg-orange-100').textContent;
        const calories = parseInt(caloriesText.replace(' Kcal', ''));

        // Obtener fechas del DOM
        const startElement = mealElement.querySelector('.start-time');
        const endElement = mealElement.querySelector('.end-time');
        let startEating = startElement ? startElement.textContent : '';
        let endEating = endElement ? endElement.textContent : '';

        // Convertir formato de visualización a formato input datetime-local
        const convertToInputFormat = (dateStr) => {
            if (dateStr === 'No especificado' || !dateStr) return '';
            return dateStr.replace(' ', 'T');
        };

        startEating = convertToInputFormat(startEating);
        endEating = convertToInputFormat(endEating);

        // Llenar el formulario de edición
        document.getElementById('edit_meal_id').value = mealId;
        document.getElementById('edit_food_name').value = foodName;
        document.getElementById('edit_calories').value = calories;
        document.getElementById('edit_start_eating').value = startEating;
        document.getElementById('edit_end_eating').value = endEating;

        // Mostrar modal
        document.getElementById('editModal').classList.remove('hidden');
    }

    /**
     * Cierra el modal de edición
     */
    closeModal() {
        document.getElementById('editModal').classList.add('hidden');
    }

    /**
     * Limpia el formulario principal y restablece horas por defecto
     */
    clearForm() {
        document.getElementById('mealForm').reset();
        this.setDefaultTimes();
    }

    /**
     * Agrega una nueva comida al DOM
     * @param {Object} meal - Objeto con los datos de la comida
     */
    addMealToDOM(meal) {
        const mealsContainer = document.getElementById('mealsContainer');
        const emptyState = document.getElementById('emptyState');

        // Remover estado vacío si existe
        if (emptyState) {
            emptyState.remove();
        }

        // Crear contenedor si no existe
        if (!mealsContainer) {
            const mealsDiv = document.querySelector('.p-4');
            mealsDiv.innerHTML = '<div class="space-y-3 max-h-96 overflow-y-auto" id="mealsContainer"></div>';
        }

        const mealElement = this.createMealElement(meal);
        const container = document.getElementById('mealsContainer');
        container.insertBefore(mealElement, container.firstChild);
    }

    /**
     * Actualiza una comida existente en el DOM
     * @param {Object} updatedMeal - Objeto con los datos actualizados de la comida
     */
    updateMealInDOM(updatedMeal) {
        const mealElement = document.querySelector(`[data-meal-id="${updatedMeal.id}"]`);
        if (mealElement) {
            const newMealElement = this.createMealElement(updatedMeal);
            mealElement.replaceWith(newMealElement);
        }
    }

    /**
     * Crea el elemento DOM para una comida
     * @param {Object} meal - Objeto con los datos de la comida
     * @returns {HTMLElement} Elemento DOM de la comida
     */
    createMealElement(meal) {
        const mealDiv = document.createElement('div');
        mealDiv.className = 'bg-gray-50 p-4 rounded-lg border border-gray-200 meal-item';
        mealDiv.dataset.mealId = meal.id;

        const formatDateTime = (datetimeStr) => {
            if (!datetimeStr) return 'No especificado';
            return datetimeStr.replace('T', ' ');
        };

        mealDiv.innerHTML = `
            <div class="flex justify-between items-start mb-2">
                <h4 class="font-semibold text-gray-800 text-lg">${meal.food_name}</h4>
                <span class="bg-orange-100 text-orange-800 text-sm px-2 py-1 rounded-full font-medium">
                    ${meal.calories} Kcal
                </span>
            </div>
            
            <div class="text-sm text-gray-600 space-y-1">
                <div class="flex justify-between">
                    <span>🕐 Inicio:</span>
                    <span class="start-time">${formatDateTime(meal.start_eating)}</span>
                </div>
                <div class="flex justify-between">
                    <span>🕒 Fin:</span>
                    <span class="end-time">${formatDateTime(meal.end_eating)}</span>
                </div>
                <div class="flex justify-between">
                    <span>📅 Registrado:</span>
                    <span>${meal.created_at}</span>
                </div>
            </div>
            
            <div class="flex space-x-2 mt-3 pt-3 border-t border-gray-200">
                <button class="edit-meal-btn flex-1 bg-blue-500 text-white py-1 px-3 rounded text-sm hover:bg-blue-600 transition-colors">
                    ✏️ Editar
                </button>
                <button class="delete-meal-btn flex-1 bg-red-500 text-white py-1 px-3 rounded text-sm hover:bg-red-600 transition-colors">
                    🗑️ Eliminar
                </button>
            </div>
        `;

        return mealDiv;
    }

    /**
     * Muestra el estado vacío cuando no hay comidas
     */
    showEmptyState() {
        const container = document.querySelector('.p-4');
        container.innerHTML = `
            <div class="text-center py-8 text-gray-500" id="emptyState">
                <div class="text-4xl mb-2">🍽️</div>
                <p class="text-lg font-medium">No hay comidas registradas</p>
                <p class="text-sm">¡Agrega tu primera comida usando el formulario!</p>
            </div>
        `;
    }

    /**
     * Actualiza las calorías del día (recarga la página)
     */
    async updateTodayCalories() {
        // Recargar la página después de un breve delay para mostrar la notificación
        setTimeout(() => {
            window.location.reload();
        }, 1500);
    }

    /**
     * Muestra una notificación temporal al usuario
     * @param {string} message - Mensaje a mostrar
     * @param {string} type - Tipo de notificación ('success' o 'error')
     */
    showNotification(message, type) {
        const notification = document.createElement('div');
        notification.className = `fixed top-4 right-4 p-4 rounded-lg shadow-lg z-50 ${
            type === 'success' ? 'bg-green-500 text-white' : 'bg-red-500 text-white'
        }`;
        notification.textContent = message;

        document.body.appendChild(notification);

        // Remover después de 3 segundos
        setTimeout(() => {
            if (notification.parentNode) {
                notification.remove();
            }
        }, 3000);
    }
}

// Inicializar cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    new NutritionTracker();
});
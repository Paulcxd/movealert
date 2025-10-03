// static/js/nutrition.js

class NutritionTracker {
    constructor() {
        this.initializeEventListeners();
        this.setDefaultTimes();
    }

    initializeEventListeners() {
        // Formulario principal
        document.getElementById('mealForm').addEventListener('submit', (e) => this.handleAddMeal(e));
        document.getElementById('clearForm').addEventListener('click', () => this.clearForm());
        
        // Modal de edición
        document.getElementById('closeModal').addEventListener('click', () => this.closeModal());
        document.getElementById('cancelEdit').addEventListener('click', () => this.closeModal());
        document.getElementById('editMealForm').addEventListener('submit', (e) => this.handleUpdateMeal(e));
        
        // Cerrar modal al hacer clic fuera
        document.getElementById('editModal').addEventListener('click', (e) => {
            if (e.target.id === 'editModal') this.closeModal();
        });
    }

    setDefaultTimes() {
        const now = new Date();
        const oneHourLater = new Date(now.getTime() + 60 * 60 * 1000);
        
        // Formatear para input datetime-local
        const formatForInput = (date) => {
            return date.toISOString().slice(0, 16);
        };
        
        // Establecer valores por defecto
        document.getElementById('start_eating').value = formatForInput(now);
        document.getElementById('end_eating').value = formatForInput(oneHourLater);
    }

    async handleAddMeal(e) {
        e.preventDefault();
        
        const formData = new FormData(e.target);
        const data = {
            food_name: formData.get('food_name'),
            calories: parseInt(formData.get('calories')),
            start_eating: formData.get('start_eating'),
            end_eating: formData.get('end_eating')
        };
        
        try {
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
                this.showNotification(result.message, 'error');
            }
        } catch (error) {
            this.showNotification('Error al agregar la comida', 'error');
            console.error('Error:', error);
        }
    }

    async handleUpdateMeal(e) {
        e.preventDefault();
        
        const mealId = document.getElementById('edit_meal_id').value;
        const formData = new FormData(e.target);
        const data = {
            food_name: formData.get('food_name'),
            calories: parseInt(formData.get('calories')),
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
            this.showNotification('Error al actualizar la comida', 'error');
            console.error('Error:', error);
        }
    }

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
                
                // Si no quedan comidas, mostrar mensaje vacío
                const mealsContainer = document.querySelector('.space-y-3');
                if (mealsContainer && mealsContainer.children.length === 0) {
                    this.showEmptyState();
                }
            } else {
                this.showNotification(result.message, 'error');
            }
        } catch (error) {
            this.showNotification('Error al eliminar la comida', 'error');
            console.error('Error:', error);
        }
    }

    openEditModal(mealElement) {
        const mealId = mealElement.dataset.mealId;
        const foodName = mealElement.querySelector('h4').textContent;
        const calories = parseInt(mealElement.querySelector('.bg-orange-100').textContent);
        
        // Obtener fechas del DOM (formateadas para el modal)
        const dateElements = mealElement.querySelectorAll('.text-sm span');
        const startEating = dateElements[0].textContent.replace(' ', 'T');
        const endEating = dateElements[1].textContent.replace(' ', 'T');
        
        // Llenar el formulario de edición
        document.getElementById('edit_meal_id').value = mealId;
        document.getElementById('edit_food_name').value = foodName;
        document.getElementById('edit_calories').value = calories;
        document.getElementById('edit_start_eating').value = startEating;
        document.getElementById('edit_end_eating').value = endEating;
        
        // Mostrar modal
        document.getElementById('editModal').classList.remove('hidden');
    }

    closeModal() {
        document.getElementById('editModal').classList.add('hidden');
    }

    clearForm() {
        document.getElementById('mealForm').reset();
        this.setDefaultTimes();
    }

    addMealToDOM(meal) {
        const mealsContainer = document.querySelector('.space-y-3');
        
        // Si está vacío, remover el estado vacío
        const emptyState = mealsContainer.querySelector('.text-center');
        if (emptyState) {
            emptyState.remove();
        }
        
        const mealElement = this.createMealElement(meal);
        mealsContainer.insertBefore(mealElement, mealsContainer.firstChild);
    }

    updateMealInDOM(updatedMeal) {
        const mealElement = document.querySelector(`[data-meal-id="${updatedMeal.id}"]`);
        if (mealElement) {
            const newMealElement = this.createMealElement(updatedMeal);
            mealElement.replaceWith(newMealElement);
        }
    }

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
                    <span>${formatDateTime(meal.start_eating)}</span>
                </div>
                <div class="flex justify-between">
                    <span>🕒 Fin:</span>
                    <span>${formatDateTime(meal.end_eating)}</span>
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
        
        // Agregar event listeners a los botones
        mealDiv.querySelector('.edit-meal-btn').addEventListener('click', () => this.openEditModal(mealDiv));
        mealDiv.querySelector('.delete-meal-btn').addEventListener('click', () => this.deleteMeal(meal.id, mealDiv));
        
        return mealDiv;
    }

    showEmptyState() {
        const mealsContainer = document.querySelector('.space-y-3');
        mealsContainer.innerHTML = `
            <div class="text-center py-8 text-gray-500">
                <div class="text-4xl mb-2">🍽️</div>
                <p class="text-lg font-medium">No hay comidas registradas</p>
                <p class="text-sm">¡Agrega tu primera comida usando el formulario!</p>
            </div>
        `;
    }

    async updateTodayCalories() {
        try {
            // Recargar la página para actualizar las calorías del día
            // En una implementación más avanzada, podrías hacer una llamada API específica
            window.location.reload();
        } catch (error) {
            console.error('Error updating calories:', error);
        }
    }

    showNotification(message, type) {
        // Crear notificación
        const notification = document.createElement('div');
        notification.className = `fixed top-4 right-4 p-4 rounded-lg shadow-lg z-50 ${
            type === 'success' ? 'bg-green-500 text-white' : 'bg-red-500 text-white'
        }`;
        notification.textContent = message;
        
        document.body.appendChild(notification);
        
        // Remover después de 3 segundos
        setTimeout(() => {
            notification.remove();
        }, 3000);
    }
}

// Inicializar cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    const tracker = new NutritionTracker();
    
    // Delegación de eventos para comidas existentes
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('edit-meal-btn')) {
            const mealElement = e.target.closest('.meal-item');
            tracker.openEditModal(mealElement);
        }
        
        if (e.target.classList.contains('delete-meal-btn')) {
            const mealElement = e.target.closest('.meal-item');
            const mealId = mealElement.dataset.mealId;
            tracker.deleteMeal(mealId, mealElement);
        }
    });
});
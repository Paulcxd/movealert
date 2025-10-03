// static/js/nutrition.js - VERSIÓN MEJORADA

class NutritionTracker {
    constructor() {
        console.log('🍽️ Inicializando NutritionTracker...');
        this.initializeEventListeners();
        this.setDefaultTimes();
    }

    initializeEventListeners() {
        console.log('🔗 Configurando event listeners...');
        
        // Formulario principal
        const mealForm = document.getElementById('mealForm');
        if (!mealForm) {
            console.error('❌ No se encontró el formulario mealForm');
            return;
        }
        
        mealForm.addEventListener('submit', (e) => {
            console.log('📝 Formulario enviado, previniendo envío tradicional...');
            e.preventDefault();
            this.handleAddMeal(e);
        });
        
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
        
        console.log('✅ Event listeners configurados');
    }

    setDefaultTimes() {
        console.log('🕐 Configurando horas por defecto...');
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
            console.log(`⏰ Hora inicio: ${startInput.value}`);
            console.log(`⏰ Hora fin: ${endInput.value}`);
        }
    }

    async handleAddMeal(e) {
        console.log('➕ Procesando nueva comida...');
        
        const formData = new FormData(e.target);
        const data = {
            food_name: formData.get('food_name'),
            calories: formData.get('calories'),
            start_eating: formData.get('start_eating'),
            end_eating: formData.get('end_eating')
        };
        
        console.log('📦 Datos del formulario:', data);
        
        // Validación básica en frontend
        if (!data.food_name || !data.food_name.trim()) {
            this.showNotification('El nombre de la comida es requerido', 'error');
            return;
        }
        
        if (!data.calories || parseInt(data.calories) <= 0) {
            this.showNotification('Las calorías deben ser mayores a 0', 'error');
            return;
        }
        
        // Si no hay fechas, usar valores por defecto
        if (!data.start_eating) {
            const now = new Date();
            data.start_eating = now.toISOString().slice(0, 16);
        }
        
        if (!data.end_eating) {
            const oneHourLater = new Date(new Date(data.start_eating).getTime() + 60 * 60 * 1000);
            data.end_eating = oneHourLater.toISOString().slice(0, 16);
        }
        
        console.log('📦 Datos finales a enviar:', data);
        
        try {
            console.log('📡 Enviando solicitud POST a /nutrition/add_meal...');
            
            // Mostrar loading en el botón
            const submitBtn = e.target.querySelector('.submit-button');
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
            
            console.log('📨 Respuesta recibida, status:', response.status);
            const result = await response.json();
            console.log('📊 Resultado:', result);
            
            if (result.success) {
                this.showNotification('Comida agregada exitosamente', 'success');
                this.clearForm();
                this.addMealToDOM(result.meal);
                this.updateTodayCalories();
            } else {
                this.showNotification(result.message || 'Error desconocido', 'error');
            }
            
        } catch (error) {
            console.error('❌ Error en handleAddMeal:', error);
            this.showNotification('Error de conexión al agregar la comida', 'error');
        } finally {
            // Restaurar botón
            const submitBtn = e.target.querySelector('.submit-button');
            if (submitBtn) {
                submitBtn.innerHTML = '💾 Guardar Comida';
                submitBtn.disabled = false;
            }
        }
    }

    async handleUpdateMeal(e) {
        const mealId = document.getElementById('edit_meal_id').value;
        console.log(`✏️ Actualizando comida ID: ${mealId}`);
        
        const formData = new FormData(e.target);
        const data = {
            food_name: formData.get('food_name'),
            calories: formData.get('calories'),
            start_eating: formData.get('start_eating'),
            end_eating: formData.get('end_eating')
        };
        
        console.log('📦 Datos de actualización:', data);
        
        try {
            const response = await fetch(`/nutrition/update_meal/${mealId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            });
            
            const result = await response.json();
            console.log('📊 Resultado de actualización:', result);
            
            if (result.success) {
                this.showNotification('Comida actualizada exitosamente', 'success');
                this.closeModal();
                this.updateMealInDOM(result.meal);
                this.updateTodayCalories();
            } else {
                this.showNotification(result.message, 'error');
            }
        } catch (error) {
            console.error('❌ Error en handleUpdateMeal:', error);
            this.showNotification('Error de conexión al actualizar la comida', 'error');
        }
    }

    async deleteMeal(mealId, mealElement) {
        console.log(`🗑️ Solicitando eliminar comida ID: ${mealId}`);
        
        if (!confirm('¿Estás seguro de que quieres eliminar esta comida?')) {
            console.log('❌ Eliminación cancelada por el usuario');
            return;
        }
        
        try {
            const response = await fetch(`/nutrition/delete_meal/${mealId}`, {
                method: 'POST'
            });
            
            const result = await response.json();
            console.log('📊 Resultado de eliminación:', result);
            
            if (result.success) {
                this.showNotification('Comida eliminada exitosamente', 'success');
                mealElement.remove();
                this.updateTodayCalories();
                
                // Si no quedan comidas, mostrar mensaje vacío
                const mealsContainer = document.getElementById('mealsContainer');
                if (mealsContainer && mealsContainer.children.length === 0) {
                    this.showEmptyState();
                }
            } else {
                this.showNotification(result.message, 'error');
            }
        } catch (error) {
            console.error('❌ Error en deleteMeal:', error);
            this.showNotification('Error de conexión al eliminar la comida', 'error');
        }
    }

    openEditModal(mealElement) {
        const mealId = mealElement.dataset.mealId;
        const foodName = mealElement.querySelector('h4').textContent;
        const caloriesText = mealElement.querySelector('.bg-orange-100').textContent;
        const calories = parseInt(caloriesText.replace(' Kcal', ''));
        
        console.log(`📝 Abriendo modal para editar comida ID: ${mealId}`);
        
        // Obtener fechas del DOM
        const startElement = mealElement.querySelector('.start-time');
        const endElement = mealElement.querySelector('.end-time');
        let startEating = startElement ? startElement.textContent : '';
        let endEating = endElement ? endElement.textContent : '';
        
        // Convertir formato de visualización a formato input datetime-local
        const convertToInputFormat = (dateStr) => {
            if (dateStr === 'No especificado' || !dateStr) return '';
            
            // Formato: "2025-10-02 19:00" -> "2025-10-02T19:00"
            return dateStr.replace(' ', 'T');
        };
        
        startEating = convertToInputFormat(startEating);
        endEating = convertToInputFormat(endEating);
        
        console.log(`🍽️ Datos de la comida: ${foodName}, ${calories}Kcal, ${startEating} -> ${endEating}`);
        
        // Llenar el formulario de edición
        document.getElementById('edit_meal_id').value = mealId;
        document.getElementById('edit_food_name').value = foodName;
        document.getElementById('edit_calories').value = calories;
        document.getElementById('edit_start_eating').value = startEating;
        document.getElementById('edit_end_eating').value = endEating;
        
        // Mostrar modal
        document.getElementById('editModal').classList.remove('hidden');
        console.log('✅ Modal de edición abierto');
    }

    closeModal() {
        console.log('❌ Cerrando modal de edición');
        document.getElementById('editModal').classList.add('hidden');
    }

    clearForm() {
        console.log('🗑️ Limpiando formulario');
        document.getElementById('mealForm').reset();
        this.setDefaultTimes();
    }

    addMealToDOM(meal) {
        console.log('📝 Agregando comida al DOM:', meal);
        const mealsContainer = document.getElementById('mealsContainer');
        const emptyState = document.getElementById('emptyState');
        
        // Si está vacío, remover el estado vacío
        if (emptyState) {
            console.log('🔄 Removiendo estado vacío');
            emptyState.remove();
            
            // Crear contenedor si no existe
            if (!mealsContainer) {
                const mealsDiv = document.querySelector('.p-4');
                mealsDiv.innerHTML = '<div class="space-y-3 max-h-96 overflow-y-auto" id="mealsContainer"></div>';
            }
        }
        
        const mealElement = this.createMealElement(meal);
        const container = document.getElementById('mealsContainer');
        container.insertBefore(mealElement, container.firstChild);
        console.log('✅ Comida agregada al DOM');
    }

    updateMealInDOM(updatedMeal) {
        console.log('🔄 Actualizando comida en DOM:', updatedMeal);
        const mealElement = document.querySelector(`[data-meal-id="${updatedMeal.id}"]`);
        if (mealElement) {
            const newMealElement = this.createMealElement(updatedMeal);
            mealElement.replaceWith(newMealElement);
            console.log('✅ Comida actualizada en DOM');
        } else {
            console.log('⚠️ Comida no encontrada en DOM para actualizar');
        }
    }

    createMealElement(meal) {
        console.log('🔨 Creando elemento DOM para comida:', meal);
        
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
        
        // Agregar event listeners a los botones
        mealDiv.querySelector('.edit-meal-btn').addEventListener('click', () => this.openEditModal(mealDiv));
        mealDiv.querySelector('.delete-meal-btn').addEventListener('click', () => this.deleteMeal(meal.id, mealDiv));
        
        return mealDiv;
    }

    showEmptyState() {
        console.log('📭 Mostrando estado vacío');
        const container = document.querySelector('.p-4');
        container.innerHTML = `
            <div class="text-center py-8 text-gray-500" id="emptyState">
                <div class="text-4xl mb-2">🍽️</div>
                <p class="text-lg font-medium">No hay comidas registradas</p>
                <p class="text-sm">¡Agrega tu primera comida usando el formulario!</p>
            </div>
        `;
    }

    async updateTodayCalories() {
        console.log('🔥 Actualizando calorías del día...');
        try {
            // Recargar la página para actualizar las calorías del día
            setTimeout(() => {
                window.location.reload();
            }, 1500);
        } catch (error) {
            console.error('❌ Error actualizando calorías:', error);
        }
    }

    showNotification(message, type) {
        console.log(`📢 Notificación [${type}]: ${message}`);
        
        // Crear notificación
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
    console.log('🚀 DOM cargado, inicializando NutritionTracker...');
    const tracker = new NutritionTracker();
    
    // Delegación de eventos para comidas existentes
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('edit-meal-btn')) {
            console.log('✏️ Botón editar clickeado');
            const mealElement = e.target.closest('.meal-item');
            tracker.openEditModal(mealElement);
        }
        
        if (e.target.classList.contains('delete-meal-btn')) {
            console.log('🗑️ Botón eliminar clickeado');
            const mealElement = e.target.closest('.meal-item');
            const mealId = mealElement.dataset.mealId;
            tracker.deleteMeal(mealId, mealElement);
        }
    });
    
    console.log('✅ NutritionTracker inicializado correctamente');
});
// static/js/stats.js

function initializeCharts(chartData, exerciseDistribution) {
    initializeDailyChart(chartData);
    initializeDistributionChart(exerciseDistribution);
    setupChartToggles();
}

function initializeDailyChart(chartData) {
    console.log('📊 Datos recibidos para gráfico:', chartData); 
    const dailyChartCtx = document.getElementById('dailyChart');
    if (!dailyChartCtx || !chartData.labels || chartData.labels.length === 0) {
        console.log('No hay datos para el gráfico diario');
        showNoDataMessage(dailyChartCtx, 'No hay datos de calorías para los últimos 30 días');
        return;
    }

    try {
        // Verificar si hay datos válidos
        const hasValidData = chartData.caloriesConsumed.some(val => val > 0) || 
                           chartData.exercise.some(val => val > 0) ||
                           chartData.bmr.some(val => val > 0);

        if (!hasValidData) {
            showNoDataMessage(dailyChartCtx, 'No hay datos de calorías para los últimos 30 días');
            return;
        }

        window.dailyChart = new Chart(dailyChartCtx, {
            type: 'bar',
            data: {
                labels: chartData.labels,
                datasets: [
                    {
                        label: 'Calorías Consumidas',
                        data: chartData.caloriesConsumed,
                        backgroundColor: 'rgba(59, 130, 246, 0.8)',
                        borderColor: '#3b82f6',
                        borderWidth: 1,
                        borderRadius: 4,
                        borderSkipped: false,
                    },
                    {
                        label: 'BMR Diario',
                        data: chartData.bmr,
                        backgroundColor: 'rgba(139, 92, 246, 0.8)',
                        borderColor: '#8b5cf6',
                        borderWidth: 1,
                        borderRadius: 4,
                        borderSkipped: false,
                    },
                    {
                        label: 'Calorías Ejercicio',
                        data: chartData.exercise,
                        backgroundColor: 'rgba(16, 185, 129, 0.8)',
                        borderColor: '#10b981',
                        borderWidth: 1,
                        borderRadius: 4,
                        borderSkipped: false,
                    },
                    {
                        label: 'Calorías Netas',
                        data: chartData.netCalories,
                        type: 'line',
                        borderColor: '#ef4444',
                        backgroundColor: 'rgba(239, 68, 68, 0.1)',
                        borderWidth: 3,
                        pointRadius: 4,
                        pointBackgroundColor: '#ef4444',
                        pointBorderColor: '#ffffff',
                        pointBorderWidth: 2,
                        pointHoverRadius: 6,
                        fill: true,
                        tension: 0.4,
                        order: 0 // Dibujar la línea encima de las barras
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top',
                        labels: {
                            usePointStyle: true,
                            pointStyle: 'circle',
                            padding: 20,
                            font: {
                                size: 12
                            }
                        }
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false,
                        backgroundColor: 'rgba(255, 255, 255, 0.95)',
                        titleColor: '#1f2937',
                        bodyColor: '#374151',
                        borderColor: '#e5e7eb',
                        borderWidth: 1,
                        padding: 12,
                        boxPadding: 6,
                        callbacks: {
                            label: function(context) {
                                let label = context.dataset.label || '';
                                if (label) {
                                    label += ': ';
                                }
                                label += context.parsed.y.toLocaleString('es-ES') + ' Kcal';
                                return label;
                            },
                            afterBody: function(context) {
                                if (context[0].datasetIndex === 3) { // Calorías netas
                                    const netCalories = context[0].parsed.y;
                                    if (netCalories > 0) {
                                        return ['🔺 Superávit calórico'];
                                    } else if (netCalories < 0) {
                                        return ['🔻 Déficit calórico'];
                                    } else {
                                        return ['⚖️ Balance equilibrado'];
                                    }
                                }
                                return [];
                            }
                        }
                    }
                },
                interaction: {
                    mode: 'nearest',
                    axis: 'x',
                    intersect: false
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Calorías (Kcal)',
                            font: {
                                size: 12,
                                weight: 'bold'
                            }
                        },
                        grid: {
                            color: 'rgba(0, 0, 0, 0.1)'
                        },
                        ticks: {
                            callback: function(value) {
                                return value.toLocaleString('es-ES') + ' Kcal';
                            }
                        },
                        stacked: false
                    },
                    x: {
                        grid: {
                            display: false
                        },
                        ticks: {
                            maxRotation: 45,
                            minRotation: 45
                        }
                    }
                },
                animation: {
                    duration: 1000,
                    easing: 'easeOutQuart'
                }
            }
        });
    } catch (error) {
        console.error('Error inicializando el gráfico diario:', error);
        showNoDataMessage(dailyChartCtx, 'Error al cargar el gráfico de calorías');
    }
}

function initializeDistributionChart(exerciseDistribution) {
    const distributionChartCtx = document.getElementById('exerciseDistributionChart');
    if (!distributionChartCtx || !exerciseDistribution || Object.keys(exerciseDistribution).length === 0) {
        console.log('No hay datos para el gráfico de distribución');
        return;
    }

    try {
        const exerciseLabels = Object.keys(exerciseDistribution);
        const exerciseData = Object.values(exerciseDistribution);

        // Filtrar ejercicios con valor 0 y ordenar por valor descendente
        const validData = exerciseLabels.reduce((acc, label, index) => {
            if (exerciseData[index] > 0) {
                acc.labels.push(label);
                acc.data.push(exerciseData[index]);
            }
            return acc;
        }, { labels: [], data: [] });

        // Ordenar por valor descendente
        const combined = validData.labels.map((label, index) => ({
            label,
            value: validData.data[index]
        })).sort((a, b) => b.value - a.value);

        validData.labels = combined.map(item => item.label);
        validData.data = combined.map(item => item.value);

        if (validData.labels.length === 0) {
            showNoDataMessage(distributionChartCtx, 'No hay datos de distribución de ejercicios');
            return;
        }

        // Colores para los segmentos del gráfico
        const backgroundColors = [
            '#4f46e5', '#10b981', '#ef4444', '#f59e0b', '#8b5cf6',
            '#06b6d4', '#84cc16', '#f97316', '#ec4899', '#14b8a6',
            '#f43f5e', '#eab308', '#6366f1', '#22c55e', '#f59e0b'
        ];

        window.distributionChart = new Chart(distributionChartCtx, {
            type: 'doughnut',
            data: {
                labels: validData.labels,
                datasets: [{
                    data: validData.data,
                    backgroundColor: backgroundColors.slice(0, validData.labels.length),
                    borderWidth: 3,
                    borderColor: '#ffffff',
                    hoverBorderWidth: 4,
                    hoverOffset: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'right',
                        labels: {
                            padding: 15,
                            usePointStyle: true,
                            pointStyle: 'rectRounded',
                            pointStyleWidth: 12,
                            font: {
                                size: 11,
                                family: "'Inter', sans-serif"
                            },
                            color: '#374151',
                            generateLabels: function(chart) {
                                const data = chart.data;
                                if (data.labels.length && data.datasets.length) {
                                    return data.labels.map((label, i) => {
                                        const value = data.datasets[0].data[i];
                                        const total = data.datasets[0].data.reduce((a, b) => a + b, 0);
                                        const percentage = ((value / total) * 100).toFixed(1);
                                        
                                        return {
                                            text: `${label}: ${value.toLocaleString('es-ES')} (${percentage}%)`,
                                            fillStyle: data.datasets[0].backgroundColor[i],
                                            strokeStyle: data.datasets[0].borderColor,
                                            lineWidth: data.datasets[0].borderWidth,
                                            hidden: false,
                                            index: i
                                        };
                                    });
                                }
                                return [];
                            }
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const label = context.label || '';
                                const value = context.parsed;
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = ((value / total) * 100).toFixed(1);
                                return `${label}: ${value.toLocaleString('es-ES')} (${percentage}%)`;
                            }
                        }
                    }
                },
                cutout: '60%',
                animation: {
                    animateScale: true,
                    animateRotate: true,
                    duration: 1000,
                    easing: 'easeOutQuart'
                }
            }
        });

        // Agregar texto en el centro del doughnut
        const totalExercises = validData.data.reduce((a, b) => a + b, 0);
        addDoughnutCenterText(distributionChartCtx, totalExercises);

    } catch (error) {
        console.error('Error inicializando el gráfico de distribución:', error);
        showNoDataMessage(distributionChartCtx, 'Error al cargar el gráfico de distribución');
    }
}

function addDoughnutCenterText(canvas, total) {
    const ctx = canvas.getContext('2d');
    const centerX = canvas.width / 2;
    const centerY = canvas.height / 2;

    // Limpiar el centro
    ctx.clearRect(centerX - 50, centerY - 30, 100, 60);

    // Dibujar texto en el centro
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    
    // Texto principal
    ctx.font = 'bold 16px Inter, sans-serif';
    ctx.fillStyle = '#1f2937';
    ctx.fillText('Total', centerX, centerY - 10);
    
    // Número
    ctx.font = 'bold 20px Inter, sans-serif';
    ctx.fillStyle = '#4f46e5';
    ctx.fillText(total.toLocaleString('es-ES'), centerX, centerY + 10);
}

function showNoDataMessage(canvasElement, message) {
    if (!canvasElement || !canvasElement.parentElement) return;
    
    canvasElement.parentElement.innerHTML = `
        <div class="text-center py-12 text-gray-500">
            <div class="text-6xl mb-4">📊</div>
            <p class="text-lg font-medium text-gray-600 mb-2">${message}</p>
            <p class="text-sm text-gray-500">Registra algunos ejercicios para ver las estadísticas</p>
        </div>
    `;
}

// Función para manejar el cambio entre gráficos
function setupChartToggles() {
    const toggles = document.querySelectorAll('.chart-toggle');

    toggles.forEach(toggle => {
        toggle.addEventListener('click', function () {
            toggles.forEach(t => {
                t.classList.remove('active', 'bg-indigo-100', 'text-indigo-800', 'border-indigo-500');
                t.classList.add('bg-gray-100', 'text-gray-600', 'border-transparent');
            });

            this.classList.add('active', 'bg-indigo-100', 'text-indigo-800', 'border-indigo-500');
            this.classList.remove('bg-gray-100', 'text-gray-600', 'border-transparent');
        });
    });
}

// Función para formatear números grandes
function formatNumber(num) {
    if (num >= 1000000) {
        return (num / 1000000).toFixed(1) + 'M';
    } else if (num >= 1000) {
        return (num / 1000).toFixed(1) + 'K';
    }
    return num.toLocaleString('es-ES');
}

// Función para animar contadores
function animateCounter(element, targetValue, duration = 2000) {
    const startValue = 0;
    const increment = targetValue / (duration / 16);
    let currentValue = startValue;
    let startTime = null;

    function animate(timestamp) {
        if (!startTime) startTime = timestamp;
        const progress = timestamp - startTime;
        
        currentValue = Math.min(targetValue, (progress / duration) * targetValue);
        
        element.textContent = formatNumber(Math.floor(currentValue));
        
        if (progress < duration) {
            requestAnimationFrame(animate);
        } else {
            element.textContent = formatNumber(targetValue);
        }
    }
    
    requestAnimationFrame(animate);
}

// Inicializar animaciones cuando la página carga
function initializeAnimations() {
    const counterElements = document.querySelectorAll('.counter-animate');
    counterElements.forEach(element => {
        const targetValue = parseInt(element.getAttribute('data-target'));
        if (!isNaN(targetValue)) {
            animateCounter(element, targetValue);
        }
    });
}

// Función para redimensionar gráficos cuando cambia el tamaño de la ventana
function setupChartResize() {
    let resizeTimeout;
    window.addEventListener('resize', function() {
        clearTimeout(resizeTimeout);
        resizeTimeout = setTimeout(function() {
            try {
                if (window.dailyChart && typeof window.dailyChart.resize === 'function') {
                    window.dailyChart.resize();
                }
                if (window.distributionChart && typeof window.distributionChart.resize === 'function') {
                    window.distributionChart.resize();
                }
            } catch (error) {
                console.log('Chart resize error:', error);
            }
        }, 250);
    });
}

// Función para exportar datos (futura funcionalidad)
function setupDataExport() {
    const exportBtn = document.getElementById('exportDataBtn');
    if (exportBtn) {
        exportBtn.addEventListener('click', function() {
            // Implementar exportación de datos
            console.log('Exportar datos functionality');
        });
    }
}

// Inicializar todas las funcionalidades cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    initializeAnimations();
    setupChartResize();
    setupDataExport();
    
    // Agregar estilos para mejoras visuales
    const style = document.createElement('style');
    style.textContent = `
        .chart-container {
            position: relative;
            height: 400px;
            width: 100%;
        }
        .no-data-message {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            height: 100%;
            color: #6b7280;
        }
        @media (max-width: 768px) {
            .chart-container {
                height: 300px;
            }
        }
    `;
    document.head.appendChild(style);
});

// Manejar errores globales de Chart.js
window.addEventListener('error', function(e) {
    if (e.error && e.error.name === 'ChartError') {
        console.error('Error en Chart.js:', e.error);
        const chartContainers = document.querySelectorAll('.chart-container');
        chartContainers.forEach(container => {
            if (!container.querySelector('.no-data-message')) {
                container.innerHTML = `
                    <div class="no-data-message">
                        <div class="text-4xl mb-2">⚠️</div>
                        <p class="text-sm">Error al cargar el gráfico</p>
                    </div>
                `;
            }
        });
    }
});

// Variables globales para el estado
let currentPeriod = 'day';
let currentPage = 1;
let totalPages = 1;

async function changeBalancePeriod(periodType, page = 1) {
    currentPeriod = periodType;
    currentPage = page;
    
    console.log(`Cambiando a período: ${periodType}, página: ${page}`);
    
    // Actualizar botones activos
    document.querySelectorAll('.period-btn').forEach(btn => {
        btn.classList.remove('active', 'bg-blue-100', 'text-blue-800', 'border-blue-500');
        btn.classList.add('bg-gray-100', 'text-gray-600', 'border-transparent');
    });
    
    const activeBtn = document.querySelector(`.period-btn[data-period="${periodType}"]`);
    if (activeBtn) {
        activeBtn.classList.add('active', 'bg-blue-100', 'text-blue-800', 'border-blue-500');
        activeBtn.classList.remove('bg-gray-100', 'text-gray-600', 'border-transparent');
    }
    
    // Cargar datos del período seleccionado
    await loadBalanceData(periodType, page);
}

async function loadBalanceData(periodType, page = 1) {
    const tableBody = document.getElementById('balanceTableBody');
    const paginationControls = document.getElementById('paginationControls');
    
    if (!tableBody) {
        console.error('No se encontró el elemento balanceTableBody');
        return;
    }
    
    // Mostrar loading
    tableBody.innerHTML = `
        <tr>
            <td colspan="6" class="py-8 text-center">
                <div class="flex items-center justify-center">
                    <div class="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"></div>
                    <span class="ml-2 text-gray-600">Cargando datos...</span>
                </div>
            </td>
        </tr>
    `;
    
    try {
        // CORREGIR: Agregar /stats/ a la ruta del API
        const response = await fetch(`/stats/api/balance/${periodType}?page=${page}`);
        
        if (!response.ok) {
            throw new Error(`Error HTTP: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.data && data.data.length > 0) {
            // Actualizar estado de paginación
            currentPage = data.current_page;
            totalPages = data.total_pages;
            
            // Renderizar tabla
            tableBody.innerHTML = data.data.map(balance => `
                <tr class="hover:bg-gray-50 transition-colors">
                    <td class="py-3 px-4 text-sm font-medium text-gray-900">
                        ${balance.period}
                    </td>
                    <td class="py-3 px-4 text-sm text-blue-600 font-semibold">
                        ${Math.round(balance.calories_consumed)} kcal
                    </td>
                    <td class="py-3 px-4 text-sm text-purple-600">
                        ${Math.round(balance.bmr_daily)} kcal
                    </td>
                    <td class="py-3 px-4 text-sm text-green-600">
                        ${balance.calories_exercise.toFixed(1)} kcal
                    </td>
                    <td class="py-3 px-4 text-sm text-orange-600 font-semibold">
                        ${balance.total_calories_out.toFixed(1)} kcal
                    </td>
                    <td class="py-3 px-4 text-sm font-bold ${balance.net_calories > 0 ? 'text-red-600' : 'text-green-600'}">
                        ${balance.net_calories.toFixed(1)} kcal
                        ${balance.net_calories > 0 ? 
                            '<span class="text-xs text-red-500">(Superávit)</span>' : 
                            '<span class="text-xs text-green-500">(Déficit)</span>'}
                    </td>
                </tr>
            `).join('');
            
        } else {
            tableBody.innerHTML = `
                <tr>
                    <td colspan="6" class="py-8 text-center text-gray-500">
                        <div class="text-4xl mb-2">📊</div>
                        <p>No hay datos disponibles para este período</p>
                    </td>
                </tr>
            `;
            if (paginationControls) {
                paginationControls.classList.add('hidden');
            }
        }
        
        // Actualizar controles de paginación
        updatePaginationControls();
        
    } catch (error) {
        console.error('Error loading balance data:', error);
        tableBody.innerHTML = `
            <tr>
                <td colspan="6" class="py-8 text-center text-red-500">
                    <div class="text-4xl mb-2">⚠️</div>
                    <p>Error al cargar los datos</p>
                    <p class="text-sm mt-2">${error.message}</p>
                </td>
            </tr>
        `;
    }
}

async function calculateWeightChange() {
    const startDate = document.getElementById('startDate').value;
    const endDate = document.getElementById('endDate').value;
    const resultDiv = document.getElementById('weightChangeResult');
    
    if (!startDate || !endDate) {
        showNotification('Por favor selecciona ambas fechas', 'error');
        return;
    }
    
    if (new Date(startDate) > new Date(endDate)) {
        showNotification('La fecha inicial debe ser anterior a la fecha final', 'error');
        return;
    }
    
    // Mostrar loading
    resultDiv.innerHTML = `
        <div class="flex items-center justify-center">
            <div class="animate-spin rounded-full h-6 w-6 border-b-2 border-purple-600"></div>
            <span class="ml-2 text-gray-600">Calculando...</span>
        </div>
    `;
    resultDiv.classList.remove('hidden');
    
    try {
        // CORREGIR: Agregar /stats/ a la ruta del API
        const response = await fetch(`/stats/api/weight-change?start_date=${startDate}&end_date=${endDate}`);
        
        if (!response.ok) {
            throw new Error(`Error HTTP: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.error) {
            resultDiv.innerHTML = `
                <div class="text-center text-red-500">
                    <p>${data.error}</p>
                </div>
            `;
            return;
        }
        
        resultDiv.innerHTML = `
            <div class="text-center">
                <h4 class="font-semibold text-gray-800 mb-2">Resultado del Período</h4>
                <p class="text-sm text-gray-600 mb-2">${data.start_date} - ${data.end_date}</p>
                <div class="grid grid-cols-2 gap-4 mt-3">
                    <div class="text-center p-3 bg-gray-50 rounded-lg">
                        <p class="text-xl font-bold ${data.total_net_calories > 0 ? 'text-red-600' : 'text-green-600'}">
                            ${data.total_net_calories > 0 ? '+' : ''}${data.total_net_calories.toFixed(0)}
                        </p>
                        <p class="text-xs text-gray-600">Calorías Netas</p>
                    </div>
                    <div class="text-center p-3 bg-gray-50 rounded-lg">
                        <p class="text-xl font-bold ${data.kg_fat > 0 ? 'text-red-600' : 'text-green-600'}">
                            ${data.kg_fat > 0 ? '+' : ''}${data.kg_fat.toFixed(2)}
                        </p>
                        <p class="text-xs text-gray-600">Kg de Grasa</p>
                    </div>
                </div>
                <p class="text-xs text-gray-500 mt-2">
                    ${data.kg_fat > 0 ? '🔺 Aumento de peso estimado' : '🔻 Pérdida de peso estimada'}
                </p>
            </div>
        `;
        
    } catch (error) {
        console.error('Error calculating weight change:', error);
        resultDiv.innerHTML = `
            <div class="text-center text-red-500">
                <p>Error al calcular el cambio de peso</p>
                <p class="text-sm mt-2">${error.message}</p>
            </div>
        `;
    }
}

function updatePaginationControls() {
    const prevBtn = document.querySelector('.pagination-btn.prev');
    const nextBtn = document.querySelector('.pagination-btn.next');
    const pageInfo = document.getElementById('pageInfo');
    
    if (!prevBtn || !nextBtn || !pageInfo) {
        console.warn('Elementos de paginación no encontrados');
        return;
    }
    
    pageInfo.textContent = `Página ${currentPage} de ${totalPages}`;
    
    // Habilitar/deshabilitar botones
    prevBtn.disabled = currentPage <= 1;
    nextBtn.disabled = currentPage >= totalPages;
    
    // Estilos para botones deshabilitados
    if (prevBtn.disabled) {
        prevBtn.classList.add('opacity-50', 'cursor-not-allowed');
    } else {
        prevBtn.classList.remove('opacity-50', 'cursor-not-allowed');
    }
    
    if (nextBtn.disabled) {
        nextBtn.classList.add('opacity-50', 'cursor-not-allowed');
    } else {
        nextBtn.classList.remove('opacity-50', 'cursor-not-allowed');
    }
    
    // Mostrar/ocultar controles si hay más de una página
    const paginationControls = document.getElementById('paginationControls');
    if (paginationControls) {
        if (totalPages > 1) {
            paginationControls.classList.remove('hidden');
        } else {
            paginationControls.classList.add('hidden');
        }
    }
}

function changePage(direction) {
    const newPage = currentPage + direction;
    if (newPage >= 1 && newPage <= totalPages) {
        changeBalancePeriod(currentPeriod, newPage);
    }
}

// Resto de las funciones permanecen igual...
function showNotification(message, type = 'info') {
    // Crear notificación temporal
    const notification = document.createElement('div');
    notification.className = `fixed top-4 right-4 p-4 rounded-lg shadow-lg z-50 ${
        type === 'error' ? 'bg-red-500 text-white' : 
        type === 'success' ? 'bg-green-500 text-white' : 
        'bg-blue-500 text-white'
    }`;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 3000);
}

// Agregar estilos CSS para los nuevos elementos
function addBalanceStyles() {
    const style = document.createElement('style');
    style.textContent = `
        .period-btn {
            padding: 8px 16px;
            border: 2px solid transparent;
            border-radius: 8px;
            font-weight: 500;
            transition: all 0.3s ease;
            cursor: pointer;
        }
        .period-btn:hover {
            transform: translateY(-1px);
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        }
        .pagination-btn {
            padding: 6px 12px;
            border: 1px solid #d1d5db;
            border-radius: 6px;
            background: white;
            color: #374151;
            cursor: pointer;
            transition: all 0.2s ease;
        }
        .pagination-btn:hover:not(:disabled) {
            background: #f3f4f6;
            border-color: #9ca3af;
        }
        .pagination-btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        #balanceTable {
            border-radius: 8px;
            overflow: hidden;
        }
        #balanceTable th {
            background: #f8fafc;
        }
        #balanceTable tbody tr {
            transition: background-color 0.2s ease;
        }
    `;
    document.head.appendChild(style);
}

// Función temporal para debuguear las rutas
async function testRoutes() {
    console.log('🔍 Probando rutas API...');
    
    const routesToTest = [
        '/stats/api/balance/day?page=1',
        '/api/balance/day?page=1',
        '/stats/api/weight-change?start_date=2024-01-01&end_date=2024-01-07',
        '/api/weight-change?start_date=2024-01-01&end_date=2024-01-07'
    ];
    
    for (const route of routesToTest) {
        try {
            const response = await fetch(route);
            console.log(`${route}: ${response.status} ${response.statusText}`);
            if (response.ok) {
                const data = await response.json();
                console.log('✅ Datos recibidos:', data);
            }
        } catch (error) {
            console.log(`❌ ${route}: ${error.message}`);
        }
    }
}

// Llamar esta función temporalmente para debuguear
// testRoutes();

// Inicializar la sección de balance cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    addBalanceStyles();
    
    // Establecer fecha por defecto para startDate (hace 7 días)
    const today = new Date();
    const sevenDaysAgo = new Date(today);
    sevenDaysAgo.setDate(today.getDate() - 7);
    
    document.getElementById('startDate').value = sevenDaysAgo.toISOString().split('T')[0];
    document.getElementById('endDate').value = today.toISOString().split('T')[0];
    
    loadBalanceData('day', 1);
    // Inicializar controles de paginación
    updatePaginationControls();
});

// Exportar funciones para uso global
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { 
        initializeCharts, 
        initializeDailyChart, 
        initializeDistributionChart,
        setupChartToggles,
        formatNumber,
        animateCounter,
        initializeAnimations,
        setupChartResize
    };
}
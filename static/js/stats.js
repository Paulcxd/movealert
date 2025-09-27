// Archivo: js/stats.js

/**
 * Inicializa los gráficos de Chart.js utilizando los datos inyectados por Jinja
 * en variables globales en la plantilla HTML.
 * * Depende de: 
 * - Chart.js (cargado en el HTML)
 * - Variables globales 'chartLabels', 'chartCalories', 'exerciseDistributionData'
 */
function initializeCharts(labels, calories, distribution) {

    // --- Gráfico de Calorías Diarias (Barra) ---
    const dailyCtx = document.getElementById('dailyChart');
    if (dailyCtx) {
        new Chart(dailyCtx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Kcal Quemadas',
                    data: calories,
                    backgroundColor: 'rgba(59, 130, 246, 0.7)', // blue-500
                    borderColor: 'rgba(37, 99, 235, 1)', // blue-600
                    borderWidth: 1,
                    borderRadius: 4,
                    hoverBackgroundColor: 'rgba(99, 102, 241, 1)', // indigo-500
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    title: { display: false }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        grid: { display: false },
                        title: { display: true, text: 'Kcal' }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { maxRotation: 45, minRotation: 45 }
                    }
                }
            }
        });
    }

    // --- Gráfico de Distribución de Ejercicios (Dona) ---
    const distributionCtx = document.getElementById('exerciseDistributionChart');
    
    // Filtrar ejercicios con valor mayor a 0 para el gráfico de distribución
    const distLabels = Object.keys(distribution).filter(key => distribution[key] > 0);
    const distData = Object.values(distribution).filter(value => value > 0);

    const backgroundColors = [
        'rgba(59, 130, 246, 0.8)',   // blue
        'rgba(16, 185, 129, 0.8)',  // green
        'rgba(239, 68, 68, 0.8)',   // red
        'rgba(168, 85, 247, 0.8)',  // purple
        'rgba(249, 115, 22, 0.8)'   // orange
    ];

    if (distributionCtx && distData.length > 0) {
        new Chart(distributionCtx, {
            type: 'doughnut',
            data: {
                labels: distLabels,
                datasets: [{
                    label: 'Total Realizado',
                    data: distData,
                    backgroundColor: backgroundColors.slice(0, distData.length),
                    hoverOffset: 10,
                    borderWidth: 2,
                    borderColor: '#ffffff',
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'right' },
                    title: { display: false }
                }
            }
        });
    } else if (distributionCtx) {
        // Mostrar mensaje si no hay datos para el gráfico
        // Aseguramos que el contenedor Canvas se convierta en un div de mensaje
        const container = distributionCtx.parentNode;
        container.innerHTML = '<div class="h-full flex items-center justify-center"><p class="text-lg text-gray-500">Aún no hay suficientes datos para el gráfico de distribución.</p></div>';
    }
}


// Punto de entrada: Inicializar gráficos cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function () {
    // Las variables globales (chartLabels, chartCalories, exerciseDistributionData)
    // están disponibles porque fueron inyectadas en un <script> antes de cargar este archivo.
    if (typeof initializeCharts === 'function') {
        initializeCharts(chartLabels, chartCalories, exerciseDistributionData);
    }
});

/**
 * stats.js - Lógica de inicialización de gráficos para el dashboard de MoveAlert.
 * Utiliza variables globales definidas en el template HTML (stats.html).
 * Requiere que la CDN de Chart.js esté cargada en el HTML.
 */

// Se ejecuta una vez que el DOM está completamente cargado.
document.addEventListener('DOMContentLoaded', function () {
    // Verificar si las variables globales mapeadas desde Jinja existen
    if (typeof chartLabels === 'undefined' || typeof chartCalories === 'undefined' || typeof exerciseDistribution === 'undefined') {
        console.error('Error: Las variables de datos de gráfico no se han definido correctamente en el HTML.');
        return;
    }

    // Llamar a la función de inicialización con los datos globales
    initializeCharts(chartLabels, chartCalories, exerciseDistribution);
});

/**
 * Inicializa los dos gráficos de Chart.js (Calorías Diarias y Distribución de Ejercicios).
 * @param {Array<string>} labels - Etiquetas (fechas) para el gráfico de barras diario.
 * @param {Array<number>} calories - Datos de calorías para el gráfico de barras diario.
 * @param {Object<string, number>} distribution - Objeto con nombre de ejercicio y repeticiones/duración total para el gráfico de dona.
 */
function initializeCharts(labels, calories, distribution) {

    // --- Gráfico 1: Calorías Diarias (Barra) ---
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

    // --- Gráfico 2: Distribución de Ejercicios (Dona) ---
    const distributionCtx = document.getElementById('exerciseDistributionChart');
    // Filtramos para incluir solo ejercicios con repeticiones mayores a 0
    const distLabels = Object.keys(distribution).filter(key => distribution[key] > 0);
    const distData = Object.values(distribution).filter(value => value > 0);

    const backgroundColors = [
        'rgba(59, 130, 246, 0.8)',   // blue (Sentadillas)
        'rgba(16, 185, 129, 0.8)',   // green (Zancadas)
        'rgba(239, 68, 68, 0.8)',    // red (Flexiones)
        'rgba(168, 85, 247, 0.8)',   // purple (Plancha)
        'rgba(249, 115, 22, 0.8)',   // orange (Talones)
        'rgba(251, 191, 36, 0.8)',   // yellow (Burpees)
        'rgba(6, 182, 212, 0.8)',    // cyan (Climbers)
        'rgba(236, 72, 153, 0.8)',   // pink (Crunches)
        'rgba(99, 102, 241, 0.8)',   // indigo (Dips)
        'rgba(132, 204, 22, 0.8)',   // lime (Jacks)
        'rgba(5, 150, 105, 0.8)',    // emerald (Puente Glúteo)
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
        // Mostrar mensaje si no hay datos
        distributionCtx.style.display = 'flex';
        distributionCtx.style.alignItems = 'center';
        distributionCtx.style.justifyContent = 'center';
        distributionCtx.innerHTML = '<p class="text-lg text-gray-500">Aún no hay suficientes datos para el gráfico de distribución.</p>';
    }
}
// static/js/stats.js

function initializeCharts(chartData, exerciseDistribution) {
    initializeDailyChart(chartData);
    initializeDistributionChart(exerciseDistribution);
}

function initializeDailyChart(chartData) {
    const dailyChartCtx = document.getElementById('dailyChart');
    if (!dailyChartCtx || !chartData.labels || chartData.labels.length === 0) {
        console.log('No hay datos para el gráfico diario');
        return;
    }

    try {
        window.dailyChart = new Chart(dailyChartCtx, {
            type: 'line',
            data: {
                labels: chartData.labels,
                datasets: [{
                    label: 'Calorías Quemadas',
                    data: chartData.calories,
                    borderColor: '#4f46e5',
                    backgroundColor: 'rgba(79, 70, 229, 0.1)',
                    tension: 0.4,
                    fill: true,
                    pointBackgroundColor: '#4f46e5',
                    pointBorderColor: '#ffffff',
                    pointBorderWidth: 2,
                    pointRadius: 4,
                    pointHoverRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top',
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false,
                        callbacks: {
                            label: function(context) {
                                return `${context.dataset.label}: ${context.parsed.y} Kcal`;
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        grid: {
                            color: 'rgba(0, 0, 0, 0.1)'
                        },
                        title: {
                            display: true,
                            text: 'Calorías (Kcal)'
                        }
                    },
                    x: {
                        grid: {
                            display: false
                        },
                        ticks: {
                            maxRotation: 45
                        }
                    }
                },
                interaction: {
                    mode: 'nearest',
                    axis: 'x',
                    intersect: false
                }
            }
        });
    } catch (error) {
        console.error('Error inicializando el gráfico diario:', error);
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

        // Filtrar ejercicios con valor 0
        const validData = exerciseLabels.reduce((acc, label, index) => {
            if (exerciseData[index] > 0) {
                acc.labels.push(label);
                acc.data.push(exerciseData[index]);
            }
            return acc;
        }, { labels: [], data: [] });

        if (validData.labels.length === 0) {
            distributionChartCtx.parentElement.innerHTML = `
                <div class="text-center py-8 text-gray-500">
                    <span class="text-4xl">📊</span>
                    <p class="mt-2">No hay datos de distribución aún</p>
                </div>
            `;
            return;
        }

        window.distributionChart = new Chart(distributionChartCtx, {
            type: 'doughnut',
            data: {
                labels: validData.labels,
                datasets: [{
                    data: validData.data,
                    backgroundColor: [
                        '#4f46e5', '#10b981', '#ef4444', '#f59e0b',
                        '#8b5cf6', '#06b6d4', '#84cc16', '#f97316'
                    ],
                    borderWidth: 2,
                    borderColor: '#ffffff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 20,
                            usePointStyle: true,
                            pointStyle: 'circle'
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const label = context.label || '';
                                const value = context.parsed;
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = Math.round((value / total) * 100);
                                return `${label}: ${value} (${percentage}%)`;
                            }
                        }
                    }
                },
                cutout: '50%'
            }
        });
    } catch (error) {
        console.error('Error inicializando el gráfico de distribución:', error);
    }
}

// Función para manejar el cambio entre gráficos (si se implementa en el futuro)
function setupChartToggles() {
    const toggles = document.querySelectorAll('.chart-toggle');

    toggles.forEach(toggle => {
        toggle.addEventListener('click', function () {
            toggles.forEach(t => {
                t.classList.remove('active', 'bg-indigo-100', 'text-indigo-800');
                t.classList.add('bg-gray-100', 'text-gray-600');
            });

            this.classList.add('active', 'bg-indigo-100', 'text-indigo-800');
            this.classList.remove('bg-gray-100', 'text-gray-600');
        });
    });
}

// Exportar funciones para uso global
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { initializeCharts, initializeDailyChart, initializeDistributionChart };
}
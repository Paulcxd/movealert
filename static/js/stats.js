// static/js/stats.js
// Este archivo contendrá la lógica JavaScript específica para la página de Estadísticas y Progreso.

document.addEventListener('DOMContentLoaded', () => {
    console.log('Stats JS cargado!');

    // Asegúrate de que los datos de chartLabels y chartData estén disponibles globalmente
    // ya que se inyectan en un script tag en progress.html

    if (typeof Chart !== 'undefined' && document.getElementById('dailyCaloriesChart')) {
        const ctx = document.getElementById('dailyCaloriesChart').getContext('2d');
        
        new Chart(ctx, {
            type: 'line', // Tipo de gráfico: línea
            data: {
                labels: chartLabels, // Etiquetas del eje X (fechas)
                datasets: [{
                    label: 'Calorías Quemadas Diarias (Kcal)',
                    data: chartData, // Datos del eje Y (calorías)
                    borderColor: 'rgb(75, 192, 192)',
                    backgroundColor: 'rgba(75, 192, 192, 0.2)',
                    fill: true,
                    tension: 0.4 // Curva suave para la línea
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false, // Permitir que el tamaño sea más flexible
                plugins: {
                    legend: {
                        display: true,
                        position: 'top',
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false,
                    }
                },
                scales: {
                    x: {
                        title: {
                            display: true,
                            text: 'Fecha'
                        }
                    },
                    y: {
                        title: {
                            display: true,
                            text: 'Calorías (Kcal)'
                        },
                        beginAtZero: true // Empezar el eje Y en 0
                    }
                }
            }
        });
    } else {
        console.warn('Chart.js no está cargado o el canvas no existe.');
    }
});

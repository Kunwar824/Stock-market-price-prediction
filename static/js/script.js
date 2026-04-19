document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('prediction-form');
    const resultsSection = document.getElementById('results');
    const loadingIndicator = document.createElement('div');
    loadingIndicator.className = 'loading';
    loadingIndicator.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
    
    form.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        const ticker = document.getElementById('ticker').value.toUpperCase();
        const days = document.getElementById('days').value;
        
        // Show loading state
        form.querySelector('button').disabled = true;
        resultsSection.insertBefore(loadingIndicator, resultsSection.firstChild);
        
        try {
            const response = await fetch('/predict', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                body: `ticker=${encodeURIComponent(ticker)}&days=${encodeURIComponent(days)}`
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            
            // Update stats
            document.getElementById('current-price').textContent = `$${data.current_price.toFixed(2)}`;
            
            const changePercent = ((data.prediction[data.prediction.length-1] - data.current_price) / data.current_price * 100).toFixed(2);
            const changeElement = document.getElementById('predicted-change');
            changeElement.textContent = `${changePercent}%`;
            changeElement.style.color = changePercent >= 0 ? '#28a745' : '#dc3545';
            
            // Create chart
            renderChart(ticker, data.dates, data.prediction, data.historical);
            
        } catch (error) {
            console.error('Error:', error);
            showError('Error making prediction. Please try again.');
        } finally {
            // Remove loading state
            form.querySelector('button').disabled = false;
            if (loadingIndicator.parentNode) {
                loadingIndicator.parentNode.removeChild(loadingIndicator);
            }
        }
    });
    
    function renderChart(ticker, dates, prediction, historical) {
        const ctx = document.getElementById('stock-chart').getContext('2d');
        
        if (window.stockChart) {
            window.stockChart.destroy();
        }
        
        // Combine historical and predicted data
        const allDates = [...historical.dates, ...dates];
        const allPrices = [...historical.prices, ...prediction];
        
            window.stockChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: allDates,
                    datasets: [{
                        label: `Historical Prices for ${ticker}`,
                        data: historical.prices,
                        borderColor: '#4361ee',
                        backgroundColor: 'rgba(67, 97, 238, 0.1)',
                        borderWidth: 2,
                        pointRadius: 0,
                        tension: 0.1
                    }, {
                        label: `Predicted Prices for ${ticker}`,
                        data: [...Array(historical.prices.length).fill(null), ...prediction],
                        borderColor: '#4cc9f0',
                        backgroundColor: 'rgba(76, 201, 240, 0.1)',
                        borderWidth: 2,
                        borderDash: [5, 5],
                        pointRadius: 3,
                        tension: 0.1
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        tooltip: {
                            mode: 'index',
                            intersect: false,
                            callbacks: {
                                label: function(context) {
                                    let label = context.dataset.label || '';
                                    if (label) {
                                        label += ': ';
                                    }
                                    if (context.parsed.y !== null) {
                                        label += '$' + context.parsed.y.toFixed(2);
                                    }
                                    return label;
                                }
                            }
                        },
                        legend: {
                            position: 'bottom',
                            labels: {
                                usePointStyle: true,
                                padding: 20
                            }
                        },
                        annotation: {
                            annotations: {
                                predictionStart: {
                                    type: 'line',
                                    xMin: historical.dates.length - 0.5,
                                    xMax: historical.dates.length - 0.5,
                                    borderColor: '#ff6b6b',
                                    borderWidth: 2,
                                    borderDash: [6, 6],
                                    label: {
                                        content: 'Prediction Start',
                                        enabled: true,
                                        position: 'top'
                                    }
                                }
                            }
                        },
                        zoom: {
                            zoom: {
                                wheel: {
                                    enabled: true,
                                },
                                pinch: {
                                    enabled: true
                                },
                                mode: 'xy',
                            },
                            pan: {
                                enabled: true,
                                mode: 'xy',
                            }
                        }
                    },
                    scales: {
                        x: {
                            grid: {
                                display: false
                            },
                            ticks: {
                                maxRotation: 45,
                                minRotation: 45
                            }
                        },
                        y: {
                            beginAtZero: false,
                            ticks: {
                                callback: function(value) {
                                    return '$' + value.toFixed(2);
                                }
                            }
                        }
                    }
                }
        });
    }
    
    function showError(message) {
        const errorElement = document.createElement('div');
        errorElement.className = 'error-message';
        errorElement.innerHTML = `<i class="fas fa-exclamation-circle"></i> ${message}`;
        resultsSection.insertBefore(errorElement, resultsSection.firstChild);
        
        setTimeout(() => {
            if (errorElement.parentNode) {
                errorElement.parentNode.removeChild(errorElement);
            }
        }, 5000);
    }
});

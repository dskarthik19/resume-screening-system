/* Chart.js visual analytics powered by live Flask JSON APIs */

const CHART_PALETTE = [
    "#4f46e5",
    "#0ea5e9",
    "#10b981",
    "#f59e0b",
    "#8b5cf6",
    "#ec4899",
    "#14b8a6",
    "#f97316",
    "#64748b",
];

function scoreColor(score) {
    if (score >= 75) return "#10b981";
    if (score >= 55) return "#4f46e5";
    if (score >= 40) return "#f59e0b";
    return "#ef4444";
}

function initDashboardCharts(apiUrl) {
    if (typeof Chart === "undefined") return;
    fetch(apiUrl)
        .then((res) => res.json())
        .then((data) => {
            if (!data.has_data) return;

            // 1. Skill Distribution Doughnut Chart
            const skillCtx = document.getElementById("skillDistributionChart");
            if (skillCtx && data.skill_distribution.labels.length > 0) {
                new Chart(skillCtx, {
                    type: "doughnut",
                    data: {
                        labels: data.skill_distribution.labels,
                        datasets: [
                            {
                                data: data.skill_distribution.values,
                                backgroundColor: CHART_PALETTE,
                                borderWidth: 2,
                                borderColor: "#ffffff",
                                hoverOffset: 6,
                            },
                        ],
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        cutout: "62%",
                        plugins: {
                            legend: {
                                position: "bottom",
                                labels: {
                                    boxWidth: 12,
                                    padding: 12,
                                    font: { size: 11 },
                                },
                            },
                            tooltip: {
                                callbacks: {
                                    label: (ctx) => ` ${ctx.label}: ${ctx.raw} skill(s)`,
                                },
                            },
                        },
                    },
                });
            }

            // 2. Job Matching Score Horizontal Bar Chart
            const matchCtx = document.getElementById("jobMatchingChart");
            if (matchCtx && data.job_matches.labels.length > 0) {
                new Chart(matchCtx, {
                    type: "bar",
                    data: {
                        labels: data.job_matches.labels,
                        datasets: [
                            {
                                label: "Overall Match (%)",
                                data: data.job_matches.scores,
                                backgroundColor: data.job_matches.scores.map(scoreColor),
                                borderRadius: 6,
                                barThickness: 22,
                            },
                            {
                                label: "TF-IDF Similarity (%)",
                                data: data.job_matches.tfidf_scores,
                                backgroundColor: "rgba(14, 165, 233, 0.35)",
                                borderColor: "#0ea5e9",
                                borderWidth: 1,
                                borderRadius: 6,
                                barThickness: 12,
                            },
                        ],
                    },
                    options: {
                        indexAxis: "y",
                        responsive: true,
                        maintainAspectRatio: false,
                        scales: {
                            x: {
                                beginAtZero: true,
                                max: 100,
                                grid: { color: "#f1f5f9" },
                                ticks: { callback: (v) => `${v}%` },
                            },
                            y: {
                                grid: { display: false },
                                ticks: { font: { weight: "600", size: 11 } },
                            },
                        },
                        plugins: {
                            legend: { position: "bottom", labels: { boxWidth: 12 } },
                        },
                    },
                });
            }

            // 3. Existing Skills vs Missing Skills Grouped Bar Chart
            const gapCtx = document.getElementById("existingVsMissingChart");
            if (gapCtx && data.existing_vs_missing.labels.length > 0) {
                new Chart(gapCtx, {
                    type: "bar",
                    data: {
                        labels: data.existing_vs_missing.labels,
                        datasets: [
                            {
                                label: "Existing Matched Skills",
                                data: data.existing_vs_missing.existing,
                                backgroundColor: "#10b981",
                                borderRadius: 6,
                            },
                            {
                                label: "Missing Required Skills",
                                data: data.existing_vs_missing.missing,
                                backgroundColor: "#ef4444",
                                borderRadius: 6,
                            },
                        ],
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        scales: {
                            y: {
                                beginAtZero: true,
                                ticks: { precision: 0 },
                                grid: { color: "#f1f5f9" },
                            },
                            x: {
                                grid: { display: false },
                                ticks: { font: { size: 11 } },
                            },
                        },
                        plugins: {
                            legend: { position: "bottom", labels: { boxWidth: 12 } },
                        },
                    },
                });
            }
        })
        .catch((err) => console.error("Failed to render dashboard charts:", err));
}

function initSkillGapCharts(config) {
    if (typeof Chart === "undefined") return;

    const overviewCtx = document.getElementById("gapOverviewChart");
    if (overviewCtx) {
        new Chart(overviewCtx, {
            type: "doughnut",
            data: {
                labels: ["Matched Required", "Missing Required", "Matched Preferred", "Recommended to Learn"],
                datasets: [
                    {
                        data: [
                            config.matchedRequired,
                            config.missingRequired,
                            config.matchedPreferred,
                            config.recommendedCount,
                        ],
                        backgroundColor: ["#10b981", "#ef4444", "#4f46e5", "#f59e0b"],
                        borderWidth: 2,
                        borderColor: "#ffffff",
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "60%",
                plugins: {
                    legend: { position: "bottom", labels: { boxWidth: 12, font: { size: 11 } } },
                },
            },
        });
    }

    const barCtx = document.getElementById("gapComparisonChart");
    if (barCtx) {
        new Chart(barCtx, {
            type: "bar",
            data: {
                labels: ["Existing Skills", "Missing Required", "Needs Improvement", "Recommended Preferred"],
                datasets: [
                    {
                        label: "Skills Count",
                        data: [
                            config.existingCount,
                            config.missingRequired,
                            config.improveCount,
                            config.recommendedCount,
                        ],
                        backgroundColor: ["#10b981", "#ef4444", "#f59e0b", "#0ea5e9"],
                        borderRadius: 8,
                        barThickness: 38,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#f1f5f9" } },
                    x: { grid: { display: false } },
                },
                plugins: {
                    legend: { display: false },
                },
            },
        });
    }
}

function initAnalysisCategoryChart(labels, values) {
    if (typeof Chart === "undefined") return;
    const ctx = document.getElementById("analysisCategoryChart");
    if (!ctx || !labels.length) return;
    new Chart(ctx, {
        type: "bar",
        data: {
            labels,
            datasets: [
                {
                    label: "Skills Identified",
                    data: values,
                    backgroundColor: CHART_PALETTE,
                    borderRadius: 6,
                },
            ],
        },
        options: {
            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#f1f5f9" } },
                y: { grid: { display: false } },
            },
            plugins: { legend: { display: false } },
        },
    });
}

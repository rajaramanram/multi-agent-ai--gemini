"""Prometheus metrics collection."""

from typing import Dict, Optional


class MetricsCollector:
    """Metrics collection for monitoring."""

    def __init__(self):
        """Initialize metrics collector."""
        self.counters: Dict[str, int] = {}
        self.gauges: Dict[str, float] = {}
        self.histograms: Dict[str, list] = {}

    def increment_counter(self, name: str, value: int = 1) -> None:
        """Increment counter metric.

        Args:
            name: Metric name
            value: Increment value
        """
        if name not in self.counters:
            self.counters[name] = 0
        self.counters[name] += value

    def set_gauge(self, name: str, value: float) -> None:
        """Set gauge metric.

        Args:
            name: Metric name
            value: Gauge value
        """
        self.gauges[name] = value

    def record_histogram(self, name: str, value: float) -> None:
        """Record histogram value.

        Args:
            name: Metric name
            value: Histogram value
        """
        if name not in self.histograms:
            self.histograms[name] = []
        self.histograms[name].append(value)

    def get_metrics(self) -> Dict:
        """Get all metrics.

        Returns:
            Dictionary of metrics
        """
        return {
            "counters": self.counters,
            "gauges": self.gauges,
            "histograms": self.histograms
        }

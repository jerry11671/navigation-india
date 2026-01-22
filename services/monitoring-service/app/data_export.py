"""
Data Export Module
Export metrics and reports in multiple formats (CSV, JSON, Excel, Prometheus)
Zero cost - uses pandas (BSD license)
"""
import asyncpg
from datetime import datetime, timedelta
from typing import Optional, List
from io import StringIO, BytesIO
import json
import csv


try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False


class DataExporter:
    """Export monitoring data in various formats"""
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db = db_pool
    
    async def export_metrics(
        self,
        service: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        format: str = "json"
    ) -> str:
        """Export metrics in specified format"""
        
        # Default to last 24 hours
        if not end_time:
            end_time = datetime.utcnow()
        if not start_time:
            start_time = end_time - timedelta(hours=24)
        
        # Build query
        query = """
            SELECT service, metric_name, metric_type, value, labels, timestamp
            FROM metrics
            WHERE timestamp BETWEEN $1 AND $2
        """
        params = [start_time, end_time]
        
        if service:
            query += " AND service = $3"
            params.append(service)
        
        query += " ORDER BY timestamp DESC"
        
        # Fetch data
        async with self.db.acquire() as conn:
            rows = await conn.fetch(query, *params)
        
        # Convert to desired format
        if format == "json":
            return self._export_json(rows)
        elif format == "csv":
            return self._export_csv(rows)
        elif format == "excel":
            return self._export_excel(rows)
        elif format == "prometheus":
            return self._export_prometheus(rows)
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def _export_json(self, rows) -> str:
        """Export as JSON"""
        data = [
            {
                "service": row["service"],
                "metric_name": row["metric_name"],
                "metric_type": row["metric_type"],
                "value": float(row["value"]),
                "labels": row["labels"],
                "timestamp": row["timestamp"].isoformat()
            }
            for row in rows
        ]
        return json.dumps(data, indent=2)
    
    def _export_csv(self, rows) -> str:
        """Export as CSV"""
        output = StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow(["service", "metric_name", "metric_type", "value", "timestamp"])
        
        # Data
        for row in rows:
            writer.writerow([
                row["service"],
                row["metric_name"],
                row["metric_type"],
                row["value"],
                row["timestamp"].isoformat()
            ])
        
        return output.getvalue()
    
    def _export_excel(self, rows) -> bytes:
        """Export as Excel (requires pandas)"""
        if not PANDAS_AVAILABLE:
            raise ImportError("pandas required for Excel export. Install: pip install pandas openpyxl")
        
        data = [
            {
                "Service": row["service"],
                "Metric": row["metric_name"],
                "Type": row["metric_type"],
                "Value": float(row["value"]),
                "Timestamp": row["timestamp"]
            }
            for row in rows
        ]
        
        df = pd.DataFrame(data)
        
        # Write to bytes
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Metrics')
        
        return output.getvalue()
    
    def _export_prometheus(self, rows) -> str:
        """Export in Prometheus exposition format"""
        output = []
        
        # Group by metric name
        metrics = {}
        for row in rows:
            metric_name = row["metric_name"]
            if metric_name not in metrics:
                metrics[metric_name] = []
            metrics[metric_name].append(row)
        
        # Format as Prometheus metrics
        for metric_name, data in metrics.items():
            # Help and type
            metric_type = data[0]["metric_type"]
            prom_type = {
                "counter": "counter",
                "gauge": "gauge",
                "histogram": "histogram"
            }.get(metric_type, "gauge")
            
            output.append(f"# HELP {metric_name} Exported from Navigate monitoring")
            output.append(f"# TYPE {metric_name} {prom_type}")
            
            # Values
            for row in data:
                labels = row.get("labels", {})
                labels["service"] = row["service"]
                
                label_str = ",".join([f'{k}="{v}"' for k, v in labels.items()])
                value = row["value"]
                timestamp = int(row["timestamp"].timestamp() * 1000)
                
                output.append(f"{metric_name}{{{label_str}}} {value} {timestamp}")
            
            output.append("")  # Blank line between metrics
        
        return "\n".join(output)
    
    async def generate_weekly_report(self, service: Optional[str] = None) -> dict:
        """Generate weekly health report"""
        
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=7)
        
        async with self.db.acquire() as conn:
            # Overall metrics
            stats = await conn.fetchrow("""
                SELECT 
                    COUNT(DISTINCT service) as services_monitored,
                    COUNT(*) as total_metrics,
                    COUNT(DISTINCT metric_name) as unique_metrics
                FROM metrics
                WHERE timestamp BETWEEN $1 AND $2
            """, start_time, end_time)
            
            # Error summary
            errors = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_errors,
                    COUNT(DISTINCT service) as services_with_errors,
                    SUM(count) as total_occurrences
                FROM errors
                WHERE last_seen BETWEEN $1 AND $2
            """, start_time, end_time)
            
            # Autonomous actions
            actions = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_actions,
                    SUM(CASE WHEN success THEN 1 ELSE 0 END) as successful,
                    COUNT(DISTINCT issue_type) as issue_types
                FROM autonomous_actions
                WHERE timestamp BETWEEN $1 AND $2
            """, start_time, end_time)
            
            # Service health summary
            health = await conn.fetch("""
                SELECT 
                    service,
                    AVG(CASE WHEN health = 'healthy' THEN 100 WHEN health = 'degraded' THEN 50 ELSE 0 END) as avg_health,
                    AVG(response_time_ms) as avg_response_time
                FROM service_health
                WHERE checked_at BETWEEN $1 AND $2
                GROUP BY service
            """, start_time, end_time)
        
        return {
            "period": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat(),
                "days": 7
            },
            "overview": {
                "services_monitored": stats["services_monitored"],
                "total_metrics_collected": stats["total_metrics"],
                "unique_metrics": stats["unique_metrics"]
            },
            "errors": {
                "total_errors": errors["total_errors"] or 0,
                "services_affected": errors["services_with_errors"] or 0,
                "total_occurrences": errors["total_occurrences"] or 0
            },
            "autonomous_actions": {
                "total_actions": actions["total_actions"] or 0,
                "successful": actions["successful"] or 0,
                "issue_types": actions["issue_types"] or 0,
                "success_rate": round((actions["successful"] or 0) * 100 / max(actions["total_actions"] or 1, 1), 2)
            },
            "service_health": [
                {
                    "service": row["service"],
                    "avg_health_percent": round(row["avg_health"], 2),
                    "avg_response_time_ms": round(row["avg_response_time"], 2) if row["avg_response_time"] else None
                }
                for row in health
            ]
        }

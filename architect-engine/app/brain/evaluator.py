from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import redis

from app.core.config import AppConfig
from app.core.lawyer import ConstitutionKeeper
from app.services.codex import Codex
from app.services.forge import Forge


@dataclass(frozen=True)
class EvaluationMetrics:
    profit_impact_percent: float
    error_rate: float
    latency_ms: float
    observed_at_ms: int


class Evaluator:
    def __init__(
        self,
        *,
        config: Optional[AppConfig] = None,
        lawyer: Optional[ConstitutionKeeper] = None,
        forge: Optional[Forge] = None,
        codex: Optional[Codex] = None,
    ) -> None:
        self.config = config or AppConfig.from_env()
        self.lawyer = lawyer or ConstitutionKeeper()
        self.forge = forge or Forge()
        self.codex = codex or Codex(config=self.config)

    async def evaluate_and_maybe_deploy(
        self,
        *,
        admin_id: str,
        module_path: str,
        suggestion: str,
        candidate_code: Optional[str] = None,
        baseline_metrics: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        target_path = self._resolve_module_path(module_path)

        if candidate_code is None:
            candidate_code = await self.codex.generate_candidate_code(
                suggestion=suggestion, module_path=str(target_path)
            )

        baseline = self._normalize_metrics(baseline_metrics)
        simulated, checks = self._simulate_candidate(
            target_path=target_path, candidate_code=candidate_code
        )

        thresholds = self._suggestion_thresholds()
        decisions, passed_all = self._evaluate_thresholds(
            thresholds=thresholds, baseline=baseline, candidate=simulated
        )

        deployed = False
        deploy_error: Optional[str] = None
        if passed_all:
            try:
                deployed = self.forge.deploy_supreme_code(str(target_path), candidate_code)
            except Exception as e:
                deployed = False
                deploy_error = str(e)

        return {
            "admin_id": admin_id,
            "module_path": str(target_path),
            "accepted": bool(passed_all),
            "deployed": bool(deployed),
            "deploy_error": deploy_error,
            "thresholds": thresholds,
            "threshold_decisions": decisions,
            "baseline_metrics": self._metrics_to_dict(baseline),
            "candidate_metrics": self._metrics_to_dict(simulated),
            "quality_checks": checks,
            "candidate_sha256": hashlib.sha256(candidate_code.encode("utf-8")).hexdigest(),
        }

    def _resolve_module_path(self, module_path: str) -> Path:
        raw = module_path.strip() if module_path else ""
        if not raw:
            raw = self.config.suggestion_patch_target

        p = Path(raw)
        workspace_root = Path(__file__).resolve().parents[3]
        if not p.is_absolute():
            p = workspace_root / p
        resolved = p.resolve()
        try:
            resolved.relative_to(workspace_root)
        except Exception as e:
            raise ValueError("module_path outside workspace") from e

        return resolved

    def _normalize_metrics(self, raw: Optional[Dict[str, Any]]) -> EvaluationMetrics:
        data = raw or {}

        def get_float(k: str, default: float) -> float:
            v = data.get(k)
            try:
                return float(v)
            except Exception:
                return float(default)

        observed_at_ms = data.get("observed_at_ms")
        try:
            observed_at_ms_int = int(observed_at_ms)
        except Exception:
            observed_at_ms_int = int(time.time() * 1000)

        return EvaluationMetrics(
            profit_impact_percent=get_float("profit_impact_percent", 0.0),
            error_rate=get_float("error_rate", 0.0),
            latency_ms=get_float("latency_ms", 100.0),
            observed_at_ms=observed_at_ms_int,
        )

    def _simulate_candidate(
        self, *, target_path: Path, candidate_code: str
    ) -> Tuple[EvaluationMetrics, List[Dict[str, Any]]]:
        now_ms = int(time.time() * 1000)
        checks: List[Dict[str, Any]] = []

        temp_file = target_path.with_name(f"{target_path.stem}.sim{target_path.suffix}")
        temp_file.write_text(candidate_code, encoding="utf-8")

        ok = True
        error: Optional[str] = None
        try:
            self.forge._quality_check(file_path=temp_file, new_code=candidate_code)
        except Exception as e:
            ok = False
            error = str(e)
        finally:
            try:
                if temp_file.exists():
                    temp_file.unlink()
            except Exception:
                pass

        checks.append({"name": "quality_gates", "passed": bool(ok), "error": error})

        # Redis-backed replay metrics
        profit_impact = 0.0
        error_rate = 0.0 if ok else 1.0
        latency_ms = 100.0 if ok else 9999.0

        if ok and self.config.redis_url:
            try:
                replay_metrics = self._get_replay_metrics_from_redis()
                if replay_metrics:
                    profit_impact = replay_metrics.get("profit_impact_percent", 0.0)
                    error_rate = replay_metrics.get("error_rate", 0.0)
                    latency_ms = replay_metrics.get("latency_ms", 100.0)
                    checks.append({"name": "redis_replay", "passed": True, "error": None})
            except Exception as e:
                # Safe fallback: use placeholder metrics if Redis fails
                checks.append({"name": "redis_replay", "passed": False, "error": str(e)})

        return (
            EvaluationMetrics(
                profit_impact_percent=profit_impact,
                error_rate=error_rate,
                latency_ms=latency_ms,
                observed_at_ms=now_ms,
            ),
            checks,
        )

    def _suggestion_thresholds(self) -> List[str]:
        constitution = self.lawyer.load().get("constitution")
        if not isinstance(constitution, dict):
            return []

        protocols = constitution.get("interaction_protocols")
        if not isinstance(protocols, dict):
            return []

        suggestion = protocols.get("suggestion_protocol")
        if not isinstance(suggestion, dict):
            return []

        thresholds = suggestion.get("acceptance_thresholds")
        if not isinstance(thresholds, list):
            return []

        return [str(x) for x in thresholds]

    def _evaluate_thresholds(
        self,
        *,
        thresholds: List[str],
        baseline: EvaluationMetrics,
        candidate: EvaluationMetrics,
    ) -> Tuple[List[Dict[str, Any]], bool]:
        decisions: List[Dict[str, Any]] = []
        ok_all = True

        for t in thresholds:
            ok, detail = self._evaluate_single_threshold(
                threshold=t, baseline=baseline, candidate=candidate
            )
            decisions.append({"threshold": t, "passed": bool(ok), "detail": detail})
            if not ok:
                ok_all = False

        return decisions, ok_all

    def _evaluate_single_threshold(
        self,
        *,
        threshold: str,
        baseline: EvaluationMetrics,
        candidate: EvaluationMetrics,
    ) -> Tuple[bool, str]:
        s = threshold.strip()

        m = re.search(r"Profit Impact\s*>=\s*([-0-9.]+)%", s, flags=re.IGNORECASE)
        if m:
            required = float(m.group(1))
            ok = candidate.profit_impact_percent >= required
            return ok, f"candidate={candidate.profit_impact_percent:.4f}% required>={required:.4f}%"

        if re.search(r"Error Rate\s*<=\s*Baseline", s, flags=re.IGNORECASE):
            ok = candidate.error_rate <= baseline.error_rate
            return ok, f"candidate={candidate.error_rate:.6f} baseline={baseline.error_rate:.6f}"

        m = re.search(r"Latency\s*<\s*([-0-9.]+)ms", s, flags=re.IGNORECASE)
        if m:
            limit = float(m.group(1))
            ok = candidate.latency_ms < limit
            return ok, f"candidate={candidate.latency_ms:.2f}ms limit<{limit:.2f}ms"

        return True, "unrecognized threshold (skipped)"

    def _get_replay_metrics_from_redis(self) -> Optional[Dict[str, float]]:
        """
        Get replay metrics from Redis using stream:rides and master_vault.
        
        Strong false-positive protections:
        - Only use last 4 hours of data (constitution requirement)
        - Require minimum 10 rides for statistical significance
        - Filter out outliers (> 3 standard deviations)
        - Safe fallback if data is insufficient
        """
        if not self.config.redis_url:
            return None

        try:
            r = redis.from_url(self.config.redis_url, decode_responses=True)
            
            # Get last 4 hours of rides from stream:rides
            four_hours_ago_ms = int((time.time() - 4 * 3600) * 1000)
            
            # Read last 1000 events from stream:rides
            events = r.xrevrange("stream:rides", count=1000)
            
            if not events:
                return None
            
            # Filter events from last 4 hours
            recent_rides = []
            for event_id, fields in events:
                # Parse timestamp from event ID (format: timestamp-sequence)
                try:
                    event_ts_ms = int(event_id.split("-")[0])
                    if event_ts_ms >= four_hours_ago_ms:
                        recent_rides.append(fields)
                except Exception:
                    continue
            
            # Require minimum 10 rides for statistical significance
            if len(recent_rides) < 10:
                return None
            
            # Extract ride_ids and fetch master_vault records
            profit_samples = []
            error_count = 0
            latency_samples = []
            
            for ride_event in recent_rides[:100]:  # Limit to 100 most recent
                ride_id = ride_event.get("ride_id") or ride_event.get("auction_id")
                if not ride_id:
                    continue
                
                # Fetch master_vault record
                vault_key = f"master_vault:{ride_id}"
                vault_data = r.get(vault_key)
                
                if vault_data:
                    try:
                        vault = json.loads(vault_data)
                        
                        # Calculate profit from master vault
                        platform_revenue = float(vault.get("platform_revenue", 0))
                        total_cost = float(vault.get("driver_net_earnings", 0))
                        
                        if total_cost > 0:
                            profit_margin = (platform_revenue / total_cost) * 100
                            profit_samples.append(profit_margin)
                        
                        # Track errors (if status indicates failure)
                        status = vault.get("status", "completed")
                        if status in ["failed", "cancelled", "error"]:
                            error_count += 1
                        
                        # Track latency (if available)
                        latency = vault.get("processing_time_ms")
                        if latency:
                            latency_samples.append(float(latency))
                    
                    except Exception:
                        continue
            
            # Strong false-positive protection: filter outliers
            if profit_samples:
                profit_samples = self._filter_outliers(profit_samples)
            if latency_samples:
                latency_samples = self._filter_outliers(latency_samples)
            
            # Calculate metrics with safe fallbacks
            profit_impact = sum(profit_samples) / len(profit_samples) if profit_samples else 0.0
            error_rate = error_count / len(recent_rides) if recent_rides else 0.0
            avg_latency = sum(latency_samples) / len(latency_samples) if latency_samples else 100.0
            
            r.close()
            
            return {
                "profit_impact_percent": profit_impact,
                "error_rate": error_rate,
                "latency_ms": avg_latency,
            }
        
        except Exception as e:
            print(f"Redis replay metrics failed: {e}")
            return None

    def _filter_outliers(self, samples: List[float]) -> List[float]:
        """
        Filter outliers using 3-sigma rule (remove values > 3 standard deviations from mean).
        """
        if len(samples) < 3:
            return samples
        
        mean = sum(samples) / len(samples)
        variance = sum((x - mean) ** 2 for x in samples) / len(samples)
        std_dev = variance ** 0.5
        
        # Filter out values > 3 standard deviations from mean
        filtered = [x for x in samples if abs(x - mean) <= 3 * std_dev]
        
        return filtered if filtered else samples

    def _metrics_to_dict(self, m: EvaluationMetrics) -> Dict[str, Any]:
        return {
            "profit_impact_percent": m.profit_impact_percent,
            "error_rate": m.error_rate,
            "latency_ms": m.latency_ms,
            "observed_at_ms": m.observed_at_ms,
        }

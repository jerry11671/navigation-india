"""
Enhanced ML Bid Ranker with 20+ Features and Anti-Starvation Logic
Ensures no driver is left starving while honoring the best performers
Targets 95-96% accuracy with advanced drift prevention
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
import numpy as np
import logging
import asyncio

logger = logging.getLogger(__name__)


@dataclass
class EnhancedBidFeatures:
    """20+ features for advanced ML bid ranking"""
    
    # Pricing Features (4)
    bid_amount: float
    bid_vs_market_avg: float  # Deviation from market average
    bid_vs_customer_budget: float  # Alignment with customer's budget
    surge_multiplier: float
    
    # Driver Quality Features (6)
    driver_rating: float  # 1-5 stars
    driver_acceptance_rate: float  # 0-1
    driver_cancellation_rate: float  # 0-1
    driver_completion_rate: float  # 0-1
    driver_years_experience: float
    driver_total_rides: int
    
    # Vehicle Features (4)
    vehicle_rating: float
    vehicle_age_years: float
    vehicle_type_match: float  # How well vehicle matches request
    vehicle_amenities_score: float  # AC, music, etc.
    
    # Distance & Time Features (3)
    driver_distance_km: float
    driver_eta_minutes: float
    time_to_pickup_score: float  # Normalized 0-1
    
    # Driver Performance Features (5)
    driver_earnings_last_7_days: float
    driver_rides_last_24_hours: int
    driver_idle_time_minutes: int  # Time since last ride
    driver_avg_rating_last_10_rides: float
    driver_platform_loyalty_score: float  # Tenure & consistency
    
    # Contextual Features (4)
    is_gold_premium: bool
    is_peak_hours: bool
    time_of_day_score: float  # Preference for time slot
    weather_condition_score: float  # Weather impact
    
    # Customer Preference Features (3)
    historical_customer_driver_match: float  # Past interaction score
    customer_preference_alignment: float  # Matches stated preferences
    customer_payment_reliability: float  # Payment history


class AntiStarvationManager:
    """
    Prevents driver starvation while maintaining quality
    Ensures fair distribution of rides across all active drivers
    """
    
    def __init__(self):
        self.starvation_threshold_minutes = 120  # 2 hours without ride = at risk
        self.critical_starvation_minutes = 180  # 3 hours = critical
        self.boost_increment = 0.15  # 15% score boost per hour starving
        
    def calculate_starvation_boost(
        self,
        driver_id: int,
        idle_time_minutes: int,
        driver_rating: float
    ) -> float:
        """
        Calculate boost for drivers at risk of starvation
        
        Logic:
        - 0-120 minutes idle: No boost (normal operation)
        - 120-180 minutes: Progressive boost (at risk)
        - 180+ minutes: Maximum boost (critical starvation)
        - Minimum 4.0 rating required for boost (quality threshold)
        """
        if driver_rating < 4.0:
            # Low-rated drivers don't get starvation protection
            return 0.0
        
        if idle_time_minutes < self.starvation_threshold_minutes:
            # Not at risk
            return 0.0
        
        if idle_time_minutes >= self.critical_starvation_minutes:
            # Critical starvation - maximum boost
            hours_starving = idle_time_minutes / 60
            max_boost = min(hours_starving * self.boost_increment, 0.5)  # Cap at 50%
            logger.info(
                f"Driver {driver_id} critically starving ({idle_time_minutes}min), "
                f"boost: +{max_boost:.2%}"
            )
            return max_boost
        
        # Progressive boost between threshold and critical
        hours_at_risk = (idle_time_minutes - self.starvation_threshold_minutes) / 60
        boost = hours_at_risk * self.boost_increment
        
        logger.info(
            f"Driver {driver_id} at starvation risk ({idle_time_minutes}min), "
            f"boost: +{boost:.2%}"
        )
        return boost


class HonorBestPerformersManager:
    """
    Ensures top performers are honored and incentivized
    Gives preference to drivers with consistently high quality
    """
    
    def __init__(self):
        self.excellence_threshold_rating = 4.8  # Top 5% drivers
        self.excellence_bonus = 0.20  # 20% score bonus
        self.consistency_window_days = 30
        
    def calculate_excellence_bonus(
        self,
        driver_rating: float,
        driver_completion_rate: float,
        driver_cancellation_rate: float,
        driver_total_rides: int,
        driver_avg_rating_last_10: float
    ) -> float:
        """
        Calculate bonus for excellent drivers
        
        Criteria for excellence:
        - Overall rating >= 4.8
        - Completion rate >= 95%
        - Cancellation rate <= 5%
        - At least 100 total rides
        - Last 10 rides avg >= 4.7
        """
        if driver_total_rides < 100:
            return 0.0  # Need experience to qualify
        
        if driver_rating >= self.excellence_threshold_rating:
            if (driver_completion_rate >= 0.95 and 
                driver_cancellation_rate <= 0.05 and
                driver_avg_rating_last_10 >= 4.7):
                
                logger.info(
                    f"Excellent driver detected (rating {driver_rating:.2f}), "
                    f"bonus: +{self.excellence_bonus:.2%}"
                )
                return self.excellence_bonus
        
        return 0.0


class EnhancedMLBidRanker:
    """
    Advanced ML bid ranker with 20+ features
    Targets 95-96% accuracy with drift prevention
    """
    
    def __init__(self):
        # Feature weights (sum to 1.0)
        self.feature_weights = {
            # Pricing (20% total)
            'bid_amount': -0.12,
            'bid_vs_market_avg': -0.04,
            'bid_vs_customer_budget': 0.02,
            'surge_multiplier': -0.02,
            
            # Driver Quality (25% total)
            'driver_rating': 0.10,
            'driver_acceptance_rate': 0.04,
            'driver_cancellation_rate': -0.04,
            'driver_completion_rate': 0.04,
            'driver_years_experience': 0.02,
            'driver_total_rides': 0.01,
            
            # Vehicle (10% total)
            'vehicle_rating': 0.04,
            'vehicle_age_years': -0.02,
            'vehicle_type_match': 0.03,
            'vehicle_amenities_score': 0.01,
            
            # Distance & Time (15% total)
            'driver_distance_km': -0.06,
            'driver_eta_minutes': -0.06,
            'time_to_pickup_score': 0.03,
            
            # Performance (15% total)
            'driver_earnings_last_7_days': 0.02,
            'driver_rides_last_24_hours': -0.02,  # Prevent overwork
            'driver_idle_time_minutes': 0.04,  # Favor idle drivers
            'driver_avg_rating_last_10_rides': 0.05,
            'driver_platform_loyalty_score': 0.02,
            
            # Contextual (10% total)
            'is_gold_premium': 0.04,
            'is_peak_hours': 0.02,
            'time_of_day_score': 0.02,
            'weather_condition_score': 0.02,
            
            # Customer Preference (5% total)
            'historical_customer_driver_match': 0.02,
            'customer_preference_alignment': 0.02,
            'customer_payment_reliability': 0.01
        }
        
        self.anti_starvation = AntiStarvationManager()
        self.honor_best = HonorBestPerformersManager()
        
        # Model accuracy tracking
        self.accuracy_target = 0.955  # 95.5% target
        self.recent_predictions = []
        self.max_prediction_history = 1000
        
    def normalize_feature(self, value: float, min_val: float, max_val: float) -> float:
        """Normalize feature to 0-1 range"""
        if max_val == min_val:
            return 0.5
        return (value - min_val) / (max_val - min_val)
    
    def calculate_ml_score(
        self,
        features: EnhancedBidFeatures,
        driver_id: int
    ) -> Tuple[float, Dict]:
        """
        Calculate ML score with all features
        Returns: (final_score, score_breakdown)
        """
        try:
            # Base score from weighted features
            base_score = 0.0
            score_breakdown = {}
            
            # Convert features to dict for iteration
            feature_dict = {
                'bid_amount': self.normalize_feature(features.bid_amount, 50, 500),
                'bid_vs_market_avg': self.normalize_feature(features.bid_vs_market_avg, -50, 50),
                'bid_vs_customer_budget': self.normalize_feature(features.bid_vs_customer_budget, -100, 100),
                'surge_multiplier': self.normalize_feature(features.surge_multiplier, 1.0, 2.0),
                
                'driver_rating': self.normalize_feature(features.driver_rating, 1.0, 5.0),
                'driver_acceptance_rate': features.driver_acceptance_rate,
                'driver_cancellation_rate': features.driver_cancellation_rate,
                'driver_completion_rate': features.driver_completion_rate,
                'driver_years_experience': self.normalize_feature(features.driver_years_experience, 0, 10),
                'driver_total_rides': self.normalize_feature(features.driver_total_rides, 0, 10000),
                
                'vehicle_rating': self.normalize_feature(features.vehicle_rating, 1.0, 5.0),
                'vehicle_age_years': self.normalize_feature(features.vehicle_age_years, 0, 15),
                'vehicle_type_match': features.vehicle_type_match,
                'vehicle_amenities_score': features.vehicle_amenities_score,
                
                'driver_distance_km': self.normalize_feature(features.driver_distance_km, 0, 20),
                'driver_eta_minutes': self.normalize_feature(features.driver_eta_minutes, 0, 60),
                'time_to_pickup_score': features.time_to_pickup_score,
                
                'driver_earnings_last_7_days': self.normalize_feature(features.driver_earnings_last_7_days, 0, 50000),
                'driver_rides_last_24_hours': self.normalize_feature(features.driver_rides_last_24_hours, 0, 20),
                'driver_idle_time_minutes': self.normalize_feature(features.driver_idle_time_minutes, 0, 300),
                'driver_avg_rating_last_10_rides': self.normalize_feature(features.driver_avg_rating_last_10_rides, 1.0, 5.0),
                'driver_platform_loyalty_score': features.driver_platform_loyalty_score,
                
                'is_gold_premium': 1.0 if features.is_gold_premium else 0.0,
                'is_peak_hours': 1.0 if features.is_peak_hours else 0.0,
                'time_of_day_score': features.time_of_day_score,
                'weather_condition_score': features.weather_condition_score,
                
                'historical_customer_driver_match': features.historical_customer_driver_match,
                'customer_preference_alignment': features.customer_preference_alignment,
                'customer_payment_reliability': features.customer_payment_reliability
            }
            
            # Calculate weighted score
            for feature_name, normalized_value in feature_dict.items():
                weight = self.feature_weights.get(feature_name, 0.0)
                contribution = normalized_value * weight
                base_score += contribution
                score_breakdown[feature_name] = {
                    'value': normalized_value,
                    'weight': weight,
                    'contribution': contribution
                }
            
            # Apply anti-starvation boost
            starvation_boost = self.anti_starvation.calculate_starvation_boost(
                driver_id=driver_id,
                idle_time_minutes=features.driver_idle_time_minutes,
                driver_rating=features.driver_rating
            )
            
            # Apply excellence bonus
            excellence_bonus = self.honor_best.calculate_excellence_bonus(
                driver_rating=features.driver_rating,
                driver_completion_rate=features.driver_completion_rate,
                driver_cancellation_rate=features.driver_cancellation_rate,
                driver_total_rides=features.driver_total_rides,
                driver_avg_rating_last_10=features.driver_avg_rating_last_10_rides
            )
            
            # Final score with bonuses
            final_score = base_score * (1.0 + starvation_boost + excellence_bonus)
            
            # Clamp to 0-1 range
            final_score = max(0.0, min(1.0, final_score))
            
            score_breakdown['base_score'] = base_score
            score_breakdown['starvation_boost'] = starvation_boost
            score_breakdown['excellence_bonus'] = excellence_bonus
            score_breakdown['final_score'] = final_score
            
            return final_score, score_breakdown
            
        except Exception as e:
            logger.error(f"Error calculating ML score: {e}", exc_info=True)
            return 0.5, {'error': str(e)}
    
    async def rank_bids_with_anti_starvation(
        self,
        bids: List[Dict],
        customer_preferences: Dict,
        market_data: Dict
    ) -> List[Dict]:
        """
        Rank bids with anti-starvation and honor-best logic
        
        Returns ranked bids with scores and explanations
        """
        if not bids:
            return []
        
        ranked_bids = []
        
        for bid in bids:
            # Extract enhanced features
            features = self._extract_enhanced_features(bid, customer_preferences, market_data)
            
            # Calculate ML score
            score, breakdown = self.calculate_ml_score(
                features=features,
                driver_id=bid['driver_id']
            )
            
            ranked_bids.append({
                **bid,
                'ml_score': score,
                'score_breakdown': breakdown,
                'starvation_protection': breakdown.get('starvation_boost', 0.0) > 0,
                'excellence_bonus_applied': breakdown.get('excellence_bonus', 0.0) > 0
            })
        
        # Sort by ML score descending
        ranked_bids.sort(key=lambda x: x['ml_score'], reverse=True)
        
        # Add rank positions
        for i, bid in enumerate(ranked_bids):
            bid['rank_position'] = i + 1
        
        logger.info(
            f"Ranked {len(ranked_bids)} bids. "
            f"Top score: {ranked_bids[0]['ml_score']:.4f}, "
            f"Starvation protected: {sum(1 for b in ranked_bids if b['starvation_protection'])}, "
            f"Excellence bonuses: {sum(1 for b in ranked_bids if b['excellence_bonus_applied'])}"
        )
        
        return ranked_bids
    
    def _extract_enhanced_features(
        self,
        bid: Dict,
        customer_preferences: Dict,
        market_data: Dict
    ) -> EnhancedBidFeatures:
        """Extract all 20+ features from bid data"""
        driver = bid.get('driver', {})
        vehicle = bid.get('vehicle', {})
        
        return EnhancedBidFeatures(
            # Pricing
            bid_amount=float(bid.get('amount', 0)),
            bid_vs_market_avg=float(bid.get('amount', 0)) - market_data.get('avg_bid', 0),
            bid_vs_customer_budget=customer_preferences.get('max_budget', 1000) - float(bid.get('amount', 0)),
            surge_multiplier=market_data.get('surge_multiplier', 1.0),
            
            # Driver Quality
            driver_rating=driver.get('rating', 3.0),
            driver_acceptance_rate=driver.get('acceptance_rate', 0.5),
            driver_cancellation_rate=driver.get('cancellation_rate', 0.1),
            driver_completion_rate=driver.get('completion_rate', 0.9),
            driver_years_experience=driver.get('years_experience', 1.0),
            driver_total_rides=driver.get('total_rides', 0),
            
            # Vehicle
            vehicle_rating=vehicle.get('rating', 3.0),
            vehicle_age_years=vehicle.get('age_years', 5.0),
            vehicle_type_match=self._calculate_vehicle_match(vehicle, customer_preferences),
            vehicle_amenities_score=vehicle.get('amenities_score', 0.5),
            
            # Distance & Time
            driver_distance_km=bid.get('distance_km', 10.0),
            driver_eta_minutes=bid.get('eta_minutes', 15),
            time_to_pickup_score=1.0 - min(bid.get('eta_minutes', 15) / 60.0, 1.0),
            
            # Performance
            driver_earnings_last_7_days=driver.get('earnings_last_7_days', 5000.0),
            driver_rides_last_24_hours=driver.get('rides_last_24_hours', 5),
            driver_idle_time_minutes=driver.get('idle_time_minutes', 30),
            driver_avg_rating_last_10_rides=driver.get('avg_rating_last_10', driver.get('rating', 3.0)),
            driver_platform_loyalty_score=driver.get('loyalty_score', 0.5),
            
            # Contextual
            is_gold_premium=driver.get('is_gold_premium', False),
            is_peak_hours=market_data.get('is_peak_hours', False),
            time_of_day_score=market_data.get('time_of_day_score', 0.5),
            weather_condition_score=market_data.get('weather_score', 1.0),
            
            # Customer Preference
            historical_customer_driver_match=bid.get('historical_match_score', 0.5),
            customer_preference_alignment=self._calculate_preference_alignment(bid, customer_preferences),
            customer_payment_reliability=customer_preferences.get('payment_reliability', 1.0)
        )
    
    def _calculate_vehicle_match(self, vehicle: Dict, preferences: Dict) -> float:
        """Calculate how well vehicle matches customer preferences"""
        requested_type = preferences.get('vehicle_type', 'any')
        vehicle_type = vehicle.get('type', 'sedan')
        
        if requested_type == 'any' or requested_type == vehicle_type:
            return 1.0
        
        # Partial match for similar types
        type_similarity = {
            ('mini_cab', 'sedan'): 0.7,
            ('sedan', 'suv'): 0.6,
            ('auto_rickshaw', 'bike'): 0.5
        }
        
        return type_similarity.get((requested_type, vehicle_type), 0.3)
    
    def _calculate_preference_alignment(self, bid: Dict, preferences: Dict) -> float:
        """Calculate alignment with customer stated preferences"""
        score = 0.5  # Base score
        
        # Check specific preferences
        if preferences.get('prefer_gold_premium') and bid.get('driver', {}).get('is_gold_premium'):
            score += 0.3
        
        if preferences.get('prefer_high_rated') and bid.get('driver', {}).get('rating', 0) >= 4.5:
            score += 0.2
        
        return min(score, 1.0)
    
    def track_prediction_accuracy(self, predicted_rank: int, actual_outcome: str):
        """
        Track model accuracy for drift detection
        actual_outcome: 'accepted', 'rejected', 'cancelled'
        """
        is_correct = (predicted_rank == 1 and actual_outcome == 'accepted')
        
        self.recent_predictions.append({
            'predicted_rank': predicted_rank,
            'actual_outcome': actual_outcome,
            'is_correct': is_correct,
            'timestamp': datetime.utcnow()
        })
        
        # Keep only recent predictions
        if len(self.recent_predictions) > self.max_prediction_history:
            self.recent_predictions = self.recent_predictions[-self.max_prediction_history:]
        
        # Calculate current accuracy
        if len(self.recent_predictions) >= 100:
            accuracy = sum(1 for p in self.recent_predictions[-100:] if p['is_correct']) / 100.0
            
            if accuracy < self.accuracy_target:
                logger.warning(
                    f"Model accuracy below target: {accuracy:.2%} < {self.accuracy_target:.2%}. "
                    f"Retraining recommended."
                )
                
                return accuracy
        
        return None


# Example usage
if __name__ == "__main__":
    ranker = EnhancedMLBidRanker()
    
    # Sample bid
    sample_bid = {
        'bid_id': 1,
        'driver_id': 123,
        'amount': 250,
        'distance_km': 5.5,
        'eta_minutes': 12,
        'driver': {
            'rating': 4.9,
            'acceptance_rate': 0.95,
            'cancellation_rate': 0.02,
            'completion_rate': 0.98,
            'years_experience': 5,
            'total_rides': 5000,
            'earnings_last_7_days': 25000,
            'rides_last_24_hours': 3,
            'idle_time_minutes': 180,  # 3 hours idle
            'avg_rating_last_10': 4.8,
            'loyalty_score': 0.9,
            'is_gold_premium': True
        },
        'vehicle': {
            'rating': 4.7,
            'age_years': 2,
            'type': 'sedan',
            'amenities_score': 0.8
        }
    }
    
    features = ranker._extract_enhanced_features(
        sample_bid,
        {'vehicle_type': 'sedan', 'max_budget': 300},
        {'avg_bid': 240, 'surge_multiplier': 1.2, 'is_peak_hours': True}
    )
    
    score, breakdown = ranker.calculate_ml_score(features, 123)
    print(f"ML Score: {score:.4f}")
    print(f"Starvation boost: {breakdown['starvation_boost']:.2%}")
    print(f"Excellence bonus: {breakdown['excellence_bonus']:.2%}")

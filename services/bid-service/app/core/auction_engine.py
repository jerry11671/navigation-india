"""
Autonomous Auction Engine
AI-powered bid ranking with multi-objective optimization
"""
from decimal import Decimal
from typing import List, Optional, Dict, Any
import logging
import asyncio
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, update

from app.models.schemas import (
    BidSchema,
    RideRequestSchema,
    RankedBidSchema,
    VehicleType
)
from app.models.database import Bid, RideRequest, BidAuditLog
from app.core.config import config
from app.core.compliance_engine import compliance_engine

logger = logging.getLogger(__name__)


class AuctionEngine:
    """
    Autonomous auction engine with ML-based bid ranking
    Optimizes for: Price, ETA, Driver Quality, Behavioral Patterns, Market Balance
    
    Enhanced with 10+ ML parameters:
    1. Price competitiveness
    2. Estimated Time of Arrival (ETA)
    3. Driver rating
    4. Vehicle condition
    5. Learning course completion score
    6. Daily acceptance rate
    7. Ride completion rate
    8. Cancellation rate (penalty)
    9. Average response time to ride requests
    10. Surge acceptance willingness
    11. Customer satisfaction score
    12. Vehicle cleanliness rating
    13. On-time pickup rate
    14. Average bid competitiveness
    """
    
    def __init__(self):
        # Core weights
        self.price_weight = config.PRICE_WEIGHT
        self.rating_weight = config.DRIVER_RATING_WEIGHT
        self.eta_weight = config.ETA_WEIGHT
        self.vehicle_weight = config.VEHICLE_CONDITION_WEIGHT
        self.ml_blend_weight = config.ML_BLEND_WEIGHT
        
        # Enhanced behavioral weights
        self.learning_score_weight = 0.08  # 8%
        self.acceptance_rate_weight = 0.10  # 10%
        self.completion_rate_weight = 0.12  # 12%
        self.cancellation_penalty_weight = 0.08  # 8% (negative impact)
        self.response_time_weight = 0.06  # 6%
        self.surge_acceptance_weight = 0.05  # 5%
        self.satisfaction_weight = 0.09  # 9%
        self.cleanliness_weight = 0.05  # 5%
        self.on_time_weight = 0.08  # 8%
        self.bid_competitiveness_weight = 0.07  # 7%
        
        # ML model (placeholder - load actual model)
        self.ml_model = None
        if config.ML_MODEL_ENABLED:
            try:
                self.ml_model = self._load_ml_model()
            except Exception as e:
                logger.warning(f"ML model not loaded: {e}")
    
    def _load_ml_model(self):
        """Load ML model for bid ranking"""
        try:
            import tensorflow as tf
            model = tf.keras.models.load_model(config.ML_MODEL_PATH)
            logger.info(f"ML model loaded from {config.ML_MODEL_PATH}")
            return model
        except Exception as e:
            logger.error(f"Failed to load ML model: {e}")
            return None
    
    async def rank_bids(
        self,
        ride_request: RideRequestSchema,
        bids: List[BidSchema],
        db: AsyncSession
    ) -> List[RankedBidSchema]:
        """
        Autonomous bid ranking with compliance validation
        Returns bids sorted by composite score
        """
        ranked_bids = []
        
        for bid in bids:
            # 1. Compliance validation
            compliance_result = await compliance_engine.validate_bid(
                bid, ride_request, db
            )
            
            if not compliance_result.is_compliant:
                # Reject non-compliant bids
                await self._reject_bid(
                    bid.id,
                    "Compliance violation: " + ", ".join(compliance_result.violations),
                    db
                )
                await self._log_bid_event(
                    bid_id=bid.id,
                    ride_request_id=ride_request.id,
                    event_type="BID_REJECTED",
                    reason=f"Compliance: {', '.join(compliance_result.violations)}",
                    actor_type="SYSTEM",
                    db=db
                )
                continue
            
            # 2. Calculate individual scores
            price_score = self._calculate_price_score(
                bid.bid_amount,
                ride_request.estimated_base_fare
            )
            
            rating_score = self._calculate_rating_score(
                bid.driver_rating,
                bid.driver_total_rides
            )
            
            eta_score = self._calculate_eta_score(
                bid.estimated_pickup_time
            )
            
            vehicle_score = self._calculate_vehicle_score(
                bid.vehicle_model,
                bid.metadata
            )
            
            # Enhanced behavioral scores
            learning_score = await self._calculate_learning_score(
                bid.driver_id, db
            )
            
            acceptance_rate_score = await self._calculate_acceptance_rate_score(
                bid.driver_id, db
            )
            
            completion_rate_score = await self._calculate_completion_rate_score(
                bid.driver_id, db
            )
            
            cancellation_penalty_score = await self._calculate_cancellation_penalty(
                bid.driver_id, db
            )
            
            response_time_score = await self._calculate_response_time_score(
                bid.driver_id, db
            )
            
            surge_acceptance_score = await self._calculate_surge_acceptance_score(
                bid.driver_id, db
            )
            
            satisfaction_score = await self._calculate_satisfaction_score(
                bid.driver_id, db
            )
            
            cleanliness_score = await self._calculate_cleanliness_score(
                bid.driver_id, db
            )
            
            on_time_score = await self._calculate_on_time_pickup_score(
                bid.driver_id, db
            )
            
            bid_competitiveness_score = await self._calculate_bid_competitiveness(
                bid.driver_id, db
            )
            
            # 3. ML-based prediction (if model available)
            ml_score = None
            if self.ml_model:
                try:
                    features = self._extract_ml_features(bid, ride_request)
                    ml_score = float(self.ml_model.predict([features])[0][0]) * 100
                except Exception as e:
                    logger.error(f"ML prediction failed: {e}")
                    ml_score = 50.0  # Neutral score
            
            # 4. Composite score (rule-based with 10+ parameters)
            composite_score = (
                self.price_weight * price_score +
                self.rating_weight * rating_score +
                self.eta_weight * eta_score +
                self.vehicle_weight * vehicle_score +
                self.learning_score_weight * learning_score +
                self.acceptance_rate_weight * acceptance_rate_score +
                self.completion_rate_weight * completion_rate_score +
                self.cancellation_penalty_weight * cancellation_penalty_score +
                self.response_time_weight * response_time_score +
                self.surge_acceptance_weight * surge_acceptance_score +
                self.satisfaction_weight * satisfaction_score +
                self.cleanliness_weight * cleanliness_score +
                self.on_time_weight * on_time_score +
                self.bid_competitiveness_weight * bid_competitiveness_score
            )
            
            # 5. Blend with ML score
            if ml_score is not None:
                final_score = (
                    (1 - self.ml_blend_weight) * composite_score +
                    self.ml_blend_weight * ml_score
                )
            else:
                final_score = composite_score
            
            ranked_bids.append(RankedBidSchema(
                bid=bid,
                price_score=price_score,
                rating_score=rating_score,
                eta_score=eta_score,
                vehicle_score=vehicle_score,
                ml_score=ml_score,
                composite_score=composite_score,
                final_score=final_score
            ))
        
        # Sort by final score (descending)
        ranked_bids.sort(key=lambda x: x.final_score, reverse=True)
        
        # Assign ranks and update database
        for i, ranked_bid in enumerate(ranked_bids, start=1):
            ranked_bid.bid.rank = i
            ranked_bid.bid.ai_score = Decimal(str(round(ranked_bid.final_score, 2)))
            
            # Update bid in database
            await db.execute(
                update(Bid)
                .where(Bid.id == ranked_bid.bid.id)
                .values(
                    rank=i,
                    ai_score=Decimal(str(round(ranked_bid.final_score, 2))),
                    status='RANKED'
                )
            )
            
            # Log ranking event
            await self._log_bid_event(
                bid_id=ranked_bid.bid.id,
                ride_request_id=ride_request.id,
                event_type="BID_RANKED",
                reason=f"Ranked #{i} with score {ranked_bid.final_score:.2f}",
                actor_type="SYSTEM",
                new_rank=i,
                db=db
            )
        
        await db.commit()
        
        logger.info(
            f"Ranked {len(ranked_bids)} bids for ride request {ride_request.id}. "
            f"Winner: Bid {ranked_bids[0].bid.id if ranked_bids else 'None'}"
        )
        
        return ranked_bids
    
    def _calculate_price_score(
        self,
        bid_amount: Decimal,
        estimated_fare: Optional[Decimal]
    ) -> float:
        """
        Calculate price score (0-100)
        Lower bid = higher score
        """
        if not estimated_fare or estimated_fare == 0:
            return 50.0  # Neutral if no estimate
        
        ratio = float(bid_amount / estimated_fare)
        
        if ratio <= 0.8:  # 20% below estimate
            return 100.0
        elif ratio <= 1.0:
            return 80.0 + (1.0 - ratio) * 100
        elif ratio <= 1.2:  # Up to 20% above
            return max(0, 60.0 - (ratio - 1.0) * 300)
        else:
            return max(0, 40.0 - (ratio - 1.2) * 200)
    
    def _calculate_rating_score(
        self,
        rating: Decimal,
        total_rides: int
    ) -> float:
        """
        Calculate driver rating score (0-100)
        Higher rating + more experience = higher score
        """
        # Rating component (70% weight)
        rating_score = float(rating / Decimal("5.0")) * 70
        
        # Experience bonus (30% weight)
        if total_rides >= 1000:
            experience_score = 30.0
        elif total_rides >= 500:
            experience_score = 25.0
        elif total_rides >= 100:
            experience_score = 20.0
        elif total_rides >= 50:
            experience_score = 15.0
        else:
            experience_score = min(10.0, (total_rides / 50) * 10)
        
        return rating_score + experience_score
    
    def _calculate_eta_score(self, eta_minutes: int) -> float:
        """
        Calculate ETA score (0-100)
        Faster pickup = higher score
        """
        if eta_minutes <= 3:
            return 100.0
        elif eta_minutes <= 5:
            return 90.0
        elif eta_minutes <= 10:
            return max(0, 80.0 - (eta_minutes - 5) * 2)
        else:
            return max(0, 60.0 - (eta_minutes - 10) * 3)
    
    def _calculate_vehicle_score(
        self,
        vehicle_model: str,
        metadata: Dict[str, Any]
    ) -> float:
        """
        Calculate vehicle condition score (0-100)
        Based on age, condition, cleanliness
        """
        base_score = 70.0
        
        # Check metadata for vehicle info
        if not metadata:
            return base_score
        
        # Vehicle age penalty
        vehicle_year = metadata.get('vehicle_year')
        if vehicle_year:
            current_year = datetime.now().year
            age = current_year - int(vehicle_year)
            if age <= 3:
                base_score += 20.0
            elif age <= 5:
                base_score += 10.0
            elif age > 10:
                base_score -= 10.0
        
        # AC availability bonus
        if metadata.get('has_ac'):
            base_score += 10.0
        
        # Cleanliness rating
        cleanliness = metadata.get('cleanliness_rating')
        if cleanliness and cleanliness >= 4:
            base_score += 5.0
        
        return min(100.0, max(0, base_score))
    
    async def _calculate_learning_score(
        self,
        driver_id: str,
        db: AsyncSession
    ) -> float:
        """
        Calculate learning course completion score (0-100)
        Checks driver's completion of safety, customer service, compliance courses
        """
        try:
            # Query driver learning records
            from app.models.database import DriverLearning
            query = select(DriverLearning).where(DriverLearning.driver_id == driver_id)
            result = await db.execute(query)
            learning_record = result.scalar_one_or_none()
            
            if not learning_record:
                return 50.0  # Neutral for new drivers
            
            total_courses = 10  # Total available courses
            completed = learning_record.courses_completed or 0
            score = (completed / total_courses) * 100
            
            # Bonus for recent completion
            if learning_record.last_course_completed:
                days_since = (datetime.utcnow() - learning_record.last_course_completed).days
                if days_since < 30:
                    score = min(100, score + 10)
            
            return score
        except Exception as e:
            logger.warning(f"Learning score calculation failed: {e}")
            return 50.0
    
    async def _calculate_acceptance_rate_score(
        self,
        driver_id: str,
        db: AsyncSession
    ) -> float:
        """
        Calculate daily acceptance rate (0-100)
        High acceptance rate = more reliable driver
        """
        try:
            from app.models.database import DriverMetrics
            query = select(DriverMetrics).where(DriverMetrics.driver_id == driver_id)
            result = await db.execute(query)
            metrics = result.scalar_one_or_none()
            
            if not metrics:
                return 50.0
            
            # Last 24 hours acceptance rate
            acceptance_rate = metrics.daily_acceptance_rate or 0.0
            score = acceptance_rate * 100
            
            # Penalty for very low acceptance (<30%)
            if acceptance_rate < 0.3:
                score = score * 0.5
            
            return min(100, score)
        except Exception as e:
            logger.warning(f"Acceptance rate calculation failed: {e}")
            return 50.0
    
    async def _calculate_completion_rate_score(
        self,
        driver_id: str,
        db: AsyncSession
    ) -> float:
        """
        Calculate ride completion rate (0-100)
        Measures reliability in completing accepted rides
        """
        try:
            from app.models.database import DriverMetrics
            query = select(DriverMetrics).where(DriverMetrics.driver_id == driver_id)
            result = await db.execute(query)
            metrics = result.scalar_one_or_none()
            
            if not metrics:
                return 80.0  # Benefit of doubt for new drivers
            
            completion_rate = metrics.completion_rate or 0.0
            score = completion_rate * 100
            
            # High completion rate bonus
            if completion_rate > 0.95:
                score = min(100, score + 5)
            
            return score
        except Exception as e:
            logger.warning(f"Completion rate calculation failed: {e}")
            return 80.0
    
    async def _calculate_cancellation_penalty(
        self,
        driver_id: str,
        db: AsyncSession
    ) -> float:
        """
        Calculate cancellation penalty (0-100, lower is worse)
        High cancellations = lower score
        """
        try:
            from app.models.database import DriverMetrics
            query = select(DriverMetrics).where(DriverMetrics.driver_id == driver_id)
            result = await db.execute(query)
            metrics = result.scalar_one_or_none()
            
            if not metrics:
                return 100.0  # No penalty for new drivers
            
            cancellation_rate = metrics.cancellation_rate or 0.0
            
            # Inverse scoring: lower cancellation = higher score
            score = (1 - cancellation_rate) * 100
            
            # Heavy penalty for high cancellations
            if cancellation_rate > 0.15:  # >15% cancellations
                score = score * 0.5
            
            return max(0, score)
        except Exception as e:
            logger.warning(f"Cancellation penalty calculation failed: {e}")
            return 100.0
    
    async def _calculate_response_time_score(
        self,
        driver_id: str,
        db: AsyncSession
    ) -> float:
        """
        Calculate average response time to ride requests (0-100)
        Faster response = higher score
        """
        try:
            from app.models.database import DriverMetrics
            query = select(DriverMetrics).where(DriverMetrics.driver_id == driver_id)
            result = await db.execute(query)
            metrics = result.scalar_one_or_none()
            
            if not metrics:
                return 70.0
            
            avg_response_seconds = metrics.avg_response_time_seconds or 30.0
            
            # Scoring: <10s = 100, <30s = 80, <60s = 60, >60s = 40
            if avg_response_seconds < 10:
                score = 100.0
            elif avg_response_seconds < 30:
                score = 80.0 + ((30 - avg_response_seconds) / 20) * 20
            elif avg_response_seconds < 60:
                score = 60.0 + ((60 - avg_response_seconds) / 30) * 20
            else:
                score = max(40, 60 - (avg_response_seconds - 60) / 10)
            
            return score
        except Exception as e:
            logger.warning(f"Response time calculation failed: {e}")
            return 70.0
    
    async def _calculate_surge_acceptance_score(
        self,
        driver_id: str,
        db: AsyncSession
    ) -> float:
        """
        Calculate surge acceptance willingness (0-100)
        Measures if driver accepts rides during surge pricing
        """
        try:
            from app.models.database import DriverMetrics
            query = select(DriverMetrics).where(DriverMetrics.driver_id == driver_id)
            result = await db.execute(query)
            metrics = result.scalar_one_or_none()
            
            if not metrics:
                return 50.0
            
            surge_acceptance_rate = metrics.surge_acceptance_rate or 0.5
            score = surge_acceptance_rate * 100
            
            # Bonus for high surge acceptance (helps during peak demand)
            if surge_acceptance_rate > 0.8:
                score = min(100, score + 10)
            
            return score
        except Exception as e:
            logger.warning(f"Surge acceptance calculation failed: {e}")
            return 50.0
    
    async def _calculate_satisfaction_score(
        self,
        driver_id: str,
        db: AsyncSession
    ) -> float:
        """
        Calculate customer satisfaction score (0-100)
        Based on post-ride feedback and ratings
        """
        try:
            from app.models.database import DriverMetrics
            query = select(DriverMetrics).where(DriverMetrics.driver_id == driver_id)
            result = await db.execute(query)
            metrics = result.scalar_one_or_none()
            
            if not metrics:
                return 70.0
            
            # Average satisfaction rating (1-5 scale)
            satisfaction_rating = metrics.satisfaction_rating or 3.5
            score = (satisfaction_rating / 5.0) * 100
            
            # Bonus for excellent satisfaction
            if satisfaction_rating >= 4.5:
                score = min(100, score + 10)
            
            return score
        except Exception as e:
            logger.warning(f"Satisfaction score calculation failed: {e}")
            return 70.0
    
    async def _calculate_cleanliness_score(
        self,
        driver_id: str,
        db: AsyncSession
    ) -> float:
        """
        Calculate vehicle cleanliness score (0-100)
        Based on customer feedback about vehicle condition
        """
        try:
            from app.models.database import DriverMetrics
            query = select(DriverMetrics).where(DriverMetrics.driver_id == driver_id)
            result = await db.execute(query)
            metrics = result.scalar_one_or_none()
            
            if not metrics:
                return 70.0
            
            cleanliness_rating = metrics.cleanliness_rating or 3.5
            score = (cleanliness_rating / 5.0) * 100
            
            # Bonus for exceptional cleanliness
            if cleanliness_rating >= 4.7:
                score = min(100, score + 10)
            
            return score
        except Exception as e:
            logger.warning(f"Cleanliness score calculation failed: {e}")
            return 70.0
    
    async def _calculate_on_time_pickup_score(
        self,
        driver_id: str,
        db: AsyncSession
    ) -> float:
        """
        Calculate on-time pickup rate (0-100)
        Measures punctuality in reaching pickup location
        """
        try:
            from app.models.database import DriverMetrics
            query = select(DriverMetrics).where(DriverMetrics.driver_id == driver_id)
            result = await db.execute(query)
            metrics = result.scalar_one_or_none()
            
            if not metrics:
                return 75.0
            
            on_time_rate = metrics.on_time_pickup_rate or 0.75
            score = on_time_rate * 100
            
            # Bonus for excellent punctuality
            if on_time_rate > 0.9:
                score = min(100, score + 10)
            
            return score
        except Exception as e:
            logger.warning(f"On-time pickup calculation failed: {e}")
            return 75.0
    
    async def _calculate_bid_competitiveness(
        self,
        driver_id: str,
        db: AsyncSession
    ) -> float:
        """
        Calculate bid competitiveness (0-100)
        Measures if driver typically bids competitively (not too high/low)
        """
        try:
            from app.models.database import DriverMetrics
            query = select(DriverMetrics).where(DriverMetrics.driver_id == driver_id)
            result = await db.execute(query)
            metrics = result.scalar_one_or_none()
            
            if not metrics:
                return 70.0
            
            # Average deviation from estimated fare
            avg_bid_deviation = metrics.avg_bid_deviation_pct or 0.0
            
            # Optimal range: -5% to +10% of estimated fare
            if -0.05 <= avg_bid_deviation <= 0.10:
                score = 100.0
            elif -0.10 <= avg_bid_deviation < -0.05:
                # Too low bids (potential loss of quality)
                score = 80.0
            elif 0.10 < avg_bid_deviation <= 0.20:
                # Slightly high bids
                score = 70.0
            else:
                # Extremely high or low bids
                score = 50.0
            
            return score
        except Exception as e:
            logger.warning(f"Bid competitiveness calculation failed: {e}")
            return 70.0
    
    def _extract_ml_features(
        self,
        bid: BidSchema,
        ride_request: RideRequestSchema,
        behavioral_scores: Dict[str, float]
    ) -> List[float]:
        """
        Extract features for ML model prediction
        Returns normalized feature vector with 20+ features
        """
        features = [
            # Core features
            float(bid.bid_amount) / 1000.0,  # Normalized fare
            float(bid.driver_rating) / 5.0,  # Normalized rating
            float(bid.driver_total_rides) / 1000.0,  # Normalized experience
            float(bid.estimated_pickup_time) / 60.0,  # Normalized ETA
            float(ride_request.estimated_distance_km or 0) / 50.0,  # Normalized distance
            float(ride_request.surge_multiplier),
            
            # Vehicle type encoding
            1.0 if ride_request.vehicle_type == VehicleType.SEDAN else 0.0,
            1.0 if ride_request.vehicle_type == VehicleType.SUV else 0.0,
            1.0 if ride_request.vehicle_type == VehicleType.AUTO else 0.0,
            1.0 if ride_request.vehicle_type == VehicleType.BIKE else 0.0,
            
            # Financial
            float(bid.pricing.commission_rate),
            
            # Time features
            datetime.now().hour / 24.0,  # Hour of day
            datetime.now().weekday() / 7.0,  # Day of week
            
            # Enhanced behavioral features
            behavioral_scores['learning_score'] / 100.0,
            behavioral_scores['acceptance_rate'] / 100.0,
            behavioral_scores['completion_rate'] / 100.0,
            behavioral_scores['cancellation_penalty'] / 100.0,
            behavioral_scores['response_time'] / 100.0,
            behavioral_scores['surge_acceptance'] / 100.0,
            behavioral_scores['satisfaction'] / 100.0,
            behavioral_scores['cleanliness'] / 100.0,
            behavioral_scores['on_time'] / 100.0,
            behavioral_scores['bid_competitiveness'] / 100.0,
        ]
        return features
    
    async def auto_select_winner(
        self,
        ride_request_id: str,
        db: AsyncSession
    ) -> Optional[str]:
        """
        Auto-select best bid after deadline
        Returns winning bid_id or None
        """
        try:
            # Get ride request
            query = select(RideRequest).where(RideRequest.id == ride_request_id)
            result = await db.execute(query)
            ride_request = result.scalar_one_or_none()
            
            if not ride_request:
                logger.error(f"Ride request {ride_request_id} not found")
                return None
            
            if ride_request.status != 'BIDDING_OPEN':
                logger.info(f"Ride request {ride_request_id} already processed")
                return None
            
            # Get all ranked bids
            bids_query = select(Bid).where(
                and_(
                    Bid.ride_request_id == ride_request_id,
                    Bid.status == 'RANKED'
                )
            ).order_by(Bid.rank.asc())
            
            result = await db.execute(bids_query)
            bids = result.scalars().all()
            
            if not bids:
                # No bids received
                await self._handle_no_bids(ride_request_id, db)
                return None
            
            # Select winner (rank 1)
            winner = bids[0]
            
            # Update winner status
            await db.execute(
                update(Bid)
                .where(Bid.id == winner.id)
                .values(
                    status='ACCEPTED',
                    accepted_at=datetime.utcnow()
                )
            )
            
            # Update ride request
            await db.execute(
                update(RideRequest)
                .where(RideRequest.id == ride_request_id)
                .values(
                    status='DRIVER_MATCHED',
                    winning_bid_id=winner.id,
                    matched_driver_id=winner.driver_id,
                    bidding_closed_at=datetime.utcnow(),
                    matched_at=datetime.utcnow()
                )
            )
            
            # Reject other bids
            for bid in bids[1:]:
                await db.execute(
                    update(Bid)
                    .where(Bid.id == bid.id)
                    .values(status='REJECTED')
                )
                
                await self._log_bid_event(
                    bid_id=bid.id,
                    ride_request_id=ride_request_id,
                    event_type="BID_REJECTED",
                    reason=f"Customer selected lower bid (your rank: {bid.rank})",
                    actor_type="SYSTEM",
                    db=db
                )
            
            # Log winner selection
            await self._log_bid_event(
                bid_id=winner.id,
                ride_request_id=ride_request_id,
                event_type="BID_ACCEPTED",
                reason="Auto-selected as best bid",
                actor_type="SYSTEM",
                db=db
            )
            
            await db.commit()
            
            logger.info(
                f"Auto-selected bid {winner.id} for ride request {ride_request_id}. "
                f"Amount: ₹{winner.bid_amount}, Driver: {winner.driver_id}"
            )
            
            return str(winner.id)
            
        except Exception as e:
            logger.error(f"Error in auto_select_winner: {str(e)}", exc_info=True)
            await db.rollback()
            return None
    
    async def _handle_no_bids(self, ride_request_id: str, db: AsyncSession):
        """Handle case where no bids were received"""
        await db.execute(
            update(RideRequest)
            .where(RideRequest.id == ride_request_id)
            .values(
                status='CANCELLED_NO_BIDS',
                bidding_closed_at=datetime.utcnow()
            )
        )
        await db.commit()
        
        logger.warning(f"No bids received for ride request {ride_request_id}")
    
    async def _reject_bid(
        self,
        bid_id: str,
        reason: str,
        db: AsyncSession
    ):
        """Reject a bid with reason"""
        await db.execute(
            update(Bid)
            .where(Bid.id == bid_id)
            .values(status='REJECTED')
        )
    
    async def _log_bid_event(
        self,
        bid_id: str,
        ride_request_id: str,
        event_type: str,
        reason: str,
        actor_type: str,
        old_rank: Optional[int] = None,
        new_rank: Optional[int] = None,
        db: AsyncSession = None
    ):
        """Log bid audit event"""
        audit_log = BidAuditLog(
            bid_id=bid_id,
            ride_request_id=ride_request_id,
            event_type=event_type,
            actor_type=actor_type,
            reason=reason,
            old_rank=old_rank,
            new_rank=new_rank,
            timestamp=datetime.utcnow()
        )
        db.add(audit_log)
    
    async def schedule_auto_select(
        self,
        ride_request_id: str,
        deadline_seconds: int,
        db: AsyncSession
    ):
        """
        Schedule auto-select task to run after deadline
        """
        async def delayed_auto_select():
            await asyncio.sleep(deadline_seconds)
            await self.auto_select_winner(ride_request_id, db)
        
        # Create background task
        asyncio.create_task(delayed_auto_select())
        
        logger.info(
            f"Scheduled auto-select for ride {ride_request_id} "
            f"in {deadline_seconds} seconds"
        )


# Singleton instance
auction_engine = AuctionEngine()

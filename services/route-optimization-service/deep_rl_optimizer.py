"""
Deep Reinforcement Learning Route Optimizer
PPO (Proximal Policy Optimization) for Indian Roads
Navigate India - Zero Budget, Maximum Performance
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.distributions import Categorical
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from collections import deque
import asyncio
import aioredis
import httpx


@dataclass
class RouteState:
    """Current state representation"""
    current_lat: float
    current_lon: float
    dest_lat: float
    dest_lon: float
    distance_remaining: float
    time_of_day: int
    traffic_level: float
    weather_condition: float
    road_quality: float
    fuel_level: float
    driver_preference: Dict[str, float]
    nearby_drivers: int
    

@dataclass
class RouteAction:
    """Action to take"""
    next_segment_id: int
    speed_recommendation: float
    route_switch: bool


@dataclass
class OptimizedRoute:
    """Complete optimized route"""
    segments: List[Dict]
    total_distance: float
    estimated_time: float
    estimated_time_with_traffic: float
    fuel_consumption: float
    toll_cost: float
    comfort_score: float
    safety_score: float
    total_reward: float
    warnings: List[str]
    recommendations: List[str]


class PolicyNetwork(nn.Module):
    """Actor network for PPO"""
    
    def __init__(self, state_dim: int = 64, action_dim: int = 10, hidden_dim: int = 256):
        super().__init__()
        
        self.fc1 = nn.Linear(state_dim, hidden_dim)
        self.fc2 = nn.Linear(hidden_dim, hidden_dim)
        self.fc3 = nn.Linear(hidden_dim, hidden_dim // 2)
        
        # Action head
        self.action_head = nn.Linear(hidden_dim // 2, action_dim)
        
        # Speed recommendation head
        self.speed_head = nn.Linear(hidden_dim // 2, 1)
        
    def forward(self, state):
        x = F.relu(self.fc1(state))
        x = F.relu(self.fc2(x))
        x = F.relu(self.fc3(x))
        
        # Action logits
        action_logits = self.action_head(x)
        action_probs = F.softmax(action_logits, dim=-1)
        
        # Speed recommendation (0-100 km/h)
        speed = torch.sigmoid(self.speed_head(x)) * 100
        
        return action_probs, speed


class ValueNetwork(nn.Module):
    """Critic network for PPO"""
    
    def __init__(self, state_dim: int = 64, hidden_dim: int = 256):
        super().__init__()
        
        self.fc1 = nn.Linear(state_dim, hidden_dim)
        self.fc2 = nn.Linear(hidden_dim, hidden_dim)
        self.fc3 = nn.Linear(hidden_dim, hidden_dim // 2)
        self.value_head = nn.Linear(hidden_dim // 2, 1)
        
    def forward(self, state):
        x = F.relu(self.fc1(state))
        x = F.relu(self.fc2(x))
        x = F.relu(self.fc3(x))
        value = self.value_head(x)
        return value


class PPOAgent:
    """Proximal Policy Optimization Agent"""
    
    def __init__(
        self,
        state_dim: int = 64,
        action_dim: int = 10,
        lr: float = 3e-4,
        gamma: float = 0.99,
        eps_clip: float = 0.2,
        K_epochs: int = 4
    ):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Networks
        self.policy = PolicyNetwork(state_dim, action_dim).to(self.device)
        self.value = ValueNetwork(state_dim).to(self.device)
        
        # Old policy for PPO
        self.policy_old = PolicyNetwork(state_dim, action_dim).to(self.device)
        self.policy_old.load_state_dict(self.policy.state_dict())
        
        # Optimizers
        self.optimizer_policy = torch.optim.Adam(self.policy.parameters(), lr=lr)
        self.optimizer_value = torch.optim.Adam(self.value.parameters(), lr=lr)
        
        # Hyperparameters
        self.gamma = gamma
        self.eps_clip = eps_clip
        self.K_epochs = K_epochs
        
        # Memory
        self.memory = []
        
        # Load pre-trained weights if available
        self._load_weights()
    
    def _load_weights(self):
        """Load pre-trained weights"""
        try:
            self.policy.load_state_dict(torch.load('models/ppo_policy.pth', map_location=self.device))
            self.value.load_state_dict(torch.load('models/ppo_value.pth', map_location=self.device))
            self.policy_old.load_state_dict(self.policy.state_dict())
            print("✅ Loaded pre-trained RL weights")
        except:
            print("⚠️  No pre-trained RL weights, using random initialization")
    
    def select_action(self, state: np.ndarray, training: bool = False):
        """Select action using current policy"""
        state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            action_probs, speed = self.policy_old(state_tensor) if training else self.policy(state_tensor)
        
        # Sample action
        dist = Categorical(action_probs)
        action = dist.sample()
        action_logprob = dist.log_prob(action)
        
        if training:
            self.memory.append({
                'state': state,
                'action': action.item(),
                'logprob': action_logprob.item(),
                'speed': speed.item()
            })
        
        return action.item(), speed.item()
    
    def update(self, rewards: List[float], is_terminals: List[bool]):
        """Update policy using PPO"""
        # Monte Carlo estimate of rewards
        discounted_rewards = []
        discounted_reward = 0
        for reward, is_terminal in zip(reversed(rewards), reversed(is_terminals)):
            if is_terminal:
                discounted_reward = 0
            discounted_reward = reward + self.gamma * discounted_reward
            discounted_rewards.insert(0, discounted_reward)
        
        # Normalize rewards
        discounted_rewards = torch.tensor(discounted_rewards, dtype=torch.float32).to(self.device)
        discounted_rewards = (discounted_rewards - discounted_rewards.mean()) / (discounted_rewards.std() + 1e-7)
        
        # Convert memory to tensors
        old_states = torch.FloatTensor(np.array([m['state'] for m in self.memory])).to(self.device)
        old_actions = torch.LongTensor([m['action'] for m in self.memory]).to(self.device)
        old_logprobs = torch.FloatTensor([m['logprob'] for m in self.memory]).to(self.device)
        
        # Optimize policy for K epochs
        for _ in range(self.K_epochs):
            # Evaluate old actions and values
            action_probs, _ = self.policy(old_states)
            dist = Categorical(action_probs)
            action_logprobs = dist.log_prob(old_actions)
            dist_entropy = dist.entropy()
            
            state_values = self.value(old_states).squeeze()
            
            # Finding the ratio (pi_theta / pi_theta__old)
            ratios = torch.exp(action_logprobs - old_logprobs)
            
            # Finding Surrogate Loss
            advantages = discounted_rewards - state_values.detach()
            surr1 = ratios * advantages
            surr2 = torch.clamp(ratios, 1 - self.eps_clip, 1 + self.eps_clip) * advantages
            
            # Final loss
            loss = -torch.min(surr1, surr2) + 0.5 * F.mse_loss(state_values, discounted_rewards) - 0.01 * dist_entropy
            
            # Take gradient step
            self.optimizer_policy.zero_grad()
            self.optimizer_value.zero_grad()
            loss.mean().backward()
            self.optimizer_policy.step()
            self.optimizer_value.step()
        
        # Copy new weights to old policy
        self.policy_old.load_state_dict(self.policy.state_dict())
        
        # Clear memory
        self.memory.clear()


class DeepRLRouteOptimizer:
    """Complete Deep RL route optimization system"""
    
    def __init__(self):
        self.agent = PPOAgent(state_dim=64, action_dim=10)
        
        # Road network graph (simplified)
        self.road_network = {}
        
        # GraphHopper and Valhalla clients
        self.graphhopper_client = httpx.AsyncClient(base_url="http://graphhopper:8989", timeout=5.0)
        self.valhalla_client = httpx.AsyncClient(base_url="http://valhalla:8002", timeout=5.0)
        
        # Redis for caching
        self.redis: Optional[aioredis.Redis] = None
    
    async def connect(self, redis_url: str):
        """Connect to Redis"""
        self.redis = await aioredis.create_redis_pool(redis_url)
    
    async def optimize_route(
        self,
        origin_lat: float,
        origin_lon: float,
        dest_lat: float,
        dest_lon: float,
        driver_preferences: Optional[Dict] = None,
        vehicle_type: str = "car"
    ) -> OptimizedRoute:
        """
        Optimize route using Deep RL
        
        Returns:
            OptimizedRoute with segments, times, costs, scores
        """
        if driver_preferences is None:
            driver_preferences = {
                'prefer_highways': 0.5,
                'avoid_tolls': 0.3,
                'comfort_priority': 0.6,
                'speed_priority': 0.7
            }
        
        # Get base routes from GraphHopper and Valhalla
        base_routes = await self._get_base_routes(origin_lat, origin_lon, dest_lat, dest_lon)
        
        if not base_routes:
            raise ValueError("No base routes found")
        
        # Use RL agent to optimize
        best_route = None
        best_reward = float('-inf')
        
        for base_route in base_routes:
            # Build state representation
            state = await self._build_state(
                origin_lat, origin_lon, dest_lat, dest_lon,
                base_route, driver_preferences
            )
            
            # Get RL action
            action, speed = self.agent.select_action(state, training=False)
            
            # Apply RL optimizations
            optimized = await self._apply_rl_optimizations(
                base_route, action, speed, driver_preferences
            )
            
            # Calculate reward
            reward = self._calculate_reward(optimized, driver_preferences)
            
            if reward > best_reward:
                best_reward = reward
                best_route = optimized
        
        # Add Indian-specific warnings and recommendations
        best_route.warnings = self._generate_warnings(best_route)
        best_route.recommendations = self._generate_recommendations(best_route)
        
        return best_route
    
    async def _get_base_routes(
        self,
        origin_lat: float,
        origin_lon: float,
        dest_lat: float,
        dest_lon: float
    ) -> List[Dict]:
        """Get base routes from GraphHopper and Valhalla"""
        routes = []
        
        # GraphHopper route
        try:
            gh_response = await self.graphhopper_client.get(
                "/route",
                params={
                    "point": [f"{origin_lat},{origin_lon}", f"{dest_lat},{dest_lon}"],
                    "type": "json",
                    "algorithm": "alternative_route",
                    "alternative_route.max_paths": 3
                }
            )
            if gh_response.status_code == 200:
                gh_data = gh_response.json()
                if gh_data.get("paths"):
                    for path in gh_data["paths"][:3]:
                        routes.append({
                            'provider': 'graphhopper',
                            'distance': path.get('distance', 0) / 1000,
                            'time': path.get('time', 0) / 1000,
                            'geometry': path.get('points', {}),
                            'instructions': path.get('instructions', [])
                        })
        except:
            pass
        
        # Valhalla route
        try:
            vh_response = await self.valhalla_client.post(
                "/route",
                json={
                    "locations": [
                        {"lat": origin_lat, "lon": origin_lon},
                        {"lat": dest_lat, "lon": dest_lon}
                    ],
                    "costing": "auto",
                    "alternates": 2
                }
            )
            if vh_response.status_code == 200:
                vh_data = vh_response.json()
                if vh_data.get("trip"):
                    trip = vh_data["trip"]
                    routes.append({
                        'provider': 'valhalla',
                        'distance': trip.get('summary', {}).get('length', 0),
                        'time': trip.get('summary', {}).get('time', 0),
                        'geometry': trip.get('legs', [{}])[0].get('shape', ''),
                        'instructions': trip.get('legs', [{}])[0].get('maneuvers', [])
                    })
        except:
            pass
        
        return routes
    
    async def _build_state(
        self,
        curr_lat: float,
        curr_lon: float,
        dest_lat: float,
        dest_lon: float,
        route: Dict,
        preferences: Dict
    ) -> np.ndarray:
        """Build state representation for RL agent"""
        state = []
        
        # Distance and position
        distance_remaining = route['distance']
        state.extend([
            curr_lat / 90.0,  # Normalize
            curr_lon / 180.0,
            dest_lat / 90.0,
            dest_lon / 180.0,
            distance_remaining / 100.0  # Normalize by max expected distance
        ])
        
        # Time features
        from datetime import datetime
        now = datetime.now()
        state.extend([
            now.hour / 24.0,
            now.weekday() / 7.0,
            float(8 <= now.hour <= 11 or 17 <= now.hour <= 21)  # Peak hour
        ])
        
        # Traffic level (from cache or estimation)
        traffic_level = await self._get_traffic_level(curr_lat, curr_lon)
        state.append(traffic_level)
        
        # Weather
        weather_impact = await self._get_weather_impact(curr_lat, curr_lon)
        state.append(weather_impact)
        
        # Road quality estimation
        road_quality = 0.7  # Default
        state.append(road_quality)
        
        # Driver preferences
        state.extend([
            preferences.get('prefer_highways', 0.5),
            preferences.get('avoid_tolls', 0.3),
            preferences.get('comfort_priority', 0.6),
            preferences.get('speed_priority', 0.7)
        ])
        
        # Route characteristics
        state.extend([
            route['distance'] / 100.0,
            route['time'] / 3600.0,  # Normalize to hours
            float(route['provider'] == 'graphhopper')
        ])
        
        # Pad to 64 dimensions
        while len(state) < 64:
            state.append(0.0)
        
        return np.array(state[:64], dtype=np.float32)
    
    async def _get_traffic_level(self, lat: float, lon: float) -> float:
        """Get traffic level from cache"""
        if self.redis:
            traffic_key = f"traffic:{lat:.2f}:{lon:.2f}"
            traffic = await self.redis.get(traffic_key)
            if traffic:
                return float(traffic) / 10.0  # Normalize 0-10 to 0-1
        return 0.5  # Default medium traffic
    
    async def _get_weather_impact(self, lat: float, lon: float) -> float:
        """Get weather impact score"""
        if self.redis:
            weather_key = f"weather:{lat:.2f}:{lon:.2f}"
            weather_data = await self.redis.get(weather_key)
            if weather_data:
                import json
                data = json.loads(weather_data)
                # Calculate impact: rain, fog, heat
                impact = 0.0
                if data.get('condition') == 'rain':
                    impact += 0.3
                if data.get('fog', False):
                    impact += 0.2
                if data.get('temperature', 25) > 40:
                    impact += 0.1
                return min(1.0, impact)
        return 0.0
    
    async def _apply_rl_optimizations(
        self,
        base_route: Dict,
        action: int,
        speed: float,
        preferences: Dict
    ) -> OptimizedRoute:
        """Apply RL agent's optimizations to base route"""
        
        # Segment breakdown
        segments = []
        total_distance = base_route['distance']
        base_time = base_route['time']
        
        # Create segments (simplified)
        num_segments = min(10, max(3, int(total_distance / 5)))  # One segment per 5km
        for i in range(num_segments):
            segment = {
                'id': i,
                'distance_km': total_distance / num_segments,
                'road_quality': 'good',
                'traffic_level': 'moderate',
                'speed_limit': 60,
                'recommended_speed': min(speed, 60),
                'toll': 0.0
            }
            segments.append(segment)
        
        # Calculate metrics
        traffic_multiplier = 1.3  # Indian traffic impact
        estimated_time_with_traffic = base_time * traffic_multiplier
        
        # Fuel consumption (L/100km)
        fuel_per_100km = 6.0  # Average for car
        fuel_consumption = (total_distance / 100) * fuel_per_100km
        
        # Toll costs
        toll_cost = 0.0
        if total_distance > 50:
            toll_cost = (total_distance / 100) * 50  # ₹50 per 100km average
        
        # Comfort score (0-1)
        comfort_score = 0.8 - (traffic_multiplier - 1.0) * 0.5
        
        # Safety score (0-1)
        safety_score = 0.85
        
        return OptimizedRoute(
            segments=segments,
            total_distance=total_distance,
            estimated_time=base_time / 60,  # Convert to minutes
            estimated_time_with_traffic=estimated_time_with_traffic / 60,
            fuel_consumption=fuel_consumption,
            toll_cost=toll_cost,
            comfort_score=comfort_score,
            safety_score=safety_score,
            total_reward=0.0,  # Will be calculated
            warnings=[],
            recommendations=[]
        )
    
    def _calculate_reward(self, route: OptimizedRoute, preferences: Dict) -> float:
        """Calculate reward for RL training"""
        # Multi-objective reward
        time_reward = -route.estimated_time_with_traffic / 60  # Negative time
        fuel_reward = -route.fuel_consumption  # Negative fuel
        comfort_reward = route.comfort_score * 10
        safety_reward = route.safety_score * 10
        cost_reward = -route.toll_cost / 100
        
        # Weighted combination based on preferences
        total_reward = (
            time_reward * preferences.get('speed_priority', 0.7) +
            fuel_reward * 0.2 +
            comfort_reward * preferences.get('comfort_priority', 0.6) +
            safety_reward * 0.15 +
            cost_reward * (1.0 - preferences.get('avoid_tolls', 0.3))
        )
        
        route.total_reward = total_reward
        return total_reward
    
    def _generate_warnings(self, route: OptimizedRoute) -> List[str]:
        """Generate warnings for the route"""
        warnings = []
        
        if route.estimated_time_with_traffic > route.estimated_time * 1.5:
            warnings.append("⚠️ Heavy traffic expected - Consider alternate timing")
        
        if route.toll_cost > 200:
            warnings.append(f"💰 High toll cost: ₹{route.toll_cost:.0f}")
        
        if route.comfort_score < 0.6:
            warnings.append("🚗 Road conditions may be challenging")
        
        if route.total_distance > 100:
            warnings.append("⛽ Long distance - Ensure sufficient fuel")
        
        return warnings
    
    def _generate_recommendations(self, route: OptimizedRoute) -> List[str]:
        """Generate recommendations"""
        recommendations = []
        
        if route.estimated_time_with_traffic > 120:
            recommendations.append("☕ Recommended: Take a break every 2 hours")
        
        recommendations.append(f"⏱️ Best departure time: Early morning (6-7 AM) or post-lunch (2-4 PM)")
        
        if route.toll_cost > 0:
            recommendations.append(f"💳 Keep FASTag ready - ₹{route.toll_cost:.0f} toll cost")
        
        recommendations.append(f"📱 Share live location with family/friends for safety")
        
        return recommendations
    
    async def close(self):
        """Close connections"""
        await self.graphhopper_client.aclose()
        await self.valhalla_client.aclose()
        if self.redis:
            self.redis.close()
            await self.redis.wait_closed()

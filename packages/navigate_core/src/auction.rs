use libm::powf;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct DriverBid {
    pub driver_id: u64,
    pub amount: f32,
    pub eta_seconds: f32,
    pub distance_km: f32,
    pub rating: f32,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct AuctionAssignment {
    pub driver_id: u64,
    pub score: f32,
}

pub fn solve_auction(bids: &[DriverBid]) -> Option<AuctionAssignment> {
    let mut best_driver_id = 0u64;
    let mut best_score = core::f32::NEG_INFINITY;
    let mut found = false;

    for bid in bids {
        let amount = bid.amount;
        let eta = bid.eta_seconds;
        let distance = bid.distance_km;
        let rating = bid.rating;

        if !amount.is_finite()
            || !eta.is_finite()
            || !distance.is_finite()
            || !rating.is_finite()
        {
            continue;
        }

        if amount <= 0.0 || eta < 0.0 || distance < 0.0 || rating < 0.0 {
            continue;
        }

        let rating_boost = powf(rating, 2.0);
        let eta_penalty = 1.0 + (eta / 60.0);
        let distance_penalty = 1.0 + distance;
        let denom = amount * eta_penalty * distance_penalty;

        if !denom.is_finite() || denom <= 0.0 {
            continue;
        }

        let score = rating_boost / denom;

        if score.is_finite() && (score > best_score || !found) {
            best_score = score;
            best_driver_id = bid.driver_id;
            found = true;
        }
    }

    if found {
        Some(AuctionAssignment {
            driver_id: best_driver_id,
            score: best_score,
        })
    } else {
        None
    }
}

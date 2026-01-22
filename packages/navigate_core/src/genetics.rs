#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Genome {
    genes: u64,
}

impl Genome {
    pub const BIT_COUNT: u8 = 64;

    pub const fn new(genes: u64) -> Self {
        Self { genes }
    }

    pub const fn as_u64(&self) -> u64 {
        self.genes
    }

    pub fn get_bit(&self, index: u8) -> Option<bool> {
        if index >= Self::BIT_COUNT {
            return None;
        }

        Some(((self.genes >> index) & 1) == 1)
    }

    pub fn set_bit(&mut self, index: u8, value: bool) -> Option<()> {
        if index >= Self::BIT_COUNT {
            return None;
        }

        if value {
            self.genes |= 1u64 << index;
        } else {
            self.genes &= !(1u64 << index);
        }

        Some(())
    }

    pub fn flip_bit(&mut self, index: u8) -> Option<bool> {
        if index >= Self::BIT_COUNT {
            return None;
        }

        self.genes ^= 1u64 << index;
        self.get_bit(index)
    }

    pub fn hamming_distance(&self, other: &Self) -> u32 {
        (self.genes ^ other.genes).count_ones()
    }

    pub fn crossover(&self, other: &Self, split: u8) -> Option<Self> {
        if split > Self::BIT_COUNT {
            return None;
        }

        let left_mask = if split == 64 {
            u64::MAX
        } else if split == 0 {
            0
        } else {
            (1u64 << split) - 1
        };

        let right_mask = !left_mask;
        Some(Self {
            genes: (self.genes & left_mask) | (other.genes & right_mask),
        })
    }
}

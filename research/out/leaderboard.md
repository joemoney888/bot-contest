# Research bot leaderboard (paper only, no orders)

Updated 2026-12-01 20:17 UTC. Generation 374, 10164 strategies tested over 90 instruments. 
Multiple-testing note: with 10164 candidates tried, a single in-sample result needs |t| of about 4.3 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION ema_cross {"fast": 40, "slow": 110, "k_atr": 3.592, "tgt": 1.957, "hold": 48, "fade": 1, "htf": 1, "htf_w": 2} | 159 / +0.165 | 68 / +0.167 | 42 / +0.026 | 0 / +0.000 | +0.00 |
| 3 | ema_cross {"fast": 38, "slow": 114, "k_atr": 3.592, "tgt": 1.772, "hold": 59, "fade": 1, "htf": 1, "htf_w": 2} | 155 / +0.162 | 69 / +0.169 | 48 / -0.161 | 0 / +0.000 | +0.00 |
| 4 | ema_cross {"fast": 40, "slow": 109, "k_atr": 3.57, "tgt": 1.957, "hold": 51, "fade": 1, "htf": 1, "htf_w": 2} | 156 / +0.162 | 70 / +0.179 | 44 / -0.029 | 0 / +0.000 | +0.00 |
| 5 | ema_cross {"fast": 39, "slow": 110, "k_atr": 3.592, "tgt": 1.758, "hold": 54, "fade": 1, "htf": 1, "htf_w": 2} | 159 / +0.161 | 70 / +0.168 | 44 / -0.020 | 0 / +0.000 | +0.00 |
| 6 | ema_cross {"fast": 40, "slow": 108, "k_atr": 3.57, "tgt": 1.957, "hold": 51, "fade": 1, "htf": 1, "htf_w": 2} | 161 / +0.161 | 70 / +0.199 | 43 / -0.025 | 0 / +0.000 | +0.00 |
| 7 | ema_cross {"fast": 39, "slow": 107, "k_atr": 3.506, "tgt": 1.799, "hold": 59, "fade": 1, "htf": 1, "htf_w": 2} | 163 / +0.165 | 72 / +0.159 | 42 / -0.062 | 0 / +0.000 | +0.00 |
| 8 | ema_cross {"fast": 40, "slow": 111, "k_atr": 3.592, "tgt": 2.293, "hold": 48, "fade": 1, "htf": 1, "htf_w": 2} | 155 / +0.158 | 67 / +0.158 | 43 / +0.012 | 0 / +0.000 | +0.00 |
| 9 | ema_cross {"fast": 40, "slow": 106, "k_atr": 3.592, "tgt": 1.957, "hold": 48, "fade": 1, "htf": 1, "htf_w": 2} | 163 / +0.158 | 72 / +0.158 | 43 / -0.054 | 0 / +0.000 | +0.00 |
| 10 | ema_cross {"fast": 38, "slow": 113, "k_atr": 3.592, "tgt": 1.745, "hold": 59, "fade": 1, "htf": 1, "htf_w": 2} | 157 / +0.157 | 70 / +0.178 | 48 / -0.160 | 0 / +0.000 | +0.00 |
| 11 | ema_cross {"fast": 38, "slow": 108, "k_atr": 3.506, "tgt": 1.799, "hold": 59, "fade": 1, "htf": 1, "htf_w": 2} | 167 / +0.156 | 74 / +0.162 | 42 / -0.071 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.

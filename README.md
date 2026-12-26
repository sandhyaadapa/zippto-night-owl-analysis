# Zippto Night Owl — Round 2 Analysis

Executive analytics and unit-economics review for **Zippto Night Owl** (00:00–04:00 IST) covering 16 weeks of data (`3 Aug – 22 Nov 2026`; night launch: `28 Sep 2026`).

## Deliverables
- **`1797833337810-zippto_night_owl_v1.1/analyze.py`**: Data cleaning, UTC-to-IST timezone conversion, `-R` refund linking, and computation of all 12 business questions.
- **`1797833337810-zippto_night_owl_v1.1/app.py`**: Interactive zero-login Streamlit dashboard.
- **`requirements.txt`**: Python dependencies (`streamlit`, `pandas`, `plotly`).

## Key Findings (12 Business Questions)
1. **Delivered orders after cleaning (16 weeks):** `316,981`
2. **Net GMV by city since launch:** Bengaluru (`₹32.12M`), Mumbai (`₹29.16M`), Gurugram (`₹17.02M`), Hyderabad (`₹16.82M`)
3. **Night order share since launch:** `16.89%` (`29,343 / 173,726`)
4. **AOV (GMV) since launch:** Night `₹475.08` vs. Day `₹575.30`
5. **On-time % since launch:** Night `80.31%` vs. Day `66.58%`
6. **Contribution margin / order:** Night `-₹21.52` (pre-store `₹48.71`, fixed store cost/order `₹70.23`) vs. Day `₹97.17`
7. **Most negative night CM / order city:** Hyderabad (`-₹52.14`), followed by Gurugram (`-₹50.65`), Mumbai (`-₹9.41`), Bengaluru (`-₹1.77`)
8. **Night repeat rate (2+ night orders):** `85.72%` (`7,687 / 8,968`)
9. **Refund rate since launch:** Night `2.72%` vs. Day `1.81%`
10. **Duplicate order rows removed:** `3,702`
11. **Raw rows stamped in UTC:** `102,224` (`legacy_pos`)
12. **Free delivery experiment lift:** `+14.85%` (`0.7467` vs. `0.6501` night orders/user)
13.

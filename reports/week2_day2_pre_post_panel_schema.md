# Week 2 Day 2: Pre/Post Treatment Panel

## Project
Causal Inference & Synthetic Control Engine for Algorithmic Pricing

## Owner
Sandeep Pal — Member 2

## Input
`C:\Users\sande\OneDrive\Desktop\Project_1_Algorithmic_Pricing\outputs\week2_day1_modeling_panel_candidate.csv`

## Standardized fields
- `date`: parsed observation date, normalized to daily frequency.
- `market_id`: standardized market or region identifier.
- `product_id`: standardized product identifier when available.
- `outcome`: numeric version of the team-approved outcome KPI.
- `period`: PRE, POST, UNKNOWN, or UNASSIGNED.
- `post_treatment`: 0 before intervention, 1 on/after intervention, missing if not configured.
- `is_treated_market`: treated-market membership, missing if not configured.
- `treatment`: treated-market and post-intervention interaction, when configured.
- `days_from_intervention`: signed day difference from the intervention date.

## Panel key
`date, market_id, product_id`

## Configuration
- Intervention date: NOT CONFIGURED
- Treated market IDs: NOT CONFIGURED

## Duplicate handling
Duplicate panel keys are exported for review. The script does not silently aggregate or delete duplicate records.

## Important limitations
- The intervention date and treated markets must be approved by the team.
- The outcome KPI must reflect the agreed causal question.
- Competitor price is not automatically treated as the outcome.
- If intervention settings are missing, the period is UNASSIGNED and separate pre/post files are not created.
- Review missing values, duplicate keys, and date coverage before using the panel for modeling.

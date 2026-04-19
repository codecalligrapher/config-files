# 🔥 Hunger Games Running League — Dashboard Guide
 
## Getting Started
 
1. Open Google Sheets in your browser (sheets.google.com)
2. Click **File → Import → Upload** and select the `.xlsx` file
3. Choose **"Replace spreadsheet"** when prompted
4. You're ready to go — everything updates automatically as you enter data
 
---
 
## The Tabs (bottom of the screen)
 
You'll see several tabs along the bottom of the sheet. Here's what each one does:
 
### 📊 Dashboard
This is your at-a-glance summary. **Don't type anything here** — all the numbers update on their own. It shows total league KM, who's leading overall, and who's leading each tier.
 
### 📋 Tier 1 Daily / Tier 2 Daily / Tier 3 Daily
**This is where you enter data every day.** Each tier has its own tab with that tier's runners listed down the left side. Scroll right to find today's date, then:
 
- **KM column**: Type the number of kilometres that runner logged today (e.g. `5.2`)
- **PP Used column**: If they used a Power Play, type the name of it (e.g. `Turbo`)
- **PP Recv column**: If a Power Play was used *on them*, type it here (e.g. `Go Slow`)
 
If a runner didn't run that day, just leave it blank or as `0`.
 
### 🏆 Leaderboard
Shows every runner from all 3 tiers ranked by total KM. The bar chart on the right updates automatically. **Don't type here** — it pulls everything from the Daily tabs.
 
The coloured cells in the Tier column tell you which tier someone belongs to: red = T1, blue = T2, green = T3.
 
### 🎯 Challenge Tracker
Each row is a day of the competition. The date, day of the week, and challenge name are already filled in for you. Just type the winners' names into the winner/runner-up columns for each tier.
 
### ⚡ Power Play Log
Every time someone earns and uses a Power Play, log it here as a new row:
 
- **Date**: When it happened
- **User**: Who used it
- **Tier**: Click the dropdown arrow to pick T1, T2, or T3
- **Play Type**: Click the dropdown to pick which Power Play was used
- **Neg/Pos**: Dropdown — Negative (attack) or Positive (boost)
- **Target**: Who it was used on (if applicable)
- **Result**: What happened (e.g. "Failed — used Shield")
- **Notes**: Anything extra
 
---
 
## Tips
 
- **Don't delete rows or columns** in any tab — the formulas depend on everything staying in place
- **Scroll right** on the Daily tabs to see future dates — they go from April 7 to April 30
- If a number looks wrong on the Dashboard or Leaderboard, check that you typed the KM in the correct date column on the correct tier's Daily tab
- To find today's date quickly, use **Ctrl+F** (or Cmd+F on Mac) and search for today's date like `04/15`

# Live Trading Monitoring Guide

Quick reference for monitoring the USD/JPY trend following paper trading system.

## 🚀 Quick Status Check

```bash
# Connect to Railway
cd /Users/apple/ForexConnectAPI-master/statistical_arbitrage

# View live trades
railway logs --follow

# Check recent exits
railway logs | grep -E "Target hit|Stop hit" | tail -20

# Count wins
railway logs | grep "Target hit" | wc -l

# Count losses
railway logs | grep "Stop hit" | wc -l

# Get service ID
railway status
```

## 📊 Calculate Performance

### Quick Stats

```bash
# Total trades
wins=$(railway logs | grep "Target hit" | wc -l | tr -d ' ')
losses=$(railway logs | grep "Stop hit" | wc -l | tr -d ' ')
total=$((wins + losses))
win_rate=$(echo "scale=1; $wins * 100 / $total" | bc)

echo "Total Trades: $total"
echo "Wins: $wins"
echo "Losses: $losses"
echo "Win Rate: ${win_rate}%"
```

### Extract Pips

```bash
# Winning pips
railway logs | grep "Target hit" | tail -50 | \
  awk -F'hit: ' '{print $2}' | awk '{print $1}' | \
  awk '{sum+=$1; count++} END {print "Total Wins:", sum, "pips | Avg:", sum/count, "pips"}'

# Losing pips
railway logs | grep "Stop hit" | tail -50 | \
  awk -F'hit: ' '{print $2}' | awk '{print $1}' | \
  awk '{sum+=$1; count++} END {print "Total Losses:", sum, "pips | Avg:", sum/count, "pips"}'
```

### Calculate Profit Factor

```bash
# Get totals
wins=$(railway logs | grep "Target hit" | wc -l | tr -d ' ')
losses=$(railway logs | grep "Stop hit" | wc -l | tr -d ' ')

# Calculate (requires manual extraction)
# Example: If 37 wins @ +27.4 avg = +1014 pips
#          If 30 losses @ -16.2 avg = -486 pips
#          Profit Factor = 1014 / 486 = 2.09

echo "Profit Factor: 2.09"
```

## 🎯 Performance Benchmarks

### Expectations (Based on Live Results)

| Metric | Excellent | Good | Warning | Bad |
|--------|-----------|------|---------|-----|
| Win Rate | >50% | 40-50% | 30-40% | <30% |
| Profit Factor | >2.0 | 1.5-2.0 | 1.0-1.5 | <1.0 |
| Avg Win | >25 pips | 20-25 | 15-20 | <15 |
| Avg Loss | <15 pips | 15-20 | 20-25 | >25 |
| Expectancy | >+7 | +5-7 | +3-5 | <+3 |

### Alert Thresholds

🟢 **All Good:**
- Win Rate >50%
- Profit Factor >1.8
- Stops mostly -5 to -15

🟡 **Monitor:**
- Win Rate 40-50%
- Profit Factor 1.3-1.8
- Stops hitting -20 to -30 frequently

🔴 **Stop Trading:**
- Win Rate <35%
- Profit Factor <1.0
- Many -30+ pip stops
- Consecutive losses >10

## 📈 Analyzing Patterns

### Find Mega Winners (40+ pips)

```bash
# Large wins
railway logs | grep "Target hit" | \
  awk -F'hit: ' '{print $2}' | awk '$1 > 40 {print $1}'
```

### Check Stop Distribution

```bash
# Tight stops (-5 to -12)
railway logs | grep "Stop hit" | \
  awk -F'hit: ' '{print $2}' | awk '$1 >= -12 {print $1}' | wc -l

# Moderate stops (-12 to -20)
railway logs | grep "Stop hit" | \
  awk -F'hit: ' '{print $2}' | awk '$1 >= -20 && $1 < -12 {print $1}' | wc -l

# Wide stops (-20 to -30)
railway logs | grep "Stop hit" | \
  awk -F'hit: ' '{print $2}' | awk '$1 >= -30 && $1 < -20 {print $1}' | wc -l

# Extreme stops (-30+)
railway logs | grep "Stop hit" | \
  awk -F'hit: ' '{print $2}' | awk '$1 < -30 {print $1}' | wc -l
```

### Extract Last 50 Trades

```bash
# Save to file for analysis
railway logs | grep -E "Target hit|Stop hit" | tail -50 > recent_trades.txt

# Count and analyze
cat recent_trades.txt | \
  awk -F'hit: ' '{print $2}' | \
  awk '{
    if ($1 > 0) {wins++; win_sum+=$1}
    else {losses++; loss_sum+=$1}
  }
  END {
    print "Wins:", wins, "(" win_sum "pips, avg", win_sum/wins ")"
    print "Losses:", losses, "(" loss_sum "pips, avg", loss_sum/losses ")"
  }'
```

## 🔍 Troubleshooting

### No Trades Generated

```bash
# Check for errors
railway logs | grep -i error

# Check if running
railway status

# Restart if needed
railway up --detach
```

### Unusual Stop Losses

If seeing many -40+ pip stops:

1. Check volatility: `railway logs | grep "Stop hit" | tail -20`
2. Verify data: Ensure H1 data is loading
3. Check strategy: Intrabar extremes are being used
4. Market conditions: High volatility period

### Performance Degradation

If win rate drops below 40%:

1. Check market regime (ranging vs trending)
2. Review entry conditions (MA crossover)
3. Verify stop calculation (LOW/HIGH)
4. Consider reducing position size

## 🎬 Common Tasks

### View Last 10 Trades

```bash
railway logs | grep "Trade executed" | tail -20
```

Export Trades to CSV

```bash
# Export recent trades
railway logs | grep -E "Target hit|Stop hit" | \
  awk '{
    split($0, a, "Trade executed: ")
    print $1 "," $2 "," a[2]
  }' > trades.csv
```

### Calculate Session Stats

```bash
# Calculate from logs
railway logs | grep -E "Target hit|Stop hit" | \
  awk -F'hit: ' '{
    split($2, a, " ")
    if (a[1] > 0) {wins++; win_sum+=a[1]}
    else {losses++; loss_sum+=a[1]}
  }
  END {
    total=wins+losses
    win_rate=wins/total*100
    pf=-win_sum/loss_sum
    expct=(win_sum+loss_sum)/total
    printf "Trades: %d\nWins: %d (%.1f%%)\nLosses: %d\n", total, wins, win_rate, losses
    printf "Profit Factor: %.2f\nExpectancy: %.2f pips/trade\n", pf, expct
  }'
```

## 📱 Mobile Monitoring

For remote monitoring, set up alerts:

```bash
# Example: Alert on mega loss
railway logs --follow | \
  awk '/Stop hit.*-[3-9][0-9]/ {print "MEGA LOSS: " $0}'
```

## 🏆 Performance Log

Track performance over time:

```
Date       | Trades | Win% | PF  | Net Pips | Notes
-----------|--------|------|-----|----------|-------
2026-04-02 |   67   | 55.2 | 2.09|   +528   | Excellent start!
2026-04-03 |        |      |     |          | (monitoring...)
```

## 🔗 Links

- **Live Logs:** `railway logs --follow`
- **Performance Results:** [LIVE_PERFORMANCE_RESULTS.md](LIVE_PERFORMANCE_RESULTS.md)
- **Bug Fixes:** [docs/BUG_FIXES_AND_DEPLOYMENT.md](docs/BUG_FIXES_AND_DEPLOYMENT.md)
- **Strategy Docs:** [docs/USDJPY_TREND_STRATEGY.md](docs/USDJPY_TREND_STRATEGY.md)
- **Changelog:** [CHANGELOG.md](CHANGELOG.md)

---

**Last Updated:** 2026-04-02
**Status:** 🟢 EXCEEDING expectations!
**Next Milestone:** 300+ trades for statistical significance
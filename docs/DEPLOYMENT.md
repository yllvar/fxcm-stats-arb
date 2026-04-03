# Deployment Guide

Complete guide to deploying the Statistical Arbitrage Trading System on Railway.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     Railway Cloud                           │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Docker Container                        │   │
│  │  ┌─────────────────────────────────────────────┐   │   │
│  │  │  Python Application                         │   │   │
│  │  │  - Paper Trading Engine                     │   │   │
│  │  │  - Data Stream Simulator                    │   │   │
│  │  │  - Performance Tracker                      │   │   │
│  │  └─────────────────────────────────────────────┘   │   │
│  │                    ↓                                 │   │
│  │  ┌─────────────────────────────────────────────┐   │   │
│  │  │  Data Layer                                 │   │   │
│  │  │  - Historical CSV Files                     │   │   │
│  │  │  - Results Storage                          │   │   │
│  │  └─────────────────────────────────────────────┘   │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## Prerequisites

### Required Accounts
- [Railway Account](https://railway.app) (free tier available)
- GitHub Account (for repository hosting)

### Required Tools
- Node.js 18+ (for Railway CLI)
- Docker (optional, for local testing)

## Step-by-Step Deployment

### 1. Install Railway CLI

```bash
# Using npm (recommended)
npm install -g @railway/cli

# Verify installation
railway --version
```

### 2. Login to Railway

```bash
railway login
```

This opens a browser for authentication.

### 3. Initialize Project

```bash
cd statistical_arbitrage
railway init
```

Follow the prompts:
- Project name: `forex-paper-trading`
- Environment: `production`

### 4. Configure Service

Create `railway.json` (already included):

```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "build": {
    "builder": "DOCKERFILE",
    "dockerfilePath": "Dockerfile"
  },
  "deploy": {
    "startCommand": "python run_paper_trading.py --bars 10000 --speed 1 --no-dashboard",
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 3
  }
}
```

### 5. Deploy

```bash
# Deploy with logs
railway up

# Deploy in background
railway up --detach
```

### 6. Verify Deployment

```bash
# Check status
railway status

# View logs
railway logs
```

## Docker Configuration

### Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc g++ && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p results paper_trading_results logs

# Environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Default command
CMD ["python", "run_paper_trading.py", "--bars", "10000", "--speed", "1", "--no-dashboard"]
```

### Building Locally (Optional)

```bash
# Build image
docker build -t forex-paper-trading .

# Run container
docker run -v $(pwd)/results:/app/results forex-paper-trading

# Check logs
docker logs <container-id>
```

## Environment Variables

### Optional Configuration

Set these in Railway dashboard or via CLI:

```bash
# Trading parameters
railway variables set INITIAL_CAPITAL=10000
railway variables set POSITION_SIZE=0.10

# Logging
railway variables set LOG_LEVEL=INFO

# Data paths
railway variables set DATA_DIR=/app/data
railway variables set RESULTS_DIR=/app/results
```

### Viewing Variables

```bash
railway variables
```

## Monitoring

### Railway Dashboard

Access your project at:
```
https://railway.com/project/<project-id>
```

Features:
- **Logs**: Real-time log streaming
- **Metrics**: CPU, Memory usage
- **Deployments**: Version history
- **Settings**: Environment variables

### CLI Monitoring

```bash
# Stream logs
railway logs --follow

# Check service status
railway status

# View deployment history
railway deployment list
```

### Custom Monitoring Script

Create `scripts/monitor_railway.sh`:

```bash
#!/bin/bash
while true; do
    clear
    echo "=== Railway Paper Trading Monitor ==="
    echo ""
    railway logs --tail 20
    echo ""
    echo "=== Service Status ==="
    railway status
    sleep 30
done
```

## Deployment Strategies

### Strategy 1: Single Service (Current)

Simple deployment with one service running paper trading.

**Pros:**
- Easy to manage
- Low resource usage
- Free tier compatible

**Cons:**
- No redundancy
- Limited monitoring

### Strategy 2: Multi-Environment

Deploy staging and production environments:

```bash
# Create staging
railway environment create staging

# Deploy to staging
railway up --environment staging

# Promote to production
railway environment production
```

### Strategy 3: CI/CD Integration

Connect to GitHub for automatic deployments:

1. **Push to GitHub**
```bash
git add .
git commit -m "Update strategy parameters"
git push origin main
```

2. **Configure Railway GitHub Integration**
   - Go to Railway Dashboard
   - Settings → GitHub
   - Enable auto-deploy on push

## Scaling

### Vertical Scaling

Upgrade Railway plan for more resources:

```bash
# Check current plan
railway plan

# Upgrade (via dashboard)
# Settings → Plan
```

### Horizontal Scaling

Run multiple instances:

```bash
# Instance 1: EUR/USD strategy
railway service create eurusd-strategy
railway up --service eurusd-strategy

# Instance 2: GBP/USD strategy  
railway service create gbpusd-strategy
railway up --service gbpusd-strategy
```

## Data Management

### Persistent Storage

Railway uses ephemeral storage. For persistent data:

**Option 1: GitHub Repository**
```bash
# Commit results
git add paper_trading_results/
git commit -m "Add trading results"
git push
```

**Option 2: External Storage**
```bash
# AWS S3
pip install boto3
# Configure AWS credentials as environment variables
```

**Option 3: Railway Volumes** (Paid feature)
```json
{
  "deploy": {
    "volumes": [
      {
        "mountPath": "/app/results",
        "size": "1GB"
      }
    ]
  }
}
```

### Data Sync Script

Create `scripts/sync_results.sh`:

```bash
#!/bin/bash
# Sync results to GitHub
git add paper_trading_results/
git commit -m "Update results $(date)"
git push

# Or sync to S3
aws s3 sync paper_trading_results/ s3://your-bucket/results/
```

## Troubleshooting

### Issue: Build Fails

**Symptoms:**
```
Error: Docker build failed
```

**Solutions:**
1. Check Dockerfile syntax
2. Verify requirements.txt
3. Check build logs: `railway logs --build`

### Issue: Container Crashes

**Symptoms:**
```
Service keeps restarting
```

**Solutions:**
1. Check application logs: `railway logs`
2. Verify data files exist
3. Check memory limits

### Issue: No Logs

**Symptoms:**
```
railway logs returns nothing
```

**Solutions:**
1. Ensure PYTHONUNBUFFERED=1
2. Wait a few minutes after deploy
3. Check service is running: `railway status`

## Security

### Credentials

Never hardcode credentials. Use environment variables:

```python
import os

FXCM_USERNAME = os.getenv('FXCM_USERNAME', 'default_username')
FXCM_PASSWORD = os.getenv('FXCM_PASSWORD', 'default_password')
```

Set in Railway:
```bash
railway variables set FXCM_USERNAME=your_username
railway variables set FXCM_PASSWORD=your_password
```

### Access Control

Railway provides:
- **Team Management**: Add team members
- **Role-Based Access**: Admin, Developer, Viewer
- **Audit Logs**: Track changes

## Cost Optimization

### Free Tier Limits

- 500 hours/month execution
- 1 GB RAM
- 1 vCPU
- 1 GB storage

### Cost Monitoring

```bash
# Check usage
railway usage

# Set spending limit (dashboard)
# Settings → Billing → Spending Limit
```

### Optimization Tips

1. **Use `--detach`** for background runs
2. **Stop when not needed** to save hours
3. **Optimize data loading** to reduce memory
4. **Use H1 data** instead of M1 to reduce CPU

## Backup & Recovery

### Backup Strategy

1. **Code**: Git repository
2. **Results**: GitHub or cloud storage
3. **Configuration**: Railway dashboard

### Recovery Steps

```bash
# 1. Re-deploy from Git
railway up

# 2. Restore results
git pull origin main

# 3. Restart service
railway service restart
```

## Troubleshooting Deployment

### Issue: Build Timeout

```
Error: Build exceeded timeout
```

**Solution:**
```dockerfile
# Optimize Dockerfile
# - Use multi-stage builds
# - Minimize layers
# - Use .dockerignore
```

### Issue: Out of Memory

```
Error: Process killed (OOM)
```

**Solution:**
```bash
# Reduce data size
# Use fewer bars in paper trading
railway variables set MAX_BARS=5000
```

### Issue: Data Not Found

```
Error: FileNotFoundError: data/EURUSD/...
```

**Solution:**
```bash
# Ensure data is in Git repo
git add data/
git commit -m "Add data files"
git push
```

## Advanced Configuration

### Custom Start Command

```bash
# Run with specific parameters
railway variables set START_COMMAND="python run_paper_trading.py --bars 5000 --speed 5"

# Update railway.json
{
  "deploy": {
    "startCommand": "python run_paper_trading.py --bars 5000 --speed 5 --no-dashboard"
  }
}
```

### Health Checks

Add health check endpoint (for future):

```python
# health.py
from flask import Flask
app = Flask(__name__)

@app.route('/health')
def health():
    return {'status': 'healthy'}

if __name__ == '__main__':
    app.run(port=8080)
```

## Next Steps

1. **Deploy**: Follow steps above
2. **Monitor**: Watch logs for 24 hours
3. **Analyze**: Review performance metrics
4. **Optimize**: Adjust parameters if needed
5. **Scale**: Consider multiple instances

## Support

- **Railway Docs**: https://docs.railway.app
- **Railway Discord**: https://discord.gg/railway
- **Project Issues**: GitHub Issues

# Cloud Deployment Guide

Deploy your OANDA Trading Bot to the cloud for 24/7 automated trading.

## Quick Deploy Options

### Option 1: Railway (Recommended - Easy & Free Tier)

1. **Fork/Push repo to GitHub**

2. **Go to [Railway.app](https://railway.app)**
   - Sign in with GitHub
   - Click "New Project" → "Deploy from GitHub repo"
   - Select your `oanda-trading-bot` repository

3. **Set Environment Variables**
   - Click on your service → "Variables"
   - Add:
     ```
     OANDA_API_KEY=cf93f0df4a291de883fb7d814d6017aa-66d2b875d1df146daae9d1e6492d20f4
     OANDA_ACCOUNT_ID=101-001-30721133-001
     OANDA_ENVIRONMENT=practice
     ```

4. **Deploy** - Railway will auto-build and start the bot

5. **View Logs** - Click "Deployments" → "View Logs"

---

### Option 2: Render (Free Tier Available)

1. **Go to [Render.com](https://render.com)**
   - Sign in with GitHub
   - Click "New" → "Background Worker"
   - Connect your repository

2. **Configure**
   - Name: `oanda-trading-bot`
   - Environment: Docker
   - Dockerfile Path: `./Dockerfile`

3. **Set Environment Variables**
   - Add the same variables as above

4. **Create Worker** - Render will deploy automatically

---

### Option 3: DigitalOcean App Platform

1. **Go to [DigitalOcean Apps](https://cloud.digitalocean.com/apps)**
   - Click "Create App" → Select GitHub repo
   - Choose "Worker" (not Web Service)

2. **Set Environment Variables** in the UI

3. **Deploy**

---

### Option 4: Docker on Any VPS

```bash
# SSH into your VPS
ssh user@your-server-ip

# Clone the repo
git clone https://github.com/YOUR_USERNAME/oanda-trading-bot.git
cd oanda-trading-bot

# Create .env file
cat > .env << EOF
OANDA_API_KEY=your_api_key_here
OANDA_ACCOUNT_ID=your_account_id_here
OANDA_ENVIRONMENT=practice
EOF

# Build and run with Docker
docker build -t oanda-bot .
docker run -d --name trading-bot --env-file .env oanda-bot

# View logs
docker logs -f trading-bot
```

---

## Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `OANDA_API_KEY` | Your OANDA API key | `cf93f0df...` |
| `OANDA_ACCOUNT_ID` | Your OANDA account ID | `101-001-30721133-001` |
| `OANDA_ENVIRONMENT` | `practice` or `live` | `practice` |

---

## Monitoring

### View Logs
- **Railway**: Dashboard → Deployments → View Logs
- **Render**: Dashboard → Logs
- **Docker**: `docker logs -f trading-bot`

### Check Bot Status
The bot logs all activity including:
- Connection status
- Price updates
- Trade signals (BUY/SELL/HOLD)
- Order executions
- Errors

---

## Important Notes

1. **Start with Practice Account**: Always test with `OANDA_ENVIRONMENT=practice` first

2. **Monitor Regularly**: Check logs daily to ensure bot is running correctly

3. **API Rate Limits**: The bot includes 1-second polling delay to respect OANDA limits

4. **Stop the Bot**:
   - Railway/Render: Delete the service or pause it
   - Docker: `docker stop trading-bot`

---

## Troubleshooting

### "Access denied" Error
- Verify API key is correct and active in OANDA dashboard
- Make sure account ID matches the API key's account

### Bot Not Trading
- Check if market is open (Forex: Sun 5pm - Fri 5pm ET)
- Verify spread is within acceptable range (default: 3 pips max)
- Ensure no existing position (bot won't open duplicate positions)

### Connection Errors
- Check OANDA service status
- Verify environment (practice vs live) matches your account type

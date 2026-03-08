# Discord Mod Bot - AI Auto-Moderation

AI-powered Discord moderation bot. Automatically handles spam, toxicity, and raids.

## Features

🤖 **Auto-Moderation**
- Spam detection (rate limiting)
- Toxic keyword filtering
- Caps/shouting detection
- Repeated message detection

🛡️ **Raid Protection**
- Raid mode toggle
- New account restrictions
- Mass join detection

⚡ **Quick Actions**
- Mute/timeout users
- Kick/ban commands
- Automatic logging

## Quick Start

### 1. Create Discord Bot
- Go to [Discord Developer Portal](https://discord.com/developers/applications)
- New Application → Bot → Copy Token

### 2. Setup
```bash
# Clone/copy files
git clone https://github.com/timbocancode/discord-mod-bot.git
cd discord-mod-bot

# Set token
export DISCORD_BOT_TOKEN='your_token_here'

# Or create .env file
echo "DISCORD_BOT_TOKEN=your_token" > .env
```

### 3. Run with Docker
```bash
docker build -t discord-mod-bot .
docker run -e DISCORD_BOT_TOKEN=$DISCORD_BOT_TOKEN discord-mod-bot
```

### 4. Or Run Directly
```bash
pip install -r requirements.txt
python bot.py
```

## Commands

| Command | Description | Permission |
|---------|-------------|------------|
| `!mute @user [minutes] [reason]` | Timeout user | Mod |
| `!unmute @user` | Remove timeout | Mod |
| `!kick @user [reason]` | Kick user | Mod |
| `!ban @user [reason]` | Ban user | Admin |
| `!raidmode on/off` | Toggle raid protection | Mod |
| `!help` | Show commands | Everyone |

## Auto-Moderation

The bot automatically:
- Deletes spam (5+ msg/min)
- Removes toxic messages
- Filters excessive caps
- Mutes repeat offenders
- Logs all actions to `#mod-logs`

## Configuration

Edit `CONFIG` in `bot.py`:

```python
CONFIG = {
    "spam_threshold": 5,        # Messages per minute
    "mute_duration": 600,       # 10 minutes
    "toxic_keywords": [...],    # Filtered words
}
```

## Pricing

- **Free** - Self-host, open source
- **Managed** - $9/month (we host for you)
- **Enterprise** - $29/month (custom features)

## License

MIT

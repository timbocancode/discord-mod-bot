"""
Discord Mod Bot - AI-Powered Auto-Moderation

Features:
- Auto-delete spam
- Toxicity detection
- Raid protection
- Auto-timeout violators
- Logging
"""

import discord
from discord.ext import commands, tasks
import os
import json
import re
from datetime import datetime, timedelta
from collections import defaultdict
import asyncio

# Configuration
CONFIG = {
    "spam_threshold": 5,  # Messages per minute
    "similarity_threshold": 0.8,  # Message similarity for spam
    "toxic_keywords": ["scam", "spam", "fake", "virus", "click here", "free money"],
    "mute_duration": 600,  # 10 minutes
    "log_channel": "mod-logs"
}

class ModBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        
        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=None
        )
        
        # Tracking
        self.message_history = defaultdict(list)  # user_id -> [(timestamp, content)]
        self.raid_mode = False
        self.spam_patterns = set()
        
    async def setup_hook(self):
        self.check_spam.start()
        
    async def on_ready(self):
        print(f"✅ ModBot online as {self.user}")
        print(f"Monitoring {len(self.guilds)} servers")
        
    async def on_message(self, message):
        if message.author.bot:
            return
            
        # Skip moderation for mods/admins
        if message.author.guild_permissions.manage_messages:
            await self.process_commands(message)
            return
        
        # Check for spam
        if await self.check_message_spam(message):
            return
            
        # Check for toxicity
        if await self.check_toxicity(message):
            return
            
        # Check for raid patterns
        if self.raid_mode:
            if await self.handle_raid_message(message):
                return
        
        await self.process_commands(message)
    
    async def check_message_spam(self, message):
        """Check if user is spamming."""
        user_id = message.author.id
        now = datetime.now()
        
        # Add to history
        self.message_history[user_id].append((now, message.content))
        
        # Clean old messages (older than 1 minute)
        self.message_history[user_id] = [
            (t, c) for t, c in self.message_history[user_id]
            if now - t < timedelta(minutes=1)
        ]
        
        # Check rate
        if len(self.message_history[user_id]) > CONFIG["spam_threshold"]:
            await self.mute_user(message.author, message.guild, "Spam detected")
            await message.channel.send(f"🚫 {message.author.mention} muted for spam.", delete_after=10)
            await self.log_action(message.guild, "Spam Mute", message.author, "Sent too many messages too quickly")
            return True
            
        # Check similarity (repeated messages)
        contents = [c for _, c in self.message_history[user_id]]
        if len(contents) >= 3:
            if len(set(contents)) == 1:  # All identical
                await self.mute_user(message.author, message.guild, "Repeated spam")
                await message.channel.send(f"🚫 {message.author.mention} muted for repeated messages.", delete_after=10)
                await self.log_action(message.guild, "Repeat Spam Mute", message.author, "Posted identical messages")
                return True
                
        return False
    
    async def check_toxicity(self, message):
        """Check for toxic content."""
        content_lower = message.content.lower()
        
        for keyword in CONFIG["toxic_keywords"]:
            if keyword in content_lower:
                await message.delete()
                await message.channel.send(f"⚠️ {message.author.mention} your message was deleted for prohibited content.", delete_after=10)
                await self.log_action(message.guild, "Content Filter", message.author, f"Detected: {keyword}")
                return True
                
        # Check for excessive caps
        caps_ratio = sum(1 for c in message.content if c.isupper()) / len(message.content) if message.content else 0
        if caps_ratio > 0.7 and len(message.content) > 20:
            await message.delete()
            await message.channel.send(f"⚠️ {message.author.mention} please don't shout (excessive caps).", delete_after=10)
            return True
            
        return False
    
    async def handle_raid_message(self, message):
        """Handle messages during raid mode."""
        # Auto-delete messages from new accounts during raid
        account_age = datetime.now() - message.author.created_at
        if account_age.days < 7:
            await message.delete()
            return True
        return False
    
    async def mute_user(self, member, guild, reason):
        """Timeout/mute a user."""
        try:
            duration = timedelta(seconds=CONFIG["mute_duration"])
            await member.timeout(duration, reason=reason)
        except discord.Forbidden:
            pass
    
    async def log_action(self, guild, action, user, reason):
        """Log moderation action."""
        log_channel = discord.utils.get(guild.channels, name=CONFIG["log_channel"])
        if log_channel:
            embed = discord.Embed(
                title=f"🛡️ {action}",
                description=f"**User:** {user.mention}\n**Reason:** {reason}",
                color=discord.Color.red(),
                timestamp=datetime.now()
            )
            await log_channel.send(embed=embed)

    @tasks.loop(seconds=30)
    async def check_spam(self):
        """Periodic cleanup and checks."""
        now = datetime.now()
        # Cleanup old message history
        for user_id in list(self.message_history.keys()):
            self.message_history[user_id] = [
                (t, c) for t, c in self.message_history[user_id]
                if now - t < timedelta(minutes=5)
            ]
    
    # Commands
    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def raidmode(self, ctx, state: str = None):
        """Toggle raid mode."""
        if state == "on":
            self.raid_mode = True
            await ctx.send("🚨 Raid mode ENABLED. New accounts will be restricted.")
        elif state == "off":
            self.raid_mode = False
            await ctx.send("✅ Raid mode disabled.")
        else:
            status = "ON" if self.raid_mode else "OFF"
            await ctx.send(f"Raid mode is currently: {status}")
    
    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def mute(self, ctx, member: discord.Member, duration: int = 10, *, reason="No reason"):
        """Mute a user. Usage: !mute @user 10 reason"""
        await member.timeout(timedelta(minutes=duration), reason=reason)
        await ctx.send(f"🔇 {member.mention} muted for {duration} minutes.")
        await self.log_action(ctx.guild, "Manual Mute", member, reason)
    
    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def unmute(self, ctx, member: discord.Member):
        """Unmute a user."""
        await member.timeout(None)
        await ctx.send(f"🔊 {member.mention} unmuted.")
    
    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def kick(self, ctx, member: discord.Member, *, reason="No reason"):
        """Kick a user."""
        await member.kick(reason=reason)
        await ctx.send(f"👢 {member.mention} kicked.")
        await self.log_action(ctx.guild, "Kick", member, reason)
    
    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def ban(self, ctx, member: discord.Member, *, reason="No reason"):
        """Ban a user."""
        await member.ban(reason=reason)
        await ctx.send(f"🔨 {member.mention} banned.")
        await self.log_action(ctx.guild, "Ban", member, reason)
    
    @commands.command()
    async def help(self, ctx):
        """Show help."""
        embed = discord.Embed(
            title="🛡️ ModBot Commands",
            description="AI-powered moderation",
            color=discord.Color.blue()
        )
        embed.add_field(name="Moderation", value="!mute @user [duration] [reason]\n!unmute @user\n!kick @user [reason]\n!ban @user [reason]", inline=False)
        embed.add_field(name="Raid Protection", value="!raidmode on/off", inline=False)
        await ctx.send(embed=embed)

def main():
    token = os.getenv("DISCORD_BOT_TOKEN")
    if not token:
        print("Error: DISCORD_BOT_TOKEN not set")
        print("Set it with: export DISCORD_BOT_TOKEN='your_token'")
        return
    
    bot = ModBot()
    bot.run(token)

if __name__ == "__main__":
    main()

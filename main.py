import discord
import asyncio
import threading
import os
from datetime import datetime, timezone
from discord.ext import commands
from dotenv import load_dotenv

def create_env_file(force_recreate=False):
    """Create .env file with user input if it doesn't exist or force recreate"""
    env_path = '.env'
    
    if not os.path.exists(env_path) or force_recreate:
        if force_recreate:
            print("\n" + "="*60)
            print("🔧 RECONFIGURING - Invalid credentials detected!")
            print("="*60)
        else:
            print("\n" + "="*60)
            print("🔧 FIRST TIME SETUP - .env file not found!")
            print("="*60)
        
        print("Please provide your Discord bot credentials:")
        print("-"*60)
        
        # Get bot token
        while True:
            bot_token = input("\n🤖 Enter your BOT TOKEN: ").strip()
            if bot_token:
                break
            print("⚠️  Bot token cannot be empty!")
        
        # Get channel ID
        while True:
            channel_id = input("\n📺 Enter your CHANNEL ID: ").strip()
            if channel_id.isdigit():
                break
            print("⚠️  Channel ID must be a number!")
        
        # Create .env file
        try:
            with open(env_path, 'w') as f:
                f.write(f"BOT_TOKEN={bot_token}\n")
                f.write(f"CHANNEL_ID={channel_id}\n")
            
            print("\n✅ .env file created successfully!")
            print(f"📁 Saved to: {os.path.abspath(env_path)}")
            print("\n🔒 Security Note: Keep your .env file private!")
            print("-"*60)
            
        except Exception as e:
            print(f"\n❌ Error creating .env file: {e}")
            return False
    
    return True

# Create .env file if it doesn't exist
if not create_env_file():
    print("❌ Failed to create .env file. Exiting...")
    exit(1)

# Load environment variables
load_dotenv()

# Configuration - Load from environment variables
CHANNEL_ID = int(os.getenv('CHANNEL_ID', '0'))
BOT_TOKEN = os.getenv('BOT_TOKEN')

def create_bot():
    """Create a new bot instance"""
    intents = discord.Intents.default()
    intents.message_content = True
    intents.members = True
    return commands.Bot(command_prefix='!', intents=intents)

# Initial bot setup
bot = create_bot()

class UserInfoBot:
    def __init__(self):
        self.channel = None
        self.running = False
    
    async def setup_channel(self):
        """Setup the target channel for sending messages"""
        try:
            self.channel = bot.get_channel(CHANNEL_ID)
            if not self.channel:
                print(f"❌ Error: Could not find channel with ID {CHANNEL_ID}")
                print("Make sure the bot has access to the channel and the ID is correct.")
                return False
            print(f"✅ Connected to channel: #{self.channel.name}")
            return True
        except Exception as e:
            print(f"❌ Error setting up channel: {e}")
            return False
    
    async def fetch_user_info(self, user_id):
        """Fetch user information by ID"""
        try:
            user = await bot.fetch_user(int(user_id))
            
            # Format user information
            user_info = {
                'username': user.name,
                'tag': str(user),
                'id': user.id,
                'is_bot': user.bot,
                'created_at': user.created_at.strftime('%Y-%m-%d %H:%M:%S UTC'),
                'avatar_url': user.display_avatar.url,
                'banner_url': user.banner.url if user.banner else None
            }
            
            return user_info
        except discord.NotFound:
            return None
        except ValueError:
            return "invalid_id"
        except Exception as e:
            print(f"❌ Error fetching user: {e}")
            return "error"
    
    async def send_user_info(self, user_info):
        """Send user information to the configured channel"""
        if not self.channel:
            print("❌ Channel not set up properly")
            return
        
        embed = discord.Embed(
            title="👤 User Information",
            color=0x00ff00,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.add_field(name="Username", value=user_info['username'], inline=True)
        embed.add_field(name="User Tag", value=user_info['tag'], inline=True)
        embed.add_field(name="User ID", value=user_info['id'], inline=True)
        embed.add_field(name="Is Bot", value="✅ Yes" if user_info['is_bot'] else "❌ No", inline=True)
        embed.add_field(name="Account Created", value=user_info['created_at'], inline=False)
        
        # Set user avatar as thumbnail
        embed.set_thumbnail(url=user_info['avatar_url'])
        
        # Add banner if available
        if user_info['banner_url']:
            embed.set_image(url=user_info['banner_url'])
            embed.add_field(name="🎨 Profile Banner", value="[View Banner](" + user_info['banner_url'] + ")", inline=True)
        else:
            embed.add_field(name="🎨 Profile Banner", value="No banner set", inline=True)
        
        embed.add_field(name="🖼️ Avatar", value="[View Avatar](" + user_info['avatar_url'] + ")", inline=True)
        
        embed.set_footer(text="User Info Bot | Created by Atif Ahmed 🖤")
        
        try:
            await self.channel.send(embed=embed)
            print(f"✅ User information sent to #{self.channel.name}")
        except Exception as e:
            print(f"❌ Error sending message: {e}")
    
    def start_input_loop(self):
        """Start the input loop in a separate thread"""
        def input_loop():
            print("\n" + "="*50)
            print("🤖 Discord User Info Bot - Ready!")
            print("="*50)
            print("✅ .env file loaded successfully!")
            print("Enter 'quit' or 'exit' to stop the bot")
            print("Use '!info' command in Discord for bot information")
            print("-"*50)
            
            while self.running:
                try:
                    user_input = input("\n📝 Enter User ID: ").strip()
                    
                    if user_input.lower() in ['quit', 'exit', 'stop']:
                        print("\n👋 Stopping bot...")
                        self.running = False
                        # Use asyncio.run_coroutine_threadsafe to schedule from thread
                        future = asyncio.run_coroutine_threadsafe(bot.close(), bot.loop)
                        break
                    
                    if not user_input:
                        print("⚠️  Please enter a valid User ID")
                        continue
                    
                    if not user_input.isdigit():
                        print("⚠️  User ID must be a number")
                        continue
                    
                    print(f"🔍 Fetching information for User ID: {user_input}")
                    
                    # Schedule the async function from the thread and wait for completion
                    future = asyncio.run_coroutine_threadsafe(self.process_user_id(user_input), bot.loop)
                    # Wait for the task to complete before continuing
                    try:
                        future.result(timeout=10)  # Wait up to 10 seconds
                    except Exception as e:
                        print(f"❌ Error processing user ID: {e}")
                    
                except KeyboardInterrupt:
                    print("\n\n👋 Bot stopped by user")
                    self.running = False
                    future = asyncio.run_coroutine_threadsafe(bot.close(), bot.loop)
                    break
                except Exception as e:
                    print(f"❌ Error in input loop: {e}")
        
        # Start input loop in separate thread
        input_thread = threading.Thread(target=input_loop, daemon=True)
        input_thread.start()
    
    async def process_user_id(self, user_id):
        """Process a user ID and send the information"""
        user_info = await self.fetch_user_info(user_id)
        
        if user_info is None:
            print(f"❌ User with ID {user_id} not found")
            return
        elif user_info == "invalid_id":
            print("❌ Invalid User ID format")
            return
        elif user_info == "error":
            print("❌ Error occurred while fetching user information")
            return
        
        print(f"✅ Found user: {user_info['tag']}")
        await self.send_user_info(user_info)

# Create bot instance
user_info_bot = UserInfoBot()

@bot.event
async def on_ready():
    print(f"\n🟢 Bot logged in as {bot.user}")
    print(f"Bot ID: {bot.user.id}")
    
    # Setup channel
    if await user_info_bot.setup_channel():
        user_info_bot.running = True
        user_info_bot.start_input_loop()
    else:
        print("❌ Failed to setup channel. Stopping bot...")
        await bot.close()

@bot.command(name='info')
async def info_command(ctx):
    """Display bot information, support server, and creator details"""
    embed = discord.Embed(
        title="🤖 Bot Information",
        description="Discord User Info Bot - Fetch user information easily!",
        color=0x00ff00,
        timestamp=datetime.now(timezone.utc)
    )  
    embed.add_field(
        name="📋 Features",
        value="• Fetch user information by ID\n• Rich embed displays\n• Command-line interface\n• Error handling",
        inline=False
    )
    embed.add_field(
        name="🔗 Support Server",
        value="Join our Discord for help and community support:\n[Click here to join](https://discord.gg/tsbBKz2k53)",
        inline=False
    )
    
    embed.add_field(
        name="👨‍💻 Creator",
        value="Created by **Atif Ahmed** 🖤",
        inline=False
    )
    
    embed.set_footer(text="User Info Bot | Created by Atif Ahmed 🖤")
    
    try:
        await ctx.send(embed=embed)
    except Exception as e:
        await ctx.send(f"❌ Error sending bot info: {e}")

@bot.event
async def on_error(event, *args, **kwargs):
    print(f"❌ An error occurred: {event}")

def main():
    """Main function to run the bot"""
    global CHANNEL_ID, BOT_TOKEN
    
    print("\n🚀 Starting Discord User Info Bot...")
    print("\n⚙️  Configuration:")
    print(f"   Channel ID: {CHANNEL_ID}")
    print(f"   Bot Token: {'*' * (len(BOT_TOKEN) - 4) + BOT_TOKEN[-4:] if BOT_TOKEN and BOT_TOKEN != 'YOUR_BOT_TOKEN_HERE' else 'NOT_SET'}")
    
    if not BOT_TOKEN or BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE':
        print("\n❌ Error: Invalid BOT_TOKEN")
        print("Please restart the program to reconfigure your .env file")
        return
    
    if CHANNEL_ID == 0:
        print("\n❌ Error: Invalid CHANNEL_ID")
        print("Please restart the program to reconfigure your .env file")
        return
    
    try:
        bot.run(BOT_TOKEN)
    except discord.LoginFailure:
        print("\n❌ Error: Invalid bot token!")
        print("Let's reconfigure your credentials...")
        if create_env_file(force_recreate=True):
            print("\n🔄 Please restart the program with: python main.py")
        return
    except KeyboardInterrupt:
        print("\n\n👋 Bot stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting bot: {e}")

if __name__ == "__main__":
    main()

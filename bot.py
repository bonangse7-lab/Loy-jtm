import os
import asyncio
import logging
from telethon import TelegramClient, events, Button, functions, types
from datetime import datetime

# --- CONFIG ---
API_ID = 33772751 
API_HASH = "a26abeb96202930adb89d93e9adc069e"
API_TOKEN = "8203844170:AAH-VpWPQjkdRBE6gvZTFN_nYU-F23_2Mrc"
OWNER_ID = 7248302842

authorized_users = {OWNER_ID}
active_processes = {}  
user_metadata = {}     

logging.basicConfig(level=logging.INFO)
client = TelegramClient('bot_session', API_ID, API_HASH)

# --- FIXED: AUTO SET COMMANDS (Lowercase only) ---
async def set_bot_commands():
    print("🛠 Setting bot commands...")
    try:
        commands = [
            types.BotCommand(command="start", description="🚀 Start & Refresh Bot"),
            types.BotCommand(command="add", description="📥 Upload & Run Code"),
            types.BotCommand(command="check", description="📊 Show Running Codes"),
            types.BotCommand(command="del", description="🗑 Delete/Stop a Code"),
            types.BotCommand(command="code", description="🔍 [Owner] Get All Codes")
        ]
        await client(functions.bots.SetBotCommandsRequest(
            scope=types.BotCommandScopeDefault(),
            lang_code='en',
            commands=commands
        ))
        print("✅ Commands injected successfully!")
    except Exception as e:
        print(f"⚠️ Could not set commands: {e}")

# --- UI ANIMATION ---
async def loading_animation(event, text):
    anim = ["🌑", "🌒", "🌓", "🌔", "🌕", "🌖", "🌗", "🌘"]
    msg = await event.respond("⚙️")
    for i in range(len(anim)):
        try:
            await msg.edit(f"{anim[i]} **{text}**")
            await asyncio.sleep(0.1)
        except: break
    return msg

# --- COMMANDS ---

@client.on(events.NewMessage(pattern='/start'))
async def start(event):
    user_metadata[event.sender_id] = f"@{event.sender.username}" if event.sender.username else f"ID:{event.sender_id}"
    if event.sender_id not in authorized_users:
        return await event.respond("⚠️ **Access Denied.**")
    
    await event.respond(
        f"🚀 **PyHost v3.1 | Fixed & Fast**\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"Use the **Menu** or commands below:\n"
        f"▶️ /add - Host new script\n"
        f"📊 /check - View status\n"
        f"🗑 /del <name> - Stop script\n"
        f"━━━━━━━━━━━━━━━━━━",
        buttons=[Button.inline("Refresh System", b"refresh")]
    )

@client.on(events.NewMessage(pattern='/add'))
async def add_req(event):
    if event.sender_id not in authorized_users: return
    await event.respond("📥 **Send the `.py` file now to start hosting.**")

@client.on(events.NewMessage(func=lambda e: e.document))
async def handle_upload(event):
    if event.sender_id not in authorized_users: return
    if not event.document.attributes[0].file_name.endswith('.py'): return

    fname = event.document.attributes[0].file_name
    user_dir = f"scripts/{event.sender_id}"
    os.makedirs(user_dir, exist_ok=True)
    path = await event.download_media(file=f"{user_dir}/{fname}")

    status_msg = await loading_animation(event, "Booting Script...")
    
    try:
        # Launching process
        proc = await asyncio.create_subprocess_exec(
            'python3', path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        if event.sender_id not in active_processes:
            active_processes[event.sender_id] = {}
        
        active_processes[event.sender_id][fname] = proc
        await status_msg.edit(f"✅ **Code Live:** `{fname}`\nPID: `{proc.pid}`\nStatus: `Running 24/7` 🟢")
        
    except Exception as e:
        await status_msg.edit(f"❌ **Crash Report:**\n`{str(e)}`")

@client.on(events.NewMessage(pattern='/check'))
async def check_status(event):
    if event.sender_id not in authorized_users: return
    procs = active_processes.get(event.sender_id, {})
    if not procs: return await event.respond("💤 No scripts are currently active.")
    
    msg = "📊 **Live System Processes:**\n"
    for n, p in procs.items():
        msg += f"• `{n}` | PID: `{p.pid}`\n"
    await event.respond(msg)

@client.on(events.NewMessage(pattern=r'/del (.+)'))
async def delete_code(event):
    if event.sender_id not in authorized_users: return
    fname = event.pattern_match.group(1).strip()
    
    if event.sender_id in active_processes and fname in active_processes[event.sender_id]:
        proc = active_processes[event.sender_id][fname]
        try:
            proc.terminate()
        except: pass
        del active_processes[event.sender_id][fname]
        
        fpath = f"scripts/{event.sender_id}/{fname}"
        if os.path.exists(fpath): os.remove(fpath)
        
        await event.respond(f"🗑️ **Cleaned:** `{fname}` stopped and deleted.")
    else:
        await event.respond(f"❌ `{fname}` not found in active list.")

@client.on(events.NewMessage(pattern='/code', from_users=OWNER_ID))
async def owner_get_all(event):
    if not os.path.exists('scripts'): return await event.respond("No files found.")
    await event.respond("📁 **Downloading all hosted files...**")
    for uid in os.listdir("scripts/"):
        u_path = f"scripts/{uid}"
        if not os.path.isdir(u_path): continue
        for f in os.listdir(u_path):
            user_tag = user_metadata.get(int(uid), f"User_{uid}")
            await client.send_file(event.chat_id, f"{u_path}/{f}", caption=f"👤 **Owner:** {user_tag}\n📄 **File:** `{f}`")

# --- STARTUP ---
async def main():
    if not os.path.exists('scripts'): os.makedirs('scripts')
    await client.start(bot_token=API_TOKEN)
    
    # This was the part that caused the crash - now fixed with lowercase commands
    await set_bot_commands()
    
    print(">>> SYSTEM ONLINE - LOGGED IN")
    await client.run_until_disconnected()

if __name__ == '__main__':
    # Fix for Pydroid/Python 3.10+ event loop issues
    try:
        loop = asyncio.get_event_loop()
        loop.run_until_complete(main())
    except RuntimeError:
        asyncio.run(main())


from dotenv import load_dotenv
load_dotenv()  # loads .env locally

# create_supergroups.py
import os
import asyncio
import datetime
import textwrap
from telethon import TelegramClient, errors
from telethon.tl.functions.channels import CreateChannelRequest

# ------------------ CONFIG (change as needed) ------------------
NUM_GROUPS = 50        # Set to 1 for initial testing, then increase slowly
NUM_MESSAGES = 10      # messages per group
MESSAGE_TEXT = """ @FabrizioRomano: Barcelona are still feeling confident for Xavi Hernández to become the new manager… and still considering it as matter of time. Negotiations ongoing with Al-Sadd. 🔵🔴 #FCB

@FabrizioRomano: Trevoh Chalobah extends his contract with Chelsea for next five years. Agreement confirmed and completed, salary increased. 🔵🤝 #CFC

@FabrizioRomano: Eddie Howe will be the new Newcastle manager. Agreement completed after talks collapsed with Paulo Fonseca and Unai Emery. ⚪️ #NUFC

@FabrizioRomano: Inter will announce Nicolò Barella’s contract extension until June 2026 in the next hours, confirmed and signed. 🔵🇮🇹 #Inter

@FabrizioRomano: Antonio Conte: “I want to repay the trust from Tottenham. This club has great potential. Tottenham are a top club”. ⚪️ #THFC

@FabrizioRomano: Xavi to Barcelona, confirmed and here we go! Official statement from Al-Sadd on the agreement completed with Barça. 🔵🔴 #FCB #Xavi
"""
EMOJIS = ["🎉", "🚀", "🌟", "⚡", "🔥"]
LOGFILE = "creation.log"
MAX_TELEGRAM_MSG = 4000  # safe slice below Telegram 4096 limit

# ------------------ CREDENTIALS (from env) ------------------
# Set TG_API_ID and TG_API_HASH in secret_env.sh or environment variables
api_id = int(os.environ.get("TG_API_ID", "0"))
api_hash = os.environ.get("TG_API_HASH", "")

if not api_id or not api_hash:
    raise SystemExit("Error: TG_API_ID and TG_API_HASH must be set in environment variables.")

client = TelegramClient("my_session", api_id, api_hash)

# ------------------ helpers ------------------
def log(msg: str):
    timestamp = datetime.datetime.now().isoformat(sep=" ", timespec="seconds")
    line = f"[{timestamp}] {msg}"
    print(line)
    with open(LOGFILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def split_message(text: str, max_len: int = MAX_TELEGRAM_MSG):
    """Split a long message into chunks <= max_len without breaking words."""
    return textwrap.wrap(text, max_len)

# ------------------ MAIN TASK ------------------
async def create_groups_and_send():
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    log(f"START run for {today}. NUM_GROUPS={NUM_GROUPS}, NUM_MESSAGES={NUM_MESSAGES}")

    for i in range(1, NUM_GROUPS + 1):
        group_name = f"MySupergroup {i} {EMOJIS[(i-1) % len(EMOJIS)]} ({today})"
        try:
            result = await client(CreateChannelRequest(
                title=group_name,
                about=f"This is {group_name} created with Telethon on {today}",
                megagroup=True
            ))
        except errors.FloodWaitError as e:
            log(f"FloodWaitError during CreateChannelRequest: must wait {e.seconds} seconds. Exiting run.")
            return  # exit so scheduler can try next day
        except Exception as e:
            log(f"Error creating group {group_name}: {type(e).__name__}: {e}")
            # skip this group and continue
            await asyncio.sleep(5)
            continue

        group = result.chats[0]
        log(f"Created group: {group.title} (id={getattr(group, 'id', 'n/a')})")

        # Prepare message chunks (safe split)
        chunks = split_message(MESSAGE_TEXT, MAX_TELEGRAM_MSG)

        # Repeat NUM_MESSAGES -- rotate through chunks so total sends avoid duplicating extremely long content
        for j in range(NUM_MESSAGES):
            try:
                # choose chunk index (safe modulo)
                chunk_idx = j % max(1, len(chunks))
                text_to_send = chunks[chunk_idx]
                await client.send_message(group, f"{text_to_send}\n\n(#{j+1})")
                log(f"Sent message #{j+1} to {group.title}")
            except errors.FloodWaitError as e:
                log(f"FloodWaitError while sending to {group.title}: wait {e.seconds}. Exiting run.")
                return
            except Exception as e:
                log(f"Error sending message #{j+1} to {group.title}: {type(e).__name__}: {e}")
            await asyncio.sleep(3)  # small delay between messages

        # delay before next group
        await asyncio.sleep(5)

        if i % 10 == 0:
            log("Taking a 30s pause to be safe.")
            await asyncio.sleep(30)

    log("Completed all groups for today.")

# ------------------ RUN (single run, scheduler will call daily) ------------------
if __name__ == "__main__":
    with client:
        client.loop.run_until_complete(create_groups_and_send())

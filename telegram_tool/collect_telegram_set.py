"""
Dalili Local Telegram Dataset Collector (Read-Only)
Collects handwritten prescription test set from 'تدريب صيدلي' Telegram group.
Validates names objectively against LNF dataset without human assumption.
"""

import os
import sys
import csv
import re
import asyncio
import time
from typing import List, Dict, Any, Optional

from dotenv import load_dotenv

# Import local modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from matcher import LnfVerifier
from parser import extract_medicine_candidates_from_text, aggregate_replies

# Telethon imports
from telethon import TelegramClient
from telethon.tl.types import MessageMediaPhoto, DocumentAttributeFilename
from telethon.errors import FloodWaitError

TARGET_GROUP_TITLE = "تدريب صيدلي"
MAX_SCAN_MESSAGES = 1500
TARGET_SAMPLES = 60
REQUEST_PAUSE = 1.6  # >= 1.5s gentle delay

def get_desktop_path() -> str:
    """Finds user Desktop path (checking OneDrive Desktop if present)."""
    user_profile = os.environ.get("USERPROFILE", "")
    onedrive_desktop = os.path.join(user_profile, "OneDrive", "Desktop")
    standard_desktop = os.path.join(user_profile, "Desktop")
    
    if os.path.exists(onedrive_desktop):
        return onedrive_desktop
    if os.path.exists(standard_desktop):
        return standard_desktop
    return standard_desktop

async def main():
    print("=" * 65)
    print("  Dalili Telegram Test Set Collector (Read-Only)")
    print("  Target Group: 'تدريب صيدلي'")
    print("=" * 65)
    
    # 1. Load credentials from .env in project root
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env_path = os.path.join(project_root, ".env")
    if os.path.exists(env_path):
        load_dotenv(env_path)
        
    api_id_str = os.environ.get("TELEGRAM_API_ID", "").strip()
    api_hash = os.environ.get("TELEGRAM_API_HASH", "").strip()
    
    if not api_id_str or not api_id_str.isdigit():
        print("\n[ERROR] TELEGRAM_API_ID is missing or not a valid number in .env!")
        print("Please open .env and set: TELEGRAM_API_ID=1234567")
        print("Get your API ID from https://my.telegram.org (API development tools).")
        sys.exit(1)
        
    if not api_hash:
        print("\n[ERROR] TELEGRAM_API_HASH is missing in .env!")
        print("Please open .env and set: TELEGRAM_API_HASH=your_hash")
        sys.exit(1)
        
    api_id = int(api_id_str)
    
    # Session file path MUST remain in telegram_tool/ within project (never on Desktop)
    session_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dalili_user.session")
    
    print("\nConnecting to Telegram using Telethon (Read-Only)...")
    client = TelegramClient(session_path, api_id, api_hash)
    
    await client.start()
    me = await client.get_me()
    print(f"Logged in successfully as: {me.first_name} (ID: {me.id})")
    
    # 2. Find target group by exact title
    print(f"\nSearching for dialog with exact title: '{TARGET_GROUP_TITLE}'...")
    matching_dialogs = []
    all_group_dialogs = []
    
    async for dialog in client.iter_dialogs():
        if dialog.is_group or dialog.is_channel:
            name = (dialog.name or "").strip()
            all_group_dialogs.append(dialog)
            if name == TARGET_GROUP_TITLE:
                matching_dialogs.append(dialog)
                
    if not matching_dialogs:
        # Fallback: search partial match
        for d in all_group_dialogs:
            if TARGET_GROUP_TITLE in (d.name or ""):
                matching_dialogs.append(d)
                
    if not matching_dialogs:
        print(f"[ERROR] Group '{TARGET_GROUP_TITLE}' was not found in your Telegram dialogs!")
        print("Available groups/channels found on your account:")
        for idx, d in enumerate(all_group_dialogs[:15], 1):
            print(f"  {idx}. {d.name} (ID: {d.id})")
        await client.disconnect()
        sys.exit(1)
        
    target_dialog = None
    if len(matching_dialogs) == 1:
        target_dialog = matching_dialogs[0]
        print(f"Found target group: '{target_dialog.name}' (ID: {target_dialog.id})")
    else:
        print(f"Multiple dialogs matched '{TARGET_GROUP_TITLE}':")
        for idx, d in enumerate(matching_dialogs, 1):
            print(f"  [{idx}] {d.name} (ID: {d.id})")
        choice = input("Enter the number of the group to select [1]: ").strip()
        selected_idx = int(choice) if choice.isdigit() else 1
        target_dialog = matching_dialogs[selected_idx - 1]
        print(f"Selected: '{target_dialog.name}' (ID: {target_dialog.id})")
        
    # Prepare output directory on Desktop
    desktop_dir = get_desktop_path()
    output_dir = os.path.join(desktop_dir, "dalili-telegram-set")
    os.makedirs(output_dir, exist_ok=True)
    print(f"\nOutput directory on Desktop: {output_dir}")
    
    # Initialize LNF verifier
    print("Loading LNF formulary dataset for objective verification...")
    lnf_verifier = LnfVerifier()
    
    # 3. Scanning messages
    print(f"\nScanning latest messages (up to {MAX_SCAN_MESSAGES}, stopping at {TARGET_SAMPLES} samples)...")
    print(f"Enforcing {REQUEST_PAUSE}s gentle rate limiting between network requests...")
    
    messages_scanned = 0
    photo_messages: Dict[int, Any] = {}
    replies_by_target: Dict[int, List[str]] = {}
    
    # We collect messages in batches to map replies
    try:
        async for msg in client.iter_messages(target_dialog.entity, limit=MAX_SCAN_MESSAGES):
            messages_scanned += 1
            if messages_scanned % 100 == 0:
                print(f"  Scanned {messages_scanned} messages... (found {len(photo_messages)} photos)")
                
            # Check if this is a reply to another message
            if msg.reply_to and msg.reply_to.reply_to_msg_id:
                reply_target_id = msg.reply_to.reply_to_msg_id
                reply_text = msg.text or msg.message or ""
                # Strip sender info, keep only message text
                if reply_text.strip():
                    if reply_target_id not in replies_by_target:
                        replies_by_target[reply_target_id] = []
                    replies_by_target[reply_target_id].append(reply_text.strip())
                    
            # Check if this message is a photo post
            is_photo = False
            if msg.media:
                if isinstance(msg.media, MessageMediaPhoto):
                    is_photo = True
                elif hasattr(msg.media, "document") and msg.media.document:
                    mime = getattr(msg.media.document, "mime_type", "")
                    if mime.startswith("image/"):
                        is_photo = True
                        
            if is_photo:
                photo_messages[msg.id] = msg
                
            # Rate limiting pause every 20 messages scanned
            if messages_scanned % 20 == 0:
                await asyncio.sleep(REQUEST_PAUSE)
                
    except FloodWaitError as e:
        print(f"\n[RATE LIMIT] Telegram requested FloodWait: sleeping {e.seconds}s...")
        await asyncio.sleep(e.seconds + 2)
    except Exception as e:
        print(f"\n[WARNING] Message scan interrupted: {e}")
        
    print(f"\nScan completed:")
    print(f"  Total messages scanned: {messages_scanned}")
    print(f"  Total photo posts discovered: {len(photo_messages)}")
    print(f"  Messages with replies: {len(replies_by_target)}")
    
    # 4. Filtering and smart selection
    valid_samples = []
    
    # Iterate through photo messages and find those with valid replies
    for photo_id, photo_msg in photo_messages.items():
        if len(valid_samples) >= TARGET_SAMPLES:
            break
            
        reply_texts = replies_by_target.get(photo_id, [])
        if not reply_texts:
            continue
            
        # Filter and aggregate candidate medicine names
        proposed_names, agreed_count, conflict = aggregate_replies(reply_texts)
        if not proposed_names:
            # All replies were conversational chatter / noise
            continue
            
        # Run objective verification against LNF for all proposed names
        lnf_matches = []
        form_statuses = []
        
        for name in proposed_names:
            verif = lnf_verifier.verify_single_name(name)
            lnf_matches.append(verif["match_type"])
            form_statuses.append(verif["form_ok"])
            
        # Determine overall lnf_match
        if any(m == "yes" for m in lnf_matches):
            overall_lnf = "yes"
        elif any(m == "close" for m in lnf_matches):
            overall_lnf = "close"
        else:
            overall_lnf = "no"
            
        # Determine overall form_ok
        if any(f == "no" for f in form_statuses):
            overall_form = "no"
        elif any(f == "yes" for f in form_statuses):
            overall_form = "yes"
        else:
            overall_form = "unknown"
            
        # Determine bucket: GREEN, YELLOW, RED
        # GREEN: found in LNF (yes or close), agreed_count >= 2, no conflict, form ok (yes or unknown)
        # YELLOW: single reply (agreed_count == 1), or not found in LNF, but no direct conflict
        # RED: conflicting replies (conflict == 'yes') or form_ok == 'no'
        if conflict == "yes" or overall_form == "no":
            bucket = "RED"
        elif overall_lnf in ["yes", "close"] and agreed_count >= 2 and conflict == "no":
            bucket = "GREEN"
        else:
            bucket = "YELLOW"
            
        valid_samples.append({
            "photo_msg": photo_msg,
            "proposed_names": "; ".join(proposed_names),
            "agreed_count": agreed_count,
            "lnf_match": overall_lnf,
            "conflict": conflict,
            "form_ok": overall_form,
            "bucket": bucket
        })
        
    print(f"\nSelection Results:")
    print(f"  Photos with member replies: {sum(1 for pid in photo_messages if pid in replies_by_target)}")
    print(f"  Valid prescription samples kept: {len(valid_samples)}")
    
    if not valid_samples:
        print("[NOTICE] No valid prescription samples with medicine replies were found.")
        await client.disconnect()
        return
        
    # Sort samples: RED first, then YELLOW, then GREEN (per instruction)
    bucket_order = {"RED": 0, "YELLOW": 1, "GREEN": 2}
    valid_samples.sort(key=lambda s: bucket_order.get(s["bucket"], 99))
    
    # 5. Download photos and write CSV
    print(f"\nDownloading {len(valid_samples)} photos to: {output_dir}...")
    csv_rows = []
    
    bucket_counts = {"RED": 0, "YELLOW": 0, "GREEN": 0}
    
    for idx, sample in enumerate(valid_samples, 1):
        image_filename = f"{idx}.jpg"
        image_path = os.path.join(output_dir, image_filename)
        
        # Download photo
        try:
            await sample["photo_msg"].download_media(file=image_path)
            await asyncio.sleep(REQUEST_PAUSE)
        except FloodWaitError as fe:
            print(f"FloodWait on photo {idx}: sleeping {fe.seconds}s...")
            await asyncio.sleep(fe.seconds + 2)
            await sample["photo_msg"].download_media(file=image_path)
        except Exception as de:
            print(f"[Warning] Failed to download photo {idx}: {de}")
            continue
            
        bucket_counts[sample["bucket"]] += 1
        
        csv_rows.append({
            "image": image_filename,
            "proposed_names": sample["proposed_names"],
            "agreed_count": sample["agreed_count"],
            "my_correct_names": "",  # EMPTY for user review
            "unreadable": "",        # EMPTY for user review
            "lnf_match": sample["lnf_match"],
            "conflict": sample["conflict"],
            "form_ok": sample["form_ok"],
            "bucket": sample["bucket"]
        })
        
        if idx % 10 == 0 or idx == len(valid_samples):
            print(f"  Saved {idx}/{len(valid_samples)} items...")
            
    # 6. Write answers-DRAFT.csv
    csv_path = os.path.join(output_dir, "answers-DRAFT.csv")
    fieldnames = [
        "image",
        "proposed_names",
        "agreed_count",
        "my_correct_names",
        "unreadable",
        "lnf_match",
        "conflict",
        "form_ok",
        "bucket"
    ]
    
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        # Header note marking clearly that these are unverified member replies
        f.write("# DISCLAIMER: Proposed names are unverified crowdsourced replies from group members. Only user review makes them final.\n")
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in csv_rows:
            writer.writerow(r)
            
    # Calculate folder size
    total_size_bytes = sum(
        os.path.getsize(os.path.join(output_dir, f))
        for f in os.listdir(output_dir)
        if os.path.isfile(os.path.join(output_dir, f))
    )
    folder_size_mb = total_size_bytes / (1024 * 1024)
    
    print("\n" + "=" * 65)
    print("  COLLECTION COMPLETE!")
    print("=" * 65)
    print(f"Messages scanned: {messages_scanned}")
    print(f"Photos with replies: {sum(1 for pid in photo_messages if pid in replies_by_target)}")
    print(f"Photos kept: {len(csv_rows)}")
    print(f"Folder on Desktop: {output_dir}")
    print(f"Folder size: {folder_size_mb:.2f} MB")
    print(f"Bucket Distribution:")
    print(f"  - RED (Conflicting / Form mismatch): {bucket_counts['RED']}")
    print(f"  - YELLOW (Single reply / Not in LNF): {bucket_counts['YELLOW']}")
    print(f"  - GREEN (LNF matched + Agreed >= 2):  {bucket_counts['GREEN']}")
    
    print("\nSample 5 rows (First 5 doubtful rows):")
    for r in csv_rows[:5]:
        print(f"  [{r['bucket']}] {r['image']}: Proposed='{r['proposed_names']}', Agreed={r['agreed_count']}, LNF={r['lnf_match']}, Conflict={r['conflict']}, Form={r['form_ok']}")
        
    await client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())

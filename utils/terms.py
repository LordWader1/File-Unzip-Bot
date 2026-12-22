from pyrogram.types import Message
import config
from keyboards.menus import terms_accept_keyboard


def get_terms_text() -> str:
    owner_part = f"the bot owner ({config.OWNER_USERNAME})" if config.OWNER_USERNAME else "the bot owner"
    parties = (
        f"{owner_part}, administrators, and {config.CHANNEL_USERNAME}"
        if config.CHANNEL_USERNAME
        else f"{owner_part} and administrators"
    )
    return (
        "📜 **Terms of Use & Disclaimer**\n\n"
        "By using this bot, you acknowledge and agree to the following terms:\n\n"
        "1️⃣ **User Responsibility:** You are **100% solely responsible** for any ZIP files, split archives, "
        "media, or documents you send, extract, or process through this bot.\n"
        f"2️⃣ **No Liability:** {parties[:1].upper() + parties[1:]} "
        "do not inspect, endorse, claim ownership of, or accept any legal or financial responsibility for user-uploaded "
        "or extracted content. Any inappropriate, illegal, or unauthorized uploads are strictly the uploader's own fault and liability.\n"
        "3️⃣ **Prohibited Content:** You must not upload or extract illegal, harmful, abusive, non-consensual, "
        "exploitative, malware/virus-infected, or copyright-infringing material.\n"
        "4️⃣ **Automated Processing & Privacy:** All archives are processed automatically in temporary storage and deleted "
        "immediately after extraction. Chat files are subject to automatic deletion timers.\n"
        "5️⃣ **Enforcement:** Violation of these terms or verification bypass attempts will result in a permanent ban without prior notice."
    )


async def send_terms_prompt(message: Message):
    text = (
        get_terms_text()
        + "\n\n⚠️ Tap **✅ I Agree & Continue** below to accept these terms and start using the bot."
    )
    await message.reply(text, reply_markup=terms_accept_keyboard())

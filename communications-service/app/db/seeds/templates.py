from __future__ import annotations

from typing import Any, Dict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.comms import Template


async def seed_templates(db: AsyncSession) -> Dict[str, int]:
    templates: list[Template] = [
        Template(
            slug="otp_login",
            channels={"push": True, "inbox": True},
            versions={
                "en": {
                    "title": "Login Verification Code",
                    "body": "Your one-time verification code is {code}. This code expires in {minutes} minutes.",
                },
                "te": {
                    "title": "లాగిన్ ధృవీకరణ కోడ్",
                    "body": "మీ ఒకసారి ఉపయోగించే ధృవీకరణ కోడ్ {code}. ఈ కోడ్ {minutes} నిమిషాల్లో గడువు ముగుస్తుంది.",
                },
                "hi": {
                    "title": "लॉगिन सत्यापन कोड",
                    "body": "आपका एक-बार उपयोग होने वाला सत्यापन कोड {code} है। यह कोड {minutes} मिनट में समाप्त हो जाएगा।",
                },
            },
            action_buttons=[],
        ),
        Template(
            slug="ride_matched",
            channels={"push": True, "inbox": True},
            versions={
                "en": {
                    "title": "Ride Matched",
                    "body": "Your ride has been matched with {driver_name}. Vehicle: {vehicle}. ETA: {eta_minutes} minutes.",
                },
                "te": {
                    "title": "రైడ్ మ్యాచ్ అయింది",
                    "body": "మీ రైడ్ {driver_name} తో మ్యాచ్ అయింది. వాహనం: {vehicle}. ETA: {eta_minutes} నిమిషాలు.",
                },
                "hi": {
                    "title": "राइड मैच हो गई",
                    "body": "आपकी राइड {driver_name} के साथ मैच हो गई है। वाहन: {vehicle}। ETA: {eta_minutes} मिनट।",
                },
            },
            action_buttons=[],
        ),
        Template(
            slug="promotional_offer",
            channels={"push": True, "inbox": True},
            versions={
                "en": {
                    "title": "Limited-Time Offer",
                    "body": "Enjoy {discount}% off on your next ride. Use code {promo_code}. Valid until {valid_until}.",
                },
                "te": {
                    "title": "పరిమిత కాల ఆఫర్",
                    "body": "మీ తదుపరి రైడ్‌పై {discount}% తగ్గింపు పొందండి. కోడ్ {promo_code} ఉపయోగించండి. {valid_until} వరకు చెల్లుతుంది.",
                },
                "hi": {
                    "title": "सीमित समय का ऑफर",
                    "body": "अपनी अगली राइड पर {discount}% की छूट पाएं। कोड {promo_code} उपयोग करें। {valid_until} तक मान्य।",
                },
            },
            action_buttons=[],
        ),
        Template(
            slug="panopticon_alert",
            channels={"push": True, "inbox": True},
            versions={
                "en": {
                    "title": "Panopticon Alert: {service_id}",
                    "body": "{service_id} is {state}. Error: {error}. Checked at {checked_at}.",
                }
            },
            action_buttons=[],
        ),
    ]

    created = 0
    updated = 0

    for tpl in templates:
        existing = (await db.execute(select(Template).where(Template.slug == tpl.slug))).scalar_one_or_none()
        if existing is None:
            db.add(tpl)
            created += 1
            continue

        existing.channels = tpl.channels
        existing.versions = tpl.versions
        existing.action_buttons = tpl.action_buttons
        updated += 1

    await db.commit()

    return {"created": created, "updated": updated}

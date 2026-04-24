from sqlalchemy.orm import Session

from app.models.worksheet import WorksheetTemplate


def seed_worksheet_templates(db: Session) -> int:
    if db.query(WorksheetTemplate).first() is not None:
        return 0

    templates = [
        WorksheetTemplate(
            slug="cbt-thought-record",
            title="CBT Thought Record",
            description="Identify situation, thought, emotion, and balanced response.",
            form_schema={
                "fields": [
                    {"id": "situation", "label": "Situation", "type": "textarea"},
                    {"id": "automatic_thought", "label": "Automatic thought", "type": "textarea"},
                    {"id": "emotion", "label": "Emotion(s) and intensity (0–100)", "type": "text"},
                    {"id": "evidence_for", "label": "Evidence supporting the thought", "type": "textarea"},
                    {"id": "evidence_against", "label": "Evidence against the thought", "type": "textarea"},
                    {"id": "balanced_thought", "label": "Balanced alternative thought", "type": "textarea"},
                    {"id": "outcome", "label": "How do you feel now?", "type": "textarea"},
                ]
            },
        ),
        WorksheetTemplate(
            slug="gratitude-journal",
            title="Gratitude Journal",
            description="Three good things — short daily practice.",
            form_schema={
                "fields": [
                    {"id": "good_thing_1", "label": "Something good today", "type": "textarea"},
                    {"id": "good_thing_2", "label": "Another good thing", "type": "textarea"},
                    {"id": "good_thing_3", "label": "A third good thing", "type": "textarea"},
                    {"id": "why_it_mattered", "label": "Why did these matter to you?", "type": "textarea"},
                ]
            },
        ),
        WorksheetTemplate(
            slug="breathing-check-in",
            title="Breathing Check-In",
            description="Grounding before/after stressful moments.",
            form_schema={
                "fields": [
                    {"id": "before_rating", "label": "Stress level before (0–10)", "type": "text"},
                    {"id": "breaths", "label": "Breaths taken / technique used", "type": "textarea"},
                    {"id": "after_rating", "label": "Stress level after (0–10)", "type": "text"},
                    {"id": "notes", "label": "Notes", "type": "textarea"},
                ]
            },
        ),
    ]
    db.add_all(templates)
    db.commit()
    return len(templates)

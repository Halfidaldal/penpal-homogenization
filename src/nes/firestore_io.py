"""
Firestore download and cleanup utilities for story data.

Supports two Firestore schemas:
- "flat": Human-AI data (all interactions in a single collection)
- "nested": Human-Human data (sessions with nested turns subcollection)
"""

from typing import Dict, List, Any
import pandas as pd
import firebase_admin
from firebase_admin import credentials, firestore
from google.cloud.firestore_v1 import FieldFilter


def init_firestore(credentials_path: str) -> firestore.Client:
    """
    Initialize Firestore client.

    Args:
        credentials_path: Path to Firebase admin SDK JSON file

    Returns:
        Firestore client instance
    """
    try:
        firebase_admin.get_app()
    except ValueError:
        cred = credentials.Certificate(credentials_path)
        firebase_admin.initialize_app(cred)

    return firestore.client()


def download_stories_from_firestore(
    db: firestore.Client,
    collection_name: str = "story_data_TEXT",
    min_interactions: int = 9,
    schema: str = "flat",
) -> pd.DataFrame:
    """
    Download stories from Firestore, keeping only complete stories.

    Supports two Firestore schemas:
    - "flat": Human-AI data (all interactions in single collection)
    - "nested": Human-Human data (sessions with nested turns subcollection)

    Args:
        db: Firestore client
        collection_name: Name of the Firestore collection
        min_interactions: Minimum number of interactions to count as a story
        schema: Firestore schema type ("flat" or "nested")

    Returns:
        DataFrame with story interaction rows (only complete stories)
    """
    if schema == "flat":
        return _download_flat_schema(db, collection_name, min_interactions)
    if schema == "nested":
        return _download_nested_schema(db, collection_name, min_interactions)
    raise ValueError(f"Unknown schema: {schema}. Must be 'flat' or 'nested'")


def _flush_complete_slices(
    conv_docs: List[Dict[str, Any]],
    min_interactions: int,
    out_rows: List[Dict[str, Any]],
) -> int:
    """Append complete min_interactions-sized slices from conv_docs to out_rows."""
    num_full = len(conv_docs) // min_interactions
    for i in range(num_full):
        out_rows.extend(conv_docs[i * min_interactions:(i + 1) * min_interactions])
    return num_full


def _download_flat_schema(
    db: firestore.Client,
    collection_name: str,
    min_interactions: int,
) -> pd.DataFrame:
    """Download from flat collection schema (human-ai)."""
    story_data_ref = db.collection(collection_name)

    count: Dict[Any, int] = {}
    out_rows: List[Dict[str, Any]] = []
    current_conv = None
    conv_docs: List[Dict[str, Any]] = []

    docs = story_data_ref.order_by("conversation_id").order_by("timestamp").stream()

    for doc in docs:
        doc_conv = doc.get("conversation_id")

        if current_conv is not None and doc_conv != current_conv:
            num_full = _flush_complete_slices(conv_docs, min_interactions, out_rows)
            if num_full:
                count[current_conv] = count.get(current_conv, 0) + num_full
            conv_docs = []
            current_conv = doc_conv
        elif current_conv is None:
            current_conv = doc_conv

        doc_dictionary = doc.to_dict()
        conv_docs.append({
            "timestamp": doc_dictionary.get("timestamp"),
            "user": doc_dictionary.get("user"),
            "ai": doc_dictionary.get("ai"),
            "conversation_id": doc_conv,
            "respondent_id": doc_dictionary.get("respondent_id"),
            "interaction_count": doc_dictionary.get("interaction_count"),
            "llm_type": doc_dictionary.get("llm_type"),
        })

    if current_conv is not None and conv_docs:
        num_full = _flush_complete_slices(conv_docs, min_interactions, out_rows)
        if num_full:
            count[current_conv] = count.get(current_conv, 0) + num_full

    total_stories = sum(count.values()) if count else 0
    print(f"Downloaded {len(out_rows)} interactions from {total_stories} complete stories (flat schema)")

    return pd.DataFrame(out_rows)


def _download_nested_schema(
    db: firestore.Client,
    collection_name: str,
    min_interactions: int,
) -> pd.DataFrame:
    """Download from nested collection schema (human-human)."""
    story_data_ref = db.collection(collection_name)

    count: Dict[str, int] = {}
    out_rows: List[Dict[str, Any]] = []

    for story_doc in story_data_ref.stream():
        story_meta = story_doc.to_dict() or {}
        doc_conv = story_doc.id
        participants = story_meta.get("participants", [])
        if not isinstance(participants, list) or len(participants) != 2:
            print(f"Skipping conversation {doc_conv} due to invalid participants field")
            continue

        turn_docs = list(
            story_doc.reference.collection("turns").order_by("timestamp").stream()
        )
        turn_dicts = [t.to_dict() or {} for t in turn_docs]

        n_turns = len(turn_dicts)
        n_interactions = n_turns // 2
        print(f"{doc_conv}: turns={n_turns}, interactions={n_interactions}, needed={min_interactions}")

        if n_turns % 2 != 0:
            print(f"Skipping conversation {doc_conv} due to odd number of turns or incorrect participants")
            continue

        conv_docs = []
        for i in range(0, n_turns - 1, 2):
            t1 = turn_dicts[i]
            t2 = turn_dicts[i + 1]
            conv_docs.append({
                "timestamp": t2.get("timestamp") or t1.get("timestamp"),
                "user": t1.get("text"),
                "user2": t2.get("text"),
                "conversation_id": doc_conv,
                "respondent_id_u1": t1.get("userId"),
                "respondent_id_u2": t2.get("userId"),
                "interaction_count": (i // 2) + 1,
            })

        if len(conv_docs) >= min_interactions:
            out_rows.extend(conv_docs)
            count[doc_conv] = 1

    total_stories = sum(count.values()) if count else 0
    print(f"Downloaded {len(out_rows)} interactions from {total_stories} complete stories (nested schema)")

    return pd.DataFrame(out_rows)


def _delete_conversation_stories(stories_ref: Any, conversation_id: Any) -> int:
    """Delete all documents in stories_ref matching conversation_id."""
    print(f"Deleting story with conversation_id: {conversation_id}")
    story_docs = stories_ref.where(
        FieldFilter("conversation_id", "==", conversation_id)
    ).stream()
    deleted = 0
    for story_doc in story_docs:
        print(f" - Deleting story document ID: {story_doc.id}")
        stories_ref.document(story_doc.id).delete()
        deleted += 1
    return deleted


def delete_incomplete_stories_from_firestore(
    db: firestore.Client,
    story_data_collection: str = "story_data_TEXT",
    stories_collection: str = "stories_TEXT",
    min_interactions: int = 10,
) -> int:
    """
    Delete stories from Firestore that have fewer than min_interactions.

    Args:
        db: Firestore client
        story_data_collection: Name of the story_data collection
        stories_collection: Name of the stories collection
        min_interactions: Minimum interactions required

    Returns:
        Number of stories deleted
    """
    story_data_ref = db.collection(story_data_collection)
    stories_ref = db.collection(stories_collection)

    counts: Dict[Any, int] = {}
    docs = story_data_ref.order_by("conversation_id").order_by("timestamp").stream()
    conversation_id = None
    deleted_count = 0

    for doc in docs:
        next_conv = doc.get("conversation_id")
        if (
            conversation_id is not None
            and conversation_id != next_conv
            and counts.get(conversation_id, 0) < min_interactions
        ):
            deleted_count += _delete_conversation_stories(stories_ref, conversation_id)

        conversation_id = next_conv
        if conversation_id is None:
            continue
        counts[conversation_id] = counts.get(conversation_id, 0) + 1

    if conversation_id is not None and counts.get(conversation_id, 0) < min_interactions:
        deleted_count += _delete_conversation_stories(stories_ref, conversation_id)

    story_count = sum(cnt // min_interactions for cnt in counts.values())
    print(f"Number of complete stories remaining: {story_count}")
    print(f"Total story documents deleted: {deleted_count}")

    return deleted_count

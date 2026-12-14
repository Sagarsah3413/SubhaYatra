from flask import Blueprint, request, jsonify
from ..database import db
from ..models import Chat, Message, SearchHistory
from ..ai import get_ai_reply
from .. import cohere_helper
from ..auth import get_verified_clerk_id
from datetime import datetime
from functools import wraps
import re
import requests

# Helper: the caller's Clerk id, verified from the session token.
# `data` is accepted for call-site compatibility but body ids are not trusted.
def _clerk_id(data=None):
    return get_verified_clerk_id()


chat_bp = Blueprint("chat", __name__)

# Maximum accepted length of a user chat message (characters).
MAX_MESSAGE_LENGTH = 4000


# ----------- COHERE AI PROXY -----------
@chat_bp.route("/cohere", methods=["POST"])
def cohere_chat():
    """
    Proxy a single chat message to Cohere, keeping the API key on the backend.

    Request JSON: { "message": str, "currency"?: "USD"|"NPR"|"INR" }
    Response JSON: { "reply": str }  on success
                   { "error": str, "fallback": true } with a non-200 otherwise,
                   so the frontend can fall back to its local responder.
    """
    data = request.get_json(silent=True) or {}

    # ── Input validation ──────────────────────────────────────────────────
    message = data.get("message")
    if not isinstance(message, str) or not message.strip():
        return jsonify({"error": "A non-empty 'message' string is required"}), 400

    message = message.strip()
    if len(message) > MAX_MESSAGE_LENGTH:
        return jsonify({
            "error": f"'message' exceeds the maximum length of {MAX_MESSAGE_LENGTH} characters"
        }), 400

    currency = data.get("currency", "USD")
    if currency not in ("USD", "NPR", "INR"):
        currency = "USD"

    # ── Config check ──────────────────────────────────────────────────────
    if not cohere_helper.is_configured():
        # Not an error the client caused; signal fallback so the UI uses its
        # local Smart-Mode responder instead.
        return jsonify({
            "error": "AI service is not configured",
            "fallback": True
        }), 503

    # ── Call Cohere ─────────────────────────────────────────────────────────
    try:
        reply = cohere_helper.generate_reply(message, currency=currency)
        return jsonify({"reply": reply})
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else 502
        print(f"Cohere HTTP error ({status}): {exc}")
        return jsonify({"error": "AI service request failed", "fallback": True}), 502
    except requests.RequestException as exc:
        print(f"Cohere network error: {exc}")
        return jsonify({"error": "AI service unavailable", "fallback": True}), 504
    except Exception as exc:  # noqa: BLE001 - defensive; never leak internals
        print(f"Cohere proxy error: {exc}")
        return jsonify({"error": "Unexpected AI service error", "fallback": True}), 500

# ----------- HELPERS: every history route is keyed on the verified caller -----------
def _require_user(f):
    """401 unless the caller has a verified Clerk session; passes clerk_id as first arg."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        clerk_id = _clerk_id()
        if not clerk_id:
            return jsonify({"error": "Authentication required"}), 401
        return f(clerk_id, *args, **kwargs)
    return wrapper


def _own_chat(clerk_id, chat_id):
    """The caller's active chat, or None (someone else's chat behaves as missing)."""
    if chat_id in (None, ""):
        return None
    return Chat.query.filter_by(id=chat_id, clerk_id=clerk_id, is_active=True).first()


def _not_found():
    return jsonify({"error": "Not found"}), 404


def _summary(text):
    return text[:200] + "..." if len(text) > 200 else text


def _record_search(clerk_id, chat_id, query, response_summary=""):
    db.session.add(SearchHistory(
        clerk_id=clerk_id,
        chat_id=chat_id,
        query=query,
        query_type=determine_query_type(query),
        response_summary=(response_summary or "")[:500],
    ))


def _touch(chat, first_user_message):
    chat.updated_at = datetime.utcnow()
    if chat.title == "New Chat" and first_user_message:
        chat.title = generate_chat_title(first_user_message)


# ----------- CREATE CHAT -----------
@chat_bp.route("/new", methods=["POST"])
@_require_user
def create_chat(clerk_id):
    data = request.get_json(silent=True) or {}
    new_chat = Chat(clerk_id=clerk_id, title=(data.get("title") or "New Chat")[:255])
    db.session.add(new_chat)
    db.session.commit()
    return jsonify({
        "chat_id": new_chat.id,
        "title": new_chat.title,
        "created_at": new_chat.created_at.isoformat(),
    })


# ----------- SAVE USER OR BOT MESSAGE -----------
@chat_bp.route("/message", methods=["POST"])
@_require_user
def save_message(clerk_id):
    data = request.get_json(silent=True) or {}
    chat = _own_chat(clerk_id, data.get("chat_id"))
    if not chat:
        return _not_found()
    if data.get("sender") not in ("user", "bot") or not data.get("content"):
        return jsonify({"error": "sender (user|bot) and content are required"}), 400
    msg = Message(chat_id=chat.id, sender=data["sender"], content=data["content"])
    db.session.add(msg)
    db.session.commit()
    return jsonify({"status": "saved", "message_id": msg.id})


# ----------- GET ALL MESSAGES FROM CHAT -----------
@chat_bp.route("/messages", methods=["GET"])
@_require_user
def get_messages(clerk_id):
    chat = _own_chat(clerk_id, request.args.get("chat_id", type=int))
    if not chat:
        return _not_found()
    msgs = Message.query.filter_by(chat_id=chat.id).order_by(Message.created_at.asc(), Message.id.asc()).all()
    return jsonify([
        {"id": m.id, "sender": m.sender, "content": m.content, "timestamp": m.created_at.isoformat()}
        for m in msgs
    ])


# ----------- GET CHAT HISTORY FOR USER -----------
@chat_bp.route("/history", methods=["GET"])
@_require_user
def chat_history(clerk_id):
    limit = min(request.args.get("limit", 20, type=int), 100)
    chats = Chat.query.filter_by(clerk_id=clerk_id, is_active=True) \
        .order_by(Chat.updated_at.desc()).limit(limit).all()
    return jsonify([
        {
            "id": c.id,
            "title": c.title,
            "created_at": c.created_at.isoformat(),
            "updated_at": c.updated_at.isoformat(),
            "message_count": Message.query.filter_by(chat_id=c.id).count(),
        }
        for c in chats
    ])


# ----------- SEARCH CHATS -----------
@chat_bp.route("/search", methods=["GET"])
@_require_user
def search_chats(clerk_id):
    query = (request.args.get("query") or "").strip()
    if not query:
        return jsonify([])
    pattern = f"%{query}%"
    by_title = Chat.query.filter(
        Chat.clerk_id == clerk_id, Chat.is_active.is_(True), Chat.title.ilike(pattern)
    ).all()
    by_message = Chat.query.join(Message, Message.chat_id == Chat.id).filter(
        Chat.clerk_id == clerk_id, Chat.is_active.is_(True), Message.content.ilike(pattern)
    ).distinct().all()
    chats = sorted({c.id: c for c in by_title + by_message}.values(), key=lambda c: c.updated_at, reverse=True)
    return jsonify([
        {"id": c.id, "title": c.title, "created_at": c.created_at.isoformat(), "updated_at": c.updated_at.isoformat()}
        for c in chats
    ])


# ----------- GET SEARCH HISTORY -----------
@chat_bp.route("/search-history", methods=["GET"])
@_require_user
def get_search_history(clerk_id):
    limit = min(request.args.get("limit", 50, type=int), 200)
    query = db.session.query(SearchHistory).filter_by(clerk_id=clerk_id)
    if request.args.get("type"):
        query = query.filter_by(query_type=request.args["type"])
    searches = query.order_by(SearchHistory.created_at.desc(), SearchHistory.id.desc()).limit(limit).all()
    return jsonify([
        {
            "id": s.id,
            "query": s.query,
            "query_type": s.query_type,
            "response_summary": s.response_summary,
            "created_at": s.created_at.isoformat(),
            "is_favorite": s.is_favorite,
            "chat_id": s.chat_id,
        }
        for s in searches
    ])


# ----------- SAVE SEARCH TO HISTORY -----------
@chat_bp.route("/search-history", methods=["POST"])
@_require_user
def save_search_history(clerk_id):
    data = request.get_json(silent=True) or {}
    query = (data.get("query") or "").strip()
    if not query:
        return jsonify({"error": "query is required"}), 400
    chat = _own_chat(clerk_id, data.get("chat_id"))

    # Skip a repeat of the same query on the same day.
    start_of_day = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    if db.session.query(SearchHistory).filter_by(clerk_id=clerk_id, query=query) \
            .filter(SearchHistory.created_at >= start_of_day).first():
        return jsonify({"status": "duplicate_skipped"})

    entry = SearchHistory(
        clerk_id=clerk_id,
        chat_id=chat.id if chat else None,
        query=query,
        query_type=determine_query_type(query),
        response_summary=(data.get("response_summary") or "")[:500],
    )
    db.session.add(entry)
    db.session.commit()
    return jsonify({"status": "saved", "search_id": entry.id, "query_type": entry.query_type})


def _own_search(clerk_id, search_id):
    return db.session.query(SearchHistory).filter_by(id=search_id, clerk_id=clerk_id).first()


# ----------- TOGGLE FAVORITE SEARCH -----------
@chat_bp.route("/search-history/<int:search_id>/favorite", methods=["POST"])
@_require_user
def toggle_favorite_search(clerk_id, search_id):
    entry = _own_search(clerk_id, search_id)
    if not entry:
        return _not_found()
    entry.is_favorite = not entry.is_favorite
    db.session.commit()
    return jsonify({"status": "updated", "is_favorite": entry.is_favorite})


# ----------- DELETE SEARCH HISTORY ENTRY -----------
@chat_bp.route("/search-history/<int:search_id>", methods=["DELETE"])
@_require_user
def delete_search_history(clerk_id, search_id):
    entry = _own_search(clerk_id, search_id)
    if not entry:
        return _not_found()
    db.session.delete(entry)
    db.session.commit()
    return jsonify({"status": "deleted"})


# ----------- CLEAR ALL SEARCH HISTORY -----------
@chat_bp.route("/search-history/clear", methods=["DELETE"])
@_require_user
def clear_search_history(clerk_id):
    db.session.query(SearchHistory).filter_by(clerk_id=clerk_id).delete()
    db.session.commit()
    return jsonify({"status": "cleared"})


# ----------- UPDATE CHAT TITLE -----------
@chat_bp.route("/chat/<int:chat_id>/title", methods=["PUT"])
@_require_user
def update_chat_title(clerk_id, chat_id):
    chat = _own_chat(clerk_id, chat_id)
    if not chat:
        return _not_found()
    title = ((request.get_json(silent=True) or {}).get("title") or "").strip()
    if not title:
        return jsonify({"error": "title is required"}), 400
    chat.title = title[:255]
    chat.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({"status": "updated", "title": chat.title})


# ----------- DELETE CHAT -----------
@chat_bp.route("/chat/<int:chat_id>", methods=["DELETE"])
@_require_user
def delete_chat(clerk_id, chat_id):
    chat = _own_chat(clerk_id, chat_id)
    if not chat:
        return _not_found()
    chat.is_active = False  # soft delete
    db.session.commit()
    return jsonify({"status": "deleted"})


# ----------- AI REPLY WITH HISTORY TRACKING -----------
@chat_bp.route("/ai-reply", methods=["POST"])
@_require_user
def ai_reply(clerk_id):
    data = request.get_json(silent=True) or {}
    chat = _own_chat(clerk_id, data.get("chat_id"))
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"error": "chat_id and message are required"}), 400
    if not chat:
        return _not_found()
    ai_text = get_ai_reply(message)
    _record_search(clerk_id, chat.id, message, _summary(ai_text))
    db.session.commit()
    return jsonify({"chat_id": chat.id, "reply": ai_text, "query_type": determine_query_type(message)})


# ----------- SEND AND GET BOT REPLY WITH HISTORY -----------
@chat_bp.route("/send", methods=["POST"])
@_require_user
def send_message(clerk_id):
    data = request.get_json(silent=True) or {}
    chat = _own_chat(clerk_id, data.get("chat_id"))
    user_msg = (data.get("message") or "").strip()
    if not user_msg:
        return jsonify({"error": "chat_id and message are required"}), 400
    if not chat:
        return _not_found()
    if len(user_msg) > MAX_MESSAGE_LENGTH:
        return jsonify({"error": f"message must be at most {MAX_MESSAGE_LENGTH} characters"}), 400

    bot_reply = get_ai_reply(user_msg)
    db.session.add(Message(chat_id=chat.id, sender="user", content=user_msg))
    bot_message = Message(chat_id=chat.id, sender="bot", content=bot_reply)
    db.session.add(bot_message)
    _touch(chat, user_msg)
    _record_search(clerk_id, chat.id, user_msg, _summary(bot_reply))
    db.session.commit()
    return jsonify({"reply": bot_reply, "message_id": bot_message.id, "query_type": determine_query_type(user_msg)})


# ----------- SAVE LOCAL AI MESSAGES -----------
@chat_bp.route("/save-local", methods=["POST"])
@_require_user
def save_local_messages(clerk_id):
    """Save a question and the reply produced client-side (Cohere proxy or local fallback)."""
    data = request.get_json(silent=True) or {}
    user_message = data.get("user_message")
    bot_response = data.get("bot_response")
    if not all([data.get("chat_id"), user_message, bot_response]):
        return jsonify({"error": "Missing required fields"}), 400
    chat = _own_chat(clerk_id, data.get("chat_id"))
    if not chat:
        return _not_found()

    user_msg = Message(chat_id=chat.id, sender="user", content=user_message)
    bot_msg = Message(chat_id=chat.id, sender="bot", content=bot_response)
    db.session.add_all([user_msg, bot_msg])
    _touch(chat, user_message)
    db.session.commit()
    return jsonify({"status": "saved", "user_message_id": user_msg.id, "bot_message_id": bot_msg.id})


# ----------- HELPER FUNCTIONS -----------

def determine_query_type(query):
    """Determine the type of query based on keywords"""
    query_lower = query.lower()
    
    if any(word in query_lower for word in ['hotel', 'stay', 'accommodation', 'lodge', 'guesthouse']):
        return 'hotel'
    elif any(word in query_lower for word in ['restaurant', 'food', 'eat', 'cuisine', 'meal', 'dining']):
        return 'restaurant'
    elif any(word in query_lower for word in ['trek', 'hiking', 'mountain', 'everest', 'annapurna', 'adventure']):
        return 'trekking'
    elif any(word in query_lower for word in ['temple', 'culture', 'heritage', 'durbar', 'monastery', 'stupa']):
        return 'culture'
    elif any(word in query_lower for word in ['weather', 'climate', 'season', 'temperature']):
        return 'weather'
    elif any(word in query_lower for word in ['price', 'cost', 'budget', 'money', 'expensive']):
        return 'budget'
    elif any(word in query_lower for word in ['kathmandu', 'pokhara', 'chitwan', 'lumbini', 'place', 'destination']):
        return 'destination'
    else:
        return 'general'


def generate_chat_title(first_message):
    """Generate a chat title from the first message"""
    # Clean and truncate the message
    title = re.sub(r'[^\w\s]', '', first_message)
    title = ' '.join(title.split()[:4])  # Take first 4 words
    
    if len(title) > 30:
        title = title[:27] + "..."
    
    return title if title else "New Chat"

"""
Tests for the chat history routes (/api/chat/*): every route is keyed on the
verified caller, and a chat or search entry belonging to someone else behaves
as if it does not exist.

Records are created under test-only clerk ids and removed in tearDown.

Run from client-server/:
    python -m unittest tests.test_chat_routes -v
"""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret")
os.environ["CLERK_AUTH_INSECURE_DEV"] = "1"

from app.app import create_app                         # noqa: E402
from app.database import db                            # noqa: E402
from app.models import Chat, Message, SearchHistory    # noqa: E402

USER_A = "test-chat-user-a"
USER_B = "test-chat-user-b"
A = {"X-Clerk-User-Id": USER_A}
B = {"X-Clerk-User-Id": USER_B}


class ChatRoutesTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config.update(TESTING=True)
        cls.client = cls.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.query(SearchHistory).filter(SearchHistory.clerk_id.in_([USER_A, USER_B])).delete()
            chats = Chat.query.filter(Chat.clerk_id.in_([USER_A, USER_B])).all()
            for c in chats:
                Message.query.filter_by(chat_id=c.id).delete()
                db.session.delete(c)
            db.session.commit()

    def _chat(self, headers=A, title="Rara lake in June"):
        r = self.client.post("/api/chat/new", json={"title": title}, headers=headers)
        self.assertEqual(r.status_code, 200, r.get_json())
        return r.get_json()["chat_id"]

    # ── Auth ──────────────────────────────────────────────────────────────

    def test_anonymous_callers_get_401(self):
        for method, url in [
            ("post", "/api/chat/new"), ("get", "/api/chat/history"),
            ("get", "/api/chat/search?query=x"), ("get", "/api/chat/search-history"),
            ("delete", "/api/chat/search-history/clear"),
        ]:
            r = getattr(self.client, method)(url, json={} if method == "post" else None)
            self.assertEqual(r.status_code, 401, url)

    # ── Search (roadmap 1.3: used to 500 on Chat.user_id) ────────────────

    def test_search_finds_own_chats_by_title_and_message(self):
        cid = self._chat(title="Rara lake in June")
        self.client.post("/api/chat/message", json={"chat_id": cid, "sender": "user", "content": "permits for Dolpo?"}, headers=A)
        self._chat(headers=B, title="Rara lake for B")

        by_title = self.client.get("/api/chat/search?query=rara", headers=A)
        self.assertEqual(by_title.status_code, 200, by_title.get_json())
        self.assertEqual([c["id"] for c in by_title.get_json()], [cid])

        by_message = self.client.get("/api/chat/search?query=dolpo", headers=A).get_json()
        self.assertEqual([c["id"] for c in by_message], [cid])

    # ── Search history ────────────────────────────────────────────────────

    def test_search_history_is_per_user(self):
        r = self.client.post("/api/chat/search-history", json={"query": "best time for Everest"}, headers=A)
        self.assertEqual(r.status_code, 200, r.get_json())
        sid = r.get_json()["search_id"]
        self.client.post("/api/chat/search-history", json={"query": "hotels in Pokhara"}, headers=B)

        mine = self.client.get("/api/chat/search-history", headers=A).get_json()
        self.assertEqual([s["query"] for s in mine], ["best time for Everest"])

        # Someone else's entry behaves as missing.
        self.assertEqual(self.client.post(f"/api/chat/search-history/{sid}/favorite", headers=B).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/chat/search-history/{sid}", headers=B).status_code, 404)
        fav = self.client.post(f"/api/chat/search-history/{sid}/favorite", headers=A)
        self.assertTrue(fav.get_json()["is_favorite"])

        self.client.delete("/api/chat/search-history/clear", headers=A)
        self.assertEqual(self.client.get("/api/chat/search-history", headers=A).get_json(), [])
        self.assertEqual(len(self.client.get("/api/chat/search-history", headers=B).get_json()), 1)

    # ── Ownership of chats ────────────────────────────────────────────────

    def test_other_users_chat_behaves_as_missing(self):
        cid = self._chat()
        self.assertEqual(self.client.get(f"/api/chat/messages?chat_id={cid}", headers=B).status_code, 404)
        self.assertEqual(self.client.post("/api/chat/message", json={"chat_id": cid, "sender": "user", "content": "x"}, headers=B).status_code, 404)
        self.assertEqual(self.client.put(f"/api/chat/chat/{cid}/title", json={"title": "hijack"}, headers=B).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/chat/chat/{cid}", headers=B).status_code, 404)
        self.assertEqual(self.client.post("/api/chat/save-local", json={
            "chat_id": cid, "user_message": "q", "bot_response": "a"}, headers=B).status_code, 404)

        history = self.client.get("/api/chat/history", headers=A).get_json()
        self.assertEqual([c["id"] for c in history], [cid])
        self.assertEqual(history[0]["title"], "Rara lake in June")

    def test_owner_saves_messages_and_renames(self):
        cid = self._chat(title="New Chat")
        r = self.client.post("/api/chat/save-local", json={
            "chat_id": cid, "user_message": "When to visit Lumbini?", "bot_response": "October to March."}, headers=A)
        self.assertEqual(r.status_code, 200, r.get_json())
        msgs = self.client.get(f"/api/chat/messages?chat_id={cid}", headers=A).get_json()
        self.assertEqual([m["sender"] for m in msgs], ["user", "bot"])

        self.assertEqual(self.client.put(f"/api/chat/chat/{cid}/title", json={"title": "Lumbini"}, headers=A).status_code, 200)
        self.assertEqual(self.client.delete(f"/api/chat/chat/{cid}", headers=A).status_code, 200)
        self.assertEqual(self.client.get("/api/chat/history", headers=A).get_json(), [])

    @mock.patch("app.routes.chat_routes.get_ai_reply", return_value="Go in autumn.")
    def test_send_records_search_history_for_caller(self, _ai):
        cid = self._chat()
        r = self.client.post("/api/chat/send", json={"chat_id": cid, "message": "best trek in October"}, headers=A)
        self.assertEqual(r.status_code, 200, r.get_json())
        self.assertEqual(r.get_json()["reply"], "Go in autumn.")
        mine = self.client.get("/api/chat/search-history", headers=A).get_json()
        self.assertEqual([s["query"] for s in mine], ["best trek in October"])
        self.assertEqual(self.client.post("/api/chat/send", json={"chat_id": cid, "message": "x"}, headers=B).status_code, 404)


    def test_global_search_saves_history_when_asked(self):
        r = self.client.get("/api/search?q=pokhara&save=1", headers=A)
        self.assertEqual(r.status_code, 200)
        mine = self.client.get("/api/chat/search-history", headers=A).get_json()
        self.assertEqual([s["query"] for s in mine], ["pokhara"])
        self.client.get("/api/search?q=pokhara", headers=A)  # no save flag
        self.assertEqual(len(self.client.get("/api/chat/search-history", headers=A).get_json()), 1)

    def test_search_has_no_hotel_results(self):
        body = self.client.get("/api/search?q=hotel&category=hotels", headers=A).get_json()
        self.assertEqual(set(body["results"]), {"places"})
        body = self.client.get("/api/search?q=pokhara", headers=A).get_json()
        self.assertEqual(set(body["results"]), {"places"})

    def test_newsletter_endpoints_are_gone(self):
        for path in ("/api/users/subscribe", "/api/users/unsubscribe"):
            self.assertEqual(self.client.post(path, json={"email": "x@example.test"}).status_code, 404)

if __name__ == "__main__":
    unittest.main()

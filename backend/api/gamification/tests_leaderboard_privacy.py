"""Release 1.1 privacy hotfix: leaderboards show display names only."""

import json

from django.core.cache import cache
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient, APITestCase

from api.gamification.models import XPTransaction

User = get_user_model()
URL = "/api/v1/gamification/leaderboard/"


def make_user(email, first_name, xp, **extra):
    user = User.objects.create_user(
        email=email, password="pw-not-secret-1", first_name=first_name, last_name="Zed", **extra
    )
    XPTransaction.objects.create(user=user, amount=xp, source="test", source_type="t", source_id=1)
    return user


class LeaderboardPrivacyTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.alice = make_user("alice.secret@example.test", "Alice", 500)
        self.nameless = make_user("nameless.person@example.test", "", 300)
        self.hidden = make_user("hidden.user@example.test", "Hana", 900)
        self.hidden.profile.leaderboard_opt_out = True
        self.hidden.profile.save()
        self.viewer = make_user("viewer.me@example.test", "Vic", 100)
        self.staff = make_user("staff.boss@example.test", "Sam", 50, is_staff=True)

    def get(self, user=None, **headers):
        client = APIClient()
        if user:
            client.force_authenticate(user)
        return client.get(URL, **headers)

    def body(self, resp):
        return json.dumps(resp.json())

    def test_anonymous_is_refused(self):
        self.assertIn(self.get().status_code, (401, 403))

    def test_learner_sees_no_ids_or_email_parts(self):
        resp = self.get(self.viewer)
        self.assertEqual(resp.status_code, 200)
        text = self.body(resp)
        for u in (self.alice, self.nameless, self.hidden, self.staff):
            local, domain = u.email.split("@")
            self.assertNotIn(u.email, text)
            self.assertNotIn(local, text)
            self.assertNotIn(domain, text)
        for entry in resp.json()["leaderboard"]:
            self.assertNotIn("id", entry["user"])
            self.assertEqual(set(entry["user"]), {"display_name", "username"})
        # the learner's own email also stays out of the list
        self.assertNotIn("viewer.me", text)

    def test_display_name_and_fallback_en(self):
        rows = self.get(self.viewer).json()["leaderboard"]
        names = {r["rank"]: r["user"]["display_name"] for r in rows}
        self.assertEqual(names[1], "Alice")
        self.assertEqual(names[2], "Learner #2")

    def test_fallback_ar(self):
        self.viewer.profile.language = "ar"
        self.viewer.profile.save()
        rows = self.get(self.viewer).json()["leaderboard"]
        self.assertEqual(rows[1]["user"]["display_name"], "متعلم رقم 2")

    def test_language_from_accept_language_header(self):
        from django.contrib.auth.models import AnonymousUser
        from django.test import RequestFactory
        from api.gamification.leaderboard_privacy import request_language

        req = RequestFactory().get(URL, HTTP_ACCEPT_LANGUAGE="ar-EG,ar;q=0.9")
        req.user = AnonymousUser()
        self.assertEqual(request_language(req), "ar")

    def test_opt_out_hidden_from_others_but_sees_own_rank(self):
        names = [r["user"]["display_name"] for r in self.get(self.viewer).json()["leaderboard"]]
        self.assertNotIn("Hana", names)
        cache.clear()
        mine = self.get(self.hidden).json()
        self.assertNotIn("Hana", [r["user"]["display_name"] for r in mine["leaderboard"]])
        self.assertIsNotNone(mine["user_rank"])
        self.assertEqual(mine["user_rank"]["total_xp"], 900)

    def test_is_self_flag(self):
        rows = self.get(self.alice).json()["leaderboard"]
        self.assertEqual([r["is_self"] for r in rows if r["rank"] == 1], [True])
        self.assertEqual(sum(r["is_self"] for r in rows), 1)

    def test_staff_keeps_ids_but_not_emails(self):
        resp = self.get(self.staff)
        text = self.body(resp)
        self.assertIn("id", resp.json()["leaderboard"][0]["user"])
        self.assertNotIn("alice.secret", text)

    def test_cache_does_not_leak_staff_ids_to_learner(self):
        self.get(self.staff)  # fills the cache first
        resp = self.get(self.viewer)
        for entry in resp.json()["leaderboard"]:
            self.assertNotIn("id", entry["user"])

    def test_profile_serializer_exposes_opt_out(self):
        from api.users.serializers import UserProfileSerializer

        self.assertIn("leaderboard_opt_out", UserProfileSerializer(self.viewer.profile).data)
        field = UserProfileSerializer().fields["leaderboard_opt_out"]
        self.assertFalse(field.read_only)
        self.assertFalse(self.viewer.profile.leaderboard_opt_out)


class DisplayNameRuleTests(APITestCase):
    def name(self, first_name, email="who.ever@example.test", rank=3, lang="en"):
        from api.gamification.leaderboard_privacy import display_name

        class U:
            pass

        u = U()
        u.first_name = first_name
        u.email = email
        return display_name(u, rank, lang)

    def test_plain_name_kept(self):
        self.assertEqual(self.name("Alice"), "Alice")
        self.assertEqual(self.name("سارة"), "سارة")

    def test_email_like_name_falls_back(self):
        self.assertEqual(self.name("bob@example.test"), "Learner #3")
        self.assertEqual(self.name("bob@example.test", lang="ar"), "متعلم رقم 3")

    def test_link_falls_back(self):
        self.assertEqual(self.name("https://x.test/me"), "Learner #3")

    def test_phone_like_digits_fall_back(self):
        self.assertEqual(self.name("0123 456 7890"), "Learner #3")
        self.assertEqual(self.name("٠١٢٣٤٥٦٧٨٩"), "Learner #3")
        self.assertEqual(self.name("Room 12"), "Room 12")

    def test_email_prefix_name_falls_back(self):
        self.assertEqual(self.name("Who.Ever"), "Learner #3")

    def test_long_name_is_cut(self):
        self.assertEqual(len(self.name("A" * 100)), 40)


class OptOutCacheTests(APITestCase):
    def test_opt_out_clears_cached_board(self):
        cache.clear()
        a = make_user("a.one@example.test", "Ann", 200)
        b = make_user("b.two@example.test", "Ben", 100)
        client = APIClient()
        client.force_authenticate(b)
        names = [r["user"]["display_name"] for r in client.get(URL).json()["leaderboard"]]
        self.assertIn("Ann", names)
        a.profile.leaderboard_opt_out = True
        a.profile.save()
        names = [r["user"]["display_name"] for r in client.get(URL).json()["leaderboard"]]
        self.assertNotIn("Ann", names)


class ChallengeAndSimulationPrivacyTests(APITestCase):
    def test_challenge_top_participants_hide_opted_out_and_emails(self):
        from datetime import timedelta

        from django.utils import timezone
        from api.gamification.models import ChallengeParticipant, GlobalChallenge
        from api.gamification.serializers import GlobalChallengeDetailSerializer

        now = timezone.now()
        ch = GlobalChallenge.objects.create(
            title="C", description="d", action_type="reach_xp", target_count=10,
            starts_at=now, ends_at=now + timedelta(days=1),
        )
        shown = make_user("shown.person@example.test", "Sue", 1)
        mail = make_user("mailer.person@example.test", "me@example.test", 1)
        hidden = make_user("hidden.person@example.test", "Hugo", 1)
        hidden.profile.leaderboard_opt_out = True
        hidden.profile.save()
        for user, progress in ((shown, 9), (mail, 8), (hidden, 10)):
            ChallengeParticipant.objects.create(challenge=ch, user=user, progress=progress)
        top = GlobalChallengeDetailSerializer(ch).get_top_participants(ch)
        self.assertEqual([t["username"] for t in top], ["Sue", "Learner #2"])
        text = json.dumps(top)
        self.assertNotIn("Hugo", text)
        self.assertNotIn("example.test", text)

    def test_challenge_username_has_no_email(self):
        from api.gamification.serializers import ChallengeParticipantSerializer

        class P:  # minimal stand-in; the serializer only reads user and public_rank
            pass

        user = make_user("someone.private@example.test", "", 10)
        p = P()
        p.user = user
        p.public_rank = 4
        ser = ChallengeParticipantSerializer()
        self.assertEqual(ser.get_username(p), "Learner #4")
